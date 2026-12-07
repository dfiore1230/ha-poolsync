from __future__ import annotations

from typing import Any

from homeassistant.const import UnitOfTemperature

from .const import DOMAIN


def _g(d: dict, *path, default=None):
    cur: Any = d
    for p in path:
        if isinstance(cur, dict):
            if p not in cur:
                return default
            cur = cur[p]
            continue
        if isinstance(cur, list):
            try:
                idx = int(p)
            except (TypeError, ValueError):
                return default
            if idx < 0 or idx >= len(cur):
                return default
            cur = cur[idx]
            continue
        return default
    return cur


def poolsync_temperature_to_ha(value: Any, unit: str) -> float | None:
    """Convert a PoolSync Fahrenheit value to Home Assistant's unit."""
    try:
        fahrenheit = float(value)
    except (TypeError, ValueError):
        return None
    if unit == UnitOfTemperature.FAHRENHEIT:
        return fahrenheit
    return (fahrenheit - 32) / 1.8


def ha_temperature_to_poolsync(value: Any, unit: str) -> float:
    """Convert a Home Assistant temperature value to PoolSync Fahrenheit."""
    temperature = float(value)
    if unit == UnitOfTemperature.FAHRENHEIT:
        return temperature
    return temperature * 1.8 + 32


def device_index_for(
    data: dict[str, Any], device_type: str, default: int | None = None
) -> int | None:
    """Return the index for a PoolSync device type."""
    indexes = device_indexes_for(data, device_type)
    return indexes[0] if indexes else default


def device_indexes_for(data: dict[str, Any], device_type: str) -> list[int]:
    """Return every valid index for a PoolSync device type."""
    device_types = _g(data, "deviceType", default={}) or {}
    if not isinstance(device_types, dict):
        return []

    indexes = []
    for index, configured_type in device_types.items():
        if configured_type != device_type:
            continue
        try:
            indexes.append(int(index))
        except (TypeError, ValueError):
            continue
    return sorted(set(indexes))


def device_unique_suffix(
    data: dict[str, Any], device_type: str, device_index: int
) -> str:
    """Preserve legacy IDs for the first device and suffix additional devices."""
    indexes = device_indexes_for(data, device_type)
    if not indexes or device_index == indexes[0]:
        return ""
    return f"_{device_index}"


def device_info(
    data: dict[str, Any],
    mac: str,
    *,
    device_type: str | None = None,
    device_index: int | None = None,
) -> dict[str, Any]:
    """Build Home Assistant device information for PoolSync hardware."""
    if device_type is None or device_index is None:
        return {
            "identifiers": {(DOMAIN, mac)},
            "manufacturer": "AquaCal",
            "name": "PoolSync",
            "sw_version": _g(data, "poolSync", "system", "fwVersion"),
            "model": "PoolSync Bridge",
        }

    name = (
        _g(data, "devices", str(device_index), "nodeAttr", "name")
        or (
            "ChlorSync"
            if device_type == "chlorSync"
            else "Heat Pump"
            if device_type == "heatPump"
            else device_type
        )
    )
    return {
        "identifiers": {(DOMAIN, f"{mac}_{device_type}_{device_index}")},
        "manufacturer": "AquaCal",
        "name": f"{name} {device_index}",
        "model": name,
        "sw_version": _g(
            data, "devices", str(device_index), "system", "cellFwVersion"
        )
        or _g(data, "devices", str(device_index), "system", "fwVersion"),
        "via_device": (DOMAIN, mac),
    }


def topology_from_data(data: dict[str, Any]) -> dict[str, str]:
    """Extract a serializable device-index map from an API response."""
    device_types = _g(data, "deviceType", default={}) or {}
    if not isinstance(device_types, dict):
        return {}
    return {
        str(index): str(device_type)
        for index, device_type in device_types.items()
        if str(index).isdigit() and device_type in {"chlorSync", "heatPump"}
    }
