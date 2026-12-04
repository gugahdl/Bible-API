"""Sensor platform for the Bible Verse of the Day integration.

One config entry holds one App Key (from the YouVersion Platform API) and
can track several Bible versions at once (see helpers.py) -- this module
creates one coordinator + one sensor (its own device) per tracked version,
and drops the entity/device for any version that is no longer tracked after
the user changes the selection in the entry's options.
"""
from __future__ import annotations

import asyncio
import html as html_lib
import json
import logging
import re
from typing import Any

from aiohttp import ClientError

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import aiohttp_client
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
    UpdateFailed,
)
from homeassistant.util import dt as dt_util

from .const import (
    API_BASE_URL,
    API_KEY_HEADER,
    API_USER_AGENT,
    CONF_APP_KEY,
    CONF_LANGUAGE,
    DEFAULT_LANGUAGE_RANGE,
    DEFAULT_UPDATE_INTERVAL,
    DOMAIN,
)
from .helpers import (
    entry_version_names,
    entry_versions,
    image_language_range,
    image_unique_id,
    sensor_unique_id,
)

_LOGGER = logging.getLogger(__name__)

_TAG_RE = re.compile(r"<[^>]+>")
_REQUEST_TIMEOUT = 15

# A DNS blip or a dropped connection is common and self-resolves in seconds;
# retry a couple of times within the same update before giving up (which
# would otherwise leave the sensor "unavailable" until the next poll).
_RETRY_ATTEMPTS = 3
_RETRY_DELAY = 5  # seconds between attempts

# Seconds after local midnight to fetch the new day's verse.
_MIDNIGHT_DELAY = 10

# Documented path of the verse-of-the-day endpoint
# (https://developers.youversion.com/api/verse-of-the-days). Older releases of
# this integration called the underscore spelling; it is kept only as a
# fallback in case the API ever answers 404 for the documented one.
_VOTD_PATHS = ("/verse-of-the-days/{day}", "/verse_of_the_days/{day}")


class _NotFound(UpdateFailed):
    """Raised when the API answers HTTP 404."""


def _strip_html(raw_html: str | None) -> str:
    """Return a plain-text rendering of an HTML fragment."""
    if not raw_html:
        return ""
    return html_lib.unescape(_TAG_RE.sub("", raw_html)).strip()


