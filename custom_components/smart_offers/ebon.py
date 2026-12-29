"""REWE-eBon (PDF) lesen: Summe, gesammelter Bonus, genutzte Coupons, Guthaben (ohne Home Assistant)."""

from __future__ import annotations

from datetime import datetime
import io
import re
from typing import Any

_AMOUNT = r"-?\d{1,5},\d{2}"
_TOTAL_RE = re.compile(rf"^\s*SUMME\s+EUR\s+({_AMOUNT})\s*$", re.M)
_ITEM_RE = re.compile(rf"^\s*(\S.*?)\s+({_AMOUNT})\s+[A-Z](?:\s+\*)?\s*$")
_DATE_RE = re.compile(r"(\d{2}\.\d{2}\.\d{4})\s+(\d{2}:\d{2})(?::\d{2})?\s+Bon-Nr\.?:\s*(\d+)")
_MARKET_RE = re.compile(r"Markt:\s*(\d+)")
_LINE_RE = re.compile(rf"^(.*\S)\s+({_AMOUNT})\s*EUR$")
# Der Bon bricht mitten im Wort um („Guthab en“), daher Leerraum zwischen allen Buchstaben erlauben
_GUTHABEN = r"\s*".join("Guthaben")
_EARNED_RE = re.compile(rf"hast\s+du\s+({_AMOUNT})\s*(?:EUR|€)\s*(?:REWE\s+)?Bonus-\s*{_GUTHABEN}", re.I)
_BALANCE_RE = re.compile(rf"Aktuelles\s+Bonus-\s*{_GUTHABEN}\s*:?\s*({_AMOUNT})", re.I)


class EbonError(Exception):
    """Datei ist kein lesbarer REWE-eBon."""


def _num(value: str) -> float:
    return float(value.replace(",", "."))


def pdf_text(content: bytes) -> str:
    """Text aus dem PDF holen. Blockiert, gehört in den Executor."""
    from pypdf import PdfReader

    if not content.startswith(b"%PDF"):
        raise EbonError("Keine PDF-Datei")
    try:
        reader = PdfReader(io.BytesIO(content))
        if len(reader.pages) > 20:
            raise EbonError("Zu viele Seiten für einen eBon")
        return "\n".join(page.extract_text() for page in reader.pages)
    except EbonError:
        raise
    except Exception as err:
        raise EbonError("PDF nicht lesbar") from err


def parse(text: str) -> dict[str, Any]:
    """Text eines eBons auswerten."""
    text = text.replace("\xa0", " ")
    total, stamp = _TOTAL_RE.search(text), _DATE_RE.search(text)
    if "REWE" not in text or not total or not stamp:
        raise EbonError("Kein REWE-eBon")
    market = _MARKET_RE.search(text)
    when = datetime.strptime(f"{stamp[1]} {stamp[2]}", "%d.%m.%Y %H:%M")
    items = [{"name": m[1], "price": _num(m[2])} for m in map(_ITEM_RE.match, text[: total.start()].splitlines()) if m]

    earned, balance = _EARNED_RE.search(text), _BALANCE_RE.search(text)
    coupons: list[dict[str, Any]] = []
    actions = 0.0
    if earned:
        section = None
        for line in text[earned.end() : balance.start() if balance else None].splitlines():
            line = line.strip()
            if line.lower().startswith("bonus-coupon"):
                section = "coupons"
            elif line.lower().startswith("bonus-aktion"):
                section = "actions"
            if not (match := _LINE_RE.match(line)):
                continue
            if match[1].lower().startswith("bonus-aktion"):
                actions += _num(match[2])
            elif section == "coupons" and not match[1].lower().startswith("bonus-coupon"):
                coupons.append({"title": " ".join(match[1].split()), "value": _num(match[2])})
            elif section == "actions":
                actions += _num(match[2])
    return {
        "id": f"{market[1] if market else '0'}-{when:%Y%m%d%H%M}-{stamp[3]}",
        "date": when.isoformat(),
        "total": _num(total[1]),
        "items": items,
        "bonus_earned": _num(earned[1]) if earned else 0.0,
        "bonus_actions": round(actions, 2),
        "coupons": coupons,
        "balance": _num(balance[1]) if balance else None,
    }
