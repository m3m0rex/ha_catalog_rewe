"""Angebote, Öffnungszeiten und eBons."""

from datetime import date, datetime
import html
import json

import pytest

from custom_components.smart_offers.ebon import EbonError, parse, pdf_text
from custom_components.smart_offers.offers import is_open, matches, parse_price, parse_week, week_for_day

from .conftest import EBON, make_pdf, offer, week


@pytest.mark.parametrize(
    ("text", "value"),
    [("0,77 €", 0.77), ("1.234,56 €", 1234.56), ("1234,50 €", 1234.5), ("Knaller", None), (None, None)],
)
def test_price(text, value):
    assert parse_price(text) == value


def test_week(raw_offers):
    result = parse_week(raw_offers["current"])
    assert [o["product"] for o in result["offers"]] == ["Musterhof Tee", "Bio Butter", "Butter"]
    tea = result["offers"][0]  # steht auch unter „Bonus-Aktionen“, zählt aber nur einmal
    assert (tea["loyalty_bonus_value"], tea["loyalty_bonus_type"], tea["category"]) == (20, "cent", "Obst & Gemüse")
    assert tea["price"] == 1.69 and tea["brand"] == "Musterhof" and tea["valid_until"] == "2026-03-14"
    assert "old_price" not in tea  # „Aktion“ ist kein Preis
    assert len(result["pages"]) == 3 and result["pages"][0]["thumbnail"] == "https://img.example.org/1.jpg"


def test_old_price():
    raw = offer("Käse", "1,99 €", priceData={"price": "1,99 €", "regularPrice": "2,99 €"})
    assert parse_week(week("2026-03-09", "2026-03-14", [raw]))["offers"][0]["old_price"] == 2.99


def test_week_tolerates_gaps():
    assert parse_week(None)["offers"] == []
    odd = week(
        "2026-03-09",
        "2026-03-14",
        [
            {"title": None},
            {"title": "", "subtitle": "Nur Untertitel"},
            offer("X", "", cellType="HERO"),
            offer("Y", "1,00 €", images=["http://unsicher.example.org/a.png"], detail=None, rawValues=None),
        ],
    )
    offers = parse_week(odd)["offers"]
    assert [o["product"] for o in offers] == ["Nur Untertitel", "Y"]
    assert offers[1]["picture_link"] is None


def test_week_rolls_over(raw_offers):
    data = {k: parse_week(raw_offers[k]) for k in ("current", "next")}
    assert week_for_day(data, date(2026, 3, 15))[0]["valid_from"] == "2026-03-09"
    current, following = week_for_day(data, date(2026, 3, 16))
    assert current["valid_from"] == "2026-03-16" and following["offers"] == []


def test_matches():
    item = {"product": "Bio Butter", "brand": "Musterhof", "base_price": "je 250-g"}
    assert matches(item, "butter musterhof") and not matches(item, "butter vegan") and not matches(item, " ")


INFO = [
    {"days": "Mo - Fr", "hours": "07:00 - 00:00"},
    {"days": "Sa", "hours": "07:00 - 21:00"},
    {"days": "03.04.", "hours": "geschlossen"},
]


@pytest.mark.parametrize(
    ("now", "expected"),
    [
        (datetime(2026, 3, 12, 7, 0), True),
        (datetime(2026, 3, 12, 6, 59), False),
        (datetime(2026, 3, 12, 23, 59), True),
        (datetime(2026, 3, 13, 0, 0), False),
        (datetime(2026, 3, 14, 21, 0), False),
        (datetime(2026, 3, 15, 12, 0), False),  # Sonntag
        (datetime(2026, 4, 3, 12, 0), False),  # Feiertag am Freitag
    ],
)
def test_open(now, expected):
    assert is_open(INFO, now) is expected


def test_open_unknown():
    assert is_open([], datetime(2026, 3, 12)) is None


