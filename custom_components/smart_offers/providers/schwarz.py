"""Prospektdienst der Schwarz-Gruppe (leaflets.schwarz), genutzt von Lidl und Kaufland."""

from __future__ import annotations

from typing import Any


def flyer_pages(flyer: dict[str, Any]) -> list[dict[str, str]]:
    """Seiten eines Prospekts als Bild."""
    pages = []
    for page in flyer.get("pages") or []:
        image, thumbnail = page.get("image"), page.get("thumbnail")
        if isinstance(image, str) and image.startswith("https://"):
            secure = isinstance(thumbnail, str) and thumbnail.startswith("https://")
            pages.append({"image": image, "thumbnail": thumbnail if secure else image})
    return pages
