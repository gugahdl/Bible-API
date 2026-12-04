"""Bible Verse of the Day -- an unofficial client of the YouVersion Platform API."""
from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import CARD_FILENAME, CARD_URL_BASE, DOMAIN, PLATFORMS

_CARD_REGISTERED = "card_registered"


async def _async_register_card(hass: HomeAssistant) -> None:
    """Serve the bundled Lovelace card and load it on every dashboard.

    Done once per Home Assistant run, no matter how many entries exist.
    The integration version goes in the URL so browsers drop a cached copy
    after an update.
    """
    domain_data = hass.data.setdefault(DOMAIN, {})
    if domain_data.get(_CARD_REGISTERED):
        return
    # Both are "after_dependencies": always present in a normal install,
    # but the sensors must still work without a frontend (e.g. in tests).
    if hass.http is None or "frontend" not in hass.config.components:
        return
    domain_data[_CARD_REGISTERED] = True

    path = Path(__file__).parent / "frontend" / CARD_FILENAME
    await hass.http.async_register_static_paths(
        [StaticPathConfig(f"{CARD_URL_BASE}/{CARD_FILENAME}", str(path), True)]
    )
    integration = await async_get_integration(hass, DOMAIN)
    add_extra_js_url(
        hass, f"{CARD_URL_BASE}/{CARD_FILENAME}?v={integration.version}"
    )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up this entry."""
    hass.data.setdefault(DOMAIN, {})
    await _async_register_card(hass)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload the config entry when options are updated."""
    await hass.config_entries.async_reload(entry.entry_id)
