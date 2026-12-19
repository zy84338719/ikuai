"""Constants for the iKuai Router Home Assistant integration."""
from __future__ import annotations

DOMAIN = "ikuai_router"

CONF_BASE_URL = "base_url"
CONF_API_KEY = "api_key"
CONF_ROUTER_ID = "router_id"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_CPU_THRESHOLD = "cpu_threshold"
CONF_MEM_THRESHOLD = "mem_threshold"

DEFAULT_SCAN_INTERVAL = 15
DEFAULT_CPU_THRESHOLD = 85
DEFAULT_MEM_THRESHOLD = 90
