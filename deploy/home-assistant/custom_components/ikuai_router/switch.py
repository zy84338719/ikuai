"""Switch entities for iKuai Router integration (UPnP, ARP Filter, Stream Control)."""
from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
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
            IkuaiConfigSwitch(coordinator, "upnp", "UPnP 自动端口映射", "upnp_enabled", "mdi:router-wireless"),
            IkuaiConfigSwitch(coordinator, "arp_filter", "ARP 防蹭网过滤", "arp_filter_enabled", "mdi:shield-lock"),
            IkuaiConfigSwitch(coordinator, "stream_control", "智能流控", "stream_control_enabled", "mdi:speedometer"),
        ]
    )


class IkuaiConfigSwitch(CoordinatorEntity[IkuaiCoordinator], SwitchEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator: IkuaiCoordinator, target: str, name: str, state_key: str, icon: str) -> None:
        super().__init__(coordinator)
        self._target = target
        self._state_key = state_key
        self._attr_name = name
        self._attr_icon = icon
        self._is_on = False
        self._attr_unique_id = f"{coordinator.client.router_id}_sw_{target}"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(identifiers={(DOMAIN, self.coordinator.client.router_id)})

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        await self._refresh()

    async def _refresh(self) -> None:
        try:
            res = await self.coordinator.client._request("GET", f"/api/v1/ikuai/{self.coordinator.client.router_id}/tools/switches")
            if isinstance(res, dict):
                self._is_on = bool(res.get(self._state_key))
        except Exception:
            pass

    @property
    def is_on(self) -> bool:
        return self._is_on

    async def async_turn_on(self, **kwargs) -> None:
        await self.coordinator.client.update_switch(self._target, True)
        self._is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.client.update_switch(self._target, False)
        self._is_on = False
        self.async_write_ha_state()
