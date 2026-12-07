import asyncio
from datetime import timedelta
from types import SimpleNamespace

import pytest

from custom_components.poolsync.coordinator import (
    PoolSyncCoordinator,
)
from custom_components.poolsync.api import (
    PoolSyncApi,
    PoolSyncApiError,
    _redact_response,
)


class _WorkingApi:
    async def get_poolsync_all(self):
        return {"poolSync": {"status": {"online": True}}}


class _UnavailableApi:
    async def get_poolsync_all(self):
        raise PoolSyncApiError("controller powered off")


def test_coordinator_raises_when_seasonal_override_is_disabled():
    coordinator = PoolSyncCoordinator(
        object(), _UnavailableApi(), timedelta(seconds=30)
    )

    with pytest.raises(Exception, match="controller powered off"):
        asyncio.run(coordinator._async_update_data())


def test_seasonal_override_keeps_initial_setup_active():
    coordinator = PoolSyncCoordinator(
        object(),
        _UnavailableApi(),
        timedelta(seconds=30),
        seasonal_override=True,
    )

    assert asyncio.run(coordinator._async_update_data()) == {}


def test_seasonal_override_preserves_last_data():
    coordinator = PoolSyncCoordinator(
        object(),
        _UnavailableApi(),
        timedelta(seconds=30),
        seasonal_override=True,
    )
    coordinator.data = {"devices": {"0": {"config": {"chlorOutput": 50}}}}

    assert asyncio.run(coordinator._async_update_data()) is coordinator.data


def test_seasonal_override_restores_persisted_topology():
    coordinator = PoolSyncCoordinator(
        object(),
        _UnavailableApi(),
        timedelta(seconds=30),
        seasonal_override=True,
        device_types={"3": "heatPump", "5": "chlorSync"},
    )

    assert asyncio.run(coordinator._async_update_data()) == {
        "deviceType": {"3": "heatPump", "5": "chlorSync"}
    }


def test_seasonal_override_does_not_hide_programming_errors():
    class BrokenApi:
        async def get_poolsync_all(self):
            raise TypeError("bad response parser")

    coordinator = PoolSyncCoordinator(
        object(),
        BrokenApi(),
        timedelta(seconds=30),
        seasonal_override=True,
    )

    with pytest.raises(TypeError, match="bad response parser"):
        asyncio.run(coordinator._async_update_data())


def test_normal_refresh_returns_latest_data():
    coordinator = PoolSyncCoordinator(
        object(), _WorkingApi(), timedelta(seconds=30)
    )

    assert asyncio.run(coordinator._async_update_data()) == {
        "poolSync": {"status": {"online": True}}
    }


def test_successful_refresh_persists_discovered_topology():
    class Entries:
        def __init__(self):
            self.updated = None

        def async_update_entry(self, entry, **kwargs):
            self.updated = kwargs

    class TopologyApi:
        async def get_poolsync_all(self):
            return {"deviceType": {"2": "chlorSync", "4": "heatPump"}}

    entries = Entries()
    coordinator = PoolSyncCoordinator(
        SimpleNamespace(config_entries=entries),
        TopologyApi(),
        timedelta(seconds=30),
    )
    coordinator.config_entry = SimpleNamespace(data={"base_url": "http://pool"})

    asyncio.run(coordinator._async_update_data())

    assert coordinator.device_types == {
        "2": "chlorSync",
        "4": "heatPump",
    }
    assert entries.updated["data"]["device_types"] == coordinator.device_types
    assert coordinator.data_stale is False
    assert coordinator.last_successful_update is not None


def test_response_redaction_is_recursive():
    assert _redact_response(
        {
            "password": "secret",
            "nested": {"token": "secret-2", "safe": 1},
            "items": [{"pass": "secret-3"}],
        }
    ) == {
        "password": "<redacted>",
        "nested": {"token": "<redacted>", "safe": 1},
        "items": [{"pass": "<redacted>"}],
    }


def test_get_poolsync_all_learns_mac_address():
    api = PoolSyncApi(object(), "http://pool.local", session=object())

    async def request_json(*args, **kwargs):
        return 200, "{}", {
            "poolSync": {"system": {"macAddr": "AA:BB:CC:DD:EE:FF"}}
        }

    api._request_json = request_json

    asyncio.run(api.get_poolsync_all())

    assert api.mac_address == "AA:BB:CC:DD:EE:FF"


def test_get_poolsync_all_rejects_failed_response():
    api = PoolSyncApi(object(), "http://pool.local", session=object())

    async def request_json(*args, **kwargs):
        return 503, "offline", None

    api._request_json = request_json

    with pytest.raises(RuntimeError, match="status=503"):
        asyncio.run(api.get_poolsync_all())


@pytest.mark.parametrize(
    ("call", "expected_payload"),
    [
        (lambda api: api.set_chlor_output(2, 75), {"chlorOutput": 75}),
        (lambda api: api.set_boost_mode(2, True), {"boostMode": True}),
        (lambda api: api.set_heatpump_setpoint(2, 82.5), {"setpoint": 82.5}),
        (lambda api: api.set_heatpump_mode(2, 1), {"mode": 1}),
    ],
)
def test_device_commands_send_expected_payload(call, expected_payload):
    api = PoolSyncApi(object(), "http://pool.local", session=object())
    requests = []

    async def request_json(method, path, **kwargs):
        requests.append((method, path, kwargs))
        return 200, '{"ok": true}', {"ok": True}

    api._request_json = request_json

    assert asyncio.run(call(api)) == {"ok": True}
    assert requests[0][0:2] == ("PATCH", "/api/poolsync")
    assert requests[0][2]["params"] == {"cmd": "devices", "device": "2"}
    assert requests[0][2]["json_body"] == expected_payload


def test_patch_commands_raise_on_failure():
    api = PoolSyncApi(object(), "http://pool.local", session=object())

    async def request_json(*args, **kwargs):
        return 500, "failed", None

    api._request_json = request_json

    with pytest.raises(RuntimeError, match="devices PATCH failed"):
        asyncio.run(api.set_boost_mode(0, True))


def test_pushlink_reuses_ephemeral_user_and_returns_credentials(monkeypatch):
    api = PoolSyncApi(object(), "http://pool.local", session=object())
    requests = []

    async def request_json(method, path, **kwargs):
        requests.append((method, path, kwargs))
        if kwargs["params"].get("start") == "":
            return 200, "{}", {}
        return 200, '{"macAddress":"AA:BB","password":"secret"}', {
            "macAddress": "AA:BB",
            "password": "secret",
        }

    api._request_json = request_json

    ok, mac, token, used_user, error = asyncio.run(
        api.async_pushlink_exchange(None, poll_interval=0)
    )

    assert (ok, mac, token, error) == (True, "AA:BB", "secret", None)
    assert used_user
    assert [call[2]["headers"]["user"] for call in requests] == [
        used_user,
        used_user,
    ]
    assert api.token == "secret"
    assert api.user_id == used_user
    assert api.mac_address == "AA:BB"


def test_pushlink_reports_start_failure():
    api = PoolSyncApi(object(), "http://pool.local", session=object())

    async def request_json(*args, **kwargs):
        return 500, "unavailable", None

    api._request_json = request_json

    result = asyncio.run(api.async_pushlink_exchange("known-user"))

    assert result == (
        False,
        None,
        None,
        "known-user",
        "pushLink start failed: status=500, body=<non-json len=11>",
    )
