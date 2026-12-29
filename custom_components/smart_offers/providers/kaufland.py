"""Kaufland: Wochenangebote je Filiale von filiale.kaufland.de. Kein Zertifikat, kein Konto.

Die Übersichtsseite enthält alle Angebote dieser und der nächsten Woche als JSON. Welche Filiale gemeint ist, sagt ein
Cookie. Preise mit Kaufland Card kommen als Treue-Vorteil, die Öffnungszeiten aus dem Filialfinder, der
Prospekt vom Prospektdienst der Schwarz-Gruppe.
"""

from __future__ import annotations

from datetime import date, timedelta
import html
import json
import re
from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout, DummyCookieJar
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.util import dt as dt_util

from ..api import CatalogAccessDenied, CatalogError
from ..const import CONF_MARKET_ID, PROVIDER_KAUFLAND, VERSION
from .base import MarketProvider
from .schwarz import flyer_pages

OFFERS_URL = "https://filiale.kaufland.de/angebote/uebersicht.html"
STORES_URL = "https://filiale.kaufland.de/.klstorefinder.json"
LEAFLETS_URL = "https://filiale.kaufland.de/prospekte.html"
FLYER_URL = "https://endpoints.leaflets.schwarz/v4/flyer?flyer_identifier={}&region_id=0&region_code=0"
STORE_COOKIE = "x-aem-variant"
USER_AGENT = f"HomeAssistant-smart_offers/{VERSION} (+https://github.com/m3m0rex/ha_smartoffers)"

_START = '{"component":"OfferTemplate"'
# Adressen der Filialprospekte enden auf die Filialnummer, bundesweite Dauerprospekte auf 0
_LEAFLET = re.compile(r"https://leaflets\.kaufland\.com/de-DE/([\w-]+)/ar/([1-9]\d*)")
_PRICE = re.compile(r"\d+\.\d{2}")
_DAYS = {
    "Monday": "Mo",
    "Tuesday": "Di",
    "Wednesday": "Mi",
    "Thursday": "Do",
    "Friday": "Fr",
    "Saturday": "Sa",
    "Sunday": "So",
}


def _text(value: Any) -> str:
    return " ".join(html.unescape(str(value or "")).split())


def _price(value: Any) -> float | None:
    """Preis aus "1.99", "0.99*" oder "UVP 29.95"."""
    match = _PRICE.search(str(value or ""))
    return float(match[0]) or None if match else None


def kaufland_categories(page: str) -> list[dict[str, Any]]:
    """Kategorien mit Angeboten aus dem eingebetteten JSON der Übersichtsseite."""
    start = page.find(_START)
    if start < 0:
        raise CatalogError("Unerwarteter Aufbau der Angebotsseite")
    try:
        data, _ = json.JSONDecoder().raw_decode(page, start)
        return [c for cycle in data["props"]["offerData"]["cycles"] for c in cycle["categories"]]
    except (ValueError, KeyError, TypeError) as err:
        raise CatalogError("Unerwarteter Aufbau der Angebotsseite") from err


def kaufland_offer(item: dict[str, Any], category: str) -> dict[str, Any] | None:
    """Einen Eintrag in ein Angebot übersetzen."""
    title, subtitle = _text(item.get("title")), _text(item.get("subtitle"))
    price, card_price = _price(item.get("formattedPrice")), _price(item.get("loyaltyFormattedPrice"))
    old_price = _price(item.get("formattedOldPrice"))
    details = [_text(item.get("unit")), _text(item.get("formattedBasePrice") or item.get("basePrice"))]
    if price is None:
        # Nur mit Karte reduziert: Der normale Preis steht dann als alter Preis beim Kartenpreis
        price = _price(item.get("loyaltyFormattedOldPrice"))
    if price is None and card_price is not None:
        price, card_price = card_price, None
        details.append("nur mit Kaufland Card")
    if price is None or not title:
        return None
    image, size = item.get("listImage"), (item.get("listImageRenditions") or {}).get("322")
    secure = isinstance(image, str) and image.startswith("https://")
    offer: dict[str, Any] = {
        "product": f"{title} {subtitle}".strip(),
        "price": price,
        "base_price": " ".join(d for d in details if d),
        "category": category,
        "picture_link": (f"{image}?{size}" if size else image) if secure else None,
        "valid_from": item.get("salesFrom") or item.get("dateFrom"),
        "valid_until": item.get("salesTo") or item.get("dateTo"),
    }
    if subtitle:
        offer["brand"] = title
    if old_price is not None and old_price > price:
        offer["old_price"] = old_price
    if card_price is not None and card_price < price:
        offer["loyalty_price"] = card_price
        offer["loyalty_name"] = "Card"
        offer["loyalty_bonus_value"] = round((price - card_price) * 100)
        offer["loyalty_bonus_type"] = "cent"
    return offer


def kaufland_weeks(categories: list[dict[str, Any]], today: date) -> tuple[dict[str, Any], dict[str, Any]]:
    """Angebote auf diese und die nächste Woche verteilen; abgelaufene entfallen."""
    monday = today - timedelta(days=today.weekday())
    following = (monday + timedelta(days=7)).isoformat()
    after = (monday + timedelta(days=14)).isoformat()
    weeks: tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]] = ({}, {})
    # Erst die Warengruppen, dann Aktionen: Ein Artikel in beiden behält seine Warengruppe
    for category in sorted(categories, key=lambda c: not c.get("main")):
        name = _text(category.get("displayName") or category.get("name"))
        for item in category.get("offers") or []:
            offer = kaufland_offer(item, name)
            if not offer or not offer["valid_from"] or not offer["valid_until"]:
                continue
            if offer["valid_until"] < today.isoformat() or offer["valid_from"] >= after:
                continue
            week = weeks[offer["valid_from"] >= following]
            # Dasselbe Produkt steht mit anderer Angebots-ID in mehreren Aktionen
            key = f"{item.get('klNr') or item.get('offerId')}/{offer['valid_from']}/{offer['price']}/{offer['product']}"
            week.setdefault(key, offer)

    def build(offers: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "available": bool(offers),
            "valid_from": min((o["valid_from"] for o in offers), default=None),
            "valid_until": max((o["valid_until"] for o in offers), default=None),
            "pages": [],
            "offers": offers,
        }

    return build(list(weeks[0].values())), build(list(weeks[1].values()))


