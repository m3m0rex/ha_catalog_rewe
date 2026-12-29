"""Titelseite des Prospekts."""

from __future__ import annotations

from typing import Any

from homeassistant.components.image import ImageEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import CatalogConfigEntry, MarketCoordinator
from .entity import CatalogEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: CatalogConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Bilder anlegen."""
    coordinator = entry.runtime_data
    assert isinstance(coordinator, MarketCoordinator)
    if not coordinator.provider.has_leaflet:
        return
    async_add_entities(
        [CoverImage(hass, coordinator, "leaflet", 0), CoverImage(hass, coordinator, "leaflet_preview", 1)]
    )


class CoverImage(CatalogEntity[MarketCoordinator], ImageEntity):
    """Erste Seite als Bild, alle Seiten im Attribut `pages`."""

    _unrecorded_attributes = frozenset({"pages"})

    def __init__(self, hass: HomeAssistant, coordinator: MarketCoordinator, key: str, week: int) -> None:
        """Bild anlegen."""
        CatalogEntity.__init__(self, coordinator, key)
        ImageEntity.__init__(self, hass)
        self._week = week
        self._refresh()

    def _refresh(self) -> None:
        pages = self.coordinator.weeks[self._week]["pages"]
        url = pages[0]["image"] if pages else None
        if url != self._attr_image_url or self._attr_image_last_updated is None:
            self._attr_image_url = url
            self._cached_image = None
            self._attr_image_last_updated = dt_util.utcnow() if url else None

    @property
    def available(self) -> bool:
        """Nur, wenn es einen Prospekt gibt."""
        return super().available and bool(self.coordinator.weeks[self._week]["pages"])

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Alle Seiten."""
        week = self.coordinator.weeks[self._week]
        return {
            "valid_from": week["valid_from"],
            "valid_until": week["valid_until"],
            "pages": [p["image"] for p in week["pages"]],
        }

    @callback
    def _handle_coordinator_update(self) -> None:
        self._refresh()
        super()._handle_coordinator_update()
