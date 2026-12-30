"""Schnittstellen für die Lovelace-Karte."""

from __future__ import annotations

from http import HTTPStatus
from pathlib import Path
from typing import Any
from zlib import crc32

from aiohttp import web
from homeassistant.components import websocket_api
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import KEY_HASS, KEY_HASS_USER, HomeAssistantView, StaticPathConfig
from homeassistant.core import HomeAssistant, callback
import voluptuous as vol

from .const import CARD_FILE, DOMAIN, EBON_MAX_BYTES, STATIC_URL, VERSION
from .coordinator import BonusCoordinator, MarketCoordinator
from .ebon import EbonError


async def async_register_api(hass: HomeAssistant) -> None:
    """WebSocket, Upload und Karte anmelden. Die Karte lädt danach in jedem Dashboard von selbst."""
    websocket_api.async_register_command(hass, ws_catalog)
    websocket_api.async_register_command(hass, ws_delete_receipts)
    hass.http.register_view(EbonUploadView)
    await hass.http.async_register_static_paths(
        [StaticPathConfig(STATIC_URL, str(Path(__file__).parent / "frontend"), cache_headers=True)]
    )
    # Prüfsumme in der Adresse: Nach einem Update lädt der Browser die neue Karte statt der gespeicherten
    card = await hass.async_add_executor_job((Path(__file__).parent / "frontend" / CARD_FILE).read_bytes)
    add_extra_js_url(hass, f"{STATIC_URL}/{CARD_FILE}?v={VERSION}-{crc32(card):08x}")


@websocket_api.websocket_command({vol.Required("type"): "smart_offers/catalog"})
@callback
def ws_catalog(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Alle Märkte; einzelne Einkäufe nur für Administratoren."""
    markets, bonus = [], None
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        coordinator = entry.runtime_data
        if isinstance(coordinator, MarketCoordinator):
            current, following = coordinator.weeks
            markets.append(
                {
                    "id": entry.entry_id,
                    "title": entry.title,
                    "fetched": coordinator.data["fetched"],
                    "weeks": [current, following],
                }
            )
        elif isinstance(coordinator, BonusCoordinator) and connection.user.is_admin:
            balance = coordinator.data["balance"]
            bonus = {
                "balance": balance and balance["balance"],
                "as_of": balance and balance["date"],
                "receipts": coordinator.data["receipts"][:100],
            }
    connection.send_result(msg["id"], {"markets": markets, "bonus": bonus})


def _bonus_coordinator(hass: HomeAssistant) -> BonusCoordinator | None:
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    return next((e.runtime_data for e in entries if isinstance(e.runtime_data, BonusCoordinator)), None)


@websocket_api.websocket_command(
    {vol.Required("type"): "smart_offers/receipts/delete", vol.Required("receipt_id"): vol.Any(str, None)}
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_delete_receipts(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Einen Einkauf löschen, mit ``receipt_id: null`` alle."""
    if (coordinator := _bonus_coordinator(hass)) is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "not_configured")
        return
    await coordinator.async_delete(msg["receipt_id"])
    connection.send_result(msg["id"])


class EbonUploadView(HomeAssistantView):
    """Nimmt einen eBon als PDF entgegen (nur Administratoren)."""

    url = "/api/smart_offers/ebon"
    name = "api:smart_offers:ebon"

    async def post(self, request: web.Request) -> web.Response:
        """PDF auswerten."""
        if not request[KEY_HASS_USER].is_admin:
            return self.json_message("forbidden", HTTPStatus.FORBIDDEN)
        hass = request.app[KEY_HASS]
        if (coordinator := _bonus_coordinator(hass)) is None:
            return self.json_message("not_configured", HTTPStatus.NOT_FOUND)
        content = bytearray()
        async for chunk in request.content.iter_chunked(65536):
            content += chunk
            if len(content) > EBON_MAX_BYTES:
                return self.json_message("too_large", HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        try:
            receipt = await coordinator.async_import(bytes(content))
        except EbonError:
            return self.json_message("not_an_ebon", HTTPStatus.UNPROCESSABLE_ENTITY)
        return self.json({"date": receipt["date"], "total": receipt["total"]})
