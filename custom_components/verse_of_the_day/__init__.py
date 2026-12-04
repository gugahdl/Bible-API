"""Bible Verse of the Day -- an unofficial client of the YouVersion Platform API."""
from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import CARD_FILENAME, CARD_URL_BASE, DOMAIN, PLATFORMS
from .helpers import entry_versions, sensor_unique_id
from .services import async_register_services

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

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


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the actions and the card (once, for all entries).

    The card is registered here, not per entry, so it shows up in the
    dashboard's card picker even while an entry is still retrying setup.
    """
    async_register_services(hass)
    await _async_register_card(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up this entry."""
    hass.data.setdefault(DOMAIN, {})
    _migrate_primary_unique_id(hass, entry)
    # Imported here: sensor.py imports Home Assistant's sensor component.
    from .sensor import async_create_coordinators

    hass.data[DOMAIN][entry.entry_id] = await async_create_coordinators(hass, entry)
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


def _migrate_primary_unique_id(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Give the first version's sensor the same unique id scheme as the rest.

    Before 3.3.0 the first tracked version used ``{entry_id}_votd`` with no
    version suffix. Removing that version then handed its entity (and entity
    id) to whichever version became first. Renaming it in place keeps the
    entity id the user already has.
    """
    versions = entry_versions(entry)
    if not versions:
        return
    registry = er.async_get(hass)
    old_entity_id = registry.async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_votd"
    )
    new_unique_id = sensor_unique_id(entry.entry_id, versions[0])
    if old_entity_id and not registry.async_get_entity_id(
        "sensor", DOMAIN, new_unique_id
    ):
        registry.async_update_entity(old_entity_id, new_unique_id=new_unique_id)
