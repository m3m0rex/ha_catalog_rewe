"""Gemeinsame Testdaten. Märkte, Orte, Produkte und Einkäufe sind frei erfunden."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import io
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID
import pytest

EBON = """\
               REWE Musterfrau oHG
                Beispielweg 1
              00000 Musterstadt
                                       EUR
HAFERDRINK 1,5%                       1,19 B
PFAND 0,25 EURO                       0,50 A *
     2 Stk x    0,25
BANANE LOSE                           1,48 B
     0,994 kg x    1,49 EUR/kg
RABATT 10%                           -0,17 B
--------------------------------------------
SUMME                       EUR       3,00
============================================
Geg. EC-Cash                EUR       3,00
12.03.2026     18:23      Bon-Nr.:4711
Markt:0001     Kasse:3    Bed.:123456
********************************************
Deine REWE Bonus-Vorteile heute
Mit diesem Einkauf hast du 0,65 EUR
REWE Bonus-Guthab
en gesammelt:
Bonus-Aktion(en)                   0,40 EUR
Bonus-Coupon(s)
5% auf Obst                        0,05 EUR
0,20EUR auf Haferdrink             0,20 EUR
Aktuelles Bonus-Guthaben: 7,55 EUR
"""


def offer(title, price, category="Obst", bonus=None, nan="1", **extra):
    """Ein Angebot, wie es die Schnittstelle liefert."""
    return {
        "cellType": "DEFAULT",
        "title": title,
        "subtitle": "je 500-g-Pckg. (1 kg = 2.00)",
        "images": ["https://img.example.org/a.png"],
        "priceData": {"price": price, "regularPrice": "Aktion"},
        "loyaltyBonus": bonus and {"bonusValue": bonus, "bonusType": "cent"},
        "detail": {"contents": [{"header": "Produktdetails", "titles": ["Hersteller: Musterhof"]}]},
        "rawValues": {"categoryTitle": category, "nan": nan},
        **extra,
    }


def week(start, end, offers, bonus=()):
    """Eine Prospektwoche."""
    return {
        "available": True,
        "fromDate": start,
        "untilDate": end,
        "handout": {"images": [{"original": f"https://img.example.org/{i}.jpg"} for i in (1, 2, 3)]},
        "categories": [
            {"id": "rewe-bonus-produkte", "title": "Bonus-Aktionen", "order": 0, "offers": list(bonus)},
            {"id": "obst", "title": "Obst & Gemüse", "order": 1, "offers": offers},
        ],
    }


@pytest.fixture
def raw_offers():
    """Zwei Wochen: 9.–14. März und 16.–21. März 2026."""
    tea = offer("Musterhof Tee", "1,69 €", "obst", 20)
    return {
        "current": week(
            "2026-03-09", "2026-03-14", [offer("Bio Butter", "1,99 €"), offer("Butter", "1,49 €"), tea], [tea]
        ),
        "next": week("2026-03-16", "2026-03-21", [offer("Äpfel", "2,22 €")]),
    }


def make_cert(days: int = 30) -> tuple[bytes, bytes]:
    """Selbst erzeugtes Zertifikat."""
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "test")])
    now = datetime.now(UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(1)
        .not_valid_before(now - timedelta(days=365))
        .not_valid_after(now + timedelta(days=days))
        .sign(key, hashes.SHA256())
    )
    return cert.public_bytes(serialization.Encoding.PEM), key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    )


def make_pdf(text: str) -> bytes:
    """eBon als PDF."""
    from reportlab.pdfgen import canvas

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.setFont("Courier", 9)
    for number, line in enumerate(text.splitlines()):
        pdf.drawString(40, 800 - number * 11, line)
    pdf.save()
    return buffer.getvalue()


@pytest.fixture(autouse=True)
def _custom(enable_custom_integrations):
    return


@pytest.fixture
def config_dir(hass, tmp_path: Path):
    """Eigener Konfigurationsordner, damit nichts im Testpaket landet."""
    hass.config.config_dir = str(tmp_path)
    return tmp_path


@pytest.fixture
def stored_cert(config_dir):
    """Gültiges Zertifikat liegt schon bereit."""
    folder = config_dir / ".storage" / "smart_offers"
    folder.mkdir(parents=True)
    cert, key = make_cert()
    (folder / "client.pem").write_bytes(cert)
    (folder / "client.key").write_bytes(key)
    return folder
