"""Rohdaten der Schnittstelle in Angebote umwandeln (ohne Home Assistant, damit gut testbar)."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
import re
from typing import Any

_PRICE_RE = re.compile(r"(\d{1,3}(?:\.\d{3})+|\d+),(\d{2})")
_GROUPS = ("bonus", "topangebote", "top-angebote")
_DAYS = {"mo": 0, "di": 1, "mi": 2, "do": 3, "fr": 4, "sa": 5, "so": 6}
_HOURS_RE = re.compile(r"(\d{1,2}):(\d{2})\s*[-–]\s*(\d{1,2}):(\d{2})")


def parse_price(value: Any) -> float | None:
    """„1.234,56 €“ → 1234.56."""
    match = _PRICE_RE.search(str(value or ""))
    return float(f"{match[1].replace('.', '')}.{match[2]}") if match else None


def _https(url: Any) -> str | None:
    return url if isinstance(url, str) and url.startswith("https://") else None


def _brand(item: dict[str, Any]) -> str | None:
    for block in (item.get("detail") or {}).get("contents") or []:
        for line in block.get("titles") or []:
            if isinstance(line, str) and line.startswith("Hersteller:"):
                return line.partition(":")[2].strip() or None
    return None


def parse_week(week: dict[str, Any] | None) -> dict[str, Any]:
    """Eine Prospektwoche aufbereiten. Doppelte Einträge (z. B. auch unter „Bonus-Aktionen“) nur einmal."""
    week = week or {}
    start, end = week.get("fromDate") or None, week.get("untilDate") or None
    pages = []
    for img in (week.get("handout") or {}).get("images") or []:
        if original := _https(img.get("original")):
            pages.append({"image": original, "thumbnail": _https(img.get("thumbnail")) or original})

    categories = [c for c in week.get("categories") or [] if isinstance(c, dict)]
    categories.sort(key=lambda c: c.get("order") or 0)
    titles = {c.get("id"): c.get("title") for c in categories}
    offers: dict[tuple[Any, ...], dict[str, Any]] = {}
    for cat in categories:
        for item in cat.get("offers") or []:
            title = " ".join(str(item.get("title") or "").split())
            subtitle = " ".join(str(item.get("subtitle") or "").split())
            if not title:
                title, subtitle = subtitle, ""
            if not title or item.get("cellType") not in (None, "DEFAULT"):
                continue
            raw = item.get("rawValues") or {}
            price_data = item.get("priceData") or {}
            price = parse_price(price_data.get("price"))
            # Sammelgruppen sagen nichts über die Ware aus: dann die eigentliche Warengruppe nehmen
            category = str(cat.get("title") or "")
            group = any(g in str(cat.get("id") or "").lower() for g in _GROUPS)
            if group:
                slug = str(raw.get("categoryTitle") or "")
                category = titles.get(slug) or category
            offer: dict[str, Any] = {
                "product": title,
                "price": price,
                "base_price": subtitle,
                "category": category,
                "picture_link": next((u for u in map(_https, item.get("images") or []) if u), None),
                "valid_from": start,
                "valid_until": end,
            }
            regular = parse_price(price_data.get("regularPrice"))
            if regular and price and regular > price:
                offer["old_price"] = regular
            if brand := _brand(item):
                offer["brand"] = brand
            bonus = item.get("loyaltyBonus") or {}
            if bonus.get("bonusValue"):
                offer["loyalty_bonus_value"] = bonus["bonusValue"]
                offer["loyalty_bonus_type"] = bonus.get("bonusType") or "cent"
            key = (title.casefold(), subtitle.casefold(), price)
            if known := offers.get(key):
                for field in ("loyalty_bonus_value", "loyalty_bonus_type"):
                    if field in offer:
                        known.setdefault(field, offer[field])
                if not group:
                    known["category"] = category
            else:
                offers[key] = offer
    return {
        "available": bool(week.get("available", bool(offers))),
        "valid_from": start,
        "valid_until": end,
        "pages": pages,
        "offers": list(offers.values()),
    }


def release_date(weekday: Any, start: str | None) -> str | None:
    """Tag, ab dem eine Woche sichtbar wird: der letzte ``weekday`` („saturday“) vor ihrem ersten Gültigkeitstag."""
    names = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
    try:
        first, day = date.fromisoformat(start or ""), names.index(str(weekday).lower())
    except ValueError:
        return None
    return (first - timedelta(days=(first.weekday() - day - 1) % 7 + 1)).isoformat()


def week_for_day(data: dict[str, Any], today: date) -> tuple[dict[str, Any], dict[str, Any]]:
    """(aktuelle, nächste) Woche für heute.

    Ab dem ersten Gültigkeitstag wird aus „nächste“ die „aktuelle“ Woche, auch wenn REWE gerade nicht erreichbar ist.
    """
    current, following = data["current"], data["next"]
    if (
        following["offers"]
        and following["valid_from"]
        and following["valid_from"] <= today.isoformat()
        and following["valid_from"] > (current["valid_from"] or "")
    ):
        return following, parse_week(None)
    return current, following


def matches(offer: dict[str, Any], term: str) -> bool:
    """Alle Wörter des Suchbegriffs müssen in Name, Marke oder Beschreibung vorkommen."""
    text = " ".join(str(offer.get(k) or "") for k in ("product", "brand", "base_price")).casefold()
    words = term.casefold().split()
    return bool(words) and all(word in text for word in words)


def _hours_for(info: list[dict[str, Any]], day: date) -> str | None:
    weekly = None
    for row in info:
        label = str(row.get("days") or "").lower().strip()
        # Einzelne Tage („03.04.“) gehen vor
        if re.match(rf"0?{day.day}\.0?{day.month}\.", label):
            return str(row.get("hours") or "")
        for part in label.split(","):
            ends = [_DAYS.get(p.strip()[:2]) for p in re.split(r"[-–]", part)]
            if None not in ends and ends[0] <= day.weekday() <= ends[-1]:  # type: ignore[operator]
                weekly = str(row.get("hours") or "")
    return weekly


def is_open(info: list[dict[str, Any]] | None, now: datetime) -> bool | None:
    """Hat der Markt gerade geöffnet? None, wenn keine Zeiten bekannt sind."""
    if not info:
        return None
    # Auch gestern prüfen: „07:00 - 00:00“ oder Öffnung über Mitternacht
    for back in (0, 1):
        day = now.date() - timedelta(days=back)
        for h1, m1, h2, m2 in _HOURS_RE.findall(_hours_for(info, day) or ""):
            midnight = datetime.combine(day, time(), tzinfo=now.tzinfo)
            start = midnight.replace(hour=int(h1) % 24, minute=int(m1))
            end = midnight.replace(hour=int(h2) % 24, minute=int(m2))
            if end <= start:
                end += timedelta(days=1)
            if start <= now < end:
                return True
    return False
