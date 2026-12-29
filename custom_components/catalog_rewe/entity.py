"""Gemeinsame Basis der Entitäten."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import BonusCoordinator, MarketCoordinator


class CatalogEntity[CoordinatorT: MarketCoordinator | BonusCoordinator](CoordinatorEntity[CoordinatorT]):
    """Entität eines Markts oder des Bonus-Eintrags."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: CoordinatorT, key: str) -> None:
        """Kennung und Gerät setzen."""
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.unique_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, str(entry.unique_id))}, name=entry.title, entry_type=DeviceEntryType.SERVICE
        )
