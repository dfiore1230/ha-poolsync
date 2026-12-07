from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable, Optional

from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.const import (
    UnitOfTemperature,
    UnitOfElectricPotential,
    UnitOfElectricCurrent,
    UnitOfTime,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    PERCENTAGE,
)
from homeassistant.components.sensor.const import SensorDeviceClass
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.config_entries import ConfigEntry

from .coordinator import PoolSyncCoordinator
from .const import DEVICE_TYPE_CHLORSYNC, DEVICE_TYPE_HEATPUMP, DOMAIN
from .util import _g, device_indexes_for, device_info, device_unique_suffix


# PoolSync reports user-facing water, air, and setpoint temperatures in Fahrenheit.
# Keep existing descriptor keys stable even when their suffix says "_c".
POOLSYNC_TEMPERATURE_UNIT = UnitOfTemperature.FAHRENHEIT


@dataclass(frozen=True)
class PoolSyncSensorDesc(SensorEntityDescription):
    """Extend SensorEntityDescription with a value extractor."""
    value_fn: Callable[[dict[str, Any]], Any] | None = None
    attr_fn: Callable[[dict[str, Any]], dict[str, Any]] | None = None


def _chlor_device(data: dict) -> dict:
    indexes = device_indexes_for(data, DEVICE_TYPE_CHLORSYNC)
    index = indexes[0] if indexes else 0
    return _g(data, "devices", str(index), default={}) or {}


# ---------- Value helpers / unit conversions ----------
def _mv_to_v(mv: Any) -> Optional[float]:
    try:
        return round(float(mv) / 1000.0, 3)
    except (TypeError, ValueError):
        return None


def _ma_to_a(ma: Any) -> Optional[float]:
    try:
        return round(float(ma) / 1000.0, 3)
    except (TypeError, ValueError):
        return None