def add_leaflets(weeks: tuple[dict[str, Any], dict[str, Any]], flyers: list[dict[str, Any]], today: date) -> None:
    """Prospektseiten der passenden Woche zuordnen, der umfangreichste Prospekt zuerst."""
    # Die Prospekte beginnen teils schon am Sonntag, daher zählt der letzte Tag
    sunday = (today + timedelta(days=6 - today.weekday())).isoformat()
    for flyer in sorted(flyers, key=lambda f: len(f.get("pages") or []), reverse=True):
        end = str(flyer.get("offerEndDate") or "")
        if end >= today.isoformat():
            week = weeks[end > sunday]
            week["pages"] += flyer_pages(flyer)
            week["available"] = week["available"] or bool(week["pages"])


def kaufland_hours(store: dict[str, Any]) -> list[dict[str, str]]:
    """Öffnungszeiten ("Monday|07:00|22:00", "2026-12-31|07:00|18:00") im gemeinsamen Format."""
    rows = []
    for raw in [*(store.get("sod") or []), *(store.get("wod") or [])]:
        parts = str(raw).split("|")
        if len(parts) != 3:
            continue
        day, opens, closes = parts
        label = _DAYS.get(day) or (f"{day[8:10]}.{day[5:7]}." if re.fullmatch(r"\d{4}-\d\d-\d\d", day) else None)
        if label:
            rows.append({"days": label, "hours": "geschlossen" if opens == closes else f"{opens} - {closes}"})
    return rows


def find_stores(stores: list[dict[str, Any]], query: str) -> list[dict[str, Any]]:
    """Filialen zu Ort oder Straße; bei einer Postleitzahl die mit dem ähnlichsten Anfang."""
    query = query.strip().casefold()
    if re.fullmatch(r"\d{2,5}", query):
        for length in range(len(query), 1, -1):
            if hits := [s for s in stores if str(s.get("pc") or "").startswith(query[:length])]:
                return hits
        return []
    words = query.split()
    return [s for s in stores if all(w in f"{s.get('cn')} {s.get('sn')} {s.get('t')}".casefold() for w in words)]


async def async_get_stores(session: ClientSession) -> list[dict[str, Any]]:
    """Alle Filialen."""
    data = await _get(session, STORES_URL, None)
    try:
        stores = json.loads(data)
    except ValueError as err:
        raise CatalogError("Unerwarteter Aufbau der Filialliste") from err
    return [s for s in stores if isinstance(s, dict) and s.get("n")] if isinstance(stores, list) else []


def create_session(hass: HomeAssistant) -> ClientSession:
    """Eigene Sitzung ohne Cookie-Speicher, damit sich mehrere Filialen nicht in die Quere kommen."""
    return async_create_clientsession(hass, cookie_jar=DummyCookieJar())


async def _get(session: ClientSession, url: str, store: str | None) -> str:
    headers = {"User-Agent": USER_AGENT}
    if store:
        headers["Cookie"] = f"{STORE_COOKIE}={store}"
    try:
        async with session.get(url, headers=headers, timeout=ClientTimeout(total=60)) as resp:
            if resp.status in (401, 403, 429):
                raise CatalogAccessDenied(f"HTTP {resp.status}")
            if resp.status != 200:
                raise CatalogError(f"HTTP {resp.status}")
            return await resp.text()
    except (ClientError, TimeoutError) as err:
        raise CatalogError(f"Keine Verbindung: {type(err).__name__}") from err


class KauflandProvider(MarketProvider):
    """Kaufland."""

    key = PROVIDER_KAUFLAND
    has_leaflet = True
    has_hours = True
    has_loyalty = True

    async def async_setup(self) -> None:
        """Sitzung vorbereiten."""
        self._session = create_session(self.hass)
        self._store = self.entry.data[CONF_MARKET_ID]

    async def _market(self) -> dict[str, Any] | None:
        """Öffnungszeiten; fehlen sie, bleibt der letzte Stand."""
        try:
            stores = await async_get_stores(self._session)
        except CatalogError:
            return None
        store = next((s for s in stores if s["n"] == self._store), None)
        return {"openingInfo": kaufland_hours(store)} if store else None

    async def _leaflets(self) -> list[dict[str, Any]]:
        """Prospekte der Filiale; ohne sie bleiben die Angebote."""
        flyers = []
        try:
            page = await _get(self._session, LEAFLETS_URL, self._store)
            for name in dict.fromkeys(match[1] for match in _LEAFLET.finditer(page)):
                data = json.loads(await _get(self._session, FLYER_URL.format(name), None))
                if isinstance(data, dict) and isinstance(data.get("flyer"), dict):
                    flyers.append(data["flyer"])
        except (CatalogError, ValueError):
            pass
        return flyers

    async def async_fetch(self) -> dict[str, Any]:
        """Diese und nächste Woche der Filiale."""
        page = await _get(self._session, OFFERS_URL, self._store)
        categories = await self.hass.async_add_executor_job(kaufland_categories, page)
        today = dt_util.now().date()
        current, following = kaufland_weeks(categories, today)
        add_leaflets((current, following), await self._leaflets(), today)
        return {"current": current, "next": following, "market": await self._market(), "recalls": []}
