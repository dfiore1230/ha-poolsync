import asyncio
from types import SimpleNamespace

from custom_components.poolsync.const import DOMAIN
from custom_components.poolsync.number import async_setup_entry as setup_numbers
from custom_components.poolsync.switch import async_setup_entry as setup_switches
from custom_components.poolsync.util import device_index_for


class _Api:
    mac_address = "AA:BB"


class _Coordinator:
    api = _Api()
    hass = SimpleNamespace(
        config=SimpleNamespace(
            units=SimpleNamespace(temperature_unit="°F")
        )
    )
    last_update_success = True
    data = {
        "deviceType": {"2": "chlorSync", "4": "heatPump"},
        "devices": {},
    }


class _Entry:
    entry_id = "entry"
    data = {"mac": "AA:BB"}


class _Hass:
    data = {DOMAIN: {_Entry.entry_id: {"coordinator": _Coordinator()}}}


def test_device_index_lookup_uses_discovered_type():
    assert device_index_for(_Coordinator.data, "chlorSync") == 2
    assert device_index_for(_Coordinator.data, "heatPump") == 4
    assert device_index_for(_Coordinator.data, "unknown", default=0) == 0
    assert device_index_for({"deviceType": []}, "unknown", default=0) == 0


def test_switch_setup_uses_discovered_chlorsync_index():
    added = []

    asyncio.run(
        setup_switches(
            _Hass(), _Entry(), lambda entities, **kwargs: added.extend(entities)
        )
    )

    assert added[0]._device_index == 2


def test_number_setup_uses_discovered_device_indexes():
    added = []

    asyncio.run(
        setup_numbers(
            _Hass(), _Entry(), lambda entities, **kwargs: added.extend(entities)
        )
    )

    assert [entity._device_index for entity in added] == [2, 4, 4]
