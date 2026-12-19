"""iKuai Router integration entrypoint for Home Assistant."""
from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import IkuaiToolsClient
from .const import CONF_API_KEY, CONF_BASE_URL, CONF_ROUTER_ID, DOMAIN
from .coordinator import IkuaiCoordinator

PLATFORMS = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.SWITCH,
    Platform.BUTTON,
]

SERVICE_BLOCK_CLIENT = "block_client"
SERVICE_UNBLOCK_CLIENT = "unblock_client"
SERVICE_WAKE_ON_LAN = "wake_on_lan"
SERVICE_RUN_HEALTH_CHECK = "run_health_check"
SERVICE_START_SPEEDTEST = "start_speedtest"
SERVICE_RECONNECT_WAN = "reconnect_wan"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    session = async_get_clientsession(hass)
    client = IkuaiToolsClient(
        session=session,
        base_url=entry.data[CONF_BASE_URL],
        router_id=entry.data[CONF_ROUTER_ID],
        api_key=entry.data.get(CONF_API_KEY, ""),
    )
    coordinator = IkuaiCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    async def _resolve_client(call: ServiceCall) -> IkuaiToolsClient:
        entries = list(hass.data.get(DOMAIN, {}).values())
        if not entries:
            raise ValueError("no configured ikuai_router entries")
        router_id = call.data.get("router_id")
        if router_id:
            for coord in entries:
                if coord.client.router_id == router_id:
                    return coord.client
        return entries[0].client

    async def _handle_block(call: ServiceCall) -> None:
        cli = await _resolve_client(call)
        await cli.block_client(
            mac=call.data["mac"],
            minutes=int(call.data.get("minutes", 120)),
            reason=str(call.data.get("reason", "HomeAssistant")),
        )

    async def _handle_unblock(call: ServiceCall) -> None:
        cli = await _resolve_client(call)
        await cli.unblock_client(mac=call.data["mac"])

    async def _handle_wol(call: ServiceCall) -> None:
        cli = await _resolve_client(call)
        await cli.wake_on_lan(mac=call.data["mac"])

    async def _handle_health(call: ServiceCall) -> None:
        cli = await _resolve_client(call)
        await cli.run_health_check()

    async def _handle_speedtest(call: ServiceCall) -> None:
        cli = await _resolve_client(call)
        await cli.start_speedtest(interface=str(call.data.get("interface", "wan1")))

    async def _handle_reconnect(call: ServiceCall) -> None:
        cli = await _resolve_client(call)
        await cli.reconnect_wan(interface_id=int(call.data.get("interface_id", 1)))

    if not hass.services.has_service(DOMAIN, SERVICE_BLOCK_CLIENT):
        hass.services.async_register(
            DOMAIN,
            SERVICE_BLOCK_CLIENT,
            _handle_block,
            schema=vol.Schema(
                {
                    vol.Required("mac"): cv.string,
                    vol.Optional("minutes", default=120): vol.All(vol.Coerce(int), vol.Range(min=0, max=43200)),
                    vol.Optional("reason", default="HomeAssistant"): cv.string,
                    vol.Optional("router_id"): cv.string,
                }
            ),
        )
        hass.services.async_register(
            DOMAIN,
            SERVICE_UNBLOCK_CLIENT,
            _handle_unblock,
            schema=vol.Schema({vol.Required("mac"): cv.string, vol.Optional("router_id"): cv.string}),
        )
        hass.services.async_register(
            DOMAIN,
            SERVICE_WAKE_ON_LAN,
            _handle_wol,
            schema=vol.Schema({vol.Required("mac"): cv.string, vol.Optional("router_id"): cv.string}),
        )
        hass.services.async_register(
            DOMAIN,
            SERVICE_RUN_HEALTH_CHECK,
            _handle_health,
            schema=vol.Schema({vol.Optional("router_id"): cv.string}),
        )
        hass.services.async_register(
            DOMAIN,
            SERVICE_START_SPEEDTEST,
            _handle_speedtest,
            schema=vol.Schema({vol.Optional("interface", default="wan1"): cv.string, vol.Optional("router_id"): cv.string}),
        )
        hass.services.async_register(
            DOMAIN,
            SERVICE_RECONNECT_WAN,
            _handle_reconnect,
            schema=vol.Schema({vol.Optional("interface_id", default=1): vol.Coerce(int), vol.Optional("router_id"): cv.string}),
        )

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return unload_ok
