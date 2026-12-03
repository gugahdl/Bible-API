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
