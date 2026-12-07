from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfTemperature

from .const import DEVICE_TYPE_CHLORSYNC, DEVICE_TYPE_HEATPUMP, DOMAIN
from .coordinator import PoolSyncCoordinator
from .util import (
    _g,
    device_indexes_for,
    device_info,
    device_unique_suffix,
    ha_temperature_to_poolsync,
    poolsync_temperature_to_ha,
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities
) -> None:
    coordinator: PoolSyncCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]

    data = coordinator.data or {}
    chlor_indexes = device_indexes_for(data, DEVICE_TYPE_CHLORSYNC)
    if not chlor_indexes:
        chlor_indexes = [0]
    entities: list[NumberEntity] = [
        PoolSyncChlorOutputNumber(coordinator, entry, device_index=index)
        for index in chlor_indexes
    ]

    for heatpump_idx in device_indexes_for(data, DEVICE_TYPE_HEATPUMP):
        entities.extend(
            [
                PoolSyncHeatSetpointNumber(
                    coordinator, entry, device_index=heatpump_idx
                ),
                PoolSyncHeatModeNumber(
                    coordinator, entry, device_index=heatpump_idx
                ),
            ]
        )

    async_add_entities(entities, update_before_add=True)


class PoolSyncChlorOutputNumber(CoordinatorEntity[PoolSyncCoordinator], NumberEntity):
    """Number for ChlorSync output percentage (0-100%)."""

    _attr_min_value = 0
    _attr_max_value = 100
    _attr_step = 1
    _attr_mode = NumberMode.SLIDER
    _attr_native_unit_of_measurement = PERCENTAGE

    def __init__(
        self, coordinator: PoolSyncCoordinator, entry: ConfigEntry, device_index: int = 0
    ) -> None:
        super().__init__(coordinator)
        self._device_index = device_index
        mac = coordinator.api.mac_address or entry.data.get("mac") or "poolsync"
        suffix = device_unique_suffix(
            coordinator.data or {}, DEVICE_TYPE_CHLORSYNC, device_index
        )
        self._attr_unique_id = (
            f"{mac}_chlor_output_0"
            if not suffix
            else f"{mac}_chlor_output_{device_index}"
        )
        self._attr_name = "Chlor Output"

        self._attr_device_info = device_info(
            coordinator.data or {},
            mac,
            device_type=DEVICE_TYPE_CHLORSYNC,
            device_index=device_index,
        )

    @property
    def native_value(self) -> float | None:
        data = self.coordinator.data or {}
        val = _g(data, "devices", str(self._device_index), "config", "chlorOutput")
        try:
            return float(val)
        except (TypeError, ValueError):
            return None

    async def async_set_native_value(self, value: float) -> None:
        # Clamp/round to int 0..100 for API
        pct = max(0, min(100, int(round(value))))
        await self.coordinator.api.set_chlor_output(self._device_index, pct)
        await self.coordinator.async_request_refresh()


class PoolSyncHeatSetpointNumber(CoordinatorEntity[PoolSyncCoordinator], NumberEntity):
    """Number for heat pump temperature setpoint."""

    _attr_mode = NumberMode.SLIDER

    def __init__(
        self, coordinator: PoolSyncCoordinator, entry: ConfigEntry, device_index: int
    ) -> None:
        super().__init__(coordinator)
        self._device_index = device_index
        mac = coordinator.api.mac_address or entry.data.get("mac") or "poolsync"
        suffix = device_unique_suffix(
            coordinator.data or {}, DEVICE_TYPE_HEATPUMP, device_index
        )
        self._attr_unique_id = (
            f"{mac}_heat_setpoint_0"
            if not suffix
            else f"{mac}_heat_setpoint_{device_index}"
        )
        self._attr_name = "Heat Pump Setpoint"

        unit = coordinator.hass.config.units.temperature_unit
        if unit == UnitOfTemperature.FAHRENHEIT:
            self._attr_native_unit_of_measurement = UnitOfTemperature.FAHRENHEIT
            self._attr_min_value = 40
            self._attr_max_value = 104
            self._attr_step = 1
            self._attr_mode = NumberMode.BOX
        else:
            self._attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
            self._attr_min_value = 5
            self._attr_max_value = 40
            self._attr_step = 0.5

        self._attr_device_info = device_info(
            coordinator.data or {},
            mac,
            device_type=DEVICE_TYPE_HEATPUMP,
            device_index=device_index,
        )

    @property
    def native_value(self) -> float | None:
        data = self.coordinator.data or {}
        val = _g(data, "devices", str(self._device_index), "config", "setpoint")
        return poolsync_temperature_to_ha(
            val, self._attr_native_unit_of_measurement
        )

    async def async_set_native_value(self, value: float) -> None:
        setpoint = ha_temperature_to_poolsync(
            value, self._attr_native_unit_of_measurement
        )
        await self.coordinator.api.set_heatpump_setpoint(
            self._device_index, setpoint
        )
        await self.coordinator.async_request_refresh()


class PoolSyncHeatModeNumber(CoordinatorEntity[PoolSyncCoordinator], NumberEntity):
    """Number for heat pump mode selection."""

    _attr_min_value = 0
    _attr_max_value = 2
    _attr_step = 1
    _attr_mode = NumberMode.BOX

    def __init__(
        self, coordinator: PoolSyncCoordinator, entry: ConfigEntry, device_index: int
    ) -> None:
        super().__init__(coordinator)
        self._device_index = device_index
        mac = coordinator.api.mac_address or entry.data.get("mac") or "poolsync"
        suffix = device_unique_suffix(
            coordinator.data or {}, DEVICE_TYPE_HEATPUMP, device_index
        )
        self._attr_unique_id = (
            f"{mac}_heat_mode_0"
            if not suffix
            else f"{mac}_heat_mode_{device_index}"
        )
        self._attr_name = "Heat Pump Mode"

        self._attr_device_info = device_info(
            coordinator.data or {},
            mac,
            device_type=DEVICE_TYPE_HEATPUMP,
            device_index=device_index,
        )

    @property
    def native_value(self) -> float | None:
        data = self.coordinator.data or {}
        val = _g(data, "devices", str(self._device_index), "config", "mode")
        try:
            return float(val)
        except (TypeError, ValueError):
            return None

    async def async_set_native_value(self, value: float) -> None:
        mode = int(value)
        if not self._attr_min_value <= mode <= self._attr_max_value:
            raise ValueError(f"Unsupported heat pump mode: {mode}")
        await self.coordinator.api.set_heatpump_mode(self._device_index, mode)
        await self.coordinator.async_request_refresh()

