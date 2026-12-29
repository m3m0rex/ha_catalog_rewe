"""Diagnose ohne persönliche Angaben: nur Zahlen, weder Markt noch Einkäufe oder Zertifikat."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .const import CONF_INTERVAL, CONF_TYPE, CONF_WATCH
from .coordinator import BonusCoordinator, CatalogConfigEntry


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: CatalogConfigEntry) -> dict[str, Any]:
    """Diagnose eines Eintrags."""
    coordinator = entry.runtime_data
    result: dict[str, Any] = {
        "type": entry.data[CONF_TYPE],
        "last_update_success": coordinator.last_update_success,
    }
    if isinstance(coordinator, BonusCoordinator):
        return result | {"receipts": len(coordinator.data["receipts"])}
    weeks = {
        name: {
            "valid_from": week["valid_from"],
            "valid_until": week["valid_until"],
            "pages": len(week["pages"]),
            "offers": len(week["offers"]),
            "without_price": sum(o["price"] is None for o in week["offers"]),
        }
        for name, week in zip(("current", "next"), coordinator.weeks, strict=True)
    }
    return result | {
        "fetched": coordinator.data["fetched"],
        "interval_hours": entry.options.get(CONF_INTERVAL),
        "watch_terms": len(entry.options.get(CONF_WATCH, [])),
        "weeks": weeks,
    }
