"""Image platform: the day's verse art from YouVersion, one per tracked version.

The art comes from ``GET /v1/images/{image_id}`` (the id is in the verse of
the day response). Its URL is a public CDN link, so Home Assistant can fetch
it without the App Key. There is no art for some days or languages; then the
entity has no image.
"""
from __future__ import annotations

from typing import Any

from homeassistant.components.image import ImageEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .helpers import image_unique_id


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up one verse-art image per tracked version."""
    coordinators = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        VerseOfTheDayImage(hass, coordinator, entry, version_id)
        for version_id, coordinator in coordinators.items()
    )


class VerseOfTheDayImage(CoordinatorEntity, ImageEntity):
    """The day's verse art."""

    _attr_has_entity_name = True
    _attr_translation_key = "verse_image"
    _attr_content_type = "image/jpeg"

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: Any,
        entry: ConfigEntry,
        version_id: int,
    ) -> None:
        """Initialize the image entity."""
        CoordinatorEntity.__init__(self, coordinator)
        ImageEntity.__init__(self, hass)
        self._attr_unique_id = image_unique_id(entry.entry_id, version_id)
        # Same device as the version's sensor (see sensor.py).
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry.entry_id}_{version_id}")},
        )
        self._current_url: str | None = None
        self._update_from_data()

    def _update_from_data(self) -> None:
        url = (self.coordinator.data or {}).get("image_url")
        if url != self._current_url:
            self._current_url = url
            self._attr_image_url = url
            self._cached_image = None
            self._attr_image_last_updated = dt_util.utcnow() if url else None

    @callback
    def _handle_coordinator_update(self) -> None:
        self._update_from_data()
        super()._handle_coordinator_update()

    @property
    def available(self) -> bool:
        """Available only when there is art for today."""
        return super().available and self._current_url is not None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Credit line YouVersion asks to show with the art."""
        data = self.coordinator.data or {}
        return {
            "attribution": data.get("image_attribution"),
            "reference": data.get("reference"),
        }
