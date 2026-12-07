from __future__ import annotations


from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import PoolSyncCoordinator
from .util import device_info


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: PoolSyncCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities([PoolSyncPingButton(coordinator, entry)])


class PoolSyncPingButton(ButtonEntity):
    """Ping button that is always available and can attempt to recover the integration."""

    def __init__(
        self, coordinator: PoolSyncCoordinator, entry: ConfigEntry
    ) -> None:
        self.coordinator = coordinator
        mac = coordinator.api.mac_address or entry.data.get("mac") or "poolsync"
        self._attr_unique_id = f"{mac}_ping"
        self._attr_name = "Ping"
        self._attr_icon = "mdi:lan-connect"
        self._attr_device_info = device_info(
            getattr(coordinator, "data", None) or {}, mac
        )

    @property
    def available(self) -> bool:
        # Always available, even if coordinator is unavailable
        return True

    async def async_press(self) -> None:
        """Request a fresh coordinator update."""
        await self.coordinator.async_request_refresh()
