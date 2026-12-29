"""ALDI SÜD: Wochenangebote über die öffentliche Shop-API (asl.api.aldi-sued.de). Kein Zertifikat, kein Konto.

Den Prospekt verlinkt aldi-sued.de/prospekte je Kalenderwoche ("kw53-26-op-mp"); seine Seiten gibt es als JSON.
"""

from __future__ import annotations

from datetime import date, timedelta
import json
import re
from typing import Any

from aiohttp import ClientError, ClientTimeout
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from ..api import CatalogAccessDenied, CatalogError
from ..const import CONF_SERVICE_POINT, DEFAULT_ALDI_SERVICE_POINT, PROVIDER_ALDI_SUED, VERSION
from ..offers import parse_price
from .base import MarketProvider

BASE_URL = "https://asl.api.aldi-sued.de/commerce"
LEAFLETS_URL = "https://www.aldi-sued.de/prospekte"
LEAFLET_URL = "https://prospekt.aldi-sued.de/{}/spreads.json"
IMAGE_HOST = "https://view.publitas.com"
USER_AGENT = f"HomeAssistant-smart_offers/{VERSION} (+https://github.com/m3m0rex/ha_smartoffers)"
PAGE_LIMIT = 48  # erlaubt sind 12/16/24/30/32/48/60
MAX_PAGES = 10

_LEAFLET = re.compile(r"https://prospekt\.aldi-sued\.de/(kw(\d\d)-(\d\d)[\w-]*)")


def iter_categories(tree: dict[str, Any]) -> list[dict[str, Any]]:
    """Alle Knoten des Kategoriebaums flach."""
    root = tree.get("data") if isinstance(tree, dict) else None
    if isinstance(root, dict):
        root = root.get("categories")
    root = root if isinstance(root, list) else (tree.get("categories") if isinstance(tree, dict) else None)
    out: list[dict[str, Any]] = []

    def walk(nodes: Any) -> None:
        for node in nodes or []:
            if isinstance(node, dict):
                out.append(node)
                walk(node.get("categories") or node.get("children"))

    walk(root)
    return out


def offers_category_key(tree: dict[str, Any]) -> str | None:
    """Schlüssel der Sammelkategorie „Wochenangebote“ (enthält alle Angebote)."""
    for node in iter_categories(tree):
        if str(node.get("name") or "").strip().casefold() == "wochenangebote":
            return str(node.get("categoryKey") or node.get("key") or node.get("id") or "") or None
    # Notnagel: irgendeine Kategorie mit „angebot“ im Namen
    for node in iter_categories(tree):
        if "angebot" in str(node.get("name") or "").casefold():
            return str(node.get("categoryKey") or node.get("key") or node.get("id") or "") or None
    return None


def aldi_offer(product: dict[str, Any]) -> dict[str, Any] | None:
    """Ein Produkt der API in ein Angebot übersetzen."""
    price = product.get("price") or {}
    amount = price.get("amount")
    name = " ".join(str(product.get("name") or "").split())
    if amount is None or not name:
        return None
    names = [c.get("name") for c in product.get("categories") or [] if c.get("name")]
    # Sammelgruppen („…angebote“) sagen nichts über die Ware – lieber die eigentliche Warengruppe
    category = next((c for c in reversed(names) if "angebot" not in c.casefold()), names[-1] if names else "")
    asset = (product.get("assets") or [{}])[0].get("url") or ""
    picture = (
        asset.replace("{width}", "500").replace("{slug}", product.get("urlSlugText") or "")
        if asset.startswith("https://")
        else None
    )
    offer: dict[str, Any] = {
        "product": name,
        "price": round(amount / 100, 2),
        "base_price": price.get("comparisonDisplay") or product.get("sellingSize") or "",
        "category": category,
        "picture_link": picture,
        "valid_from": None,
        "valid_until": None,
    }
    old = parse_price(price.get("wasPriceDisplay"))
    if old and offer["price"] and old > offer["price"]:
        offer["old_price"] = old
    if product.get("brandName"):
        offer["brand"] = product["brandName"]
    return offer


