"""Tests for the Bible Verse of the Day integration."""
from __future__ import annotations

import re

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.verse_of_the_day.const import (
    API_BASE_URL,
    CONF_APP_KEY,
    CONF_VERSION,
    CONF_VERSION_NAME,
    CONF_VERSION_NAMES,
    CONF_VERSIONS,
    DOMAIN,
)
from custom_components.verse_of_the_day.helpers import (
    entry_version_names,
    entry_versions,
    versions_tracked_elsewhere,
)


def _entry(**options) -> MockConfigEntry:
    return MockConfigEntry(domain=DOMAIN, data={CONF_APP_KEY: "key"}, options=options)


def test_entry_versions_current_and_legacy() -> None:
    """Both the multi-version and the pre-2.2.0 layouts are read."""
    current = _entry(
        **{CONF_VERSIONS: [129, "212", 129], CONF_VERSION_NAMES: {"129": "NVI"}}
    )
    assert entry_versions(current) == [129, 212]
    assert entry_version_names(current) == {129: "NVI"}

    legacy = _entry(**{CONF_VERSION: "129", CONF_VERSION_NAME: "NVI"})
    assert entry_versions(legacy) == [129]
    assert entry_version_names(legacy) == {129: "NVI"}

    assert entry_versions(_entry()) == []


async def test_versions_tracked_elsewhere(hass: HomeAssistant) -> None:
    """Versions of other entries are reported, the excluded one is not."""
    first = _entry(**{CONF_VERSIONS: [129]})
    second = _entry(**{CONF_VERSIONS: [212]})
    first.add_to_hass(hass)
    second.add_to_hass(hass)
    assert versions_tracked_elsewhere(hass) == {129, 212}
    assert versions_tracked_elsewhere(hass, exclude_entry_id=first.entry_id) == {212}


