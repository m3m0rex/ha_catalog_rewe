"""Ablage des Client-Zertifikats: nur lokal unter .storage/catalog_rewe/, nie im Repository und nie in Diagnosen."""

from __future__ import annotations

import os
from pathlib import Path
import ssl
import tempfile

from homeassistant.core import HomeAssistant

from .api import load_ssl_context
from .const import DOMAIN


def _paths(hass: HomeAssistant) -> tuple[Path, Path]:
    folder = Path(hass.config.path(".storage", DOMAIN))
    return folder / "client.pem", folder / "client.key"


def load_stored(hass: HomeAssistant) -> ssl.SSLContext:
    """Gespeichertes Zertifikat laden (Executor)."""
    return load_ssl_context(*_paths(hass))


def check_and_store(hass: HomeAssistant, cert: bytes, key: bytes) -> ssl.SSLContext:
    """Erst prüfen, dann speichern (Executor). Ein ungültiges Zertifikat ersetzt nie ein funktionierendes."""
    cert_path, key_path = _paths(hass)
    cert_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cert_path.parent) as tmp:
        new_cert, new_key = Path(tmp, "client.pem"), Path(tmp, "client.key")
        for path, content in ((new_cert, cert), (new_key, key)):
            path.touch(mode=0o600)
            path.write_bytes(content)
        context = load_ssl_context(new_cert, new_key)
        os.replace(new_cert, cert_path)
        os.replace(new_key, key_path)
    return context


def remove(hass: HomeAssistant) -> None:
    """Zertifikat löschen (Executor)."""
    for path in _paths(hass):
        path.unlink(missing_ok=True)