@pytest.mark.parametrize("through_pdf", [False, True])
def test_ebon(through_pdf):
    result = parse(pdf_text(make_pdf(EBON)) if through_pdf else EBON)
    assert result["id"] == "0001-202603121823-4711"
    assert (result["total"], result["bonus_earned"], result["bonus_actions"], result["balance"]) == (
        3.0,
        0.65,
        0.4,
        7.55,
    )
    assert result["coupons"] == [
        {"title": "5% auf Obst", "value": 0.05},
        {"title": "0,20EUR auf Haferdrink", "value": 0.2},
    ]
    assert [i["name"] for i in result["items"]] == ["HAFERDRINK 1,5%", "PFAND 0,25 EURO", "BANANE LOSE", "RABATT 10%"]


def test_ebon_without_bonus():
    result = parse(EBON[: EBON.index("****")])
    assert result["bonus_earned"] == 0 and result["balance"] is None and result["coupons"] == []


def test_not_an_ebon():
    with pytest.raises(EbonError):
        parse("Irgendein Text")
    with pytest.raises(EbonError):
        pdf_text(b"kein PDF")
    with pytest.raises(EbonError):
        pdf_text(b"%PDF-1.7 kaputt")


ALDI_TREE = {
    "data": {
        "categories": [
            {
                "categoryKey": "100",
                "name": "Wochenangebote",
                "categories": [{"categoryKey": "101", "name": "Frischeprodukte im Angebot"}],
            }
        ]
    }
}
ALDI_APPLE = {
    "sku": "1",
    "name": "Äpfel ALDIamo, lose",
    "brandName": None,
    "urlSlugText": "aepfel-lose",
    "sellingSize": None,
    "price": {"amount": 199, "comparisonDisplay": None, "wasPriceDisplay": None},
    "categories": [{"name": "Wochenangebote"}, {"name": "Frischeprodukte im Angebot"}],
    "assets": [{"url": "https://dm.aldi.cx/is/image/scaleWidth/{width}/abc/{slug}"}],
}
ALDI_KINDER = {
    "sku": "2",
    "name": "Bueno 6+2  172 g",
    "brandName": "KINDER",
    "urlSlugText": "kinder-bueno",
    "sellingSize": "172 g",
    "price": {"amount": 199, "comparisonDisplay": "11,57 €/1 kg", "wasPriceDisplay": "3,29 €"},
    "categories": [{"name": "Süßigkeiten & salzige Snacks"}, {"name": "Schokolade"}],
    "assets": [{"url": "https://dm.aldi.cx/is/image/scaleWidth/{width}/def/{slug}"}],
}


def test_aldi_category_key():
    from custom_components.smart_offers.providers.aldi import offers_category_key

    assert offers_category_key(ALDI_TREE) == "100"
    assert offers_category_key({"data": {"categories": []}}) is None


def test_aldi_offer():
    from custom_components.smart_offers.providers.aldi import aldi_offer

    apple = aldi_offer(ALDI_APPLE)
    assert apple["product"] == "Äpfel ALDIamo, lose" and apple["price"] == 1.99
    assert apple["picture_link"] == "https://dm.aldi.cx/is/image/scaleWidth/500/abc/aepfel-lose"
    assert "old_price" not in apple and "brand" not in apple

    kinder = aldi_offer(ALDI_KINDER)
    assert kinder["product"] == "Bueno 6+2 172 g"  # Mehrfach-Leerzeichen zusammengefasst
    assert kinder["price"] == 1.99 and kinder["old_price"] == 3.29
    assert kinder["base_price"] == "11,57 €/1 kg" and kinder["brand"] == "KINDER"
    assert kinder["category"] == "Schokolade"  # nicht die „…angebote“-Sammelgruppe

    assert aldi_offer({"name": "", "price": {"amount": 100}}) is None
    assert aldi_offer({"name": "X", "price": {}}) is None


