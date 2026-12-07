import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from custom_components.poolsync.binary_sensor import (
    async_setup_entry as setup_binary_sensors,
)
from custom_components.poolsync.climate import async_setup_entry as setup_climate
from custom_components.poolsync.const import DOMAIN
from custom_components.poolsync.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.poolsync.number import async_setup_entry as setup_numbers
from custom_components.poolsync.sensor import async_setup_entry as setup_sensors
from custom_components.poolsync.select import (
    PoolSyncHeatModeSelect,
    async_setup_entry as setup_selects,
)
from custom_components.poolsync.switch import async_setup_entry as setup_switches

FIXTURE = Path(__file__).parent / "fixtures" / "poolsync_multi_device.json"


def _data():
    return json.loads(FIXTURE.read_text())


class _Api:
    mac_address = "AA:BB:CC:DD:EE:FF"

    def __init__(self):
        self.mode_updates = []
        self.setpoint_updates = []
        self.output_updates = []
        self.boost_updates = []

    async def set_heatpump_mode(self, device_index, value):
        self.mode_updates.append((device_index, value))

    async def set_heatpump_setpoint(self, device_index, value):
        self.setpoint_updates.append((device_index, value))

    async def set_chlor_output(self, device_index, value):
        self.output_updates.append((device_index, value))

    async def set_boost_mode(self, device_index, value):
        self.boost_updates.append((device_index, value))


class _Coordinator:
    last_update_success = True
    data_stale = True
    last_successful_update = None
    last_update_error = "offline"
    seasonal_override = True

    def __init__(self):
        self.api = _Api()
        self.data = _data()
        self.device_types = self.data["deviceType"]
        self.hass = SimpleNamespace(
            config=SimpleNamespace(
                units=SimpleNamespace(temperature_unit="°F")
            )
        )

    async def async_request_refresh(self):
        return None


class _Entry:
    entry_id = "entry"
    title = "PoolSync"
    data = {
        "mac": "AA:BB:CC:DD:EE:FF",
        "token": "top-secret",
    }
    options = {"seasonal_override": True}


def _hass():
    coordinator = _Coordinator()
    return (
        SimpleNamespace(data={DOMAIN: {"entry": {"coordinator": coordinator}}}),
        coordinator,
    )


def test_all_device_controls_are_created_for_every_device():
    hass, _ = _hass()
    switches = []
    numbers = []
    selects = []
    climates = []

    asyncio.run(setup_switches(hass, _Entry(), lambda items, **kw: switches.extend(items)))
    asyncio.run(setup_numbers(hass, _Entry(), lambda items, **kw: numbers.extend(items)))
    asyncio.run(setup_selects(hass, _Entry(), lambda items, **kw: selects.extend(items)))
    asyncio.run(setup_climate(hass, _Entry(), lambda items, **kw: climates.extend(items)))

    assert [entity._device_index for entity in switches] == [2, 5]
    assert [entity._device_index for entity in numbers] == [2, 5, 3, 3, 8, 8]
    assert [entity._device_index for entity in selects] == [3, 8]
    assert [entity._device_index for entity in climates] == [3, 8]
    assert len({entity._attr_unique_id for entity in selects}) == 2


def test_all_sensors_and_binary_sensors_are_created_for_every_device():
    hass, _ = _hass()
    sensors = []
    binary_sensors = []

    asyncio.run(
        setup_sensors(hass, _Entry(), lambda items, **kw: sensors.extend(items))
    )
    asyncio.run(
        setup_binary_sensors(
            hass, _Entry(), lambda items, **kw: binary_sensors.extend(items)
        )
    )

    chlor_sensor_count = sum(
        str(entity._attr_device_info["identifiers"]).find("chlorSync") >= 0
        for entity in sensors
    )
    heat_sensor_count = sum(
        str(entity._attr_device_info["identifiers"]).find("heatPump") >= 0
        for entity in sensors
    )
    assert chlor_sensor_count == 28
    assert heat_sensor_count == 8
    assert len(binary_sensors) == 10
    assert len({entity._attr_unique_id for entity in sensors}) == len(sensors)


def test_first_device_keeps_legacy_unique_id():
    hass, coordinator = _hass()
    selects = []
    switches = []

    asyncio.run(setup_selects(hass, _Entry(), lambda items, **kw: selects.extend(items)))
    asyncio.run(setup_switches(hass, _Entry(), lambda items, **kw: switches.extend(items)))

    assert switches[0]._attr_unique_id == (
        "AA:BB:CC:DD:EE:FF_boost_0"
    )
    assert coordinator.data_stale is True


def test_select_uses_named_mode_mapping():
    coordinator = _Coordinator()
    entity = PoolSyncHeatModeSelect(coordinator, _Entry(), 8)

    assert entity.current_option == "cool"
    asyncio.run(entity.async_select_option("heat"))
    assert coordinator.api.mode_updates == [(8, 1)]


def test_entity_write_actions_forward_to_each_device():
    hass, coordinator = _hass()
    switches = []
    numbers = []
    climates = []

    asyncio.run(
        setup_switches(hass, _Entry(), lambda items, **kw: switches.extend(items))
    )
    asyncio.run(
        setup_numbers(hass, _Entry(), lambda items, **kw: numbers.extend(items))
    )
    asyncio.run(
        setup_climate(hass, _Entry(), lambda items, **kw: climates.extend(items))
    )

    asyncio.run(switches[1].async_turn_on())
    asyncio.run(switches[1].async_turn_off())
    asyncio.run(numbers[1].async_set_native_value(33.6))
    asyncio.run(numbers[4].async_set_native_value(88))
    asyncio.run(numbers[5].async_set_native_value(2))
    asyncio.run(climates[1].async_set_hvac_mode("heat"))
    asyncio.run(climates[1].async_set_temperature(temperature=92))

    assert coordinator.api.boost_updates == [(5, True), (5, False)]
    assert coordinator.api.output_updates == [(5, 34)]
    assert coordinator.api.mode_updates == [(8, 2), (8, 1)]
    assert coordinator.api.setpoint_updates[0] == (8, 88)
    assert coordinator.api.setpoint_updates[-1] == (8, 92)


def test_entity_write_actions_reject_invalid_mode():
    hass, _ = _hass()
    numbers = []
    asyncio.run(
        setup_numbers(hass, _Entry(), lambda items, **kw: numbers.extend(items))
    )

    with pytest.raises(ValueError, match="Unsupported heat pump mode"):
        asyncio.run(numbers[3].async_set_native_value(4))


def test_diagnostics_redact_token_and_include_health():
    hass, coordinator = _hass()
    coordinator.data["token"] = "response-secret"

    result = asyncio.run(
        async_get_config_entry_diagnostics(hass, _Entry())
    )

    assert result["entry"]["data"]["token"] == "<redacted>"
    assert result["data"]["token"] == "<redacted>"
    assert result["coordinator"]["data_stale"] is True
    assert result["coordinator"]["device_types"]["8"] == "heatPump"
