"""EDEKA: Wochenangebote je Markt von edeka.de. Kein Zertifikat, kein Konto.

Alles steht in den Seiten selbst: Jedes Angebot trägt seine Eckdaten als JSON am <article>, die Öffnungszeiten
stehen als schema.org-Daten auf der Marktseite. EDEKA veröffentlicht nur die laufende Woche.
"""

from __future__ import annotations

from datetime import date, timedelta
import html
import json
import re
from typing import Any
from urllib.parse import quote

from aiohttp import ClientError, ClientSession, ClientTimeout
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from ..api import CatalogAccessDenied, CatalogError
from ..const import CONF_MARKET_ID, PROVIDER_EDEKA, VERSION
from .base import MarketProvider

BASE_URL = "https://www.edeka.de/maerkte"
USER_AGENT = f"HomeAssistant-smart_offers/{VERSION} (+https://github.com/m3m0rex/ha_smartoffers)"

_ARTICLE = re.compile(r"<article\b([^>]*)>(.*?)</article>", re.S)
_EVENT = re.compile(r'data-tracking-event="([^"]*)"')
_DIALOG = re.compile(r'<dialog\b[^>]*\bid="dialog-angebot-([0-9a-f-]+)"[^>]*>(.*?)</dialog>', re.S)
_ANCHOR = re.compile(r'href="#angebot-([0-9a-f-]+)"')
_IMAGE = re.compile(r'<img\b[^>]*\bsrc="(https://[^"]+)"')
_NOTE = re.compile(r"<p\b[^>]*>(.*?)</p>", re.S)
_APP_PRICE = re.compile(r"App Preis von (\d+\.\d{2})\s*€")
_SHELF_PRICE = re.compile(r"(?:Festpreis|Rabattierter Preis) von (\d+\.\d{2})\s*€")
_GROUND = re.compile(r"Grundpreis(?: ohne App)?: ([^<]+)")
_VALID = re.compile(r"Gültig vom (\d\d)\.(\d\d)\.(\d{4}) bis zum (\d\d)\.(\d\d)\.(\d{4})")
_STORE = re.compile(r'<li\b[^>]*\bid="results-[^"]*"[^>]*>(.*?)(?=<li\b[^>]*\bid="results-|</main>|\Z)', re.S)
_LD_JSON = re.compile(r'<script\b[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.S)
_DAYS = {
    "Monday": "Mo",
    "Tuesday": "Di",
    "Wednesday": "Mi",
    "Thursday": "Do",
    "Friday": "Fr",
    "Saturday": "Sa",
    "Sunday": "So",
}


def _text(markup: str | None) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup or "")).split())


def _first(pattern: re.Pattern[str], text: str) -> str | None:
    match = pattern.search(text)
    return match[1] if match else None


def edeka_offer(attributes: str, body: str, ground: str | None, start: str, end: str) -> dict[str, Any] | None:
    """Ein <article> in ein Angebot übersetzen; None, wenn es keines ist."""
    try:
        info = json.loads(html.unescape(_first(_EVENT, attributes) or ""))[1]
        name = _text(info.get("promotion_item_name"))
    except (ValueError, IndexError, KeyError, TypeError, AttributeError):
        return None
    text = _text(body)
    app_price, price = _first(_APP_PRICE, text), _first(_SHELF_PRICE, text)
    if not name or not (price or app_price):
        return None
    details = [_text(_first(_NOTE, body))]
    if ground:
        details.append(f"({ground})")
    if not price:
        price, app_price = app_price, None
        details.append("nur mit EDEKA App")
    brand = _text(info.get("promotion_item_brand"))
    image = _first(_IMAGE, body)
    offer: dict[str, Any] = {
        "product": name if not brand or brand.casefold() in name.casefold() else f"{brand} {name}",
        "price": float(price),
        "base_price": " ".join(d for d in details if d),
        "category": _text(info.get("promotion_item_category")) or "Sonstiges",
        "picture_link": html.unescape(image) if image else None,
        "valid_from": start,
        "valid_until": str(info.get("promotion_item_expiration_date") or end)[:10],
    }
    if brand:
        offer["brand"] = brand
    if app_price and float(app_price) < offer["price"]:
        offer["loyalty_price"] = float(app_price)
        offer["loyalty_name"] = "App"
        offer["loyalty_bonus_value"] = round((offer["price"] - float(app_price)) * 100)
        offer["loyalty_bonus_type"] = "cent"
    return offer


