"""Prospekt, Angebote und Bonus von REWE in Home Assistant (inoffiziell)."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from . import certs
from .api import ReweCertificateError, ReweClient
from .const import CONF_MARKET_ID, CONF_TYPE, DOMAIN, ISSUE_DENIED, TYPE_BONUS, TYPE_MARKET
from .coordinator import (
    BonusCoordinator,
    CatalogConfigEntry,
    MarketCoordinator,
    bonus_store,
    market_store,
)
from .websocket import async_register_api

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

PLATFORMS = {
    TYPE_MARKET: [Platform.BINARY_SENSOR, Platform.IMAGE, Platform.SENSOR],
    TYPE_BONUS: [Platform.SENSOR],
}


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Schnittstellen und Karte einmalig anmelden."""
    await async_register_api(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: CatalogConfigEntry) -> bool:
    """Markt oder Bonus einrichten."""
    coordinator: MarketCoordinator | BonusCoordinator
    if entry.data[CONF_TYPE] == TYPE_MARKET:
        try:
            context = await hass.async_add_executor_job(certs.load_stored, hass)
        except ReweCertificateError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        coordinator = MarketCoordinator(hass, entry, ReweClient(async_get_clientsession(hass), context))
    else:
        coordinator = BonusCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS[entry.data[CONF_TYPE]])
    return True


async def async_unload_entry(hass: HomeAssistant, entry: CatalogConfigEntry) -> bool:
    """Entladen."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS[entry.data[CONF_TYPE]])


async def async_remove_entry(hass: HomeAssistant, entry: CatalogConfigEntry) -> None:
    """Gespeicherte Daten mitlöschen; das Zertifikat erst mit dem letzten Markt. eBon-PDFs bleiben liegen."""
    if entry.data[CONF_TYPE] == TYPE_BONUS:
        await bonus_store(hass, entry.entry_id).async_remove()
        return
    await market_store(hass, entry.entry_id).async_remove()
    ir.async_delete_issue(hass, DOMAIN, f"{ISSUE_DENIED}_{entry.data[CONF_MARKET_ID]}")
    others = [
        e
        for e in hass.config_entries.async_entries(DOMAIN)
        if e.entry_id != entry.entry_id and e.data[CONF_TYPE] == TYPE_MARKET
    ]
    if not others:
        await hass.async_add_executor_job(certs.remove, hass)
