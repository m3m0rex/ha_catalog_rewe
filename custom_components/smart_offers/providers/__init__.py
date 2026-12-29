"""Verfügbare Markt-Anbieter."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from ..const import CONF_PROVIDER, PROVIDER_REWE
from .aldi import AldiSuedProvider
from .aldi_nord import AldiNordProvider
from .base import MarketProvider
from .dennree import DennreeProvider
from .edeka import EdekaProvider
from .globus import GlobusProvider
from .kaufland import KauflandProvider
from .lidl import LidlProvider
from .norma import NormaProvider
from .penny import PennyProvider
from .rewe import ReweProvider

_PROVIDERS: dict[str, type[MarketProvider]] = {
    p.key: p
    for p in (
        ReweProvider,
        AldiSuedProvider,
        AldiNordProvider,
        LidlProvider,
        PennyProvider,
        KauflandProvider,
        EdekaProvider,
        NormaProvider,
        DennreeProvider,
        GlobusProvider,
    )
}


def build_provider(hass: HomeAssistant, entry: ConfigEntry) -> MarketProvider:
    """Anbieter laut Eintrag erzeugen (Standard: REWE, für Einträge vor der Multi-Markt-Version)."""
    return _PROVIDERS[entry.data.get(CONF_PROVIDER, PROVIDER_REWE)](hass, entry)
