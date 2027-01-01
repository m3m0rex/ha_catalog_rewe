"""Sensoren. Die Angebotslisten haben dieselben Felder, die auch SmartDiscounts erkennt."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import CURRENCY_EURO, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify

from .const import CONF_WATCH
from .coordinator import BonusCoordinator, CatalogConfigEntry, MarketCoordinator
from .entity import CatalogEntity
from .offers import matches

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: CatalogConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Sensoren anlegen."""
    coordinator = entry.runtime_data
    if isinstance(coordinator, BonusCoordinator):
        async_add_entities([BalanceSensor(coordinator), MonthSensor(coordinator), ReceiptSensor(coordinator)])
        return
    provider = coordinator.provider
    entities: list[SensorEntity] = [
        OffersSensor(coordinator, "offers", week=0, bonus=False),
        OffersSensor(coordinator, "offers_preview", week=1, bonus=False),
    ]
    if provider.has_loyalty:
        entities += [
            OffersSensor(coordinator, "bonus_offers", week=0, bonus=True),
            OffersSensor(coordinator, "bonus_offers_preview", week=1, bonus=True),
        ]
    if provider.has_recalls:
        entities.append(RecallsSensor(coordinator))
    watch = [WatchSensor(coordinator, term) for term in entry.options.get(CONF_WATCH, [])]
    # Sensoren zu gelöschten Suchbegriffen aufräumen
    registry, keep = er.async_get(hass), {w.unique_id for w in watch}
    for known in er.async_entries_for_config_entry(registry, entry.entry_id):
        if known.unique_id.startswith(f"{entry.unique_id}_watch_") and known.unique_id not in keep:
            registry.async_remove(known.entity_id)
    async_add_entities([*entities, *watch])


class OffersSensor(CatalogEntity[MarketCoordinator], SensorEntity):
    """Anzahl der Angebote, die Liste steht im Attribut `discounts`."""

    _unrecorded_attributes = frozenset({"discounts"})

    def __init__(self, coordinator: MarketCoordinator, key: str, *, week: int, bonus: bool) -> None:
        """Woche und Filter festlegen."""
        super().__init__(coordinator, key)
        self._week, self._bonus = week, bonus

    @property
    def _offers(self) -> list[dict[str, Any]]:
        offers = self.coordinator.weeks[self._week]["offers"]
        return [o for o in offers if "loyalty_bonus_value" in o] if self._bonus else offers

    @property
    def native_value(self) -> int | None:
        """Anzahl; unbekannt, solange der Händler die nächste Woche noch nicht veröffentlicht hat."""
        if self._week and not self.coordinator.weeks[self._week]["offers"]:
            return None
        return len(self._offers)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Liste und Gültigkeit."""
        week = self.coordinator.weeks[self._week]
        attributes = {
            "valid_from": week["valid_from"],
            "valid_until": week["valid_until"],
            "last_fetched": self.coordinator.data["fetched"],
            "discounts": self._offers,
        }
        if available_from := week.get("available_from"):
            attributes["available_from"] = available_from
        return attributes


class WatchSensor(CatalogEntity[MarketCoordinator], SensorEntity):
    """Günstigster Preis zu einem Suchbegriff; unbekannt, wenn nichts im Angebot ist."""

    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = CURRENCY_EURO
    _attr_suggested_display_precision = 2
    _unrecorded_attributes = frozenset({"matches", "matches_preview"})

    def __init__(self, coordinator: MarketCoordinator, term: str) -> None:
        """Suchbegriff merken."""
        super().__init__(coordinator, "watch")
        self._term = term
        self._attr_unique_id = f"{coordinator.config_entry.unique_id}_watch_{slugify(term)}"
        self._attr_translation_placeholders = {"term": term}

    def _matches(self, week: int) -> list[dict[str, Any]]:
        return [o for o in self.coordinator.weeks[week]["offers"] if matches(o, self._term)]

    @property
    def native_value(self) -> float | None:
        """Kleinster Preis dieser Woche."""
        return min((o["price"] for o in self._matches(0) if o["price"]), default=None)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Treffer beider Wochen. Bewusst nicht `discounts`, sonst zählte SmartDiscounts sie doppelt."""
        current, preview = self._matches(0), self._matches(1)
        return {
            "on_offer": bool(current),
            "on_offer_next_week": bool(preview),
            "matches": current,
            "matches_preview": preview,
        }


class RecallsSensor(CatalogEntity[MarketCoordinator], SensorEntity):
    """Anzahl der Produktrückrufe."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: MarketCoordinator) -> None:
        """Sensor anlegen."""
        super().__init__(coordinator, "recalls")

    @property
    def native_value(self) -> int:
        """Anzahl."""
        return len(self.coordinator.data["recalls"])

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Produkt, Grund, Link."""
        return {
            "recalls": [
                {"product": r.get("subjectProduct"), "reason": r.get("subjectReason"), "url": r.get("url")}
                for r in self.coordinator.data["recalls"]
            ]
        }


class _MoneySensor(CatalogEntity[BonusCoordinator], SensorEntity):
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = CURRENCY_EURO
    _attr_suggested_display_precision = 2


class BalanceSensor(_MoneySensor):
    """Bonus-Guthaben laut letztem eBon."""

    _attr_state_class = SensorStateClass.TOTAL

    def __init__(self, coordinator: BonusCoordinator) -> None:
        """Sensor anlegen."""
        super().__init__(coordinator, "balance")

    @property
    def native_value(self) -> float | None:
        """Guthaben."""
        receipt = self.coordinator.data["balance"]
        return receipt["balance"] if receipt else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Stand des Guthabens: Zeitpunkt des Bons."""
        receipt = self.coordinator.data["balance"]
        return {"as_of": receipt["date"] if receipt else None}


class MonthSensor(_MoneySensor):
    """Im laufenden Monat gesammelter Bonus."""

    def __init__(self, coordinator: BonusCoordinator) -> None:
        """Sensor anlegen."""
        super().__init__(coordinator, "earned_month")

    @property
    def _receipts(self) -> list[dict[str, Any]]:
        month = dt_util.now().strftime("%Y-%m")
        return [r for r in self.coordinator.data["receipts"] if r["date"].startswith(month)]

    @property
    def native_value(self) -> float:
        """Summe."""
        return round(sum(r["bonus_earned"] for r in self._receipts), 2)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Einkäufe und Coupons des Monats."""
        receipts = self._receipts
        coupons = [c for r in receipts for c in r["coupons"]]
        return {
            "purchases": len(receipts),
            "spent": round(sum(r["total"] for r in receipts), 2),
            "coupons_used": len(coupons),
            "coupon_bonus": round(sum(c["value"] for c in coupons), 2),
        }


class ReceiptSensor(_MoneySensor):
    """Summe des letzten Einkaufs."""

    _unrecorded_attributes = frozenset({"coupons"})

    def __init__(self, coordinator: BonusCoordinator) -> None:
        """Sensor anlegen."""
        super().__init__(coordinator, "last_receipt")

    @property
    def native_value(self) -> float | None:
        """Summe."""
        receipts = self.coordinator.data["receipts"]
        return receipts[0]["total"] if receipts else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Datum, Bonus und genutzte Coupons."""
        if not (receipts := self.coordinator.data["receipts"]):
            return {}
        return {k: receipts[0][k] for k in ("date", "bonus_earned", "bonus_actions", "coupons")}