def leaflet_slug(page: str, day: date) -> str | None:
    """Kürzel des Prospekts für die Woche von ``day``."""
    year, week, _ = day.isocalendar()
    return next((m[1] for m in _LEAFLET.finditer(page) if (int(m[2]), int(m[3])) == (week, year % 100)), None)


def spread_pages(spreads: Any) -> list[dict[str, str]]:
    """Seiten eines Prospekts aus seinen Doppelseiten."""
    pages = []
    for spread in spreads if isinstance(spreads, list) else []:
        for page in spread.get("pages") or []:
            images = page.get("images") or {}
            image = str(images.get("at1600") or images.get("at1200") or "")
            thumbnail = str(images.get("at200") or image)
            if image.startswith("/") and thumbnail.startswith("/"):
                pages.append({"image": f"{IMAGE_HOST}{image}", "thumbnail": f"{IMAGE_HOST}{thumbnail}"})
    return pages


class AldiSuedProvider(MarketProvider):
    """ALDI SÜD."""

    key = PROVIDER_ALDI_SUED
    has_leaflet = True

    async def async_setup(self) -> None:
        """Sitzung und Markt vorbereiten."""
        self._session = async_get_clientsession(self.hass)
        self._service_point = self.entry.data.get(CONF_SERVICE_POINT) or DEFAULT_ALDI_SERVICE_POINT

    async def _get(self, path: str, params: dict[str, str]) -> dict[str, Any]:
        try:
            async with self._session.get(
                f"{BASE_URL}/{path}",
                params={**params, "servicePoint": self._service_point, "serviceType": "walk-in"},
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

    async def _text(self, url: str) -> str:
        async with self._session.get(url, headers={"User-Agent": USER_AGENT}, timeout=ClientTimeout(total=30)) as resp:
            resp.raise_for_status()
            return await resp.text()

    async def _leaflets(self, *days: date) -> list[list[dict[str, str]]]:
        """Prospektseiten je Woche; ohne Prospekt bleiben die Angebote."""
        result: list[list[dict[str, str]]] = [[] for _ in days]
        try:
            overview = await self._text(LEAFLETS_URL)
            for index, day in enumerate(days):
                if slug := leaflet_slug(overview, day):
                    result[index] = spread_pages(json.loads(await self._text(LEAFLET_URL.format(slug))))
        except (ClientError, TimeoutError, ValueError):
            pass
        return result

    async def async_fetch(self) -> dict[str, Any]:
        """Alle Wochenangebote holen."""
        tree = await self._get("v2/product-category-tree", {})
        key = offers_category_key(tree)
        if not key:
            raise CatalogError("Kategorie „Wochenangebote“ nicht gefunden")
        found: dict[str, dict[str, Any]] = {}
        for page in range(MAX_PAGES):
            result = await self._get(
                "v3/product-search",
                {"currency": "EUR", "categoryKey": key, "limit": str(PAGE_LIMIT), "offset": str(page * PAGE_LIMIT)},
            )
            items = result.get("data") or []
            for product in items:
                offer = aldi_offer(product)
                if offer:
                    found.setdefault(str(product.get("sku") or offer["product"]), offer)
            if len(items) < PAGE_LIMIT:
                break
        # ALDI nennt keine Datumsangaben – Wochenangebote gelten Mo–Sa
        today = dt_util.now().date()
        monday = today - timedelta(days=today.weekday())
        start, end = monday.isoformat(), (monday + timedelta(days=5)).isoformat()
        offers = list(found.values())
        for offer in offers:
            offer["valid_from"], offer["valid_until"] = start, end
        pages, next_pages = await self._leaflets(monday, monday + timedelta(days=7))
        current = {
            "available": bool(offers or pages),
            "valid_from": start,
            "valid_until": end,
            "pages": pages,
            "offers": offers,
        }
        # Für die nächste Woche gibt es nur den Prospekt, noch keine einzelnen Angebote
        following = {
            "available": bool(next_pages),
            "valid_from": (monday + timedelta(days=7)).isoformat() if next_pages else None,
            "valid_until": (monday + timedelta(days=12)).isoformat() if next_pages else None,
            "pages": next_pages,
            "offers": [],
        }
        return {"current": current, "next": following, "market": {}, "recalls": []}
