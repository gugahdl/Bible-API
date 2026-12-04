"""Helpers shared by the config flow and the sensor platform.

One config entry can track several Bible versions (since v2.2.0). The tracked
versions live in the entry's options under CONF_VERSIONS / CONF_VERSION_NAMES.
Entries created by versions <= 2.1.0 stored a single version under the legacy
CONF_VERSION / CONF_VERSION_NAME keys (in options, or in data for the very
first releases); these helpers read both layouts so old entries keep working.
"""
from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import (
    CONF_VERSION,
    CONF_VERSION_NAME,
    CONF_VERSION_NAMES,
    CONF_VERSIONS,
    DOMAIN,
)


def _to_int(value: Any) -> int | None:
    """Return ``value`` as an int, or None if it isn't a valid id."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def entry_versions(entry: ConfigEntry) -> list[int]:
    """Return the Bible version ids tracked by ``entry``, in stored order.

    Duplicates and invalid values are dropped. The first item is the entry's
    "primary" version (see sensor._unique_id_for).
    """
    raw = entry.options.get(CONF_VERSIONS)
    if raw is None:
        legacy = entry.options.get(CONF_VERSION, entry.data.get(CONF_VERSION))
        raw = [legacy] if legacy is not None else []
    elif not isinstance(raw, (list, tuple)):
        raw = [raw]

    versions: list[int] = []
    for value in raw:
        version_id = _to_int(value)
        if version_id is not None and version_id not in versions:
            versions.append(version_id)
    return versions


def entry_version_names(entry: ConfigEntry) -> dict[int, str]:
    """Return a mapping of tracked version id -> short display label."""
    names: dict[int, str] = {}

    raw_names = entry.options.get(CONF_VERSION_NAMES)
    if isinstance(raw_names, dict):
        for key, label in raw_names.items():
            version_id = _to_int(key)
            if version_id is not None and label:
                names[version_id] = str(label)

    legacy_name = entry.options.get(
        CONF_VERSION_NAME, entry.data.get(CONF_VERSION_NAME)
    )
    if legacy_name:
        versions = entry_versions(entry)
        if versions and versions[0] not in names:
            names[versions[0]] = str(legacy_name)

    return names


# ISO 639-3 codes used by the config flow -> BCP-47 tags used for images.
_ISO3_TO_BCP47 = {
    "eng": "en", "por": "pt", "spa": "es", "fra": "fr", "deu": "de",
    "ita": "it", "nld": "nl", "pol": "pl", "rus": "ru", "ukr": "uk",
    "tur": "tr", "ara": "ar", "zho": "zh", "jpn": "ja", "kor": "ko",
}


def image_language_range(language: str) -> str:
    """Return the language range to ask for verse art in (e.g. "por" -> "pt")."""
    code = (language or "").strip().lower()
    return _ISO3_TO_BCP47.get(code, code or "en")


def sensor_unique_id(entry_id: str, version_id: int) -> str:
    """Return the unique id of the sensor for one tracked version."""
    return f"{entry_id}_votd_{version_id}"


def image_unique_id(entry_id: str, version_id: int) -> str:
    """Return the unique id of the verse-art image for one tracked version."""
    return f"{entry_id}_image_{version_id}"


def versions_tracked_elsewhere(
    hass: HomeAssistant, exclude_entry_id: str | None = None
) -> set[int]:
    """Return version ids already tracked by other entries of this domain."""
    tracked: set[int] = set()
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.entry_id == exclude_entry_id:
            continue
        tracked.update(entry_versions(entry))
    return tracked
