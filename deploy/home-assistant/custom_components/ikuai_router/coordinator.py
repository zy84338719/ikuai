"""DataUpdateCoordinator for iKuai Router integration."""
from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import IkuaiServiceError, IkuaiToolsClient
from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class IkuaiCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Polls ikuai-tools-service overview & health score."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: IkuaiToolsClient) -> None:
        self.entry = entry
        self.client = client
        interval = int(entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{client.router_id}",
            update_interval=timedelta(seconds=max(5, interval)),
        )

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self.client.get_overview()
        except IkuaiServiceError as err:
            raise UpdateFailed(str(err)) from err
