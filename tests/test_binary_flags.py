import asyncio

from custom_components.poolsync.binary_sensor import async_setup_entry
from custom_components.poolsync.const import DOMAIN


class _Api:
    mac_address = "AA:BB"


class _Coordinator:
    api = _Api()
    last_update_success = True
    data = {
        "deviceType": {"3": "heatPump"},
        "devices": {
            "3": {
                "nodeAttr": {"online": True},
                "faults": [0],
                "status": {"ctrlFlags": 5, "stateFlags": 777},
            }
        },
    }


class _Entry:
    entry_id = "entry"
    data = {"mac": "AA:BB"}


class _Hass:
    data = {DOMAIN: {_Entry.entry_id: {"coordinator": _Coordinator()}}}


def test_heat_pump_flag_sensors_treat_flags_as_bitmasks():
    added = []

    asyncio.run(
        async_setup_entry(_Hass(), _Entry(), lambda entities, **kwargs: added.extend(entities))
    )

    by_name = {entity._attr_name: entity for entity in added}
    assert by_name["Heat Pump Flow"].is_on is True
    assert by_name["Heat Pump Compressor"].is_on is True
    assert by_name["Heat Pump Fan"].is_on is True