LIDL_OVERVIEW = {
    "categories": [
        {"name": "Lidl-Reisen", "subcategories": []},
        {
            "name": "Filial-Angebote",
            "subcategories": [
                {
                    "flyers": [
                        {
                            "title": "09.03.2026 – 14.03.2026",
                            "offerStartDate": "2026-03-09",
                            "offerEndDate": "2026-03-14",
                            "flyerJson": "https://endpoints.leaflets.schwarz/v4/flyer?flyer_identifier=cur&client=lidl",
                        },
                        {
                            "title": "Tausche Punkte",
                            "offerStartDate": "2026-01-01",
                            "offerEndDate": "2050-01-01",
                            "flyerJson": "x",
                        },
                    ]
                }
            ],
        },
    ]
}
LIDL_PRODUCT = {
    "productId": "1",
    "title": "ESMARA®  Nicki-Hausanzug",
    "brand": "ESMARA®",
    "price": "9.99",
    "image": "https://www.lidl.de/assets/x.png",
    "categoryPrimary": "Kategorien/Mode/Damenmode/Homewear/Hausanzüge",
}


def test_lidl_weekly_flyers():
    from custom_components.smart_offers.providers.lidl import weekly_flyers

    flyers = weekly_flyers(LIDL_OVERVIEW)
    assert len(flyers) == 1  # „Tausche Punkte“ ist kein Wochenprospekt
    assert flyers[0] == {
        "url": "https://endpoints.leaflets.schwarz/v4/flyer?flyer_identifier=cur&client=lidl",
        "start": "2026-03-09",
        "end": "2026-03-14",
    }


def test_lidl_offer():
    from custom_components.smart_offers.providers.lidl import lidl_offer

    offer = lidl_offer(LIDL_PRODUCT, "2026-03-09", "2026-03-14")
    assert offer["product"] == "ESMARA® Nicki-Hausanzug" and offer["price"] == 9.99
    assert offer["category"] == "Hausanzüge" and offer["brand"] == "ESMARA®"
    assert offer["picture_link"] == "https://www.lidl.de/assets/x.png"
    assert offer["valid_from"] == "2026-03-09" and offer["valid_until"] == "2026-03-14"
    assert lidl_offer({"title": "X", "price": None}, "a", "b") is None


PENNY_TILE = {
    "title": "Käse Mini*",
    "quantity": "je 200 g",
    "price": "3.33",
    "listPrice": "4.79",
    "benefitPrice": "2.99²",
    "basePrice": "(1 kg = 16.65)",
    "imageRendition": {"tileMd": "https://cdn.penny.de/a.png"},
}


@pytest.mark.parametrize(
    ("raw", "value"),
    [("0.89", (0.89, False)), ("2.99²", (2.99, True)), ("25% Rabatt", (None, False)), (None, (None, False))],
)
def test_penny_price(raw, value):
    from custom_components.smart_offers.providers.penny import penny_price

    assert penny_price(raw) == value


def test_penny_offer():
    from custom_components.smart_offers.providers.penny import penny_offer

    offer = penny_offer(PENNY_TILE, "2026-03-09", "2026-03-14", "Kühlregal")
    assert offer == {
        "product": "Käse Mini",
        "price": 3.33,
        "base_price": "je 200 g (1 kg = 16.65)",
        "category": "Kühlregal",
        "picture_link": "https://cdn.penny.de/a.png",
        "valid_from": "2026-03-09",
        "valid_until": "2026-03-14",
        "old_price": 4.79,
        "loyalty_price": 2.99,
        "loyalty_name": "App",
        "loyalty_bonus_value": 34,
        "loyalty_bonus_type": "cent",
    }


