
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import PoolSyncApi, PoolSyncApiError
from .util import topology_from_data

_LOGGER = logging.getLogger(__name__)

class PoolSyncCoordinator(DataUpdateCoordinator[Dict[str, Any]]):
    def __init__(
        self,
        hass: HomeAssistant,
        api: PoolSyncApi,
        scan_interval: timedelta,
        seasonal_override: bool = False,
        device_types: dict[str, str] | None = None,
    ) -> None:
        super().__init__(hass, _LOGGER, name="PoolSync Coordinator", update_interval=scan_interval)
        self.api = api
        self.seasonal_override = seasonal_override
        self.device_types = device_types or {}
        self.data_stale = False
        self.last_successful_update: datetime | None = None
        self.last_update_error: str | None = None
        if self.device_types:
            self.data = {"deviceType": dict(self.device_types)}

    async def _async_update_data(self) -> Dict[str, Any]:
        try:
            data = await self.api.get_poolsync_all()
        except PoolSyncApiError as err:
            if self.seasonal_override:
                _LOGGER.warning(
                    "PoolSync is unavailable; seasonal override is keeping the "
                    "integration active: %s",
                    err,
                )
                self.data_stale = True
                self.last_update_error = str(err)
                return self.data or (
                    {"deviceType": dict(self.device_types)}
                    if self.device_types
                    else {}
                )
            raise UpdateFailed(f"Error communicating with PoolSync API: {err}") from err

        discovered_types = topology_from_data(data)
        if discovered_types != self.device_types:
            self.device_types = discovered_types
            config_entry = self.config_entry
            if config_entry is not None:
                self.hass.config_entries.async_update_entry(
                    config_entry,
                    data={
                        **config_entry.data,
                        "device_types": discovered_types,
                    },
                )
        self.data_stale = False
        self.last_update_error = None
        self.last_successful_update = datetime.now(timezone.utc)
        return data
