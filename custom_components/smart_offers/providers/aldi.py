"""ALDI SÜD: Wochenangebote über die öffentliche Shop-API (asl.api.aldi-sued.de). Kein Zertifikat, kein Konto.

Nur Angebote – kein Prospektbild, keine Öffnungszeiten, keine Rückrufe, keine Treue-Angebote.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from aiohttp import ClientError, ClientTimeout
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from ..api import CatalogAccessDenied, CatalogError
from ..const import CONF_SERVICE_POINT, DEFAULT_ALDI_SERVICE_POINT, PROVIDER_ALDI_SUED, VERSION
from ..offers import parse_price
from .base import MarketProvider

BASE_URL = "https://asl.api.aldi-sued.de/commerce"
USER_AGENT = f"HomeAssistant-smart_offers/{VERSION} (+https://github.com/m3m0rex/ha_smartoffers)"
PAGE_LIMIT = 48  # erlaubt sind 12/16/24/30/32/48/60
MAX_PAGES = 10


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


class AldiSuedProvider(MarketProvider):
    """ALDI SÜD."""

    key = PROVIDER_ALDI_SUED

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
        current = {"available": bool(offers), "valid_from": start, "valid_until": end, "pages": [], "offers": offers}
        empty = {"available": False, "valid_from": None, "valid_until": None, "pages": [], "offers": []}
        return {"current": current, "next": empty, "market": {}, "recalls": []}
