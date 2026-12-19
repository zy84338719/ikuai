"""Binary sensor entities for iKuai Router integration."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_CPU_THRESHOLD, CONF_MEM_THRESHOLD, DEFAULT_CPU_THRESHOLD, DEFAULT_MEM_THRESHOLD, DOMAIN
from .coordinator import IkuaiCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: IkuaiCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            IkuaiOnlineBinarySensor(coordinator),
            IkuaiThresholdBinarySensor(coordinator, "high_cpu", "CPU 高负载告警", "cpu", int(entry.options.get(CONF_CPU_THRESHOLD, DEFAULT_CPU_THRESHOLD)), "mdi:alert"),
            IkuaiThresholdBinarySensor(coordinator, "high_mem", "内存高占用告警", "memory", int(entry.options.get(CONF_MEM_THRESHOLD, DEFAULT_MEM_THRESHOLD)), "mdi:alert-circle"),
        ]
    )


class IkuaiOnlineBinarySensor(CoordinatorEntity[IkuaiCoordinator], BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_has_entity_name = True

    def __init__(self, coordinator: IkuaiCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_name = "路由器在线"
        self._attr_unique_id = f"{coordinator.client.router_id}_online"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(identifiers={(DOMAIN, self.coordinator.client.router_id)})

    @property
    def is_on(self) -> bool:
        return bool((self.coordinator.data or {}).get("online"))


class IkuaiThresholdBinarySensor(CoordinatorEntity[IkuaiCoordinator], BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_has_entity_name = True

    def __init__(self, coordinator: IkuaiCoordinator, key: str, name: str, field: str, threshold: int, icon: str) -> None:
        super().__init__(coordinator)
        self._field = field
        self._threshold = threshold
        self._attr_name = name
        self._attr_icon = icon
        self._attr_unique_id = f"{coordinator.client.router_id}_{key}"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(identifiers={(DOMAIN, self.coordinator.client.router_id)})

    @property
    def is_on(self) -> bool:
        val = float(((self.coordinator.data or {}).get("system") or {}).get(self._field, {}).get("used") or 0)
        return val >= self._threshold
