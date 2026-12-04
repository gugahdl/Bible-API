"""The Assist blueprint is a valid automation once its inputs are filled."""
from __future__ import annotations

from pathlib import Path

from homeassistant.components.automation.config import async_validate_config_item
from homeassistant.components.blueprint.models import Blueprint
from homeassistant.components.blueprint.schemas import BLUEPRINT_SCHEMA
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util.yaml import load_yaml

BLUEPRINT = (
    Path(__file__).parent.parent
    / "blueprints/automation/verse_of_the_day/assist.yaml"
)


async def test_assist_blueprint_is_valid(hass: HomeAssistant) -> None:
    """Blueprint schema and the resulting automation both validate."""
    await async_setup_component(hass, "conversation", {})
    data = await hass.async_add_executor_job(load_yaml, BLUEPRINT)
    blueprint = Blueprint(data, expected_domain="automation", schema=BLUEPRINT_SCHEMA)
    config = {
        "use_blueprint": {
            "path": "verse_of_the_day/assist.yaml",
            "input": {"verse_sensor": "sensor.nvi_verse_of_the_day"},
        }
    }
    from homeassistant.components.blueprint.models import BlueprintInputs

    inputs = BlueprintInputs(blueprint, config)
    inputs.validate()
    automation = inputs.async_substitute()
    result = await async_validate_config_item(hass, "test", automation)
    assert result is not None
    assert result.validation_status.value == "ok", result.validation_error
