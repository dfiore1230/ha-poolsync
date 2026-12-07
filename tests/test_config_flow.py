import asyncio
from types import SimpleNamespace

from custom_components.poolsync.config_flow import (
    PoolSyncConfigFlow,
    PoolSyncOptionsFlow,
)
from custom_components.poolsync.const import (
    CONF_POLL_SECONDS,
    CONF_REQUEST_TIMEOUT,
    CONF_SEASONAL_OVERRIDE,
)


def test_options_flow_accepts_read_only_base_config_entry():
    entry = SimpleNamespace(
        data={
            CONF_POLL_SECONDS: 300,
            CONF_REQUEST_TIMEOUT: 30,
        },
        options={CONF_SEASONAL_OVERRIDE: True},
    )

    flow = PoolSyncConfigFlow.async_get_options_flow(entry)

    assert isinstance(flow, PoolSyncOptionsFlow)
    assert flow.config_entry is entry


def test_options_flow_form_opens_with_saved_values():
    entry = SimpleNamespace(
        data={
            CONF_POLL_SECONDS: 60,
            CONF_REQUEST_TIMEOUT: 10,
        },
        options={
            CONF_POLL_SECONDS: 120,
            CONF_SEASONAL_OVERRIDE: True,
        },
    )
    flow = PoolSyncOptionsFlow(entry)

    result = asyncio.run(flow.async_step_init())

    assert result["step_id"] == "init"
    schema = result["data_schema"]
    assert schema(
        {
            CONF_POLL_SECONDS: 120,
            CONF_REQUEST_TIMEOUT: 10,
            CONF_SEASONAL_OVERRIDE: True,
        }
    ) == {
        CONF_POLL_SECONDS: 120,
        CONF_REQUEST_TIMEOUT: 10,
        CONF_SEASONAL_OVERRIDE: True,
    }