def test_penny_app_only():
    """Steht der App-Preis im Preisfeld, bleibt der Regalpreis der Preis."""
    from custom_components.smart_offers.providers.penny import penny_offer

    tile = {"title": "Joghurt", "quantity": "je 250 g", "price": "0.45²", "basePrice": "0.59 (1 kg = 2.36)"}
    offer = penny_offer({**tile, "crossOutPrice": "0.59"}, "a", "b", "c")
    assert (offer["price"], offer["loyalty_price"]) == (0.59, 0.45)
    assert offer["base_price"] == "je 250 g (1 kg = 2.36)"
    alone = penny_offer(tile, "a", "b", "c")
    assert alone["price"] == 0.45 and "nur mit PENNY App" in alone["base_price"]


def test_penny_skips_tiles_without_price():
    from custom_components.smart_offers.providers.penny import penny_offer

    assert penny_offer({"title": "Pflege", "price": "20% Rabatt"}, "a", "b", "c") is None
    assert penny_offer({"uuid": "werbung"}, "a", "b", "c") is None


def test_kaufland_offer():
    from custom_components.smart_offers.providers.kaufland import kaufland_offer

    base = {"title": "MARKE", "subtitle": "Kräuter-Butter ", "unit": "je 100 g", "salesFrom": "a", "salesTo": "b"}
    offer = kaufland_offer(
        {
            **base,
            "formattedPrice": "1.29",
            "formattedOldPrice": "UVP 2.19",
            "formattedBasePrice": "(1 kg = 12.90)",
            "loyaltyFormattedPrice": "0.99*",
            "listImage": "https://k.example/x",
            "listImageRenditions": {"322": "gross"},
        },
        "Kühlung",
    )
    assert offer["product"] == "MARKE Kräuter-Butter" and offer["brand"] == "MARKE"
    assert (offer["price"], offer["old_price"], offer["loyalty_price"]) == (1.29, 2.19, 0.99)
    assert offer["loyalty_name"] == "Card" and offer["loyalty_bonus_value"] == 30
    assert offer["base_price"] == "je 100 g (1 kg = 12.90)"
    assert offer["picture_link"] == "https://k.example/x?gross"
    # Nur mit Karte reduziert: price ist 0, der Regalpreis steht beim Kartenpreis
    card = kaufland_offer(
        {**base, "price": 0, "loyaltyFormattedPrice": "0.99*", "loyaltyFormattedOldPrice": "1.29"}, "c"
    )
    assert (card["price"], card["loyalty_price"]) == (1.29, 0.99)
    assert kaufland_offer(base, "c") is None


def test_kaufland_stores_and_hours():
    from custom_components.smart_offers.providers.kaufland import find_stores, kaufland_hours

    stores = [
        {"n": "DE1", "cn": "Kaufland Wuppertal", "pc": "42285", "sn": "Weg 1", "t": "Wuppertal"},
        {"n": "DE2", "cn": "Kaufland Ahaus", "pc": "48683", "sn": "Allee 2", "t": "Ahaus"},
    ]
    assert [s["n"] for s in find_stores(stores, "42103")] == ["DE1"]  # nächstgelegener PLZ-Bereich
    assert [s["n"] for s in find_stores(stores, "ahaus allee")] == ["DE2"]
    assert find_stores(stores, "99999") == [] == find_stores(stores, "Nirgendwo")

    hours = kaufland_hours({"wod": ["Thursday|07:00|22:00", "Sunday|00:00|00:00"], "sod": ["2026-12-31|07:00|18:00"]})
    assert is_open(hours, datetime(2026, 12, 17, 20, 0)) is True
    assert is_open(hours, datetime(2026, 12, 31, 20, 0)) is False  # Silvester schließt früher
    assert is_open(hours, datetime(2026, 12, 20, 12, 0)) is False


def test_kaufland_page_without_data():
    from custom_components.smart_offers.api import CatalogError
    from custom_components.smart_offers.providers.kaufland import kaufland_categories

    with pytest.raises(CatalogError):
        kaufland_categories("<html>Wartung</html>")


