"""Sensor entities for iKuai Router integration."""
from __future__ import annotations

from typing import Any
from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import IkuaiCoordinator


def _as_int(v: Any) -> int:
    try:
        return int(float(v or 0))
    except (TypeError, ValueError):
        return 0


def _as_float(v: Any) -> float:
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: IkuaiCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            IkuaiMetricSensor(coordinator, "health_score", "综合健康分", None, lambda d: _as_int((d.get("health_score") or {}).get("score", -1)), "mdi:heart-pulse"),
            IkuaiMetricSensor(coordinator, "cpu_usage", "CPU 使用率", PERCENTAGE, lambda d: _as_float(((d.get("system") or {}).get("cpu") or {}).get("used")), "mdi:cpu-64-bit"),
            IkuaiMetricSensor(coordinator, "mem_usage", "内存使用率", PERCENTAGE, lambda d: _as_float(((d.get("system") or {}).get("memory") or {}).get("used")), "mdi:memory"),
            IkuaiMetricSensor(coordinator, "cpu_temp", "CPU 温度", "°C", lambda d: _as_int(((d.get("system") or {}).get("cputemp") or {}).get("now")), "mdi:thermometer"),
            IkuaiMetricSensor(coordinator, "clients_online", "在线终端数", "台", lambda d: _as_int((d.get("clients_summary") or {}).get("total")), "mdi:lan-connect"),
            IkuaiMetricSensor(coordinator, "connections_total", "总连接数", "个", lambda d: _as_int(((d.get("system") or {}).get("connection") or {}).get("total")), "mdi:swap-horizontal"),
            IkuaiMetricSensor(coordinator, "wan_download", "实时下行速率", "KB/s", lambda d: _as_float(((d.get("system") or {}).get("network") or {}).get("down")), "mdi:download-network"),
            IkuaiMetricSensor(coordinator, "wan_upload", "实时上行速率", "KB/s", lambda d: _as_float(((d.get("system") or {}).get("network") or {}).get("up")), "mdi:upload-network"),
        ]
    )


class IkuaiMetricSensor(CoordinatorEntity[IkuaiCoordinator], SensorEntity):
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: IkuaiCoordinator,
        key: str,
        name: str,
        unit: str | None,
        getter,
        icon: str,
    ) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_name = name
        self._attr_native_unit_of_measurement = unit
        self._getter = getter
        self._attr_icon = icon
        self._attr_unique_id = f"{coordinator.client.router_id}_{key}"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.client.router_id)},
            name=f"iKuai ({self.coordinator.client.router_id})",
            manufacturer="iKuai",
            model=(self.coordinator.data or {}).get("system", {}).get("verinfo", "iKuai v4"),
        )

    @property
    def native_value(self) -> Any:
        return self._getter(self.coordinator.data or {})

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self._key == "health_score":
            hs = (self.coordinator.data or {}).get("health_score") or {}
            return {
                "abnormal_count": hs.get("abnormal_count", 0),
                "last_check_time": hs.get("last_check_time", ""),
            }
        if self._key == "clients_online":
            cs = (self.coordinator.data or {}).get("clients_summary") or {}
            return {"wired": cs.get("wired", 0), "wireless": cs.get("wireless", 0)}
        return None
