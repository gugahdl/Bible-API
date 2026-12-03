"""Tests for the Bible Verse of the Day integration."""
from __future__ import annotations

import re

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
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
