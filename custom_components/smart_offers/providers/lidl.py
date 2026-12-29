"""Lidl: Wochenangebote über den Schwarz-Prospektdienst (endpoints.leaflets.schwarz). Kein Zertifikat, kein Konto.

Angebote und Prospektseiten – keine Öffnungszeiten, keine Rückrufe, keine Treue-Angebote.
"""

from __future__ import annotations

import html
import re
from typing import Any

from aiohttp import ClientError, ClientTimeout
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from ..api import CatalogAccessDenied, CatalogError
from ..const import PROVIDER_LIDL, VERSION
from .base import MarketProvider
from .schwarz import flyer_pages

OVERVIEW_URL = "https://endpoints.leaflets.schwarz/v4/overview?client_locale=lidl%2Fde-DE&region_id=0&region_code=0"
USER_AGENT = f"HomeAssistant-smart_offers/{VERSION} (+https://github.com/m3m0rex/ha_smartoffers)"
_DATE_TITLE = re.compile(r"^\d{2}\.\d{2}\.\d{4}")


def lidl_price(value: Any) -> float | None:
    """Lidl liefert Preise mit Punkt als Dezimaltrenner, z. B. "9.99"."""
    try:
        return round(float(str(value).replace(",", ".")), 2)
    except (TypeError, ValueError):
        return None


def weekly_flyers(overview: dict[str, Any]) -> list[dict[str, str]]:
    """Wochenprospekte aus der Übersicht (Filial-Angebote) mit JSON-Link und Gültigkeit."""
    categories = overview.get("categories") or []
    category = next((c for c in categories if "filial" in str(c.get("name") or "").lower()), None)
    flyers: list[dict[str, str]] = []
    for sub in (category or {}).get("subcategories") or []:
        for flyer in sub.get("flyers") or []:
            start, end = flyer.get("offerStartDate"), flyer.get("offerEndDate")
            if _DATE_TITLE.match(str(flyer.get("title") or "")) and flyer.get("flyerJson") and start and end:
                flyers.append({"url": flyer["flyerJson"], "start": start[:10], "end": end[:10]})
    return flyers


def lidl_offer(product: dict[str, Any], start: str, end: str) -> dict[str, Any] | None:
    """Ein Flyer-Produkt in ein Angebot übersetzen."""
    price = lidl_price(product.get("price"))
    title = html.unescape(" ".join(str(product.get("title") or "").split()))
    if price is None or not title:
        return None
    category = str(product.get("categoryPrimary") or "").rstrip("/").rsplit("/", 1)[-1]
    image = product.get("image")
    offer: dict[str, Any] = {
        "product": title,
        "price": price,
        "base_price": "",
        "category": category,
        "picture_link": image if isinstance(image, str) and image.startswith("https://") else None,
        "valid_from": start,
        "valid_until": end,
    }
    if product.get("brand"):
        offer["brand"] = html.unescape(str(product["brand"]))
    return offer


class LidlProvider(MarketProvider):
    """Lidl."""

    key = PROVIDER_LIDL
    has_leaflet = True

    async def async_setup(self) -> None:
        """Sitzung vorbereiten."""
        self._session = async_get_clientsession(self.hass)

    async def _get(self, url: str) -> dict[str, Any]:
        try:
            async with self._session.get(
                url,
                headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
                timeout=ClientTimeout(total=30),
            ) as resp:
                if resp.status in (401, 403, 429):
                    raise CatalogAccessDenied(f"HTTP {resp.status}")
                if resp.status != 200:
                    raise CatalogError(f"HTTP {resp.status}")
                data = await resp.json(content_type=None)
        except (ClientError, TimeoutError) as err:
            raise CatalogError(f"Keine Verbindung: {type(err).__name__}") from err
        if not isinstance(data, dict):
            raise CatalogError("Unerwarteter Aufbau der Antwort")
        return data

    async def _week(self, flyers: list[dict[str, str]]) -> dict[str, Any]:
        """Angebote mehrerer gleichzeitig gültiger Prospekte zu einer Woche zusammenführen."""
        found: dict[str, dict[str, Any]] = {}
        leaflets: list[list[dict[str, str]]] = []
        for flyer in flyers:
            data = await self._get(flyer["url"])
            leaflets.append(flyer_pages(data.get("flyer") or {}))
            products = ((data.get("flyer") or {}).get("products")) or {}
            for pid, product in products.items() if isinstance(products, dict) else enumerate(products):
                offer = lidl_offer(product, flyer["start"], flyer["end"])
                if offer:
                    found.setdefault(str(product.get("productId") or pid), offer)
        offers = list(found.values())
        start = min((f["start"] for f in flyers), default=None)
        end = max((f["end"] for f in flyers), default=None)
        # Der Hauptprospekt zuerst, danach Beilagen
        pages = [page for leaflet in sorted(leaflets, key=len, reverse=True) for page in leaflet]
        return {
            "available": bool(offers or pages),
            "valid_from": start,
            "valid_until": end,
            "pages": pages,
            "offers": offers,
        }

    async def async_fetch(self) -> dict[str, Any]:
        """Aktuelle und nächste Woche aus den Prospekten."""
        flyers = weekly_flyers(await self._get(OVERVIEW_URL))
        today = dt_util.now().date().isoformat()
        current = [f for f in flyers if f["start"] <= today <= f["end"]]
        future = [f for f in flyers if f["start"] > today]
        next_start = min((f["start"] for f in future), default=None)
        following = [f for f in future if f["start"] == next_start]
        empty = {"available": False, "valid_from": None, "valid_until": None, "pages": [], "offers": []}
        return {
            "current": await self._week(current) if current else empty,
            "next": await self._week(following) if following else empty,
            "market": {},
            "recalls": [],
        }