async def async_create_coordinators(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[int, VerseOfTheDayCoordinator]:
    """Create and first-refresh one coordinator per tracked version.

    Called from ``__init__.async_setup_entry`` before the sensor platform is
    set up, so a rejected App Key (HTTP 401) can start Home Assistant's
    re-authentication flow.
    """
    app_key = entry.data[CONF_APP_KEY]
    language = entry.options.get(CONF_LANGUAGE, DEFAULT_LANGUAGE_RANGE)
    version_names = entry_version_names(entry)
    coordinators: dict[int, VerseOfTheDayCoordinator] = {}
    for version_id in entry_versions(entry):
        coordinator = VerseOfTheDayCoordinator(
            hass,
            app_key,
            version_id,
            version_names.get(version_id, str(version_id)),
            language,
        )
        await coordinator.async_config_entry_first_refresh()
        coordinators[version_id] = coordinator
    return coordinators


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up one sensor per Bible version tracked by this entry."""
    coordinators: dict[int, VerseOfTheDayCoordinator] = hass.data[DOMAIN][
        entry.entry_id
    ]
    version_names = entry_version_names(entry)

    entities: list[VerseOfTheDaySensor] = []
    keep_unique_ids: set[str] = set()

    for version_id, coordinator in coordinators.items():
        version_name = version_names.get(version_id, str(version_id))
        unique_id = sensor_unique_id(entry.entry_id, version_id)
        entities.append(
            VerseOfTheDaySensor(coordinator, entry, version_id, version_name, unique_id)
        )
        keep_unique_ids.add(unique_id)
        # The image platform's entity for the same version stays too.
        keep_unique_ids.add(image_unique_id(entry.entry_id, version_id))

    async_add_entities(entities)

    # Fetch the new verse right after midnight. async_track_time_change uses
    # the time zone configured in Home Assistant (Settings > System >
    # General), so the day flips at the user's local midnight. The hourly
    # poll stays as a retry if this fetch fails.
    coordinators = [entity.coordinator for entity in entities]

    @callback
    def _midnight_refresh(_now: Any) -> None:
        for coordinator in coordinators:
            hass.async_create_task(coordinator.async_request_refresh())

    entry.async_on_unload(
        async_track_time_change(
            hass, _midnight_refresh, hour=0, minute=0, second=_MIDNIGHT_DELAY
        )
    )
    _cleanup_removed_versions(hass, entry, keep_unique_ids)


def _cleanup_removed_versions(
    hass: HomeAssistant, entry: ConfigEntry, keep_unique_ids: set[str]
) -> None:
    """Remove entities/devices for versions no longer tracked by this entry."""
    registry = er.async_get(hass)
    for entity_entry in list(
        er.async_entries_for_config_entry(registry, entry.entry_id)
    ):
        if entity_entry.unique_id not in keep_unique_ids:
            _LOGGER.debug(
                "Removing entity %s: its Bible version is no longer tracked",
                entity_entry.entity_id,
            )
            registry.async_remove(entity_entry.entity_id)

    device_registry = dr.async_get(hass)
    for device_entry in list(
        dr.async_entries_for_config_entry(device_registry, entry.entry_id)
    ):
        remaining = er.async_entries_for_device(
            registry, device_entry.id, include_disabled_entities=True
        )
        if not remaining:
            device_registry.async_remove_device(device_entry.id)


class VerseOfTheDayCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetches the verse of the day from the YouVersion Platform API."""

    def __init__(
        self,
        hass: HomeAssistant,
        app_key: str,
        version_id: int,
        version_name: str,
        language: str = DEFAULT_LANGUAGE_RANGE,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=f"Bible Verse of the Day ({version_name})",
            update_interval=DEFAULT_UPDATE_INTERVAL,
        )
        self._app_key = app_key
        self._version_id = version_id
        self.version_id = version_id
        self.version_name = version_name
        # Language of the day's verse art (image), as a BCP-47 range.
        self._image_language = image_language_range(language)
        self._session = aiohttp_client.async_get_clientsession(hass)
        # Publisher copyright text for this Bible version. Fetched once and
        # reused: it rarely changes and the license requires showing it.
        self._copyright: str | None = None
        self._copyright_fetched = False

    @property
    def _headers(self) -> dict[str, str]:
        return {
            API_KEY_HEADER: self._app_key,
            "Accept": "application/json",
            "User-Agent": API_USER_AGENT,
        }

    async def _get_json(
        self, path: str, params: dict[str, str] | None = None
    ) -> dict[str, Any]:
        """GET ``path`` on the YouVersion API and return the parsed body.

        Transient network errors (DNS timeouts, dropped connections) are
        retried a few times before giving up; HTTP-level errors (bad key,
        rate limit, ...) fail immediately since retrying won't help.
        """
        url = f"{API_BASE_URL}{path}"
        raw_body: str | None = None
        status: int | None = None
        last_network_err: Exception | None = None

        for attempt in range(1, _RETRY_ATTEMPTS + 1):
            try:
                async with asyncio.timeout(_REQUEST_TIMEOUT):
                    async with self._session.get(
                        url, headers=self._headers, params=params
                    ) as resp:
                        status = resp.status
                        raw_body = await resp.text()
                break
            except (ClientError, TimeoutError) as err:
                last_network_err = err
                if attempt < _RETRY_ATTEMPTS:
                    _LOGGER.debug(
                        "YouVersion request to %s failed (%s); retrying in %ss "
                        "(%s/%s)",
                        path,
                        err,
                        _RETRY_DELAY,
                        attempt,
                        _RETRY_ATTEMPTS,
                    )
                    await asyncio.sleep(_RETRY_DELAY)

        if raw_body is None:
            raise UpdateFailed(
                f"Error communicating with YouVersion: {last_network_err}"
            ) from last_network_err

        if status == 401:
            # Starts Home Assistant's "re-authenticate" flow for a new key.
            raise ConfigEntryAuthFailed(
                "YouVersion no longer recognizes the App Key (HTTP 401)"
            )
        if status == 403:
            raise UpdateFailed(
                f"YouVersion refused this request (HTTP {status}): the Bible "
                "version may not be licensed for your App Key. "
                "Check the App Key in the integration options."
            )
        if status == 404:
            raise _NotFound(f"YouVersion API returned HTTP 404 for {path}")
        if status == 429:
            raise UpdateFailed("YouVersion rate limit reached (HTTP 429)")
        if status is not None and status >= 400:
            raise UpdateFailed(
                f"YouVersion API returned HTTP {status} for {path}: "
                f"{raw_body[:300]}"
            )

        try:
            data = json.loads(raw_body)
        except ValueError as err:
            raise UpdateFailed(
                f"YouVersion API returned invalid JSON for {path}: "
                f"{raw_body[:300]}"
            ) from err

        if not isinstance(data, dict):
            raise UpdateFailed(
                f"YouVersion API returned an unexpected payload for {path}: "
                f"{raw_body[:300]}"
            )
        return data

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch today's verse: reference -> passage text (+ html)."""
        today = dt_util.now()  # in Home Assistant's configured time zone
        date = today.date().isoformat()
        day = today.timetuple().tm_yday

        # Already have today's verse: nothing to do. The hourly poll only
        # matters when a fetch failed or the day changed.
        if self.data and self.data.get("date") == date:
            if not self._copyright_fetched:
                await self._fetch_copyright()
                return {**self.data, "copyright": self._copyright}
            return self.data

        try:
            return await self._fetch_verse(date, day)
        except UpdateFailed:
            # A failed refresh during the same day keeps today's verse on
            # screen. On a new day it fails, so the sensor shows
            # "unavailable" instead of yesterday's verse.
            if self.data and self.data.get("date") == date:
                _LOGGER.debug("Refresh failed; keeping today's verse")
                return self.data
            raise

    async def _fetch_verse(self, date: str, day: int) -> dict[str, Any]:
        """Fetch the verse for ``day`` (day of the year)."""

        # 1) Which passage is the verse of the day for this day-of-year.
        votd = await self._get_votd(day)
        passage_id = votd.get("passage_id")
        if not passage_id:
            raise UpdateFailed(
                f"YouVersion returned no passage_id for day {day}: {votd}"
            )

        # 2) The passage text in the selected Bible version.
        text_resp = await self._get_json(
            f"/bibles/{self._version_id}/passages/{passage_id}",
            params={"format": "text"},
        )

        # 3) HTML rendering is a nice-to-have; don't fail the update on it.
        html_content: str | None = None
        try:
            html_resp = await self._get_json(
                f"/bibles/{self._version_id}/passages/{passage_id}",
                params={"format": "html"},
            )
            html_content = html_resp.get("content")
        except UpdateFailed as err:
            _LOGGER.debug(
                "Could not fetch HTML rendering for %s: %s", passage_id, err
            )

        text_content = text_resp.get("content") or _strip_html(html_content)

        # 4) Copyright / attribution of the Bible version (once).
        if not self._copyright_fetched:
            await self._fetch_copyright()

        # 5) The day's verse art, when YouVersion has one in this language.
        #    Nice-to-have: never fails the update.
        image_url, image_attribution = await self._fetch_image(
            votd.get("image_id")
        )

        return {
            "date": date,
            "day": day,
            "passage_id": passage_id,
            "reference": text_resp.get("reference"),
            "text": text_content,
            "html": html_content,
            "version_id": self._version_id,
            "copyright": self._copyright,
            "image_url": image_url,
            "image_attribution": image_attribution,
        }

    async def async_get_passage(self, passage_id: str) -> dict[str, Any]:
        """Return any passage (``PSA.23``, ``JHN.3.16``...) in this version.

        Raises ``LookupError`` when the passage doesn't exist (HTTP 404) and
        ``UpdateFailed`` for other API errors.
        """
        try:
            resp = await self._get_json(
                f"/bibles/{self._version_id}/passages/{passage_id}",
                params={"format": "text"},
            )
        except _NotFound as err:
            raise LookupError(passage_id) from err
        if not self._copyright_fetched:
            await self._fetch_copyright()
        return {
            "reference": resp.get("reference"),
            "text": resp.get("content"),
            "passage_id": passage_id,
            "version": self.version_name,
            "version_id": self._version_id,
            "copyright": self._copyright,
            "url": f"https://www.bible.com/bible/{self._version_id}/{passage_id}",
        }

    async def _fetch_image(
        self, image_id: str | None
    ) -> tuple[str | None, str | None]:
        """Return ``(image_url, attribution)`` for the day's verse art."""
        if not image_id:
            return None, None
        try:
            image = await self._get_json(f"/images/{image_id}")
        except UpdateFailed as err:
            _LOGGER.debug("Could not fetch the verse image: %s", err)
            return None, None
        return image.get("image_url"), image.get("attribution")

    async def _get_votd(self, day: int) -> dict[str, Any]:
        """Return the verse-of-the-day record for ``day`` (1-366)."""
        last_err: _NotFound | None = None
        for template in _VOTD_PATHS:
            try:
                return await self._get_json(
                    template.format(day=day),
                    params={"language_ranges[]": self._image_language},
                )
            except _NotFound as err:
                last_err = err
        assert last_err is not None
        raise last_err

    async def _fetch_copyright(self) -> None:
        """Fetch the version's copyright text from ``GET /bibles/{id}``.

        YouVersion asks apps to always show the version's copyright
        attribution next to Bible text. The API exposes it on the Bible
        object (``copyright``, falling back to ``promotional_content``), not
        on passages. A failure here is logged and retried on the next update
        instead of failing the whole update.
        """
        try:
            bible = await self._get_json(f"/bibles/{self._version_id}")
        except UpdateFailed as err:
            _LOGGER.debug(
                "Could not fetch copyright for Bible %s: %s", self._version_id, err
            )
            return
        raw = bible.get("copyright") or bible.get("promotional_content")
        self._copyright = _strip_html(raw) or None
        self._copyright_fetched = True


class VerseOfTheDaySensor(
    CoordinatorEntity[VerseOfTheDayCoordinator], SensorEntity
):
    """Representation of the Verse of the Day sensor for one Bible version."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:book-open-variant"
    # Long, unchanging-within-a-day text: keep it out of the recorder
    # database. The dashboard still sees it; only history skips it.
    _unrecorded_attributes = frozenset({"text", "html", "copyright"})

    def __init__(
        self,
        coordinator: VerseOfTheDayCoordinator,
        entry: ConfigEntry,
        version_id: int,
        version_name: str,
        unique_id: str,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._entry = entry
        self._version_id = version_id
        self._version_name = version_name
        self._attr_name = "Verse of the Day"
        self._attr_unique_id = unique_id
        # A device per tracked version, so e.g. NVI and ARC show up as
        # clearly separate devices/entities instead of colliding on one name.
        # No `manufacturer` is set here on purpose -- this project is an
        # independent, unofficial client of the YouVersion API and isn't
        # branded as if it were their product; the README explains where
        # the data actually comes from.
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry.entry_id}_{version_id}")},
            name=version_name,
            model="Bible Verse of the Day",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def native_value(self) -> str | None:
        """Return the verse reference as the state.

        The state is limited to 255 characters in Home Assistant and verses
        can exceed that, so the short reference is the state and the full
        text is exposed as an attribute.
        """
        data = self.coordinator.data or {}
        reference = data.get("reference")
        return reference[:255] if reference else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return additional attributes."""
        data = self.coordinator.data or {}
        passage_id = data.get("passage_id")
        return {
            "text": data.get("text"),
            "html": data.get("html"),
            "reference": data.get("reference"),
            "passage_id": passage_id,
            "day": data.get("day"),
            "date": data.get("date"),
            "version_id": self._version_id,
            "version": self._version_name,
            "copyright": data.get("copyright"),
            "image_url": data.get("image_url"),
            "image_attribution": data.get("image_attribution"),
            "url": (
                f"https://www.bible.com/bible/{self._version_id}/{passage_id}"
                if passage_id
                else None
            ),
        }