def edeka_article(uid, event, prices, note="versch. Sorten, 400g"):
    data = html.escape(json.dumps(["show_promotion", event]))
    return (
        f'<article class="x" data-tracking-event="{data}"><a href="#angebot-{uid}">A</a><span>{prices}</span>'
        f'<p class="y">{note}</p><img src="https://cdn.example/{uid}.tif?a=1&amp;b=2"></article>'
        f'<dialog id="dialog-angebot-{uid}" x="y"><span>Grundpreis ohne App: 1kg = € 8,98 </span></dialog>'
    )


def test_edeka_week():
    from custom_components.smart_offers.api import CatalogError
    from custom_components.smart_offers.providers.edeka import edeka_week

    until = {"promotion_item_expiration_date": "2026-03-14T00:00:00Z"}
    page = (
        edeka_article(
            "a1",
            {"promotion_item_name": "Raclette", "promotion_item_brand": "Marke ", "promotion_item_category": "Käse"},
            "App Preis von 3.29€</span> <span>Rabattierter Preis von 3.59€ (Insgesamt -40% Rabatt)",
        )
        + edeka_article("a2", {"promotion_item_name": "Tee", **until}, "Festpreis von 1.99€")
        + edeka_article("a3", {"promotion_item_name": "Nur App"}, "App Preis von 0.99€")
        + "<article>Rezept</article>"
        + "<p>Gültig vom\n <time>09.03.2026</time> bis zum <time>14.03.2026</time></p>"
    )
    week = edeka_week(page)
    assert (week["valid_from"], week["valid_until"]) == ("2026-03-09", "2026-03-14")
    raclette, tee, app = week["offers"]
    assert raclette["product"] == "Marke Raclette" and raclette["category"] == "Käse"
    assert (raclette["price"], raclette["loyalty_price"], raclette["loyalty_bonus_value"]) == (3.59, 3.29, 30)
    assert raclette["base_price"] == "versch. Sorten, 400g (1kg = € 8,98)"
    assert raclette["picture_link"] == "https://cdn.example/a1.tif?a=1&b=2"
    assert tee["price"] == 1.99 and "loyalty_price" not in tee and tee["category"] == "Sonstiges"
    assert app["price"] == 0.99 and "nur mit EDEKA App" in app["base_price"]
    with pytest.raises(CatalogError):
        edeka_week("<html>Wartung</html>")


def test_edeka_hours():
    from custom_components.smart_offers.providers.edeka import edeka_hours

    data = {
        "openingHoursSpecification": [{"dayOfWeek": "Friday", "opens": "07:00", "closes": "21:00"}],
        "specialOpeningHoursSpecification": [{"validFrom": "2027-01-01", "validThrough": "2027-01-01"}],
    }
    hours = edeka_hours(f'<script type="application/ld+json">{json.dumps(data)}</script>')
    assert is_open(hours, datetime(2026, 12, 18, 12, 0)) is True
    assert is_open(hours, datetime(2027, 1, 1, 12, 0)) is False  # Neujahr ist ein Freitag
    assert is_open(hours, datetime(2026, 12, 20, 12, 0)) is False
    assert edeka_hours("") == []


def norma_box(title, price, *, old="", alt="", ground=("1 kg = 5,93 ohne App", "1 kg = 4,33 mit App")):
    lines = "".join(f'<li class="produktBox-txt-price">{g}</li>' for g in ground)
    return (
        f'<a href="x"><div class="produktBox bfsg"><img src="/ext/a.png" alt="{alt}">'
        f'<strong class="supplier">Marke</strong><h3 class="produktBox-txt-headline">{title}</h3>'
        f'<ul><li class="produktBox-txt-inh">je 150 g</li>{lines}</ul>'
        f'<ul><li class="produktBox-cont-wrapper-uvp">{old}</li><li class="produktBox-cont-wrapper-price">'
        f'<span aria-label="{price} Euro">x</span></li></ul></div></a>'
    )


