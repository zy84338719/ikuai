"""Button entities for iKuai Router integration."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Awaitable

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import IkuaiCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: IkuaiCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            IkuaiActionButton(coordinator, "health_check", "发起路由体检", "mdi:heart-pulse", lambda c: c.run_health_check()),
            IkuaiActionButton(coordinator, "speedtest", "发起线路测速 (WAN1)", "mdi:speedometer", lambda c: c.start_speedtest("wan1")),
            IkuaiActionButton(coordinator, "reconnect_wan", "重拨 WAN1", "mdi:refresh", lambda c: c.reconnect_wan(1)),
        ]
    )


class IkuaiActionButton(CoordinatorEntity[IkuaiCoordinator], ButtonEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator: IkuaiCoordinator, key: str, name: str, icon: str, action: Callable) -> None:
        super().__init__(coordinator)
        self._action = action
        self._attr_name = name
        self._attr_icon = icon
        self._attr_unique_id = f"{coordinator.client.router_id}_btn_{key}"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(identifiers={(DOMAIN, self.coordinator.client.router_id)})

    async def async_press(self) -> None:
        await self._action(self.coordinator.client)
        await self.coordinator.async_request_refresh()
