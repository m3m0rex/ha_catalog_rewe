"""Hat der Markt geöffnet?"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.util import dt as dt_util

from .coordinator import CatalogConfigEntry, MarketCoordinator
from .entity import CatalogEntity
from .offers import is_open

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: CatalogConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Sensor anlegen."""
    coordinator = entry.runtime_data
    assert isinstance(coordinator, MarketCoordinator)
    if coordinator.provider.has_hours:
        async_add_entities([OpenSensor(coordinator)])


class OpenSensor(CatalogEntity[MarketCoordinator], BinarySensorEntity):
    """Aus den Öffnungszeiten berechnet, ohne zusätzliche Abfragen."""

    def __init__(self, coordinator: MarketCoordinator) -> None:
        """Sensor anlegen."""
        super().__init__(coordinator, "open")

    async def async_added_to_hass(self) -> None:
        """Jede Minute neu berechnen."""
        await super().async_added_to_hass()
        self.async_on_remove(async_track_time_change(self.hass, self._tick, second=0))

    @callback
    def _tick(self, _now: datetime) -> None:
        self.async_write_ha_state()

    @property
    def is_on(self) -> bool | None:
        """Geöffnet?"""
        return is_open(self.coordinator.data["market"].get("openingInfo"), dt_util.now())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Öffnungszeiten."""
        info = self.coordinator.data["market"].get("openingInfo") or []
        return {"opening_hours": {str(row.get("days")): row.get("hours") for row in info}}
