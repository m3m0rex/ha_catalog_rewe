"""Knopf „Jetzt aktualisieren“ je Markt bzw. je Bonus-Eintrag – stößt sofort einen Abruf an."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import CatalogConfigEntry
from .entity import CatalogEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: CatalogConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Knopf anlegen."""
    async_add_entities([RefreshButton(entry.runtime_data)])


class RefreshButton(CatalogEntity, ButtonEntity):
    """Löst einen sofortigen Abruf aus, ohne auf das Intervall zu warten."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator) -> None:
        """Knopf anlegen."""
        super().__init__(coordinator, "refresh")

    async def async_press(self) -> None:
        """Daten jetzt neu holen."""
        await self.coordinator.async_request_refresh()
