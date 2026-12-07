from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .api import _redact_response
from .const import CONF_TOKEN, DOMAIN


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics with credentials and raw response secrets removed."""
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    entry_data = {
        key: "<redacted>" if key == CONF_TOKEN else value
        for key, value in entry.data.items()
    }
    return {
        "entry": {
            "title": entry.title,
            "data": entry_data,
            "options": entry.options,
        },
        "coordinator": {
            "available": coordinator.last_update_success,
            "data_stale": coordinator.data_stale,
            "last_successful_update": (
                coordinator.last_successful_update.isoformat()
                if coordinator.last_successful_update
                else None
            ),
            "last_update_error": coordinator.last_update_error,
            "device_types": coordinator.device_types,
        },
        "data": _redact_response(coordinator.data or {}),
    }
