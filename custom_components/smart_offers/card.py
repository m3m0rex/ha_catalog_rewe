"""Lovelace-Karte bereitstellen. Der Schalter dafür gilt für alle Einträge gemeinsam."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from zlib import crc32

from homeassistant.components.frontend import add_extra_js_url, remove_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store
from homeassistant.util.hass_dict import HassKey

from .const import CARD_FILE, CONF_CARD, DOMAIN, STATIC_URL, VERSION

# Adresse der Karte und ob sie geladen wird
DATA_CARD: HassKey[dict[str, Any]] = HassKey(f"{DOMAIN}_card")


def _store(hass: HomeAssistant) -> Store[dict[str, Any]]:
    return Store(hass, 1, f"{DOMAIN}/settings")


async def async_register_card(hass: HomeAssistant) -> None:
    """Karte anmelden. Sie lädt danach in jedem Dashboard von selbst, sofern sie nicht abgeschaltet ist."""
    folder = Path(__file__).parent / "frontend"
    await hass.http.async_register_static_paths([StaticPathConfig(STATIC_URL, str(folder), cache_headers=True)])
    # Prüfsumme in der Adresse: Nach einem Update lädt der Browser die neue Karte statt der gespeicherten
    content = await hass.async_add_executor_job((folder / CARD_FILE).read_bytes)
    url = f"{STATIC_URL}/{CARD_FILE}?v={VERSION}-{crc32(content):08x}"
    settings = await _store(hass).async_load() or {}
    hass.data[DATA_CARD] = {"url": url, "enabled": False}
    _switch(hass, settings.get(CONF_CARD, True))


@callback
def card_enabled(hass: HomeAssistant) -> bool:
    """Wird die Karte geladen?"""
    return hass.data[DATA_CARD]["enabled"]


@callback
def _switch(hass: HomeAssistant, enabled: bool) -> None:
    card = hass.data[DATA_CARD]
    if enabled != card["enabled"]:
        (add_extra_js_url if enabled else remove_extra_js_url)(hass, card["url"])
        card["enabled"] = enabled


async def async_set_card(hass: HomeAssistant, enabled: bool) -> None:
    """Karte an- oder abschalten; wirkt, sobald der Browser die Seite neu lädt."""
    if enabled != card_enabled(hass):
        _switch(hass, enabled)
        await _store(hass).async_save({CONF_CARD: enabled})


async def async_reset_card(hass: HomeAssistant) -> None:
    """Einstellung mit dem letzten Eintrag entfernen."""
    _switch(hass, True)
    await _store(hass).async_remove()
