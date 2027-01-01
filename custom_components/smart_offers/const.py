"""Konstanten."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "smart_offers"
VERSION = "1.2.0"

CONF_PROVIDER = "provider"
CONF_TYPE = "type"
TYPE_MARKET = "market"
TYPE_BONUS = "bonus"

# Markt-Anbieter
PROVIDER_REWE = "rewe"
PROVIDER_ALDI_SUED = "aldi_sued"
PROVIDER_ALDI_NORD = "aldi_nord"
PROVIDER_LIDL = "lidl"
PROVIDER_PENNY = "penny"
PROVIDER_KAUFLAND = "kaufland"
PROVIDER_EDEKA = "edeka"
PROVIDER_NORMA = "norma"
PROVIDER_DENNREE = "dennree"
PROVIDER_GLOBUS = "globus"
MARKET_PROVIDERS = (
    PROVIDER_REWE,
    PROVIDER_ALDI_SUED,
    PROVIDER_ALDI_NORD,
    PROVIDER_LIDL,
    PROVIDER_PENNY,
    PROVIDER_KAUFLAND,
    PROVIDER_EDEKA,
    PROVIDER_NORMA,
    PROVIDER_DENNREE,
    PROVIDER_GLOBUS,
)

# Kurze Marktnamen für Einkaufslisten, Schreibweise wie in SmartLists und SmartDiscounts
STORE_NAMES = {
    PROVIDER_REWE: "REWE",
    PROVIDER_ALDI_SUED: "ALDI Süd",
    PROVIDER_ALDI_NORD: "ALDI Nord",
    PROVIDER_LIDL: "Lidl",
    PROVIDER_PENNY: "Penny",
    PROVIDER_KAUFLAND: "Kaufland",
    PROVIDER_EDEKA: "EDEKA",
    PROVIDER_NORMA: "Norma",
    PROVIDER_DENNREE: "denns",
    PROVIDER_GLOBUS: "Globus",
}

# ALDI SÜD: Standard-Markt (servicePoint der Angebote-Seite); je Markt kaum unterschiedlich
DEFAULT_ALDI_SERVICE_POINT = "B384"

CONF_MARKET_ID = "market_id"
CONF_SERVICE_POINT = "service_point"
CONF_CERTIFICATE = "certificate"
CONF_KEY = "key"
CONF_QUERY = "query"
CONF_INTERVAL = "interval_hours"
CONF_WATCH = "watch"
CONF_FOLDER = "folder"
CONF_CARD = "card"

DEFAULT_INTERVAL = 12
MIN_INTERVAL = 6
MAX_INTERVAL = 24
DEFAULT_FOLDER = "smart_offers/ebons"

# Nach einer Ablehnung (403/429) erst nach dieser Pause erneut fragen, danach jeweils doppelt so lange
BACKOFF_START = timedelta(hours=6)
BACKOFF_MAX = timedelta(hours=48)

EBON_SCAN_INTERVAL = timedelta(minutes=30)
EBON_MAX_BYTES = 5 * 1024 * 1024

ISSUE_DENIED = "access_denied"

CARD_FILE = "smart-offers-card.js"
STATIC_URL = "/smart_offers_static"
