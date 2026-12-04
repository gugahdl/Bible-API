"""Actions (services) of Bible Verse of the Day.

``verse_of_the_day.get_passage`` returns any Bible passage as response data,
e.g. "Salmos 23" or "John 3:16", in one of the versions you track.
"""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.update_coordinator import UpdateFailed

from .const import DOMAIN
from .passage import to_usfm

SERVICE_GET_PASSAGE = "get_passage"
ATTR_PASSAGE = "passage"
ATTR_VERSION = "version"

_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_PASSAGE): cv.string,
        vol.Optional(ATTR_VERSION): cv.string,
    }
)


def _coordinators(hass: HomeAssistant) -> list[Any]:
    """All loaded version coordinators, in setup order."""
    found: list[Any] = []
    for value in hass.data.get(DOMAIN, {}).values():
        if isinstance(value, dict):
            found.extend(value.values())
    return found


def _pick(hass: HomeAssistant, version: str | None) -> Any:
    coordinators = _coordinators(hass)
    if not coordinators:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="no_entry"
        )
    if not version:
        return coordinators[0]
    wanted = version.strip().casefold()
    for coordinator in coordinators:
        if wanted in (str(coordinator.version_id), coordinator.version_name.casefold()):
            return coordinator
    raise ServiceValidationError(
        translation_domain=DOMAIN,
        translation_key="unknown_version",
        translation_placeholders={"version": version},
    )


async def _async_get_passage(call: ServiceCall) -> ServiceResponse:
    passage = call.data[ATTR_PASSAGE]
    usfm = to_usfm(passage)
    if usfm is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="bad_reference",
            translation_placeholders={"passage": passage},
        )
    coordinator = _pick(call.hass, call.data.get(ATTR_VERSION))
    try:
        return await coordinator.async_get_passage(usfm)
    except LookupError as err:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="passage_not_found",
            translation_placeholders={"passage": passage},
        ) from err
    except UpdateFailed as err:
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="fetch_failed",
            translation_placeholders={"error": str(err)},
        ) from err


@callback
def async_register_services(hass: HomeAssistant) -> None:
    """Register the integration's actions."""
    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_PASSAGE,
        _async_get_passage,
        schema=_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
