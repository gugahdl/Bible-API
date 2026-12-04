"""Tests for the Bible reference parser and the get_passage action."""
from __future__ import annotations

import re

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.verse_of_the_day.const import API_BASE_URL, DOMAIN
from custom_components.verse_of_the_day.passage import to_usfm

from .test_init import _mock_api, _setup


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("João 3:16", "JHN.3.16"),
        ("joao 3.16", "JHN.3.16"),
        ("John 3:16", "JHN.3.16"),
        ("Salmos 23", "PSA.23"),
        ("Sl 23:1-6", "PSA.23.1-6"),
        ("Psalm 23:1–6", "PSA.23.1-6"),
        ("1 Coríntios 13:4-7", "1CO.13.4-7"),
        ("I Cor 13:4", "1CO.13.4"),
        ("1º João 4:8", "1JN.4.8"),
        ("Primeira Pedro 5:7", "1PE.5.7"),
        ("Cântico dos Cânticos 2:4", "SNG.2.4"),
        ("Apocalipse 21:4", "REV.21.4"),
        ("JHN.3.16", "JHN.3.16"),
        ("psa.23", "PSA.23"),
        ("Gênesis 1:1", "GEN.1.1"),
    ],
)
def test_to_usfm(text: str, expected: str) -> None:
    assert to_usfm(text) == expected


@pytest.mark.parametrize("text", ["", "hello", "Livro 3:16", "João"])
def test_to_usfm_rejects(text: str) -> None:
    assert to_usfm(text) is None


async def test_get_passage_action(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """The action returns the passage text, reference and copyright."""
    _mock_api(aioclient_mock, "JHN.3.16", "João 3:16")
    aioclient_mock.get(
        f"{API_BASE_URL}/bibles/129/passages/PSA.23.1-2",
        json={"id": "PSA.23.1-2", "content": "O Senhor é o meu pastor", "reference": "Salmos 23:1-2"},
    )
    await _setup(hass)
    result = await hass.services.async_call(
        DOMAIN,
        "get_passage",
        {"passage": "Salmos 23:1-2", "version": "nvi"},
        blocking=True,
        return_response=True,
    )
    assert result["text"] == "O Senhor é o meu pastor"
    assert result["reference"] == "Salmos 23:1-2"
    assert result["copyright"] == "©"
    assert result["version"] == "NVI"


async def test_get_passage_errors(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Bad references, unknown versions and missing passages are clear errors."""
    _mock_api(aioclient_mock, "JHN.3.16", "João 3:16")
    aioclient_mock.get(
        re.compile(rf"{API_BASE_URL}/bibles/129/passages/REV\..*"), status=404, text="nf"
    )
    await _setup(hass)
    for data, key in (
        ({"passage": "blah"}, "bad_reference"),
        ({"passage": "João 3:16", "version": "XYZ"}, "unknown_version"),
        ({"passage": "Apocalipse 99:1"}, "passage_not_found"),
    ):
        with pytest.raises(ServiceValidationError) as err:
            await hass.services.async_call(
                DOMAIN, "get_passage", data, blocking=True, return_response=True
            )
        assert err.value.translation_key == key
