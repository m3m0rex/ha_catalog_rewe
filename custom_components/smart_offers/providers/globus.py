"""GLOBUS Markthallen: Prospekt und Angebote je Markthalle von globus.de. Kein Zertifikat, kein Konto.

Das Online-Faltblatt liefert ein JSON mit den Seiten als Bild und den Artikeln darauf. Die nächste Woche gibt GLOBUS ab
Donnerstag frei; vorher wird sie nicht abgefragt.
"""

from __future__ import annotations

from datetime import date, timedelta
import html
import re
from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from ..api import CatalogAccessDenied, CatalogError
from ..const import CONF_MARKET_ID, PROVIDER_GLOBUS, VERSION
from ..offers import parse_price
from .base import MarketProvider

STORES_URL = "https://www.globus.de/bochum/aktuelles-prospekt.php"
LEAFLET_URL = "https://www.globus.de/faltblatt_online/{week}/{store}/pageitems.json"
USER_AGENT = f"HomeAssistant-smart_offers/{VERSION} (+https://github.com/m3m0rex/ha_smartoffers)"
THURSDAY = 3

_LINK = re.compile(r"<a\b[^>]*>")
_CODE = re.compile(r'data-available-in="([a-z0-9-]{2,5})"')
_SLUG = re.compile(r'href="/([a-z0-9-]+)/aktuelles-prospekt\.php"')
_PREFIX = re.compile(r"^(?:OFB-|[A-Z]{2,3} - |Titelseite - )")
# Adressen kennen keine Umlaute, Ortsnamen schon
_UMLAUTS = {
    "Koeln": "Köln",
    "Gruenstadt": "Grünstadt",
    "Muehldorf": "Mühldorf",
    "Ruesselsheim": "Rüsselsheim",
    "Saarbruecken": "Saarbrücken",
    "Guedingen": "Güdingen",
    "Voelklingen": "Völklingen",
    "Einoed": "Einöd",
    "Toenisvorst": "Tönisvorst",
    "Waechtersbach": "Wächtersbach",
    "Theissen": "Theißen",
    "Dieselstrasse": "Dieselstraße",
}


def _text(value: Any) -> str:
    return " ".join(html.unescape(str(value or "")).split())


def globus_stores(page: str) -> dict[str, str]:
    """Kürzel → Name aller Markthallen aus der Navigation."""
    stores = {}
    for link in _LINK.findall(page):
        code, slug = _CODE.search(link), _SLUG.search(link)
        if code and slug:
            stores[code[1]] = "-".join(_UMLAUTS.get(p, p) for p in slug[1].title().split("-"))
    return dict(sorted(stores.items(), key=lambda item: item[1]))


def globus_offer(item: dict[str, Any], category: str) -> dict[str, Any] | None:
    """Einen Artikel in ein Angebot übersetzen."""
    title, price = _text(item.get("title")), parse_price(item.get("price"))
    if not title or price is None:
        return None
    offer: dict[str, Any] = {
        "product": title,
        "price": price,
        "base_price": " · ".join(d for d in (_text(item.get("menge")), _text(item.get("subtitle"))) if d),
        "category": category,
        # Einzelne Produktbilder gibt es nicht, nur die Prospektseiten
        "picture_link": None,
        "valid_from": item.get("begin"),
        "valid_until": item.get("end"),
    }
    old_price, member_price = parse_price(item.get("dsp")), parse_price(item.get("mgprice"))
    if old_price is not None and old_price > price:
        offer["old_price"] = old_price
    if member_price is not None and member_price < price:
        offer["loyalty_price"] = member_price
        offer["loyalty_name"] = "mein GLOBUS"
        offer["loyalty_bonus_value"] = round((price - member_price) * 100)
        offer["loyalty_bonus_type"] = "cent"
    return offer


def globus_week(data: dict[str, Any] | None) -> dict[str, Any]:
    """Prospektseiten und Artikel; derselbe Artikel liegt oft mehrfach auf einer Seite."""
    pages: list[dict[str, str]] = []
    offers: dict[str, dict[str, Any]] = {}
    for page in (data or {}).get("pages") or []:
        image, thumbnail = page.get("image"), page.get("preview-image")
        if isinstance(image, str) and image.startswith("https://"):
            secure = isinstance(thumbnail, str) and thumbnail.startswith("https://")
            pages.append({"image": image, "thumbnail": thumbnail if secure else image})
        category = _PREFIX.sub("", _text(page.get("name")))
        for item in page.get("articles") or []:
            if offer := globus_offer(item, category):
                offers.setdefault(str(item.get("article_id") or offer["product"]), offer)
    found = list(offers.values())
    return {
        "available": bool(pages or found),
        "valid_from": min((o["valid_from"] for o in found if o["valid_from"]), default=None),
        "valid_until": max((o["valid_until"] for o in found if o["valid_until"]), default=None),
        "pages": pages,
        "offers": found,
    }


async def _get(session: ClientSession, url: str, *, as_json: bool) -> Any:
    """Seite oder JSON holen; None, wenn es die Adresse (noch) nicht gibt."""
    try:
        async with session.get(url, headers={"User-Agent": USER_AGENT}, timeout=ClientTimeout(total=60)) as resp:
            if resp.status == 404:
                return None
            if resp.status in (401, 403, 429):
                raise CatalogAccessDenied(f"HTTP {resp.status}")
            if resp.status != 200:
                raise CatalogError(f"HTTP {resp.status}")
            return await resp.json(content_type=None) if as_json else await resp.text()
    except (ClientError, TimeoutError) as err:
        raise CatalogError(f"Keine Verbindung: {type(err).__name__}") from err
    except ValueError as err:
        raise CatalogError("Unerwarteter Aufbau der Antwort") from err


async def async_get_stores(session: ClientSession) -> dict[str, str]:
    """Alle Markthallen."""
    stores = globus_stores(await _get(session, STORES_URL, as_json=False) or "")
    if not stores:
        raise CatalogError("Unerwarteter Aufbau der Marktliste")
    return stores


class GlobusProvider(MarketProvider):
    """GLOBUS Markthallen."""

    key = PROVIDER_GLOBUS
    has_leaflet = True
    has_loyalty = True

    async def _next_week(self, session: ClientSession, today: date) -> dict[str, Any]:
        if today.weekday() < THURSDAY:
            return globus_week(None)
        year, week, _ = (today + timedelta(days=7)).isocalendar()
        url = LEAFLET_URL.format(week=f"{year}{week:02d}", store=self.entry.data[CONF_MARKET_ID])
        try:
            return globus_week(await _get(session, url, as_json=True))
        except CatalogError:
            return globus_week(None)  # Die laufende Woche soll daran nicht scheitern

    async def async_fetch(self) -> dict[str, Any]:
        """Laufende Woche und, ab Donnerstag, die nächste."""
        session = async_get_clientsession(self.hass)
        url = LEAFLET_URL.format(week="aktuelle_woche", store=self.entry.data[CONF_MARKET_ID])
        current = globus_week(await _get(session, url, as_json=True))
        if not current["available"]:
            raise CatalogError("Zurzeit kein Faltblatt vorhanden")
        return {
            "current": current,
            "next": await self._next_week(session, dt_util.now().date()),
            "market": {},
            "recalls": [],
        }
