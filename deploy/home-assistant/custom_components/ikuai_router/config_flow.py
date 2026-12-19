"""Config flow for iKuai Router integration."""
from __future__ import annotations

from typing import Any
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import IkuaiServiceError, IkuaiToolsClient
from .const import CONF_API_KEY, CONF_BASE_URL, CONF_ROUTER_ID, DOMAIN


class IkuaiConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle initial UI setup via ikuai-tools-service."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        if user_input is not None:
            base_url = str(user_input[CONF_BASE_URL]).strip().rstrip("/")
            api_key = str(user_input.get(CONF_API_KEY, "")).strip()
            router_id = str(user_input.get(CONF_ROUTER_ID, "")).strip()
            client = IkuaiToolsClient(async_get_clientsession(self.hass), base_url, router_id, api_key)
            try:
                routers = await client.list_routers()
                if not routers:
                    errors["base"] = "no_routers"
                else:
                    if not router_id:
                        router_id = routers[0]["name"]
                    await self.async_set_unique_id(f"{base_url}::{router_id}")
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(
                        title=f"iKuai ({router_id})",
                        data={
                            CONF_NAME: f"iKuai ({router_id})",
                            CONF_BASE_URL: base_url,
                            CONF_API_KEY: api_key,
                            CONF_ROUTER_ID: router_id,
                        },
                    )
            except IkuaiServiceError:
                errors["base"] = "cannot_connect"

        schema = vol.Schema(
            {
                vol.Required(CONF_BASE_URL, default="http://127.0.0.1:9997"): str,
                vol.Optional(CONF_API_KEY, default=""): str,
                vol.Optional(CONF_ROUTER_ID, default=""): str,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)