async def test_setup_creates_sensor_with_copyright(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """The sensor shows the reference, the text and the version copyright."""
    aioclient_mock.get(
        re.compile(rf"{API_BASE_URL}/verse-of-the-days/\d+"),
        json={"day": 1, "passage_id": "JHN.3.16", "image_id": None},
    )
    aioclient_mock.get(
        f"{API_BASE_URL}/bibles/129/passages/JHN.3.16",
        json={"id": "JHN.3.16", "content": "Porque Deus tanto amou o mundo", "reference": "João 3:16"},
    )
    aioclient_mock.get(
        f"{API_BASE_URL}/bibles/129",
        json={"id": 129, "copyright": "<p>Copyright © Biblica</p>"},
    )

    entry = _entry(**{CONF_VERSIONS: [129], CONF_VERSION_NAMES: {"129": "NVI"}})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED

    state = hass.states.get("sensor.nvi_verse_of_the_day")
    assert state is not None
    assert state.state == "João 3:16"
    assert state.attributes["text"] == "Porque Deus tanto amou o mundo"
    assert state.attributes["copyright"] == "Copyright © Biblica"
    assert state.attributes["url"] == "https://www.bible.com/bible/129/JHN.3.16"


async def test_votd_falls_back_to_legacy_path(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """If the documented path 404s, the old underscore path is tried."""
    aioclient_mock.get(re.compile(rf"{API_BASE_URL}/verse-of-the-days/\d+"), status=404, text="nf")
    aioclient_mock.get(
        re.compile(rf"{API_BASE_URL}/verse_of_the_days/\d+"),
        json={"day": 1, "passage_id": "PSA.23.1"},
    )
    aioclient_mock.get(
        f"{API_BASE_URL}/bibles/129/passages/PSA.23.1",
        json={"id": "PSA.23.1", "content": "O Senhor é o meu pastor", "reference": "Salmos 23:1"},
    )
    aioclient_mock.get(f"{API_BASE_URL}/bibles/129", json={"id": 129})

    entry = _entry(**{CONF_VERSIONS: [129], CONF_VERSION_NAMES: {"129": "NVI"}})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.nvi_verse_of_the_day").state == "Salmos 23:1"


def _mock_api(aioclient_mock: AiohttpClientMocker, passage: str, reference: str) -> None:
    aioclient_mock.get(
        re.compile(rf"{API_BASE_URL}/verse-of-the-days/\d+"),
        json={"passage_id": passage},
    )
    aioclient_mock.get(
        f"{API_BASE_URL}/bibles/129/passages/{passage}",
        json={"id": passage, "content": "texto", "reference": reference},
    )
    aioclient_mock.get(f"{API_BASE_URL}/bibles/129", json={"copyright": "©"})


async def _setup(hass: HomeAssistant) -> MockConfigEntry:
    entry = _entry(**{CONF_VERSIONS: [129], CONF_VERSION_NAMES: {"129": "NVI"}})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_new_verse_at_local_midnight(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer
) -> None:
    """The verse changes at midnight in Home Assistant's time zone."""
    await hass.config.async_set_time_zone("America/Sao_Paulo")
    # 23:50 in São Paulo on 3 Dec = 02:50 UTC on 4 Dec.
    freezer.move_to("2026-12-04T02:50:00+00:00")
    _mock_api(aioclient_mock, "JHN.3.16", "João 3:16")
    await _setup(hass)
    state = hass.states.get("sensor.nvi_verse_of_the_day")
    assert state.attributes["date"] == "2026-12-03"

    aioclient_mock.clear_requests()
    _mock_api(aioclient_mock, "PSA.23.1", "Salmos 23:1")
    freezer.move_to("2026-12-04T03:00:15+00:00")  # 00:00:15 local
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    state = hass.states.get("sensor.nvi_verse_of_the_day")
    assert state.state == "Salmos 23:1"
    assert state.attributes["date"] == "2026-12-04"


async def test_failure_same_day_keeps_verse_new_day_unavailable(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer
) -> None:
    """Same-day failures keep today's verse; a new day never shows yesterday's."""
    await hass.config.async_set_time_zone("America/Sao_Paulo")
    freezer.move_to("2026-12-04T13:00:00+00:00")  # 10:00 local
    _mock_api(aioclient_mock, "JHN.3.16", "João 3:16")
    await _setup(hass)

    aioclient_mock.clear_requests()
    aioclient_mock.get(re.compile(rf"{API_BASE_URL}/.*"), status=500, text="boom")

    # Same day: a refresh doesn't even call the API, verse stays.
    freezer.move_to("2026-12-04T16:00:00+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.nvi_verse_of_the_day").state == "João 3:16"

    # Next day, API down: unavailable rather than yesterday's verse.
    freezer.move_to("2026-12-05T03:00:15+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.nvi_verse_of_the_day").state == "unavailable"


async def test_card_registered_once(hass: HomeAssistant) -> None:
    """The bundled card is served and added to the frontend only once."""
    from unittest.mock import AsyncMock, MagicMock, patch

    from custom_components.verse_of_the_day import _async_register_card

    hass.http = MagicMock(async_register_static_paths=AsyncMock())
    hass.config.components.add("frontend")
    with patch(
        "custom_components.verse_of_the_day.add_extra_js_url"
    ) as add_js:
        await _async_register_card(hass)
        await _async_register_card(hass)

    hass.http.async_register_static_paths.assert_awaited_once()
    config = hass.http.async_register_static_paths.call_args.args[0][0]
    assert config.url_path == "/verse_of_the_day/verse-of-the-day-card.js"
    assert config.path.endswith("frontend/verse-of-the-day-card.js")
    add_js.assert_called_once()
    assert add_js.call_args.args[1].startswith(
        "/verse_of_the_day/verse-of-the-day-card.js?v="
    )


async def test_card_skipped_without_frontend(hass: HomeAssistant) -> None:
    """Without http/frontend the integration still loads, minus the card."""
    from custom_components.verse_of_the_day import _async_register_card

    hass.http = None
    await _async_register_card(hass)
    assert not hass.data.get(DOMAIN, {}).get("card_registered")


async def test_primary_unique_id_migrated(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """The old unsuffixed unique id is renamed in place, keeping the entity id."""
    from homeassistant.helpers import entity_registry as er

    _mock_api(aioclient_mock, "JHN.3.16", "João 3:16")
    entry = _entry(**{CONF_VERSIONS: [129], CONF_VERSION_NAMES: {"129": "NVI"}})
    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    old = registry.async_get_or_create(
        "sensor", DOMAIN, f"{entry.entry_id}_votd",
        config_entry=entry, suggested_object_id="nvi_verse_of_the_day",
    )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    migrated = registry.async_get(old.entity_id)
    assert migrated.unique_id == f"{entry.entry_id}_votd_129"
    assert hass.states.get(old.entity_id).attributes["version"] == "NVI"


async def test_unauthorized_starts_reauth(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """HTTP 401 asks the user for a new App Key."""
    aioclient_mock.get(re.compile(rf"{API_BASE_URL}/.*"), status=401, text="no")
    entry = _entry(**{CONF_VERSIONS: [129]})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert any(f["context"]["source"] == "reauth" for f in flows)


async def test_diagnostics_redacts_key(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Diagnostics never contain the App Key or the verse text."""
    from custom_components.verse_of_the_day.diagnostics import (
        async_get_config_entry_diagnostics,
    )

    _mock_api(aioclient_mock, "JHN.3.16", "João 3:16")
    entry = await _setup(hass)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["entry"]["data"]["app_key"] == "**REDACTED**"
    assert "text" not in diag["versions"]["129"]["data"]
    assert diag["versions"]["129"]["data"]["reference"] == "João 3:16"


async def test_verse_image(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """The day's art becomes an image entity, with its credit line."""
    aioclient_mock.get(
        re.compile(rf"{API_BASE_URL}/verse-of-the-days/\d+"),
        json={"passage_id": "JHN.3.16", "image_id": "abc"},
    )
    aioclient_mock.get(
        f"{API_BASE_URL}/bibles/129/passages/JHN.3.16",
        json={"id": "JHN.3.16", "content": "texto", "reference": "João 3:16"},
    )
    aioclient_mock.get(f"{API_BASE_URL}/bibles/129", json={"copyright": "©"})
    aioclient_mock.get(
        f"{API_BASE_URL}/images/abc",
        json={"image_url": "https://cdn.example/abc/1080x1920.jpg", "attribution": "© YouVersion"},
    )
    await _setup(hass)
    images = hass.states.async_all("image")
    assert len(images) == 1
    assert images[0].attributes["attribution"] == "© YouVersion"
    sensor = hass.states.get("sensor.nvi_verse_of_the_day")
    assert sensor.attributes["image_url"] == "https://cdn.example/abc/1080x1920.jpg"
    # The image language follows the entry language (por -> pt).
    votd_calls = [c for c in aioclient_mock.mock_calls if "verse-of-the-days" in str(c[1])]
    assert "language_ranges" in str(votd_calls[0][1])


async def test_card_registered_without_entries(hass: HomeAssistant) -> None:
    """The card is offered in the picker even before any entry loads."""
    from unittest.mock import AsyncMock, patch

    from custom_components.verse_of_the_day import async_setup

    with patch(
        "custom_components.verse_of_the_day._async_register_card", AsyncMock()
    ) as register:
        assert await async_setup(hass, {})
    register.assert_awaited_once_with(hass)
