"""NORMA: Filialangebote von norma-online.de. Kein Zertifikat, kein Konto.

Die Übersicht verlinkt je Starttag eine Seite ("ab-montag,-28.12.26"), auch schon für die nächste Woche. Abgerufen wird
ohne Filialauswahl, regionale Zusatzangebote fehlen daher. Preise mit der NORMA-App stehen nur im Bildtext der Coupons.
"""

from __future__ import annotations

from datetime import date, timedelta
import html
import re
from typing import Any
from urllib.parse import urljoin

from aiohttp import ClientError, ClientTimeout
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from ..api import CatalogAccessDenied, CatalogError
from ..const import PROVIDER_NORMA, VERSION
from .base import MarketProvider

PAGE_URL = "https://www.norma-online.de/de/angebote/"
USER_AGENT = f"HomeAssistant-smart_offers/{VERSION} (+https://github.com/m3m0rex/ha_smartoffers)"

_DAY = re.compile(r'href="(/de/angebote/ab-[a-z]+,-(\d\d)\.(\d\d)\.(\d\d)/)"')
_TOKEN = re.compile(r'data-topic="([^"]*)"|<div class="produktBox ')
_TITLE = re.compile(r'class="produktBox-txt-headline[^"]*"[^>]*>(.*?)</h3>', re.S)
_BRAND = re.compile(r'<strong class="supplier"[^>]*>(.*?)</strong>', re.S)
_NOTE = re.compile(r'class="produktBox-txt-description[^"]*"[^>]*>(.*?)</p>', re.S)
_UNIT = re.compile(r'<li class="produktBox-txt-inh"[^>]*>(.*?)</li>', re.S)
_GROUND = re.compile(r'<li class="produktBox-txt-price"[^>]*>(.*?)</li>', re.S)
_OLD = re.compile(r'<li class="produktBox-cont-wrapper-uvp[^"]*"[^>]*>(.*?)</li>', re.S)
_PRICE = re.compile(r'class="produktBox-cont-wrapper-price"[^>]*>\s*<span aria-label="(\d+,\d\d) Euro"')
_IMAGE = re.compile(r'<img src="([^"]+)"(?:[^>]*?alt="([^"]*)")?')
_APP = re.compile(r"NORMA Plus\w* App\b.*:\s*([\d–-]+,[\d–-]+)\s*$")
_AMOUNT = re.compile(r"(\d+|–),(\d\d|–)")


def _text(markup: str | None) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup or "")).split())


def _first(pattern: re.Pattern[str], text: str) -> str:
    match = pattern.search(text)
    return _text(match[1]) if match else ""


def norma_price(value: str) -> float | None:
    """Betrag in der Schreibweise "1,19", "–,89" oder "5,–"."""
    match = _AMOUNT.search(value)
    return float(f"{match[1].replace('–', '0')}.{match[2].replace('–', '00')}") or None if match else None


def norma_days(page: str) -> dict[str, date]:
    """Seiten je Starttag."""
    return {path: date(2000 + int(y), int(m), int(d)) for path, d, m, y in _DAY.findall(page)}


def norma_offer(box: str, category: str, start: date) -> dict[str, Any] | None:
    """Eine Produktkachel in ein Angebot übersetzen; Banner und Artikel ohne Preis entfallen."""
    title, brand, price = _first(_TITLE, box), _first(_BRAND, box), norma_price(_first(_PRICE, box))
    if not title or price is None:
        return None
    image, alt = _IMAGE.search(box), ""
    if image:
        alt = html.unescape(image[2] or "")
    app = _APP.search(alt)
    app_price = norma_price(app[1]) if app else None
    old = _first(_OLD, box)
    if old.startswith("Ständig") and app_price is None:
        return None  # Normales Sortiment, kein Angebot
    # Bei Coupons steht der Grundpreis zweimal: "ohne App" und "mit App"
    ground = next((g for g in map(_text, _GROUND.findall(box)) if g and "mit App" not in g), "")
    details = [_first(_NOTE, box), _first(_UNIT, box), f"({ground.removesuffix(' ohne App')})" if ground else ""]
    offer: dict[str, Any] = {
        "product": f"{brand} {title}".strip(),
        "price": price,
        "base_price": " ".join(d for d in details if d),
        "category": category,
        "picture_link": urljoin(PAGE_URL, html.unescape(image[1])) if image else None,
        "valid_from": start.isoformat(),
        "valid_until": (start + timedelta(days=5 - start.weekday() if start.weekday() < 6 else 6)).isoformat(),
    }
    if brand:
        offer["brand"] = brand
    old_price = norma_price(old) if old.startswith(("statt", "UVP")) else None
    if old_price is not None and old_price > price:
        offer["old_price"] = old_price
    if app_price is not None and app_price < price:
        offer["loyalty_price"] = app_price
        offer["loyalty_name"] = "App"
        offer["loyalty_bonus_value"] = round((price - app_price) * 100)
        offer["loyalty_bonus_type"] = "cent"
    return offer


def norma_offers(page: str, start: date) -> list[dict[str, Any]]:
    """Alle Angebote einer Tagesseite; das Thema dient als Kategorie."""
    tokens = list(_TOKEN.finditer(page))
    category, offers = "", []
    for index, token in enumerate(tokens):
        if token[1] is not None:
            category = _text(token[1])
            continue
        end = tokens[index + 1].start() if index + 1 < len(tokens) else len(page)
        if offer := norma_offer(page[token.start() : end], category, start):
            offers.append(offer)
    return offers


class NormaProvider(MarketProvider):
    """NORMA."""

    key = PROVIDER_NORMA
    has_loyalty = True

    async def _get(self, url: str) -> str:
        try:
            async with async_get_clientsession(self.hass).get(
                url, headers={"User-Agent": USER_AGENT}, timeout=ClientTimeout(total=30)
            ) as resp:
                if resp.status in (401, 403, 429):
                    raise CatalogAccessDenied(f"HTTP {resp.status}")
                if resp.status != 200:
                    raise CatalogError(f"HTTP {resp.status}")
                return await resp.text()
        except (ClientError, TimeoutError) as err:
            raise CatalogError(f"Keine Verbindung: {type(err).__name__}") from err

    async def _week(self, days: dict[str, date]) -> dict[str, Any]:
        found: dict[tuple[Any, ...], dict[str, Any]] = {}
        for path, start in sorted(days.items(), key=lambda item: item[1]):
            page = await self._get(urljoin(PAGE_URL, path))
            for offer in await self.hass.async_add_executor_job(norma_offers, page, start):
                found.setdefault((offer["product"], offer["base_price"], offer["price"]), offer)
        offers = list(found.values())
        return {
            "available": bool(offers),
            "valid_from": min((o["valid_from"] for o in offers), default=None),
            "valid_until": max((o["valid_until"] for o in offers), default=None),
            "pages": [],
            "offers": offers,
        }

    async def async_fetch(self) -> dict[str, Any]:
        """Diese und nächste Woche."""
        days = norma_days(await self._get(PAGE_URL))
        if not days:
            raise CatalogError("Unerwarteter Aufbau der Angebotsseite")
        today = dt_util.now().date()
        monday = today - timedelta(days=today.weekday())
        following = monday + timedelta(days=7)
        return {
            "current": await self._week({p: d for p, d in days.items() if monday <= d < following}),
            "next": await self._week({p: d for p, d in days.items() if following <= d < following + timedelta(days=7)}),
            "market": {},
            "recalls": [],
        }
