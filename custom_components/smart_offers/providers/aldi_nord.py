"""ALDI Nord: Angebote und Prospekt beider Wochen von aldi-nord.de. Kein Zertifikat, kein Konto.

Die Angebotsseiten betten alle Daten als JSON ein. Der Prospekt ist ein iPaper-Katalog, den die Prospektseite verlinkt;
seine Bildadressen laufen nach knapp einem Tag ab.
"""

from __future__ import annotations

from collections import Counter
from datetime import date, timedelta
import html
import json
import re
from typing import Any

from aiohttp import ClientError, ClientTimeout
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from ..api import CatalogAccessDenied, CatalogError
from ..const import PROVIDER_ALDI_NORD, VERSION
from .base import MarketProvider

BASE_URL = "https://www.aldi-nord.de"
# (Angebote, Prospekt) je Woche
CURRENT = (f"{BASE_URL}/angebote.html", f"{BASE_URL}/prospekte/aldi-aktuell.html")
FOLLOWING = (f"{BASE_URL}/angebote-vorschau.html", f"{BASE_URL}/prospekte/aldi-vorschau.html")
LEAFLET_HOST = "https://magazine.aldi-nord.de/"
USER_AGENT = f"HomeAssistant-smart_offers/{VERSION} (+https://github.com/m3m0rex/ha_smartoffers)"

_NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)
_SETTINGS = "window.staticSettings ="


def _text(value: Any) -> str:
    return " ".join(html.unescape(str(value or "")).split())


def _props(page: str) -> dict[str, Any]:
    match = _NEXT_DATA.search(page)
    try:
        return json.loads(match[1])["props"]["pageProps"]  # type: ignore[index]
    except (TypeError, ValueError, KeyError) as err:
        raise CatalogError("Unerwarteter Aufbau der Seite") from err


def aldi_nord_offer(item: dict[str, Any], category: str, today: date) -> dict[str, Any] | None:
    """Ein Produkt in ein Angebot übersetzen; ohne laufenden oder kommenden Aktionspreis entfällt es."""
    name, brand = _text(item.get("name")), _text(item.get("brandName"))
    now = today.isoformat()
    prices = [
        p
        for p in item.get("promotionPrices") or []
        if p.get("priceValue") and p.get("validFromLocalDate") and (p.get("validUntilLocalDate") or "") >= now
    ]
    if not name or not prices:
        return None
    price = min(prices, key=lambda p: p["validFromLocalDate"])
    ground = " / ".join(
        f"1 {_text(b.get('basePriceScale'))} = {b['basePriceValue']:.2f}"
        for b in price.get("basePrice") or []
        if isinstance(b.get("basePriceValue"), int | float)
    )
    deposit = item.get("depositValue")
    details = [_text(item.get("salesUnit")), _text(item.get("shortDescription")), f"({ground})" if ground else ""]
    if isinstance(deposit, int | float) and deposit > 0:
        details.append("zzgl. " + f"{deposit:.2f}".replace(".", ",") + " € Pfand")
    images = sorted(item.get("assets") or [], key=lambda a: a.get("type") != "primary")
    image = next((a["url"] for a in images if str(a.get("url") or "").startswith("https://")), None)
    offer: dict[str, Any] = {
        "product": name if not brand or brand.casefold() in name.casefold() else f"{brand} {name}",
        "price": float(price["priceValue"]),
        "base_price": " ".join(d for d in details if d),
        "category": category,
        "picture_link": image,
        "valid_from": price["validFromLocalDate"],
        "valid_until": price["validUntilLocalDate"],
    }
    if brand:
        offer["brand"] = brand
    old_price = (price.get("strikePrice") or {}).get("strikePriceValue")
    if isinstance(old_price, int | float) and old_price > offer["price"]:
        offer["old_price"] = float(old_price)
    return offer