# ---------- Sensor map ----------
SENSORS: list[PoolSyncSensorDesc] = [
    # --- PoolSync hub stats/system ---
    PoolSyncSensorDesc(
        key="board_temp_c",
        name="PoolSync Board Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        value_fn=lambda d: _g(d, "poolSync", "status", "boardTemp"),
    ),
    PoolSyncSensorDesc(
        key="rssi_dbm",
        name="PoolSync RSSI",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        value_fn=lambda d: _g(d, "poolSync", "status", "rssi"),
    ),
    PoolSyncSensorDesc(
        key="uptime_secs",
        name="PoolSync Uptime",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        value_fn=lambda d: _g(d, "poolSync", "stats", "upTimeSecs"),
    ),
    PoolSyncSensorDesc(
        key="device_info",
        name="PoolSync System Details",
        value_fn=lambda d: _g(d, "poolSync", "config", "name"),
        attr_fn=lambda d: {
            "macAddr": _g(d, "poolSync", "system", "macAddr"),
            "bssid": _g(d, "poolSync", "system", "bssid"),
            "fwVersion": _g(d, "poolSync", "system", "fwVersion"),
            "hwVersion": _g(d, "poolSync", "system", "hwVersion"),
        },
    ),
    PoolSyncSensorDesc(
        key="status_info",
        name="PoolSync Status",
        value_fn=lambda d: "online" if _g(d, "poolSync", "status", "online") else "offline",
        attr_fn=lambda d: {
            "online": _g(d, "poolSync", "status", "online"),
            "flags": _g(d, "poolSync", "status", "flags"),
            "dateTime": _g(d, "poolSync", "status", "dateTime"),
        },
    ),
    PoolSyncSensorDesc(
        key="diagnostics",
        name="PoolSync Diagnostics",
        value_fn=lambda d: "diagnostics",
        attr_fn=lambda d: {
            "wifiDisconnects": _g(d, "poolSync", "stats", "wifiDisconnects"),
            "awsDisconnects": _g(d, "poolSync", "stats", "awsDisconnects"),
            "minRssi": _g(d, "poolSync", "stats", "minRssi"),
            "maxRssi": _g(d, "poolSync", "stats", "maxRssi"),
            "minBoardTemp": _g(d, "poolSync", "stats", "minBoardTemp"),
            "maxBoardTemp": _g(d, "poolSync", "stats", "maxBoardTemp"),
            "systemRestarts": _g(d, "poolSync", "stats", "systemRestarts"),
            "numDeviceMsgNoResp": _g(d, "poolSync", "stats", "numDeviceMsgNoResp"),
        },
    ),

    # --- Device 0: ChlorSync status / config ---
    PoolSyncSensorDesc(
        key="water_temp_c",
        name="Pool Water Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=POOLSYNC_TEMPERATURE_UNIT,
        value_fn=lambda d: _g(_chlor_device(d), "status", "waterTemp"),
    ),
    PoolSyncSensorDesc(
        key="flow_rate_gpm",
        name="Salt Cell Flow Rate",
        native_unit_of_measurement="gal/min",
        value_fn=lambda d: _g(_chlor_device(d), "status", "flowRate"),
    ),
    PoolSyncSensorDesc(
        key="salt_ppm",
        name="Salt PPM",
        native_unit_of_measurement="ppm",
        value_fn=lambda d: _g(_chlor_device(d), "status", "saltPPM"),
    ),
    PoolSyncSensorDesc(
        key="chlor_output_pct",
        name="Chlor Output",
        native_unit_of_measurement=PERCENTAGE,
        value_fn=lambda d: _g(_chlor_device(d), "config", "chlorOutput"),
    ),
    PoolSyncSensorDesc(
        key="boost_remaining_min",
        name="Chlor Boost Remaining",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        value_fn=lambda d: _g(_chlor_device(d), "status", "boostRemaining"),
    ),
    PoolSyncSensorDesc(
        key="raw_salt_adc",
        name="Cell Raw Salt ADC",
        value_fn=lambda d: _g(_chlor_device(d), "status", "cellRawSaltADC"),
    ),
    PoolSyncSensorDesc(
        key="cell_rail_voltage_v",
        name="Cell Rail Voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        value_fn=lambda d: _mv_to_v(
            _g(_chlor_device(d), "status", "cellRailVoltage")
        ),
    ),
    PoolSyncSensorDesc(
        key="fwd_current_a",
        name="Cell Forward Current",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        value_fn=lambda d: _ma_to_a(_g(_chlor_device(d), "status", "fwdCurrent")),
    ),
    PoolSyncSensorDesc(
        key="rev_current_a",
        name="Cell Reverse Current",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        value_fn=lambda d: _ma_to_a(_g(_chlor_device(d), "status", "revCurrent")),
    ),
    PoolSyncSensorDesc(
        key="out_voltage_v",
        name="Cell Output Voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        value_fn=lambda d: _mv_to_v(
            _g(_chlor_device(d), "status", "outVoltage")
        ),
    ),
    PoolSyncSensorDesc(
        key="device_config",
        name="ChlorSync Config",
        value_fn=lambda d: _g(_chlor_device(d), "nodeAttr", "name") or "ChlorSync",
        attr_fn=lambda d: {
            "poolCoverCtrl": _g(_chlor_device(d), "config", "poolCoverCtrl"),
            "gallons": _g(_chlor_device(d), "config", "gallons"),
            "polarityChangeTime": _g(
                _chlor_device(d), "config", "polarityChangeTime"
            ),
            "userSaltCalib": _g(_chlor_device(d), "config", "userSaltCalib"),
        },
    ),
    PoolSyncSensorDesc(
        key="cell_system",
        name="Cell System",
        value_fn=lambda d: _g(_chlor_device(d), "nodeAttr", "name") or "ChlorSync",
        attr_fn=lambda d: {
            "drvFwVersion": _g(_chlor_device(d), "system", "drvFwVersion"),
            "cellFwVersion": _g(_chlor_device(d), "system", "cellFwVersion"),
            "cellHwVersion": _g(_chlor_device(d), "system", "cellHwVersion"),
            "cellCalib": _g(_chlor_device(d), "system", "cellCalib"),
            "numBlades": _g(_chlor_device(d), "system", "numBlades"),
            "cellSerialNum": _g(_chlor_device(d), "system", "cellSerialNum"),
        },
    ),
    PoolSyncSensorDesc(
        key="cell_faults",
        name="Cell Faults",
        value_fn=lambda d: (_g(_chlor_device(d), "faults") or [0])[0],
    ),
    PoolSyncSensorDesc(
        key="device_stats",
        name="ChlorSync Stats",
        value_fn=lambda d: "stats",
        attr_fn=lambda d: {
            "stat0": _g(_chlor_device(d), "stats", 0),
            "stat1": _g(_chlor_device(d), "stats", 1),
            "stat2": _g(_chlor_device(d), "stats", 2),
            "stat3": _g(_chlor_device(d), "stats", 3),
            "stat4": _g(_chlor_device(d), "stats", 4),
            "stat5": _g(_chlor_device(d), "stats", 5),
            "stat6": _g(_chlor_device(d), "stats", 6),
            "stat7": _g(_chlor_device(d), "stats", 7),
            "stat8": _g(_chlor_device(d), "stats", 8),
            "stat9": _g(_chlor_device(d), "stats", 9),
        },
    ),
]

HUB_SENSOR_KEYS = {
    "board_temp_c",
    "rssi_dbm",
    "uptime_secs",
    "device_info",
    "status_info",
    "diagnostics",
}


