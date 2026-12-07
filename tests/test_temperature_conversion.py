import asyncio

import pytest
from homeassistant.const import UnitOfTemperature

from custom_components.poolsync.climate import PoolSyncHeatPumpClimate
from custom_components.poolsync.number import PoolSyncHeatSetpointNumber
from custom_components.poolsync.util import (
    ha_temperature_to_poolsync,
    poolsync_temperature_to_ha,
)


class _Units:
    def __init__(self, temperature_unit):
        self.temperature_unit = temperature_unit


class _Config:
    def __init__(self, temperature_unit):
        self.units = _Units(temperature_unit)


class _Hass:
    def __init__(self, temperature_unit):
        self.config = _Config(temperature_unit)


class _Api:
    def __init__(self):
        self.mac_address = "AA:BB"
        self.setpoints = []

    async def set_heatpump_setpoint(self, device_index, value):
        self.setpoints.append((device_index, value))


class _Coordinator:
    def __init__(self, temperature_unit):
        self.hass = _Hass(temperature_unit)
        self.api = _Api()
        self.data = {
            "devices": {"1": {"status": {"waterTemp": 77}, "config": {"setpoint": 86}}}
        }
        self.last_update_success = True

    async def async_request_refresh(self):
        return None


class _Entry:
    data = {"mac": "AA:BB"}


def test_temperature_conversions_support_celsius_and_fahrenheit():
    assert poolsync_temperature_to_ha(77, UnitOfTemperature.CELSIUS) == 25
    assert poolsync_temperature_to_ha(77, UnitOfTemperature.FAHRENHEIT) == 77
    assert ha_temperature_to_poolsync(25, UnitOfTemperature.CELSIUS) == 77
    assert ha_temperature_to_poolsync(77, UnitOfTemperature.FAHRENHEIT) == 77
    assert poolsync_temperature_to_ha(None, UnitOfTemperature.CELSIUS) is None


def test_climate_converts_values_and_setpoint_for_celsius_home():
    coordinator = _Coordinator(UnitOfTemperature.CELSIUS)
    entity = PoolSyncHeatPumpClimate(coordinator, _Entry(), 1)

    assert entity.current_temperature == 25
    assert entity.target_temperature == 30

    asyncio.run(entity.async_set_temperature(temperature=26))

    assert coordinator.api.setpoints[0][0] == 1
    assert coordinator.api.setpoints[0][1] == pytest.approx(78.8)


def test_number_converts_values_and_setpoint_for_celsius_home():
    coordinator = _Coordinator(UnitOfTemperature.CELSIUS)
    entity = PoolSyncHeatSetpointNumber(coordinator, _Entry(), 1)

    assert entity.native_value == 30

    asyncio.run(entity.async_set_native_value(27))

    assert coordinator.api.setpoints[0][0] == 1
    assert coordinator.api.setpoints[0][1] == pytest.approx(80.6)
