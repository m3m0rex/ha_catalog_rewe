"""denns BioMarkt: Angebote über die öffentliche Schnittstelle von biomarkt.de. Kein Zertifikat, kein Konto.

Die Angebote gelten bundesweit und laufen meist zwei bis drei Wochen statt von Montag bis Samstag.
"""

from __future__ import annotations

from datetime import date
import html
import re
from typing import Any

from aiohttp import ClientError, ClientTimeout
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from ..api import CatalogAccessDenied, CatalogError
from ..const import PROVIDER_DENNREE, VERSION
from ..offers import parse_price
from .base import MarketProvider

OFFERS_URL = "https://www.biomarkt.de/api/es/offer/_search/de"
PARAMS = {"searchTerm": "", "index": "offer", "searchLimit": "500", "locale": "de"}
USER_AGENT = f"HomeAssistant-smart_offers/{VERSION} (+https://github.com/m3m0rex/ha_smartoffers)"


def _text(value: Any) -> str:
    return " ".join(html.unescape(str(value or "")).split())


def dennree_offer(item: dict[str, Any], today: date) -> dict[str, Any] | None:
    """Einen Eintrag in ein Angebot übersetzen; reine Rabatt-Aktionen ohne Preis entfallen."""
    title, brand = _text(item.get("title")).strip("* "), _text(item.get("brand"))
    price, old_price = parse_price(item.get("price") or None), parse_price(item.get("priceb") or None)
    app_price = parse_price(item.get("priceApp") or None)
    if str(item.get("appValidto") or "9999") < today.isoformat():
        app_price = None
    if price is None:
        # Nur in der App reduziert: priceb ist dann der Regalpreis
        price, old_price = old_price, None
        if app_price is None:
            return None
    if price is None or not title or not item.get("validfrom") or not item.get("validto"):
        return None
    ground, deposit = _text(item.get("pricec")), _text(item.get("deposit"))
    details = [_text(item.get("subtitle")), f"({ground})" if ground else ""]
    if amount := re.search(r"\d+,\d\d", deposit):
        details.append(f"zzgl. {amount[0]} € Pfand")
    image = item.get("image") or item.get("offerImage")
    offer: dict[str, Any] = {
        "product": f"{brand} {title}".strip(),
        "price": price,
        "base_price": " ".join(d for d in details if d),
        "category": _text(((item.get("articleGroup") or {}).get("productGroup") or {}).get("title")) or "Sonstiges",
        "picture_link": image if isinstance(image, str) and image.startswith("https://") else None,
        "valid_from": str(item["validfrom"])[:10],
        "valid_until": str(item["validto"])[:10],
    }
    if brand:
        offer["brand"] = brand
    if old_price is not None and old_price > price:
        offer["old_price"] = old_price
    if app_price is not None and app_price < price:
        offer["loyalty_price"] = app_price
        offer["loyalty_name"] = "App"
        offer["loyalty_bonus_value"] = round((price - app_price) * 100)
        offer["loyalty_bonus_type"] = "cent"
    return offer


def dennree_week(offers: list[dict[str, Any]]) -> dict[str, Any]:
    """Angebote zu einem Zeitraum bündeln."""
    return {
        "available": bool(offers),
        "valid_from": min((o["valid_from"] for o in offers), default=None),
        "valid_until": max((o["valid_until"] for o in offers), default=None),
        "pages": [],
        "offers": offers,
    }


class DennreeProvider(MarketProvider):
    """denns BioMarkt."""

    key = PROVIDER_DENNREE
    has_loyalty = True

    async def async_fetch(self) -> dict[str, Any]:
        """Laufende und kommende Angebote."""
        try:
            async with async_get_clientsession(self.hass).get(
                OFFERS_URL, params=PARAMS, headers={"User-Agent": USER_AGENT}, timeout=ClientTimeout(total=30)
            ) as resp:
                if resp.status in (401, 403, 429):
                    raise CatalogAccessDenied(f"HTTP {resp.status}")
                if resp.status != 200:
                    raise CatalogError(f"HTTP {resp.status}")
                items = [hit["_source"] for hit in (await resp.json(content_type=None))["hits"]["hits"]]
        except (ClientError, TimeoutError) as err:
            raise CatalogError(f"Keine Verbindung: {type(err).__name__}") from err
        except (ValueError, KeyError, TypeError) as err:
            raise CatalogError("Unerwarteter Aufbau der Antwort") from err
        today = dt_util.now().date()
        now = today.isoformat()
        offers = [o for item in items if (o := dennree_offer(item, today)) and o["valid_until"] >= now]
        return {
            "current": dennree_week([o for o in offers if o["valid_from"] <= now]),
            "next": dennree_week([o for o in offers if o["valid_from"] > now]),
            "market": {},
            "recalls": [],
        }
