"""Test MyGekko sensors."""
import pytest
from custom_components.mygekko.const import CONF_CONNECTION_DEMO_MODE
from custom_components.mygekko.const import CONF_CONNECTION_TYPE
from custom_components.mygekko.const import DOMAIN
from homeassistant.const import PERCENTAGE
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

DEMO_CONFIG = {CONF_CONNECTION_TYPE: CONF_CONNECTION_DEMO_MODE}


@pytest.mark.asyncio
async def test_room_temp_valve_opening_level_sensor(hass):
    """Every room temperature controller gets a valve opening level sensor."""
    config_entry = MockConfigEntry(
        domain=DOMAIN, data=DEMO_CONFIG, entry_id="test", version=4
    )
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    registry = er.async_get(hass)
    valve_entities = [
        entry
        for entry in er.async_entries_for_config_entry(
            registry, config_entry.entry_id
        )
        if entry.translation_key == "mygekko_roomtemp_valve_opening_level"
    ]
    # The demo data contains four room temperature controllers.
    assert len(valve_entities) == 4

    entity_id = registry.async_get_entity_id(
        "sensor", DOMAIN, "test_room_tempsitem0Valve Opening Level"
    )
    assert entity_id is not None

    state = hass.states.get(entity_id)
    assert state is not None
    assert float(state.state) == 1.37
    assert state.attributes["unit_of_measurement"] == PERCENTAGE
    assert state.attributes["state_class"] == "measurement"
