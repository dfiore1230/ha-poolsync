from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DEVICE_TYPE_HEATPUMP, DOMAIN
from .coordinator import PoolSyncCoordinator
from .util import _g, device_indexes_for, device_info, device_unique_suffix

MODE_TO_OPTION = {0: "off", 1: "heat", 2: "cool"}
OPTION_TO_MODE = {value: key for key, value in MODE_TO_OPTION.items()}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities
) -> None:
    coordinator: PoolSyncCoordinator = hass.data[DOMAIN][entry.entry_id][
        "coordinator"
    ]
    entities = [
        PoolSyncHeatModeSelect(coordinator, entry, device_index)
        for device_index in device_indexes_for(
            coordinator.data or {}, DEVICE_TYPE_HEATPUMP
        )
    ]
    if entities:
        async_add_entities(entities, update_before_add=True)


class PoolSyncHeatModeSelect(
    CoordinatorEntity[PoolSyncCoordinator], SelectEntity
):
    """Named heat-pump mode selection."""

    _attr_options = list(MODE_TO_OPTION.values())

    def __init__(
        self,
        coordinator: PoolSyncCoordinator,
        entry: ConfigEntry,
        device_index: int,
    ) -> None:
        super().__init__(coordinator)
        self._device_index = device_index
        mac = coordinator.api.mac_address or entry.data.get("mac") or "poolsync"
        suffix = device_unique_suffix(
            coordinator.data or {}, DEVICE_TYPE_HEATPUMP, device_index
        )
        self._attr_unique_id = f"{mac}_heat_mode_select{suffix}"
        self._attr_name = "Heat Pump Mode Select"
        self._attr_icon = "mdi:thermostat"
        self._attr_device_info = device_info(
            coordinator.data or {},
            mac,
            device_type=DEVICE_TYPE_HEATPUMP,
            device_index=device_index,
        )

    @property
    def current_option(self) -> str | None:
        mode = _g(
            self.coordinator.data or {},
            "devices",
            str(self._device_index),
            "config",
            "mode",
        )
        try:
            return MODE_TO_OPTION[int(mode)]
        except (KeyError, TypeError, ValueError):
            return None

    async def async_select_option(self, option: str) -> None:
        if option not in OPTION_TO_MODE:
            raise ValueError(f"Unsupported heat pump mode: {option}")
        await self.coordinator.api.set_heatpump_mode(
            self._device_index, OPTION_TO_MODE[option]
        )
        await self.coordinator.async_request_refresh()