def aldi_nord_offers(page: str, today: date) -> list[dict[str, Any]]:
    """Alle Angebote einer Angebotsseite."""
    try:
        calls = dict(json.loads(_props(page)["apiData"]))
        result = calls["OFFER_GET"]["res"]
        products = result["algoliaDataMap"]
    except (KeyError, TypeError, ValueError) as err:
        raise CatalogError("Unerwarteter Aufbau der Angebotsseite") from err
    categories: dict[str, str] = {}
    for period in result.get("categories") or []:
        for group in period.get("content") or []:
            for product_id in group.get("productIds") or []:
                categories.setdefault(str(product_id), _text(group.get("title")))
    found = (aldi_nord_offer(item, categories.get(key) or "Angebote", today) for key, item in products.items())
    return [offer for offer in found if offer]


def leaflet_pages(page: str) -> list[dict[str, str]]:
    """Seiten eines iPaper-Katalogs."""
    start = page.find(_SETTINGS)
    try:
        settings, _ = json.JSONDecoder().raw_decode(page, page.index("{", start) if start >= 0 else len(page))
        base, policy = settings["aws"]["url"], settings["aws"]["policy"]
        numbers = [int(n) for n in settings["pages"]]
    except (ValueError, KeyError, TypeError) as err:
        raise CatalogError("Unerwarteter Aufbau des Prospekts") from err
    if not str(base).startswith("https://"):
        return []
    return [
        {"image": f"{base}Pages/{n}/Zoom.jpg?{policy}", "thumbnail": f"{base}Pages/{n}/Thumb.jpg?{policy}"}
        for n in numbers
    ]


def week_span(offers: list[dict[str, Any]]) -> tuple[str | None, str | None]:
    """Montag bis Samstag der Woche, in der die meisten Angebote beginnen; Dauerartikel verfälschen sie so nicht."""
    if not offers:
        return None, None
    day = date.fromisoformat(Counter(o["valid_from"] for o in offers).most_common(1)[0][0])
    monday = day - timedelta(days=day.weekday())
    return monday.isoformat(), (monday + timedelta(days=5)).isoformat()


class AldiNordProvider(MarketProvider):
    """ALDI Nord."""

    key = PROVIDER_ALDI_NORD
    has_leaflet = True
    max_interval = timedelta(hours=12)

    async def _get(self, url: str) -> str:
        try:
            async with async_get_clientsession(self.hass).get(
                url, headers={"User-Agent": USER_AGENT}, timeout=ClientTimeout(total=60)
            ) as resp:
                if resp.status in (401, 403, 429):
                    raise CatalogAccessDenied(f"HTTP {resp.status}")
                if resp.status != 200:
                    raise CatalogError(f"HTTP {resp.status}")
                return await resp.text()
        except (ClientError, TimeoutError) as err:
            raise CatalogError(f"Keine Verbindung: {type(err).__name__}") from err

    async def _leaflet(self, url: str) -> list[dict[str, str]]:
        """Prospektseiten; ohne Prospekt bleiben wenigstens die Angebote."""
        try:
            link = str(_props(await self._get(url)).get("page", {}).get("link") or "")
            return leaflet_pages(await self._get(link)) if link.startswith(LEAFLET_HOST) else []
        except CatalogError:
            return []

    async def _week(self, urls: tuple[str, str], today: date) -> dict[str, Any]:
        page = await self._get(urls[0])
        offers = await self.hass.async_add_executor_job(aldi_nord_offers, page, today)
        pages = await self._leaflet(urls[1])
        start, end = week_span(offers)
        return {
            "available": bool(offers or pages),
            "valid_from": start,
            "valid_until": end,
            "pages": pages,
            "offers": offers,
        }

    async def async_fetch(self) -> dict[str, Any]:
        """Laufende und nächste Woche."""
        today = dt_util.now().date()
        current = await self._week(CURRENT, today)
        try:
            following = await self._week(FOLLOWING, today)
        except CatalogError:  # Die laufende Woche soll an der Vorschau nicht scheitern
            following = {"available": False, "valid_from": None, "valid_until": None, "pages": [], "offers": []}
        return {"current": current, "next": following, "market": {}, "recalls": []}
