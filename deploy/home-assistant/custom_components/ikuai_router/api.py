"""HTTP client for ikuai-tools-service (supports both Direct and cross-network Agent routers)."""
from __future__ import annotations

from typing import Any
import aiohttp


class IkuaiServiceError(Exception):
    """Raised when ikuai-tools-service returns an error."""


class IkuaiToolsClient:
    """Async client backed by Home Assistant's shared aiohttp session."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        base_url: str,
        router_id: str,
        api_key: str = "",
    ) -> None:
        self._session = session
        self.base_url = base_url.rstrip("/")
        self.router_id = router_id
        self._api_key = api_key.strip()

    def _headers(self) -> dict[str, str]:
        h = {"Accept": "application/json"}
        if self._api_key:
            h["Authorization"] = f"Bearer {self._api_key}"
            h["X-API-Key"] = self._api_key
        return h

    async def _request(self, method: str, path: str, json_body: dict[str, Any] | None = None) -> Any:
        url = f"{self.base_url}{path}"
        try:
            async with self._session.request(
                method,
                url,
                headers=self._headers(),
                json=json_body,
                timeout=aiohttp.ClientTimeout(total=15),
            ) as resp:
                payload = await resp.json(content_type=None)
        except Exception as err:
            raise IkuaiServiceError(f"request failed: {err}") from err

        if resp.status >= 400 or (isinstance(payload, dict) and payload.get("code", 0) != 0):
            msg = payload.get("message") if isinstance(payload, dict) else f"HTTP {resp.status}"
            raise IkuaiServiceError(str(msg))
        return payload.get("data") if isinstance(payload, dict) else payload

    async def list_routers(self) -> list[dict[str, Any]]:
        data = await self._request("GET", "/api/v1/routers")
        return data if isinstance(data, list) else []

    async def get_overview(self) -> dict[str, Any]:
        return await self._request("GET", f"/api/v1/ikuai/{self.router_id}/overview")

    async def get_health_score(self) -> dict[str, Any]:
        return await self._request("GET", f"/api/v1/ikuai/{self.router_id}/tools/health-score")

    async def run_health_check(self) -> Any:
        return await self._request("POST", f"/api/v1/ikuai/{self.router_id}/tools/health-score/run", {})

    async def start_speedtest(self, interface: str = "wan1") -> Any:
        return await self._request("POST", f"/api/v1/ikuai/{self.router_id}/tools/speedtest", {"interface": interface})

    async def reconnect_wan(self, interface_id: int = 1) -> Any:
        return await self._request("POST", f"/api/v1/ikuai/{self.router_id}/tools/wan/reconnect", {"interface_id": interface_id})

    async def wake_on_lan(self, mac: str) -> Any:
        return await self._request("POST", f"/api/v1/ikuai/{self.router_id}/tools/wol", {"mac": mac})

    async def update_switch(self, target: str, enabled: bool, rule_id: int | None = None) -> Any:
        body: dict[str, Any] = {"target": target, "enabled": enabled}
        if rule_id is not None:
            body["rule_id"] = rule_id
        return await self._request("PUT", f"/api/v1/ikuai/{self.router_id}/tools/switches", body)

    async def block_client(self, mac: str, minutes: int = 120, reason: str = "HomeAssistant") -> Any:
        return await self._request(
            "POST",
            f"/api/v1/ikuai/{self.router_id}/clients/block",
            {"mac": mac, "minutes": minutes, "reason": reason},
        )

    async def unblock_client(self, mac: str) -> Any:
        return await self._request("POST", f"/api/v1/ikuai/{self.router_id}/clients/unblock", {"mac": mac})
