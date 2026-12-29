"""PENNY: Wochenangebote von penny.de. Kein Zertifikat, kein Konto.

Die Angebotsseite nennt die Kategorien je Woche samt Starttag ("ab-samstag--framstag"), die Angebote selbst kommen
als JSON je Kategorie. Abgerufen wird ohne Marktauswahl, einzelne Märkte können abweichen.
"""

from __future__ import annotations

from datetime import date, timedelta
import html
import re
from typing import Any

from aiohttp import ClientError, ClientTimeout
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from ..api import CatalogAccessDenied, CatalogError
from ..const import PROVIDER_PENNY, VERSION
from .base import MarketProvider

PAGE_URL = "https://www.penny.de/angebote"
OFFERS_URL = "https://www.penny.de/.rest/offers/by-category"
USER_AGENT = f"HomeAssistant-smart_offers/{VERSION} (+https://github.com/m3m0rex/ha_smartoffers)"

_DAYS = ("montag", "dienstag", "mittwoch", "donnerstag", "freitag", "samstag")
_BUTTON = re.compile(r"<button\b([^>]*\bdata-category-id=[^>]*)>(.*?)</button>", re.S)
_CATEGORY = re.compile(r'data-category-id="ab-([a-z]+)--([a-z0-9-]+)"')
_WEEK = re.compile(r'data-week="([a-z]+)"')
_LABEL = re.compile(r"tile-button__label[^>]*>([^<]+)<")
# "2.99", mit Fußnote "2.99²"; "25% Rabatt" ist kein Preis
_PRICE = re.compile(r"(\d+\.\d{2})\s*([¹²³*]*)")


def penny_categories(page: str) -> dict[str, list[tuple[str, int, str]]]:
    """Kategorien der Angebotsseite je Woche ("current"/"next") als (Kürzel, Starttag 0-5, Name)."""
    found: dict[str, list[tuple[str, int, str]]] = {}
    for attributes, body in _BUTTON.findall(page):
        category, week, label = _CATEGORY.search(attributes), _WEEK.search(attributes), _LABEL.search(body)
        if not category or not week:
            continue
        day, slug = category.groups()
        name = html.unescape(label[1]).strip() if label else slug.replace("-", " ").capitalize()
        entry = (slug, _DAYS.index(day) if day in _DAYS else 0, name)
        if entry not in found.setdefault(week[1], []):
            found[week[1]].append(entry)
    return found


def penny_price(value: Any) -> tuple[float | None, bool]:
    """(Preis, gilt nur mit App). Die Fußnote ² kennzeichnet Preise mit der PENNY App."""
    match = _PRICE.fullmatch(str(value or "").strip())
    return (float(match[1]), "²" in match[2]) if match else (None, False)


def _text(value: Any) -> str:
    return " ".join(html.unescape(str(value or "")).split())


def penny_offer(tile: dict[str, Any], start: str, end: str, category: str) -> dict[str, Any] | None:
    """Eine Kachel in ein Angebot übersetzen. Ohne Preis (z. B. "25% Rabatt" oder Werbung) entfällt sie."""
    title = _text(tile.get("title")).rstrip("*").strip()
    price, app_only = penny_price(tile.get("price"))
    app_price, _ = penny_price(tile.get("benefitPrice"))
    old_price, _ = penny_price(tile.get("listPrice"))
    if price is None or not title:
        return None
    details = [_text(tile.get("quantity"))]
    if app_only:
        # Hier steht der App-Preis im Preisfeld und der Regalpreis im Streichpreis
        shelf, _ = penny_price(tile.get("crossOutPrice"))
        if shelf is None:
            details.append("nur mit PENNY App")
        else:
            price, app_price = shelf, price
    # Bei App-Preisen steht vor dem Grundpreis noch einmal der Regalpreis: "0.59 (1 kg = 2.36)"
    if ground := re.search(r"\(.*\)", _text(tile.get("basePrice"))):
        details.append(ground[0])

    images = tile.get("imageRendition") or {}
    image = images.get("tileMd") or images.get("tileLg")
    offer: dict[str, Any] = {
        "product": title,
        "price": price,
        "base_price": " ".join(d for d in details if d),
        "category": category,
        "picture_link": image if isinstance(image, str) and image.startswith("https://") else None,
        "valid_from": start,
        "valid_until": end,
    }
    if old_price is not None and old_price > price:
        offer["old_price"] = old_price
    if app_price is not None and app_price < price:
        offer["loyalty_price"] = app_price
        offer["loyalty_name"] = "App"
        offer["loyalty_bonus_value"] = round((price - app_price) * 100)
        offer["loyalty_bonus_type"] = "cent"
    return offer


class PennyProvider(MarketProvider):
    """PENNY."""

    key = PROVIDER_PENNY
    has_loyalty = True

    async def async_setup(self) -> None:
        """Sitzung vorbereiten."""
        self._session = async_get_clientsession(self.hass)

    async def _get(self, url: str, *, as_json: bool) -> Any:
        """Seite oder JSON holen; None, wenn es die Adresse nicht gibt."""
        try:
            async with self._session.get(
                url, headers={"User-Agent": USER_AGENT}, timeout=ClientTimeout(total=30)
            ) as resp:
                if resp.status in (401, 403, 429):
                    raise CatalogAccessDenied(f"HTTP {resp.status}")
                if resp.status == 404:
                    return None
                if resp.status != 200:
                    raise CatalogError(f"HTTP {resp.status}")
                return await resp.json(content_type=None) if as_json else await resp.text()
        except (ClientError, TimeoutError) as err:
            raise CatalogError(f"Keine Verbindung: {type(err).__name__}") from err
        except ValueError as err:
            raise CatalogError("Unerwarteter Aufbau der Antwort") from err

    async def _week(self, categories: list[tuple[str, int, str]], monday: date) -> dict[str, Any]:
        """Alle Kategorien einer Woche nacheinander abrufen."""
        year, week, _ = monday.isocalendar()
        end = (monday + timedelta(days=5)).isoformat()
        found: dict[str, dict[str, Any]] = {}
        for slug, day, name in categories:
            data = await self._get(f"{OFFERS_URL}/{year}-{week:02d}/{slug}", as_json=True)
            start = (monday + timedelta(days=day)).isoformat()
            for tile in (data.get("offerTiles") if isinstance(data, dict) else None) or []:
                if offer := penny_offer(tile, start, end, name):
                    found.setdefault(str(tile.get("uuid") or f"{slug}/{offer['product']}"), offer)
        return {
            "available": bool(found),
            "valid_from": monday.isoformat() if found else None,
            "valid_until": end if found else None,
            "pages": [],
            "offers": list(found.values()),
        }

    async def async_fetch(self) -> dict[str, Any]:
        """Aktuelle Woche und, sobald veröffentlicht, die nächste."""
        categories = penny_categories(await self._get(PAGE_URL, as_json=False) or "")
        if not categories.get("current"):
            raise CatalogError("Unerwarteter Aufbau der Angebotsseite")
        today = dt_util.now().date()
        monday = today - timedelta(days=today.weekday())
        return {
            "current": await self._week(categories["current"], monday),
            "next": await self._week(categories.get("next", []), monday + timedelta(days=7)),
            "market": {},
            "recalls": [],
        }
