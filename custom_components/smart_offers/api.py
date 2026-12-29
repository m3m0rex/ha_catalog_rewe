"""Kleiner Client für die Markt-Schnittstelle, die auch die REWE-App nutzt.

Der Client gibt sich nicht als App oder Browser aus und umgeht keine Sperren: Lehnt REWE eine Anfrage ab,
wird das als Fehler gemeldet. Das Client-Zertifikat stellt der Nutzer selbst bereit.
"""

from __future__ import annotations

from datetime import UTC, datetime
import json
from pathlib import Path
import re
import ssl
from typing import Any

from aiohttp import ClientError, ClientSession, ClientSSLError, ClientTimeout
from cryptography import x509

from .const import VERSION

BASE_URL = "https://mobile-clients-api.rewe.de/api"
USER_AGENT = f"HomeAssistant-smart_offers/{VERSION} (+https://github.com/m3m0rex/ha_smartoffers)"
MARKET_ID_RE = re.compile(r"[0-9A-Za-z]{1,20}")


class CatalogError(Exception):
    """Allgemeiner Fehler (Netz, unerwartete Antwort)."""


class CatalogAuthError(CatalogError):
    """Anmeldung nötig: Zertifikat/Konto fehlt, passt nicht oder ist abgelaufen."""


class CatalogAccessDenied(CatalogError):
    """Der Händler lehnt die Anfrage ab (401/403) oder bremst (429)."""


def load_ssl_context(cert: Path, key: Path) -> ssl.SSLContext:
    """TLS-Kontext mit Client-Zertifikat laden. Blockiert, gehört in den Executor."""
    try:
        for item in x509.load_pem_x509_certificates(cert.read_bytes())[:1]:
            if item.not_valid_after_utc < datetime.now(UTC):
                raise CatalogAuthError("Zertifikat ist abgelaufen")
        context = ssl.create_default_context()
        # Ein leeres Passwort verhindert, dass OpenSSL bei verschlüsselten Schlüsseln auf der Konsole nachfragt
        context.load_cert_chain(cert, key, password=lambda: "")
    except (OSError, ValueError) as err:  # ssl.SSLError ist ein OSError
        raise CatalogAuthError("Zertifikat oder Schlüssel nicht lesbar") from err
    return context


class ReweClient:
    """Lesender Zugriff auf Märkte, Angebote und Rückrufe."""

    def __init__(self, session: ClientSession, context: ssl.SSLContext) -> None:
        """Client anlegen."""
        self._session = session
        self._context = context

    async def _get(self, path: str, params: dict[str, str] | None = None) -> dict[str, Any]:
        try:
            async with self._session.get(
                f"{BASE_URL}/{path}",
                params=params,
                headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
                ssl=self._context,
                timeout=ClientTimeout(total=30),
                allow_redirects=False,
            ) as resp:
                if resp.status in (401, 403, 429):
                    raise CatalogAccessDenied(f"HTTP {resp.status}")
                if resp.status != 200:
                    raise CatalogError(f"HTTP {resp.status}")
                body = await resp.text()
        except ClientSSLError as err:
            raise CatalogAuthError("TLS-Verbindung abgelehnt") from err
        except (ClientError, TimeoutError, UnicodeDecodeError) as err:
            raise CatalogError(f"Keine Verbindung: {type(err).__name__}") from err
        try:
            data = json.loads(body)
        except ValueError as err:
            raise CatalogError("Antwort ist kein JSON") from err
        inner = data.get("data") if isinstance(data, dict) else None
        if not isinstance(inner, dict):
            raise CatalogError("Unerwarteter Aufbau der Antwort")
        return inner

    @staticmethod
    def _market_path(market_id: str) -> str:
        if not MARKET_ID_RE.fullmatch(market_id):
            raise CatalogError("Ungültige Marktnummer")
        return market_id

    async def search_markets(self, query: str) -> list[dict[str, Any]]:
        """Märkte nach PLZ, Ort oder Straße suchen."""
        data = await self._get("stationary-markets", {"search": query})
        markets = (data.get("marketSearch") or {}).get("markets")
        return [m for m in markets or [] if isinstance(m, dict) and m.get("wwIdent")]

    async def market(self, market_id: str) -> dict[str, Any]:
        """Stammdaten eines Markts."""
        data = await self._get(f"stationary-markets/{self._market_path(market_id)}")
        return data.get("market") or {}

    async def offers(self, market_id: str) -> dict[str, Any]:
        """Prospekt und Angebote dieser und der nächsten Woche (Rohdaten)."""
        data = await self._get(f"stationary-offers/{self._market_path(market_id)}")
        offers = data.get("offers")
        if not isinstance(offers, dict):
            raise CatalogError("Antwort enthält keine Angebote")
        return offers

    async def recalls(self) -> list[dict[str, Any]]:
        """Aktuelle Produktrückrufe."""
        data = await self._get("products/recalls")
        return [r for r in (data.get("productRecalls") or {}).get("products") or [] if isinstance(r, dict)]
