"""Konstanten."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "catalog_rewe"
VERSION = "0.1.0"

CONF_TYPE = "type"
TYPE_MARKET = "market"
TYPE_BONUS = "bonus"

CONF_MARKET_ID = "market_id"
CONF_CERTIFICATE = "certificate"
CONF_KEY = "key"
CONF_QUERY = "query"
CONF_INTERVAL = "interval_hours"
CONF_WATCH = "watch"
CONF_FOLDER = "folder"

DEFAULT_INTERVAL = 12
MIN_INTERVAL = 6
MAX_INTERVAL = 24
DEFAULT_FOLDER = "catalog_rewe/ebons"

# Nach einer Ablehnung (403/429) erst nach dieser Pause erneut fragen, danach jeweils doppelt so lange
BACKOFF_START = timedelta(hours=6)
BACKOFF_MAX = timedelta(hours=48)

EBON_SCAN_INTERVAL = timedelta(minutes=30)
EBON_MAX_BYTES = 5 * 1024 * 1024

ISSUE_DENIED = "access_denied"

CARD_FILE = "catalog-rewe-card.js"
STATIC_URL = "/catalog_rewe_static"
