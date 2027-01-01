"""REWE: Prospekt, Angebote, Bonus-Aktionen, Öffnungszeiten und Rückrufe über die eigene Schnittstelle."""

from __future__ import annotations

from typing import Any

from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .. import certs
from ..api import CatalogError, ReweClient
from ..const import CONF_MARKET_ID, PROVIDER_REWE
from ..offers import parse_week, release_date
from .base import MarketProvider


class ReweProvider(MarketProvider):
    """Braucht ein Client-Zertifikat (siehe certs)."""

    key = PROVIDER_REWE
    has_leaflet = True
    has_hours = True
    has_recalls = True
    has_loyalty = True

    async def async_setup(self) -> None:
        """Zertifikat laden und Client anlegen."""
        context = await self.hass.async_add_executor_job(certs.load_stored, self.hass)
        self._client = ReweClient(async_get_clientsession(self.hass), context)
        self._market_id: str = self.entry.data[CONF_MARKET_ID]

    async def async_fetch(self) -> dict[str, Any]:
        """Angebote (Pflicht) sowie Markt und Rückrufe (optional)."""
        raw = await self._client.offers(self._market_id)
        data: dict[str, Any] = {
            "current": parse_week(raw.get("current")),
            "next": parse_week(raw.get("next")),
            "market": None,
            "recalls": None,
        }
        if not data["next"]["offers"]:
            # REWE nennt den Wochentag, ab dem die nächste Woche sichtbar wird
            data["next"]["available_from"] = release_date(raw.get("nextWeekAvailableFrom"), data["next"]["valid_from"])
        try:
            data["market"] = await self._client.market(self._market_id)
        except CatalogError:
            pass
        try:
            data["recalls"] = await self._client.recalls()
        except CatalogError:
            pass
        return data