class PoolSyncSensor(CoordinatorEntity[PoolSyncCoordinator], SensorEntity):
    """Generic PoolSync sensor wired to the coordinator."""

    entity_description: PoolSyncSensorDesc

    def __init__(
        self,
        coordinator: PoolSyncCoordinator,
        entry: ConfigEntry,
        description: PoolSyncSensorDesc,
        *,
        device_type: str | None = None,
        device_index: int | None = None,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._device_type = device_type
        self._device_index = device_index

        mac = coordinator.api.mac_address or entry.data.get("mac") or "poolsync"
        suffix = (
            device_unique_suffix(
                coordinator.data or {}, device_type, device_index
            )
            if device_type is not None and device_index is not None
            else ""
        )
        self._attr_unique_id = f"{mac}_{description.key}{suffix}"
        self._attr_has_entity_name = True
        self._attr_name = description.name
        self._attr_native_value = None

        self._attr_device_info = device_info(
            coordinator.data or {},
            mac,
            device_type=device_type,
            device_index=device_index,
        )

    def _entity_data(self) -> dict[str, Any]:
        data = self.coordinator.data or {}
        if (
            self._device_type != DEVICE_TYPE_CHLORSYNC
            or self._device_index is None
        ):
            return data
        devices = dict(data.get("devices") or {})
        devices["0"] = _g(data, "devices", str(self._device_index), default={})
        return {
            **data,
            "devices": devices,
            "deviceType": {
                **(data.get("deviceType") or {}),
                "0": DEVICE_TYPE_CHLORSYNC,
            },
        }

    @property
    def native_value(self) -> Any:
        data = self._entity_data()
        if self.entity_description.value_fn:
            try:
                return self.entity_description.value_fn(data)
            except (IndexError, TypeError, ValueError):
                return None
        return None

    @property
    def extra_state_attributes(self) -> Optional[dict[str, Any]]:
        data = self._entity_data()
        if self.entity_description.attr_fn:
            try:
                return self.entity_description.attr_fn(data)
            except (AttributeError, TypeError, ValueError):
                return None
        return None


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: PoolSyncCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]

    entities: list[PoolSyncSensor] = [
        PoolSyncSensor(coordinator, entry, desc)
        for desc in SENSORS
        if desc.key in HUB_SENSOR_KEYS
    ]

    data = coordinator.data or {}
    chlor_indexes = device_indexes_for(data, DEVICE_TYPE_CHLORSYNC)
    if not chlor_indexes:
        chlor_indexes = [0]
    for chlor_index in chlor_indexes:
        entities.extend(
            PoolSyncSensor(
                coordinator,
                entry,
                desc,
                device_type=DEVICE_TYPE_CHLORSYNC,
                device_index=chlor_index,
            )
            for desc in SENSORS
            if desc.key not in HUB_SENSOR_KEYS
        )

    for heatpump_idx in device_indexes_for(data, DEVICE_TYPE_HEATPUMP):
        hp_idx = str(heatpump_idx)
        hp_sensors = [
            PoolSyncSensorDesc(
                key="hp_water_temp_c",
                name="Heat Pump Water Temperature",
                device_class=SensorDeviceClass.TEMPERATURE,
                native_unit_of_measurement=POOLSYNC_TEMPERATURE_UNIT,
                value_fn=lambda d, i=hp_idx: _g(d, "devices", i, "status", "waterTemp"),
            ),
            PoolSyncSensorDesc(
                key="hp_air_temp_c",
                name="Heat Pump Air Temperature",
                device_class=SensorDeviceClass.TEMPERATURE,
                native_unit_of_measurement=POOLSYNC_TEMPERATURE_UNIT,
                value_fn=lambda d, i=hp_idx: _g(d, "devices", i, "status", "airTemp"),
            ),
            PoolSyncSensorDesc(
                key="hp_mode",
                name="Heat Pump Mode",
                value_fn=lambda d, i=hp_idx: _g(d, "devices", i, "config", "mode"),
            ),
            PoolSyncSensorDesc(
                key="hp_setpoint_temp_c",
                name="Heat Pump SetPoint Temperature",
                device_class=SensorDeviceClass.TEMPERATURE,
                native_unit_of_measurement=POOLSYNC_TEMPERATURE_UNIT,
                value_fn=lambda d, i=hp_idx: _g(d, "devices", i, "config", "setpoint"),
            ),
        ]
        for desc in hp_sensors:
            entities.append(
                PoolSyncSensor(
                    coordinator,
                    entry,
                    desc,
                    device_type=DEVICE_TYPE_HEATPUMP,
                    device_index=heatpump_idx,
                )
            )

    entities.append(PoolSyncLastUpdateSensor(coordinator, entry))

    async_add_entities(entities, update_before_add=True)


class PoolSyncLastUpdateSensor(
    CoordinatorEntity[PoolSyncCoordinator], SensorEntity
):
    """Expose the latest successful update and stale state."""

    _attr_name = "PoolSync Last Successful Update"
    _attr_icon = "mdi:clock-check-outline"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: PoolSyncCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        mac = coordinator.api.mac_address or entry.data.get("mac") or "poolsync"
        self._attr_unique_id = f"{mac}_last_successful_update"
        self._attr_device_info = device_info(coordinator.data or {}, mac)

    @property
    def native_value(self) -> datetime | None:
        return self.coordinator.last_successful_update

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "data_stale": self.coordinator.data_stale,
            "last_update_error": self.coordinator.last_update_error,
            "seasonal_override": self.coordinator.seasonal_override,
            "discovered_device_types": self.coordinator.device_types,
        }
