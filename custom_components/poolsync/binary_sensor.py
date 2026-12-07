from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Optional

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DEVICE_TYPE_HEATPUMP, DOMAIN
from .coordinator import PoolSyncCoordinator
from .util import _g, device_indexes_for, device_info


@dataclass(frozen=True)
class PoolSyncBinarySensorDesc(BinarySensorEntityDescription):
    """Descriptor with a value extractor."""

    value_fn: Callable[[dict[str, Any]], Any] | None = None


class PoolSyncBinarySensor(CoordinatorEntity[PoolSyncCoordinator], BinarySensorEntity):
    """Generic PoolSync binary sensor."""

    entity_description: PoolSyncBinarySensorDesc

    def __init__(
        self,
        coordinator: PoolSyncCoordinator,
        entry: ConfigEntry,
        description: PoolSyncBinarySensorDesc,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description

        mac = coordinator.api.mac_address or entry.data.get("mac") or "poolsync"
        self._attr_unique_id = f"{mac}_{description.key}"
        self._attr_has_entity_name = True
        self._attr_name = description.name

        device_index = getattr(description, "device_index", None)
        self._attr_device_info = device_info(
            coordinator.data or {},
            mac,
            device_type=(
                DEVICE_TYPE_HEATPUMP if device_index is not None else None
            ),
            device_index=device_index,
        )

    @property
    def is_on(self) -> Optional[bool]:
        data = self.coordinator.data or {}
        if self.entity_description.value_fn is None:
            return None
        try:
            val = self.entity_description.value_fn(data)
        except (AttributeError, TypeError, ValueError):
            return None
        if val is None:
            return None
        if isinstance(val, bool):
            return val
        if isinstance(val, int):
            return val != 0
        return bool(val)

    @property
    def available(self) -> bool:
        return super().available and self.is_on is not None


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities
) -> None:
    coordinator: PoolSyncCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]

    entities: list[PoolSyncBinarySensor] = []

    data = coordinator.data or {}
    for heatpump_idx in device_indexes_for(data, DEVICE_TYPE_HEATPUMP):
        hp_idx = str(heatpump_idx)
        suffix = "" if (
            heatpump_idx
            == device_indexes_for(data, DEVICE_TYPE_HEATPUMP)[0]
        ) else f"_{heatpump_idx}"
        sensors = [
            PoolSyncBinarySensorDesc(
                key=f"heatpump_online{suffix}",
                name="Heat Pump Online",
                device_class=BinarySensorDeviceClass.CONNECTIVITY,
                value_fn=lambda d, i=hp_idx: _g(d, "devices", i, "nodeAttr", "online"),
            ),
            PoolSyncBinarySensorDesc(
                key=f"heatpump_fault{suffix}",
                name="Heat Pump Fault",
                device_class=BinarySensorDeviceClass.PROBLEM,
                value_fn=lambda d, i=hp_idx: (
                    any(f != 0 for f in (_g(d, "devices", i, "faults") or []))
                ),
            ),
            PoolSyncBinarySensorDesc(
                key=f"heatpump_flow{suffix}",
                name="Heat Pump Flow",
                value_fn=lambda d, i=hp_idx: (
                    (_g(d, "devices", i, "status", "ctrlFlags") or 0) & 1
                    != 0
                ),
            ),
            PoolSyncBinarySensorDesc(
                key=f"heatpump_compressor{suffix}",
                name="Heat Pump Compressor",
                value_fn=lambda d, i=hp_idx: (
                    (_g(d, "devices", i, "status", "stateFlags") or 0) & 8
                    != 0
                ),
            ),
            PoolSyncBinarySensorDesc(
                key=f"heatpump_fan{suffix}",
                name="Heat Pump Fan",
                value_fn=lambda d, i=hp_idx: (
                    (_g(d, "devices", i, "status", "stateFlags") or 0) & 512
                    != 0
                ),
            ),
        ]
        for desc in sensors:
            entity = PoolSyncBinarySensor(coordinator, entry, desc)
            entity._attr_device_info = device_info(
                data,
                coordinator.api.mac_address or entry.data.get("mac") or "poolsync",
                device_type=DEVICE_TYPE_HEATPUMP,
                device_index=heatpump_idx,
            )
            entities.append(entity)

    if entities:
        async_add_entities(entities, update_before_add=True)