def edeka_week(page: str) -> dict[str, Any]:
    """Alle Angebote einer Angebotsseite."""
    valid = next(
        (m for part in page.split("Gültig vom")[1:] if (m := _VALID.search(_text("Gültig vom" + part[:600])))), None
    )
    if not valid:
        raise CatalogError("Unerwarteter Aufbau der Angebotsseite")
    d1, m1, y1, d2, m2, y2 = valid.groups()
    start, end = f"{y1}-{m1}-{d1}", f"{y2}-{m2}-{d2}"
    ground = {uid: _text(_first(_GROUND, body)) for uid, body in _DIALOG.findall(page)}
    offers: dict[str, dict[str, Any]] = {}
    for attributes, body in _ARTICLE.findall(page):
        uid = _first(_ANCHOR, body) or ""
        if offer := edeka_offer(attributes, body, ground.get(uid), start, end):
            offers.setdefault(uid or offer["product"], offer)
    return {
        "available": bool(offers),
        "valid_from": start,
        "valid_until": end,
        "pages": [],
        "offers": list(offers.values()),
    }


def edeka_hours(page: str) -> list[dict[str, str]]:
    """Öffnungszeiten der Marktseite; Tage ohne Angabe sind geschlossen."""
    store: dict[str, Any] = {}
    for raw in _LD_JSON.findall(page):
        try:
            data = json.loads(raw)
        except ValueError:
            continue
        if isinstance(data, dict) and data.get("openingHoursSpecification"):
            store = data
    if not store:
        return []

    def hours(spec: dict[str, Any]) -> str:
        opens, closes = str(spec.get("opens") or "")[:5], str(spec.get("closes") or "")[:5]
        return f"{opens} - {closes}" if opens and closes and opens != closes else "geschlossen"

    rows = []
    for spec in store.get("specialOpeningHoursSpecification") or []:
        try:
            day = date.fromisoformat(str(spec.get("validFrom"))[:10])
            last = date.fromisoformat(str(spec.get("validThrough") or spec.get("validFrom"))[:10])
        except ValueError:
            continue
        for offset in range(min((last - day).days, 13) + 1):
            rows.append({"days": f"{day + timedelta(days=offset):%d.%m.}", "hours": hours(spec)})
    regular: dict[str, str] = dict.fromkeys(_DAYS.values(), "geschlossen")
    for spec in store["openingHoursSpecification"]:
        days = spec.get("dayOfWeek")
        for name in days if isinstance(days, list) else [days]:
            if label := _DAYS.get(str(name).rsplit("/", 1)[-1]):
                regular[label] = hours(spec)
    return rows + [{"days": day, "hours": value} for day, value in regular.items()]


def edeka_stores(page: str) -> dict[str, tuple[str, str]]:
    """Märkte mit Online-Angeboten aus der Marktsuche: Nummer → (Name, Adresse)."""
    stores = {}
    for body in _STORE.findall(page):
        number = _first(re.compile(r'href="/maerkte/(\d+)/angebote'), body)
        try:
            name = _text(json.loads(html.unescape(_first(_EVENT, body) or ""))[1]["market_name"])
        except (ValueError, IndexError, KeyError, TypeError):
            continue
        if number and name:
            stores[number] = (name, _text(_first(re.compile(r"<address\b[^>]*>(.*?)</address>", re.S), body)))
    return stores


async def _get(session: ClientSession, url: str) -> str:
    try:
        async with session.get(url, headers={"User-Agent": USER_AGENT}, timeout=ClientTimeout(total=60)) as resp:
            if resp.status in (401, 403, 429):
                raise CatalogAccessDenied(f"HTTP {resp.status}")
            if resp.status != 200:
                raise CatalogError(f"HTTP {resp.status}")
            return await resp.text()
    except (ClientError, TimeoutError) as err:
        raise CatalogError(f"Keine Verbindung: {type(err).__name__}") from err


async def async_find_stores(session: ClientSession, query: str) -> dict[str, tuple[str, str]]:
    """Markt suchen."""
    return edeka_stores(await _get(session, f"{BASE_URL}/suche/?suchbegriff={quote(query)}"))


class EdekaProvider(MarketProvider):
    """EDEKA."""

    key = PROVIDER_EDEKA
    has_hours = True
    has_loyalty = True

    async def async_fetch(self) -> dict[str, Any]:
        """Laufende Woche und Öffnungszeiten."""
        session = async_get_clientsession(self.hass)
        url = f"{BASE_URL}/{self.entry.data[CONF_MARKET_ID]}/"
        page = await _get(session, f"{url}angebote/")
        week = await self.hass.async_add_executor_job(edeka_week, page)
        try:
            hours = edeka_hours(await _get(session, url))
        except CatalogError:
            hours = []
        empty = {"available": False, "valid_from": None, "valid_until": None, "pages": [], "offers": []}
        upcoming = week["valid_from"] > dt_util.now().date().isoformat()
        return {
            "current": empty if upcoming else week,
            "next": week if upcoming else empty,
            # Fehlen die Zeiten, bleibt der letzte Stand
            "market": {"openingInfo": hours} if hours else None,
            "recalls": [],
        }