def test_norma():
    from custom_components.smart_offers.providers.norma import norma_days, norma_offers, norma_price

    assert [norma_price(v) for v in ("1,19", "–,89", "5,–", "z.B. 9 g")] == [1.19, 0.89, 5.0, None]
    link = '<a href="/de/angebote/ab-mittwoch,-30.12.26/">'
    assert norma_days(link + link) == {"/de/angebote/ab-mittwoch,-30.12.26/": date(2026, 12, 30)}

    coupon = "Nur gültig vom 27.12. bis 03.01.2027 und nur mit der NORMA Pluss App 45% billiger: –,65"
    page = (
        '<div data-topic="Coupons &amp; mehr">'
        + norma_box("Gummi", "0,89", old="statt 1,19", alt=coupon)
        + norma_box("Pommes", "1,59", old="Ständig im Sortiment")
        + '<div class="produktBox banner"><img src="/b.png"></div><div data-topic="Mode">'
        + norma_box("Socken", "5,00", old="UVP = 9,–", ground=())
    )
    gummi, socks = norma_offers(page, date(2026, 12, 30))  # Dauersortiment und Banner fehlen
    assert gummi == {
        "product": "Marke Gummi",
        "price": 0.89,
        "base_price": "je 150 g (1 kg = 5,93)",
        "category": "Coupons & mehr",
        "picture_link": "https://www.norma-online.de/ext/a.png",
        "valid_from": "2026-12-30",
        "valid_until": "2027-01-02",
        "brand": "Marke",
        "old_price": 1.19,
        "loyalty_price": 0.65,
        "loyalty_name": "App",
        "loyalty_bonus_value": 24,
        "loyalty_bonus_type": "cent",
    }
    assert socks["category"] == "Mode" and socks["old_price"] == 9.0 and socks["base_price"] == "je 150 g"


def test_dennree_offer():
    from custom_components.smart_offers.providers.dennree import dennree_offer

    item = {"title": "***Saft", "brand": "Bio", "validfrom": "2026-12-16", "validto": "2027-01-05", "deposit": "+ 0,15"}
    both = {**item, "price": "1,99", "priceb": "2,29", "priceApp": "1,69", "pricec": "1 l = 1,99", "subtitle": "1 l"}
    offer = dennree_offer(both, date(2026, 12, 29))
    assert offer["product"] == "Bio Saft" and offer["base_price"] == "1 l (1 l = 1,99) zzgl. 0,15 € Pfand"
    assert (offer["price"], offer["old_price"], offer["loyalty_price"]) == (1.99, 2.29, 1.69)
    # Coupon abgelaufen, Angebot läuft weiter
    assert "loyalty_price" not in dennree_offer({**both, "appValidto": "2026-12-22"}, date(2026, 12, 29))
    app = dennree_offer({**item, "price": "", "priceb": "3,59", "priceApp": "2,99"}, date(2026, 12, 29))
    assert (app["price"], app["loyalty_price"]) == (3.59, 2.99) and "old_price" not in app
    assert dennree_offer({**item, "price": ""}, date(2026, 12, 29)) is None  # „20 % Rabatt auf …“


def test_aldi_nord_week_span():
    """Ein Dauerartikel aus dem Vorjahr darf die Woche nicht verschieben."""
    from custom_components.smart_offers.providers.aldi_nord import week_span

    starts = ["2026-01-07", "2027-01-04", "2027-01-04", "2027-01-06"]
    assert week_span([{"valid_from": s} for s in starts]) == ("2027-01-04", "2027-01-09")
    assert week_span([]) == (None, None)


def test_release_date():
    """REWE: „saturday“ meint den Samstag vor der nächsten Woche."""
    from custom_components.smart_offers.offers import release_date

    assert release_date("saturday", "2027-01-04") == "2027-01-02"
    assert release_date("monday", "2027-01-04") == "2026-12-28"
    assert release_date(None, "2027-01-04") is None
    assert release_date("saturday", None) is None
