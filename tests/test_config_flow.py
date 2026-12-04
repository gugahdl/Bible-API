"""Tests for the config and options flows."""
from __future__ import annotations

from unittest.mock import patch

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.verse_of_the_day.const import (
    API_BASE_URL,
    CONF_APP_KEY,
    CONF_LANGUAGE,
    CONF_VERSION,
    CONF_VERSION_NAMES,
    CONF_VERSIONS,
    DOMAIN,
)

BIBLES = {
    "data": [
        {"id": 129, "title": "Nova Versão Internacional", "abbreviation": "NVI"},
        {"id": 212, "title": "Almeida Revista e Corrigida", "abbreviation": "ARC"},
    ]
}


async def test_full_user_flow(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """App key -> pick versions -> entry created."""
    aioclient_mock.get(f"{API_BASE_URL}/bibles", json=BIBLES)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_APP_KEY: " key ", CONF_LANGUAGE: "por"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "select"

    with patch(
        "custom_components.verse_of_the_day.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_VERSION: ["129", "212"]}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {CONF_APP_KEY: "key"}
    assert result["options"][CONF_VERSIONS] == [129, 212]
    assert result["options"][CONF_VERSION_NAMES] == {"129": "NVI", "212": "ARC"}


async def test_invalid_key(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A 401 from the API shows the invalid key error."""
    aioclient_mock.get(f"{API_BASE_URL}/bibles", status=401)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_APP_KEY: "bad", CONF_LANGUAGE: "por"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_app_key"}


async def test_duplicate_app_key_aborts(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """The same App Key can't be added twice."""
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    from custom_components.verse_of_the_day.config_flow import _key_unique_id

    MockConfigEntry(
        domain=DOMAIN, unique_id=_key_unique_id("key"), data={CONF_APP_KEY: "key"}
    ).add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_APP_KEY: "key", CONF_LANGUAGE: "por"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_no_content_shows_no_versions(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """HTTP 204 (no Bibles in that language) is "no versions", not an outage."""
    aioclient_mock.get(f"{API_BASE_URL}/bibles", status=204)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_APP_KEY: "k", CONF_LANGUAGE: "xyz"}
    )
    assert result["errors"] == {"base": "no_versions"}


async def test_reauth_updates_key(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A new App Key entered in the reauth flow replaces the old one."""
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_APP_KEY: "old"},
        options={CONF_VERSIONS: [129], CONF_LANGUAGE: "por"},
    )
    entry.add_to_hass(hass)
    aioclient_mock.get(f"{API_BASE_URL}/bibles", json=BIBLES)

    result = await entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"
    with patch(
        "custom_components.verse_of_the_day.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_APP_KEY: "new"}
        )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data[CONF_APP_KEY] == "new"


async def test_options_language_change_reloads_list(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Changing the language shows the form again with the new list."""
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_APP_KEY: "key"},
        options={CONF_VERSIONS: [129], CONF_VERSION_NAMES: {"129": "NVI"}, CONF_LANGUAGE: "por"},
    )
    entry.add_to_hass(hass)
    aioclient_mock.get(f"{API_BASE_URL}/bibles", json=BIBLES)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_VERSION: ["129"], CONF_LANGUAGE: "eng"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "language_changed"}
    with patch(
        "custom_components.verse_of_the_day.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {CONF_VERSION: ["129"], CONF_LANGUAGE: "eng"}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_LANGUAGE] == "eng"
