"""Basis für Markt-Anbieter. Jeder Anbieter liefert Angebote im einheitlichen Format."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant


class MarketProvider:
    """Ein Supermarkt als Datenquelle.

    `async_fetch` gibt ``{"current": woche, "next": woche, "market": …|None, "recalls": […]|None}`` zurück.
    Eine Woche ist ``{"available", "valid_from", "valid_until", "pages", "offers"}`` wie in `offers.parse_week`.
    Die Merkmale steuern, welche Entitäten entstehen.
    """

    key: str = ""
    has_leaflet: bool = False  # Prospekt als Bild
    has_hours: bool = False  # Öffnungszeiten
    has_recalls: bool = False  # Produktrückrufe
    has_loyalty: bool = False  # Bonus-/Treue-Angebote
    max_interval: timedelta | None = None  # Öfter abfragen als eingestellt, z. B. bei ablaufenden Bildadressen

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Anbieter an einen Eintrag binden."""
        self.hass = hass
        self.entry = entry

    async def async_setup(self) -> None:
        """Einmalige Vorbereitung (z. B. Zertifikat laden). Darf CatalogAuthError werfen."""

    async def async_fetch(self) -> dict[str, Any]:
        """Aktuelle Daten holen. Wirft CatalogAuthError / CatalogAccessDenied / CatalogError."""
        raise NotImplementedError
