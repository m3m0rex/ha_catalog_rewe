"""Daten holen und zwischenspeichern."""

from __future__ import annotations

from datetime import datetime, timedelta
import logging
from pathlib import Path
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from . import ebon
from .api import CatalogAccessDenied, CatalogAuthError, CatalogError
from .const import (
    BACKOFF_MAX,
    BACKOFF_START,
    CONF_FOLDER,
    CONF_INTERVAL,
    DEFAULT_FOLDER,
    DEFAULT_INTERVAL,
    DOMAIN,
    EBON_MAX_BYTES,
    EBON_SCAN_INTERVAL,
    ISSUE_DENIED,
)
from .offers import week_for_day
from .providers import MarketProvider

_LOGGER = logging.getLogger(__name__)

type CatalogConfigEntry = ConfigEntry[MarketCoordinator | BonusCoordinator]


class MarketCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Prospekt und Angebote eines Markts, geliefert von einem Anbieter."""

    def __init__(self, hass: HomeAssistant, entry: CatalogConfigEntry, provider: MarketProvider) -> None:
        """Koordinator anlegen."""
        interval = timedelta(hours=entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL))
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=entry.title,
            update_interval=min(interval, provider.max_interval or interval),
        )
        self.provider = provider
        self._key = entry.unique_id or entry.entry_id
        self._store = market_store(hass, entry.entry_id)
        self._backoff = timedelta()
        self._blocked_until: datetime | None = None
        self._cached: dict[str, Any] | None = None

    async def _async_setup(self) -> None:
        try:
            await self.provider.async_setup()
        except CatalogAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        self._cached = await self._store.async_load()

    async def _async_update_data(self) -> dict[str, Any]:
        cached = self.data or self._cached
        now = dt_util.utcnow()
        # Direkt nach einem Neustart nicht erneut fragen, wenn der letzte Stand noch frisch ist
        if self.data is None and cached and (fetched := dt_util.parse_datetime(cached["fetched"])):
            if timedelta() <= now - fetched < timedelta(hours=1):
                return cached
        if self._blocked_until and now < self._blocked_until:
            return self._fallback(cached, "Anbieter lehnt Anfragen ab, nächster Versuch später")
        try:
            result = await self.provider.async_fetch()
        except CatalogAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except CatalogAccessDenied as err:
            self._backoff = min(self._backoff * 2 or BACKOFF_START, BACKOFF_MAX)
            self._blocked_until = now + self._backoff
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                f"{ISSUE_DENIED}_{self._key}",
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=ISSUE_DENIED,
                translation_placeholders={"market": self.config_entry.title},
            )
            return self._fallback(cached, f"Anbieter lehnt die Anfrage ab ({err})")
        except CatalogError as err:
            return self._fallback(cached, str(err))

        self._backoff, self._blocked_until = timedelta(), None
        ir.async_delete_issue(self.hass, DOMAIN, f"{ISSUE_DENIED}_{self._key}")
        prev = cached or {}
        data = {
            "fetched": now.isoformat(),
            "current": result["current"],
            "next": result["next"],
            # Nebensachen: Fehlen sie, bleibt der letzte Stand
            "market": result["market"] if result.get("market") is not None else prev.get("market") or {},
            "recalls": result["recalls"] if result.get("recalls") is not None else prev.get("recalls") or [],
        }
        await self._store.async_save(data)
        return data

    def _fallback(self, cached: dict[str, Any] | None, reason: str) -> dict[str, Any]:
        """Letzten Stand weiter nutzen, solange der Prospekt noch gilt."""
        if cached:
            today = dt_util.now().date()
            week, _ = week_for_day(cached, today)
            if (week["valid_until"] or "") >= today.isoformat():
                _LOGGER.debug("Nutze gespeicherten Stand: %s", reason)
                return cached
        raise UpdateFailed(reason)

    @property
    def weeks(self) -> tuple[dict[str, Any], dict[str, Any]]:
        """(aktuelle, nächste) Woche."""
        return week_for_day(self.data, dt_util.now().date())


class BonusCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """eBons aus einem lokalen Ordner auswerten. Fragt nichts im Internet ab."""

    def __init__(self, hass: HomeAssistant, entry: CatalogConfigEntry) -> None:
        """Koordinator anlegen."""
        super().__init__(hass, _LOGGER, config_entry=entry, name=entry.title, update_interval=EBON_SCAN_INTERVAL)
        self.folder = Path(hass.config.path(entry.options.get(CONF_FOLDER, DEFAULT_FOLDER)))
        self._store = bonus_store(hass, entry.entry_id)
        self._receipts: dict[str, dict[str, Any]] = {}
        self._balance: dict[str, Any] | None = None
        self._seen: dict[str, list[int]] = {}

    async def _async_setup(self) -> None:
        if stored := await self._store.async_load():
            self._receipts, self._seen = stored["receipts"], stored["seen"]
            self._balance = stored.get("balance")

    def _scan(self) -> tuple[list[dict[str, Any]], dict[str, list[int]]]:
        """Neue oder geänderte PDFs lesen (Executor)."""
        self.folder.mkdir(parents=True, exist_ok=True)
        found, seen = [], {}
        for path in sorted(self.folder.iterdir()):
            if path.suffix.lower() != ".pdf" or not path.is_file():
                continue
            stat = path.stat()
            seen[path.name] = [stat.st_mtime_ns, stat.st_size]
            if self._seen.get(path.name) == seen[path.name] or stat.st_size > EBON_MAX_BYTES:
                continue
            try:
                found.append(ebon.parse(ebon.pdf_text(path.read_bytes())))
            except ebon.EbonError as err:
                _LOGGER.warning("%s übersprungen: %s", path.name, err)
        return found, seen

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            found, seen = await self.hass.async_add_executor_job(self._scan)
        except OSError as err:
            raise UpdateFailed(f"Ordner für eBons nicht lesbar: {err.strerror}") from err
        changed = seen != self._seen
        self._seen = seen
        self._receipts.update({r["id"]: r for r in found})
        if found or changed:
            await self._save()
        return self._summary()

    async def async_import(self, content: bytes) -> dict[str, Any]:
        """Einen hochgeladenen eBon übernehmen. Das PDF selbst wird nicht aufbewahrt."""
        receipt = await self.hass.async_add_executor_job(lambda: ebon.parse(ebon.pdf_text(content)))
        self._receipts[receipt["id"]] = receipt
        await self._save()
        self.async_set_updated_data(self._summary())
        return receipt

    async def async_delete(self, receipt_id: str | None) -> None:
        """Einen oder alle Einkäufe löschen. Das letzte Guthaben bleibt, PDFs im Ordner werden nicht angefasst."""
        self._balance = self._summary()["balance"]
        if receipt_id is None:
            self._receipts.clear()
        else:
            self._receipts.pop(receipt_id, None)
        await self._save()
        self.async_set_updated_data(self._summary())

    async def _save(self) -> None:
        await self._store.async_save({"receipts": self._receipts, "seen": self._seen, "balance": self._balance})

    def _summary(self) -> dict[str, Any]:
        receipts = sorted(self._receipts.values(), key=lambda r: r["date"], reverse=True)
        balances = [{"balance": r["balance"], "date": r["date"]} for r in receipts if r["balance"] is not None]
        if self._balance:
            balances.append(self._balance)
        return {"receipts": receipts, "balance": max(balances, key=lambda b: b["date"], default=None)}


def market_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    """Zwischenspeicher eines Markts."""
    return Store(hass, 1, f"{DOMAIN}/market_{entry_id}")


def bonus_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    """Ausgewertete eBons."""
    return Store(hass, 1, f"{DOMAIN}/bonus_{entry_id}", private=True)
