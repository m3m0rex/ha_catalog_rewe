"""Supermarkt-Prospekte, Angebote und Treue-Vorteile in Home Assistant (inoffiziell)."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.typing import ConfigType

from . import certs
from .card import async_register_card, async_reset_card
from .const import CONF_PROVIDER, CONF_TYPE, DOMAIN, ISSUE_DENIED, PROVIDER_REWE, TYPE_BONUS, TYPE_MARKET
from .coordinator import (
    BonusCoordinator,
    CatalogConfigEntry,
    MarketCoordinator,
    bonus_store,
    market_store,
)
from .providers import build_provider
from .websocket import async_register_api

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

PLATFORMS = {
    TYPE_MARKET: [Platform.BINARY_SENSOR, Platform.BUTTON, Platform.IMAGE, Platform.SENSOR],
    TYPE_BONUS: [Platform.BUTTON, Platform.SENSOR],
}


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Schnittstellen und Karte einmalig anmelden."""
    async_register_api(hass)
    await async_register_card(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: CatalogConfigEntry) -> bool:
    """Markt oder Bonus einrichten."""
    coordinator: MarketCoordinator | BonusCoordinator
    if entry.data[CONF_TYPE] == TYPE_MARKET:
        coordinator = MarketCoordinator(hass, entry, build_provider(hass, entry))
    else:
        coordinator = BonusCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS[entry.data[CONF_TYPE]])
    return True


async def async_unload_entry(hass: HomeAssistant, entry: CatalogConfigEntry) -> bool:
    """Entladen."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS[entry.data[CONF_TYPE]])


def _is_rewe_market(entry: CatalogConfigEntry) -> bool:
    return entry.data[CONF_TYPE] == TYPE_MARKET and entry.data.get(CONF_PROVIDER, PROVIDER_REWE) == PROVIDER_REWE


async def async_remove_entry(hass: HomeAssistant, entry: CatalogConfigEntry) -> None:
    """Gespeicherte Daten mitlöschen; das REWE-Zertifikat erst mit dem letzten REWE-Markt. eBon-PDFs bleiben liegen."""
    if not any(e.entry_id != entry.entry_id for e in hass.config_entries.async_entries(DOMAIN)):
        await async_reset_card(hass)
    if entry.data[CONF_TYPE] == TYPE_BONUS:
        await bonus_store(hass, entry.entry_id).async_remove()
        return
    await market_store(hass, entry.entry_id).async_remove()
    ir.async_delete_issue(hass, DOMAIN, f"{ISSUE_DENIED}_{entry.unique_id}")
    if _is_rewe_market(entry) and not any(
        e.entry_id != entry.entry_id and _is_rewe_market(e) for e in hass.config_entries.async_entries(DOMAIN)
    ):
        await hass.async_add_executor_job(certs.remove, hass)
