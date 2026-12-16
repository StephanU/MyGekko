"""Light platform for MyGekko."""
import logging
from typing import Any

from homeassistant.components.water_heater import ATTR_TEMPERATURE
from homeassistant.components.water_heater import WaterHeaterEntity
from homeassistant.components.water_heater import WaterHeaterEntityFeature
from homeassistant.const import MAJOR_VERSION
from homeassistant.const import MINOR_VERSION
from homeassistant.const import STATE_OFF
from homeassistant.const import STATE_ON
from homeassistant.const import UnitOfTemperature
from homeassistant.core import callback
from PyMyGekko.resources.HotWaterSystems import HotWaterSystem
from PyMyGekko.resources.HotWaterSystems import HotWaterSystemFeature
from PyMyGekko.resources.HotWaterSystems import HotWaterSystemState

from .const import DOMAIN
from .entity import MyGekkoEntity


_LOGGER: logging.Logger = logging.getLogger(__name__)

# Home Assistant 2026.11 renamed the temperature properties of water heater
# entities (current_temperature -> native_current_temperature, ...). The old
# names are deprecated and stop working in 2027.11. Keep supporting older
# versions.
_NATIVE_TEMPERATURE = (MAJOR_VERSION, MINOR_VERSION) >= (2026, 11)


async def async_setup_entry(hass, entry, async_add_devices):
    """Set up light platform."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    hotwater_systems = coordinator.api.get_hot_water_systems()
    if hotwater_systems is not None:
        async_add_devices(
            MyGekkoWaterHeater(coordinator, hotwater_system)
            for hotwater_system in hotwater_systems
        )


class MyGekkoWaterHeater(MyGekkoEntity, WaterHeaterEntity):
    """mygekko water heater class."""

    _attr_name = None
    if _NATIVE_TEMPERATURE:
        _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    else:
        _attr_temperature_unit = UnitOfTemperature.CELSIUS

    def __init__(self, coordinator, hotwater_system: HotWaterSystem):
        """Initialize a MyGekko water heater."""
        super().__init__(coordinator, hotwater_system, "hotwater_systems")
        self._hotwater_system = hotwater_system

        supported_features = self._hotwater_system.supported_features
        self._attr_supported_features = 0

        if HotWaterSystemFeature.ON_OFF in supported_features:
            self._attr_supported_features |= WaterHeaterEntityFeature.ON_OFF

        if HotWaterSystemFeature.TARGET_TEMPERATURE in supported_features:
            self._attr_supported_features |= WaterHeaterEntityFeature.TARGET_TEMPERATURE

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs):
        """Turn off the water heater."""
        async with self._command_lock:
            _LOGGER.debug("Switch off water heater %s", self._hotwater_system.name)
            await self._hotwater_system.set_state(HotWaterSystemState.OFF)
            self._set_optimistic(
                "state", HotWaterSystemState.OFF, self._hotwater_system.state
            )
        await self.coordinator.async_request_refresh()

    async def async_turn_on(self, **kwargs):
        """Turn on the water heater."""
        async with self._command_lock:
            _LOGGER.debug("Switch on water heater %s", self._hotwater_system.name)
            await self._hotwater_system.set_state(HotWaterSystemState.ON)
            self._set_optimistic(
                "state", HotWaterSystemState.ON, self._hotwater_system.state
            )
        await self.coordinator.async_request_refresh()

    @property
    def native_target_temperature(self) -> float | None:
        """Return the target temperature of the water heater."""
        target_temperature = self._get_optimistic(
            "target_temperature", self._hotwater_system.target_temperature
        )
        _LOGGER.debug(
            "The water heaters %s current target temperature is %s",
            self._hotwater_system.name,
            target_temperature,
        )

        return target_temperature

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set new target temperature."""
        async with self._command_lock:
            target_temperature = float(kwargs[ATTR_TEMPERATURE])
            await self._hotwater_system.set_target_temperature(target_temperature)
            self._set_optimistic(
                "target_temperature",
                target_temperature,
                self._hotwater_system.target_temperature,
            )
        await self.coordinator.async_request_refresh()

    @property
    def native_current_temperature(self) -> float | None:
        """Return the top temperature of the water heater."""
        _LOGGER.debug(
            "The water heaters %s current top temperature is %s",
            self._hotwater_system.name,
            self._hotwater_system.current_temperature_top,
        )

        return self._hotwater_system.current_temperature_top

    if not _NATIVE_TEMPERATURE:
        current_temperature = native_current_temperature
        target_temperature = native_target_temperature

    @property
    def current_operation(self) -> str | None:
        """Return current operation ie. eco, electric, performance, ..."""
        state = self._get_optimistic("state", self._hotwater_system.state)
        if state == HotWaterSystemState.OFF:
            return STATE_OFF
        else:
            return STATE_ON
