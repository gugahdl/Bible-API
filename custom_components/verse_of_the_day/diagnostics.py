"""Diagnostics for Bible Verse of the Day (Settings > Devices > Download diagnostics).

The App Key is a secret, so it is redacted. Verse text is left out: it isn't
needed to debug and it's the publisher's content.
"""
from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_APP_KEY, DOMAIN

_TO_REDACT = {CONF_APP_KEY}
_SKIP = {"text", "html"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinators = hass.data.get(DOMAIN, {}).get(entry.entry_id, {})
    return {
        "entry": {
            "data": async_redact_data(dict(entry.data), _TO_REDACT),
            "options": dict(entry.options),
        },
        "versions": {
            str(version_id): {
                "last_update_success": coordinator.last_update_success,
                "data": {
                    key: value
                    for key, value in (coordinator.data or {}).items()
                    if key not in _SKIP
                },
            }
            for version_id, coordinator in coordinators.items()
        },
    }
