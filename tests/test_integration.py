"""Einrichtung, Sensoren, Fehlerfälle und Karte in Home Assistant."""

from contextlib import contextmanager
from datetime import timedelta
import html
from http import HTTPStatus
import json
from pathlib import Path
from unittest.mock import patch
from uuid import UUID

from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_offers.api import BASE_URL
from custom_components.smart_offers.const import DOMAIN
from custom_components.smart_offers.diagnostics import async_get_config_entry_diagnostics

from .conftest import EBON, make_cert, make_pdf

# Home Assistant vergibt Kennungen in diesem Format für hochgeladene Dateien
CERT, KEY, OTHER_KEY, OLD_CERT = (str(UUID(int=n)) for n in range(1, 5))

MARKET = {
    "wwIdent": "0001",
    "name": "REWE Markt",
    "street": "Beispielweg 1",
    "zipCode": "00000",
    "city": "Musterstadt",
    "openingInfo": [{"days": "Mo - Sa", "hours": "07:00 - 21:00"}],
}


def mock_api(aioclient_mock, raw, status=200):
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{BASE_URL}/stationary-offers/0001", json={"data": {"offers": raw}}, status=status)
    aioclient_mock.get(f"{BASE_URL}/stationary-markets/0001", json={"data": {"market": MARKET}}, status=status)
    aioclient_mock.get(
        f"{BASE_URL}/stationary-markets", json={"data": {"marketSearch": {"markets": [MARKET]}}}, status=status
    )
    aioclient_mock.get(
        f"{BASE_URL}/products/recalls",
        json={
            "data": {
                "productRecalls": {
                    "products": [
                        {"subjectProduct": "Musterkeks", "subjectReason": "Test", "url": "https://example.org"}
                    ]
                }
            }
        },
        status=status,
    )


async def setup_entry(hass, kind="market", **options):
    data = {"type": kind} | ({"market_id": "0001"} if kind == "market" else {})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="REWE Markt Beispielweg 1" if kind == "market" else "REWE Bonus",
        unique_id="0001" if kind == "market" else "bonus",
        data=data,
        options=options,
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def state(hass, unique_id, domain="sensor"):
    entity_id = er.async_get(hass).async_get_entity_id(domain, DOMAIN, unique_id)
    assert entity_id, unique_id
    return hass.states.get(entity_id)


@pytest.fixture
async def march(hass, freezer):
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to("2026-03-12 11:00:00+00:00")
    return freezer


@pytest.fixture
def uploads(tmp_path):
    """Hochgeladene Dateien: Kennung → Inhalt."""
    files: dict[str, bytes] = {}

    @contextmanager
    def fake(_hass, file_id):
        path = tmp_path / file_id
        path.write_bytes(files[file_id])
        yield path

    with patch("custom_components.smart_offers.config_flow.process_uploaded_file", fake):
        yield files


async def test_market_flow(hass, config_dir, aioclient_mock, raw_offers, uploads):
    mock_api(aioclient_mock, raw_offers)
    flow = hass.config_entries.flow
    result = await flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.MENU
    result = await flow.async_configure(result["flow_id"], {"next_step_id": "rewe"})
    assert result["step_id"] == "certificate"

    cert, key = make_cert()
    uploads |= {CERT: cert, KEY: key, OTHER_KEY: make_cert()[1], OLD_CERT: make_cert(-1)[0]}
    result = await flow.async_configure(result["flow_id"], {"certificate": CERT, "key": OTHER_KEY})
    assert result["errors"] == {"base": "invalid_certificate"}
    result = await flow.async_configure(result["flow_id"], {"certificate": OLD_CERT, "key": KEY})
    assert result["errors"] == {"base": "invalid_certificate"}
    assert not list((config_dir / ".storage" / DOMAIN).iterdir())
    result = await flow.async_configure(result["flow_id"], {"certificate": CERT, "key": KEY})
    assert result["step_id"] == "search"
    assert (config_dir / ".storage" / DOMAIN / "client.key").stat().st_mode & 0o077 == 0

    mock_api(aioclient_mock, raw_offers, status=403)
    result = await flow.async_configure(result["flow_id"], {"query": "00000"})
    assert result["errors"] == {"base": "access_denied"}
    mock_api(aioclient_mock, raw_offers)
    result = await flow.async_configure(result["flow_id"], {"query": "00000"})
    assert result["step_id"] == "select"
    result = await flow.async_configure(result["flow_id"], {"market_id": "0001"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "REWE Markt Beispielweg 1"
    await hass.async_block_till_done()


async def test_market_entities(hass, march, stored_cert, aioclient_mock, raw_offers):
    mock_api(aioclient_mock, raw_offers)
    entry = await setup_entry(hass, watch=["Butter", "Äpfel"])
    assert entry.state is ConfigEntryState.LOADED
    offers = state(hass, "0001_offers")
    assert offers.state == "3" and offers.attributes["discounts"][0]["product"] == "Musterhof Tee"
    assert "rewe" in offers.entity_id  # daran erkennt SmartDiscounts den Markt
    assert state(hass, "0001_bonus_offers").state == "1"
    assert state(hass, "0001_offers_preview").state == "1"
    assert "preview" in state(hass, "0001_offers_preview").entity_id
    assert state(hass, "0001_watch_butter").state == "1.49"
    apples = state(hass, "0001_watch_apfel")
    assert apples.state == "unknown" and apples.attributes["on_offer_next_week"]
    assert state(hass, "0001_open", "binary_sensor").state == "on"
    assert state(hass, "0001_recalls").attributes["recalls"][0]["product"] == "Musterkeks"
    assert len(state(hass, "0001_leaflet", "image").attributes["pages"]) == 3

    diagnostics = json.dumps(await async_get_config_entry_diagnostics(hass, entry))
    assert "Beispielweg" not in diagnostics and "0001" not in diagnostics

    hass.config_entries.async_update_entry(entry, options={"watch": ["Butter"]})
    await hass.config_entries.async_reload(entry.entry_id)
    assert er.async_get(hass).async_get_entity_id("sensor", DOMAIN, "0001_watch_apfel") is None

    await hass.config_entries.async_remove(entry.entry_id)
    assert not (stored_cert / "client.key").exists()


async def test_denied_keeps_cache_and_backs_off(hass, march, stored_cert, aioclient_mock, raw_offers):
    mock_api(aioclient_mock, raw_offers)
    entry = await setup_entry(hass)
    coordinator = entry.runtime_data

    mock_api(aioclient_mock, raw_offers, status=403)
    march.tick(timedelta(hours=2))
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert state(hass, "0001_offers").state == "3"  # gespeicherter Prospekt gilt noch
    assert ir.async_get(hass).async_get_issue(DOMAIN, "access_denied_0001")
    assert aioclient_mock.call_count == 1

    march.tick(timedelta(hours=5))
    await coordinator.async_refresh()
    assert aioclient_mock.call_count == 1  # innerhalb der Pause keine weitere Anfrage

    march.move_to("2026-03-23 11:00:00+00:00")
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert state(hass, "0001_offers").state == "unavailable"  # auch die nächste Woche ist vorbei

    mock_api(aioclient_mock, raw_offers)
    march.tick(timedelta(hours=49))
    await coordinator.async_refresh()
    assert ir.async_get(hass).async_get_issue(DOMAIN, "access_denied_0001") is None


async def test_missing_certificate_starts_reauth(hass, config_dir, aioclient_mock, raw_offers, uploads):
    mock_api(aioclient_mock, raw_offers)
    entry = await setup_entry(hass)
    assert entry.state is ConfigEntryState.SETUP_ERROR
    (flow,) = hass.config_entries.flow.async_progress()
    uploads[CERT], uploads[KEY] = make_cert()
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"certificate": CERT, "key": KEY})
    assert result["reason"] == "reauth_successful"
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED


async def test_bonus_folder(hass, march, config_dir):
    folder = config_dir / "smart_offers" / "ebons"
    folder.mkdir(parents=True)
    (folder / "bon.pdf").write_bytes(make_pdf(EBON))
    (folder / "kaputt.pdf").write_bytes(b"nichts")
    entry = await setup_entry(hass, "bonus")
    assert state(hass, "bonus_balance").state == "7.55"
    assert state(hass, "bonus_last_receipt").attributes["bonus_earned"] == 0.65
    month = state(hass, "bonus_earned_month")
    assert month.state == "0.65" and month.attributes["coupons_used"] == 2

    await entry.runtime_data.async_delete(None)  # gelöschte Einkäufe kommen aus dem Ordner nicht zurück
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert state(hass, "bonus_last_receipt").state == "unknown"

    (folder / "bon.pdf").unlink()  # ausgewertete Einkäufe bleiben erhalten
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert state(hass, "bonus_balance").state == "7.55"


async def test_folder_option_stays_inside_config(hass, config_dir):
    entry = await setup_entry(hass, "bonus")
    for bad in ("/etc", "../x", ".storage"):
        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(result["flow_id"], {"folder": bad})
        assert result["errors"] == {"folder": "invalid_folder"}, bad
        hass.config_entries.options.async_abort(result["flow_id"])


async def test_card_api(
    hass, march, stored_cert, aioclient_mock, raw_offers, hass_client, hass_ws_client, hass_admin_user
):
    mock_api(aioclient_mock, raw_offers)
    await setup_entry(hass)
    bonus = await setup_entry(hass, "bonus")
    client = await hass_client()
    url = "/api/smart_offers/ebon"
    assert (await client.post(url, data=b"nichts")).status == HTTPStatus.UNPROCESSABLE_ENTITY
    assert (await client.post(url, data=b"x" * (5 * 1024 * 1024 + 1))).status == HTTPStatus.REQUEST_ENTITY_TOO_LARGE
    for _ in range(2):  # doppelt hochgeladen zählt einmal
        assert (await client.post(url, data=make_pdf(EBON))).status == HTTPStatus.OK

    ws = await hass_ws_client(hass)
    await ws.send_json_auto_id({"type": "smart_offers/catalog"})
    result = (await ws.receive_json())["result"]
    assert len(result["markets"][0]["weeks"][0]["offers"]) == 3
    assert result["markets"][0]["store"] == "REWE"
    assert result["bonus"]["balance"] == 7.55 and len(result["bonus"]["receipts"]) == 1

    # Löschen: Guthaben bleibt, auch nach einem Neustart
    receipt_id = result["bonus"]["receipts"][0]["id"]
    for target in (receipt_id, None):
        await client.post(url, data=make_pdf(EBON))
        await ws.send_json_auto_id({"type": "smart_offers/receipts/delete", "receipt_id": target})
        assert (await ws.receive_json())["success"]
        await hass.async_block_till_done()
        assert state(hass, "bonus_balance").state == "7.55"
        assert state(hass, "bonus_earned_month").state == "0"
    await hass.config_entries.async_reload(bonus.entry_id)
    await hass.async_block_till_done()
    assert state(hass, "bonus_balance").state == "7.55"
    assert state(hass, "bonus_last_receipt").state == "unknown"

    hass_admin_user.groups = []  # ohne Admin-Rechte keine Einkäufe
    await ws.send_json_auto_id({"type": "smart_offers/receipts/delete", "receipt_id": None})
    assert (await ws.receive_json())["error"]["code"] == "unauthorized"
    await ws.send_json_auto_id({"type": "smart_offers/catalog"})
    assert (await ws.receive_json())["result"]["bonus"] is None
    assert (await client.post(url, data=make_pdf(EBON))).status == HTTPStatus.FORBIDDEN

    assert any("smart-offers-card.js" in url for url in hass.data["frontend_extra_module_url"].urls)
    assert (await client.get("/smart_offers_static/smart-offers-card.js")).status == HTTPStatus.OK


ALDI_BASE = "https://asl.api.aldi-sued.de/commerce"
ALDI_TREE = {"data": {"categories": [{"categoryKey": "100", "name": "Wochenangebote"}]}}
ALDI_PRODUCTS = {
    "meta": {},
    "data": [
        {
            "sku": "1",
            "name": "Bio Butter",
            "brandName": "ALDIamo",
            "urlSlugText": "bio-butter",
            "sellingSize": "250 g",
            "price": {"amount": 149, "comparisonDisplay": "5,96 €/1 kg", "wasPriceDisplay": "1,99 €"},
            "categories": [{"name": "Wochenangebote"}, {"name": "Kühlung"}],
            "assets": [{"url": "https://dm.aldi.cx/is/image/scaleWidth/{width}/x/{slug}"}],
        },
        {
            "sku": "2",
            "name": "Bananen",
            "brandName": None,
            "urlSlugText": "bananen",
            "sellingSize": None,
            "price": {"amount": 139, "comparisonDisplay": "1,39 €/1 kg", "wasPriceDisplay": None},
            "categories": [{"name": "Wochenangebote"}, {"name": "Obst & Gemüse"}],
            "assets": [],
        },
    ],
}


def mock_aldi(aioclient_mock):
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{ALDI_BASE}/v2/product-category-tree", json=ALDI_TREE)
    aioclient_mock.get(f"{ALDI_BASE}/v3/product-search", json=ALDI_PRODUCTS)
    leaflets = "https://prospekt.aldi-sued.de"
    links = "".join(f'<a href="{leaflets}/{slug}">' for slug in ("aldi-reisemagazin", "kw11-26-op-mp", "kw12-26-op"))
    aioclient_mock.get("https://www.aldi-sued.de/prospekte", text=links)
    spreads = [{"pages": [{"images": {"at1600": "/1/a-at1600.jpg", "at200": "/1/a-at200.jpg"}}, {"images": {}}]}]
    aioclient_mock.get(f"{leaflets}/kw11-26-op-mp/spreads.json", json=spreads)
    aioclient_mock.get(f"{leaflets}/kw12-26-op/spreads.json", status=500)


async def test_aldi_sued(hass, march, aioclient_mock):
    mock_aldi(aioclient_mock)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="ALDI SÜD",
        unique_id="aldi_sued",
        data={"type": "market", "provider": "aldi_sued", "service_point": "B384"},
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED

    offers = state(hass, "aldi_sued_offers")
    assert offers.state == "2"
    butter = offers.attributes["discounts"][0]
    assert butter["product"] == "Bio Butter" and butter["price"] == 1.49 and butter["old_price"] == 1.99
    assert butter["base_price"] == "5,96 €/1 kg" and butter["category"] == "Kühlung"
    assert butter["picture_link"] == "https://dm.aldi.cx/is/image/scaleWidth/500/x/bio-butter"
    assert offers.attributes["discounts"][1]["picture_link"] is None  # kein Bild
    assert offers.attributes["valid_until"] == "2026-03-14"  # Mo–Sa der laufenden Woche

    leaflet = state(hass, "aldi_sued_leaflet", "image")
    assert leaflet.attributes["pages"] == ["https://view.publitas.com/1/a-at1600.jpg"]
    assert state(hass, "aldi_sued_leaflet_preview", "image").state == "unavailable"
    # ALDI hat keine Öffnungszeiten, keine Rückrufe, keine Bonus-Angebote
    registry = er.async_get(hass)
    for domain, key in (
        ("sensor", "aldi_sued_bonus_offers"),
        ("sensor", "aldi_sued_recalls"),
        ("binary_sensor", "aldi_sued_open"),
    ):
        assert registry.async_get_entity_id(domain, DOMAIN, key) is None, key


async def test_refresh_button(hass, march, stored_cert, aioclient_mock, raw_offers):
    mock_api(aioclient_mock, raw_offers)
    await setup_entry(hass)
    button = er.async_get(hass).async_get_entity_id("button", DOMAIN, "0001_refresh")
    assert button
    before = aioclient_mock.call_count
    await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    await hass.async_block_till_done()
    assert aioclient_mock.call_count > before  # hat einen neuen Abruf ausgelöst


LIDL_OVERVIEW = {
    "categories": [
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
                            "title": "16.03.2026 – 21.03.2026",
                            "offerStartDate": "2026-03-16",
                            "offerEndDate": "2026-03-21",
                            "flyerJson": "https://endpoints.leaflets.schwarz/v4/flyer?flyer_identifier=next&client=lidl",
                        },
                    ]
                }
            ],
        }
    ]
}
LIDL_FLYER_CUR = {
    "flyer": {
        "pages": [{"image": "https://l.example/1.jpg", "thumbnail": "https://l.example/1s.jpg"}, {"image": None}],
        "products": {
            "1": {
                "productId": "1",
                "title": "Bio Bananen",
                "brand": None,
                "price": "1.49",
                "image": "https://www.lidl.de/assets/b.png",
                "categoryPrimary": "Kategorien/Obst/Bananen",
            },
            "2": {
                "productId": "2",
                "title": "Kaffee &amp; Co",
                "brand": "Bellarom",
                "price": "4.99",
                "image": "http://unsicher/x.png",
                "categoryPrimary": "Getränke/Kaffee",
            },
        },
    }
}
LIDL_FLYER_NEXT = {
    "flyer": {
        "products": {
            "9": {
                "productId": "9",
                "title": "Winterjacke",
                "brand": None,
                "price": "19.99",
                "image": None,
                "categoryPrimary": "Mode/Jacken",
            },
        }
    }
}


def mock_lidl(aioclient_mock):
    aioclient_mock.clear_requests()
    base = "https://endpoints.leaflets.schwarz/v4"
    aioclient_mock.get(f"{base}/overview", json=LIDL_OVERVIEW)
    aioclient_mock.get(f"{base}/flyer", json=LIDL_FLYER_CUR)


async def test_lidl(hass, march, aioclient_mock):
    # beide Flyer-URLs liefern je eigene Produkte
    aioclient_mock.clear_requests()
    base = "https://endpoints.leaflets.schwarz/v4"
    aioclient_mock.get(f"{base}/overview", json=LIDL_OVERVIEW)
    aioclient_mock.get(f"{base}/flyer?flyer_identifier=cur&client=lidl", json=LIDL_FLYER_CUR)
    aioclient_mock.get(f"{base}/flyer?flyer_identifier=next&client=lidl", json=LIDL_FLYER_NEXT)
    entry = MockConfigEntry(domain=DOMAIN, title="Lidl", unique_id="lidl", data={"type": "market", "provider": "lidl"})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED

    offers = state(hass, "lidl_offers")
    assert offers.state == "2"
    banana = offers.attributes["discounts"][0]
    assert banana["product"] == "Bio Bananen" and banana["price"] == 1.49 and banana["category"] == "Bananen"
    assert offers.attributes["discounts"][1]["product"] == "Kaffee & Co"  # HTML entschärft
    assert offers.attributes["discounts"][1]["picture_link"] is None  # unsicheres http verworfen
    assert offers.attributes["valid_until"] == "2026-03-14"
    assert state(hass, "lidl_offers_preview").state == "1"  # nächste Woche
    assert state(hass, "lidl_leaflet", "image").attributes["pages"] == ["https://l.example/1.jpg"]


def penny_button(category, week, label):
    return (
        f'<button\nclass="tile-button"\ndata-category-id="{category}"\ndata-week="{week}"\n>\n<img src="x">'
        f'<span class="tile-button__label">{label}</span>\n</button>'
    )


async def test_penny(hass, march, aioclient_mock):
    aioclient_mock.clear_requests()
    aioclient_mock.get(
        "https://www.penny.de/angebote",
        text=penny_button("ab-montag--obst", "current", "Obst &amp; Gemüse")
        + penny_button("ab-samstag--framstag", "current", "Framstag")
        + penny_button("ab-montag--leer", "current", "Leer")
        + penny_button("ab-montag--obst", "next", "Obst"),
    )
    base = "https://www.penny.de/.rest/offers/by-category"
    mango = {"uuid": "1", "title": "Mango*", "price": "0.89", "benefitPrice": "0.79²"}
    aioclient_mock.get(f"{base}/2026-11/obst", json={"offerTiles": [mango, {"uuid": "2", "price": None}]})
    aioclient_mock.get(
        f"{base}/2026-11/framstag", json={"offerTiles": [mango, {"uuid": "3", "title": "Pizza", "price": "1.99"}]}
    )
    aioclient_mock.get(f"{base}/2026-11/leer", status=404)
    aioclient_mock.get(f"{base}/2026-12/obst", json={"offerTiles": [{"uuid": "4", "title": "Kiwi", "price": "0.25"}]})

    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "penny"})
    assert result["type"] == "create_entry" and result["title"] == "PENNY"
    await hass.async_block_till_done()

    offers = state(hass, "penny_offers").attributes["discounts"]
    assert [o["product"] for o in offers] == ["Mango", "Pizza"]  # doppelte Mango nur einmal
    assert offers[0]["category"] == "Obst & Gemüse" and offers[0]["valid_from"] == "2026-03-09"
    assert offers[1]["valid_from"] == "2026-03-14"  # gilt erst ab Samstag
    assert state(hass, "penny_bonus_offers").state == "1"
    assert state(hass, "penny_offers_preview").state == "1"


async def test_kaufland(hass, march, aioclient_mock):
    def item(number, title, price, start, end):
        return {"klNr": number, "title": title, "formattedPrice": price, "salesFrom": start, "salesTo": end}

    week, later = ("2026-03-09", "2026-03-14"), ("2026-03-16", "2026-03-21")
    categories = [
        {"displayName": "Knüller", "main": False, "offers": [item("1", "Zitronen", "1.99", *week)]},
        {"displayName": "Obst", "main": True, "offers": [item("1", "Zitronen", "1.99", *week)]},
        {"displayName": "Alt", "main": True, "offers": [item("2", "Vorbei", "1.00", "2026-03-02", "2026-03-07")]},
        {"displayName": "Nächste Woche", "main": False, "offers": [item("3", "Kiwi", "0.25", *later)]},
    ]
    data = {"component": "OfferTemplate", "props": {"offerData": {"cycles": [{"categories": categories}]}}}
    store = {"n": "DE2713", "cn": "Kaufland Musterstadt", "sn": "Weg 8", "pc": "12345", "t": "Musterstadt"}
    store["wod"] = ["Monday|07:00|22:00"]
    aioclient_mock.clear_requests()
    aioclient_mock.get("https://filiale.kaufland.de/.klstorefinder.json", json=[store])
    aioclient_mock.get(
        "https://filiale.kaufland.de/angebote/uebersicht.html",
        text=f"<script>window.SSR['x'] = {json.dumps(data, separators=(',', ':'))};</script>",
    )

    aioclient_mock.get(
        "https://filiale.kaufland.de/prospekte.html",
        text="".join(
            f'<a href="https://leaflets.kaufland.com/de-DE/{name}">'
            for name in ("A_2713/ar/2713", "B/ar/2713", "C/ar/0")
        ),
    )
    flyer = "https://endpoints.leaflets.schwarz/v4/flyer?region_id=0&region_code=0&flyer_identifier="
    for name, last in (("A_2713", "2026-03-14"), ("B", "2026-03-21")):
        pages = [{"image": f"https://k.example/{name}.jpg"}]
        aioclient_mock.get(f"{flyer}{name}", json={"flyer": {"offerEndDate": last, "pages": pages}})

    flow = hass.config_entries.flow
    result = await flow.async_init(DOMAIN, context={"source": "user"})
    result = await flow.async_configure(result["flow_id"], {"next_step_id": "kaufland"})
    result = await flow.async_configure(result["flow_id"], {"query": "Nirgendwo"})
    assert result["errors"] == {"base": "no_markets"}
    result = await flow.async_configure(result["flow_id"], {"query": "12345"})
    result = await flow.async_configure(result["flow_id"], {"market_id": "DE2713"})
    assert result["type"] == "create_entry" and result["title"] == "Kaufland Musterstadt Weg 8"
    await hass.async_block_till_done()

    prefix = "kaufland_DE2713"
    offers = state(hass, f"{prefix}_offers").attributes["discounts"]
    assert [(o["product"], o["category"]) for o in offers] == [("Zitronen", "Obst")]
    assert state(hass, f"{prefix}_offers_preview").state == "1"
    assert state(hass, f"{prefix}_open", "binary_sensor").attributes["opening_hours"] == {"Mo": "07:00 - 22:00"}
    assert state(hass, f"{prefix}_leaflet", "image").attributes["pages"] == ["https://k.example/A_2713.jpg"]
    assert state(hass, f"{prefix}_leaflet_preview", "image").attributes["pages"] == ["https://k.example/B.jpg"]
    page_calls = [c for c in aioclient_mock.mock_calls if c[1].path.endswith("uebersicht.html")]
    assert page_calls[0][3]["Cookie"] == "x-aem-variant=DE2713"


async def test_edeka(hass, march, aioclient_mock):
    def attr(value):
        return html.escape(json.dumps(value))

    def store(number, name, page):
        event = attr(["select_market", {"market_name": name}])
        return (
            f'<li id="results-{number}"><x data-tracking-event="{event}"></x><address>Weg 1, 12345 Ort</address>'
            f'<ul><li>x</li></ul><a href="/maerkte/{number}/{page}">x</a></li>'
        )

    offer = attr(["show_promotion", {"promotion_item_name": "Tee"}])
    base = "https://www.edeka.de/maerkte"
    aioclient_mock.clear_requests()
    aioclient_mock.get(
        f"{base}/suche/?suchbegriff=Ort", text=store("1", "Ohne", "prospekte") + store("072", "E center", "angebote")
    )
    aioclient_mock.get(
        f"{base}/072/angebote/",
        text=f'<article data-tracking-event="{offer}">Festpreis von 1.99€</article>'
        "Gültig vom 09.03.2026 bis zum 14.03.2026",
    )
    aioclient_mock.get(f"{base}/072/", status=500)  # ohne Öffnungszeiten geht es trotzdem

    flow = hass.config_entries.flow
    result = await flow.async_init(DOMAIN, context={"source": "user"})
    result = await flow.async_configure(result["flow_id"], {"next_step_id": "edeka"})
    result = await flow.async_configure(result["flow_id"], {"query": "Ort"})
    options = result["data_schema"].schema["market_id"].config["options"]
    assert [o["value"] for o in options] == ["072"]  # Markt ohne Online-Angebote fehlt
    result = await flow.async_configure(result["flow_id"], {"market_id": "072"})
    assert result["type"] == "create_entry" and result["title"] == "E center Weg 1"
    await hass.async_block_till_done()
    assert state(hass, "edeka_072_offers").attributes["discounts"][0]["price"] == 1.99
    assert state(hass, "edeka_072_open", "binary_sensor").state == "unknown"


async def test_norma(hass, march, aioclient_mock):
    def page(title):
        return (
            f'<div data-topic="Thema"><div class="produktBox x"><h3 class="produktBox-txt-headline">{title}</h3>'
            '<li class="produktBox-cont-wrapper-price"><span aria-label="1,99 Euro"></span></li></div>'
        )

    base = "https://www.norma-online.de/de/angebote/"
    aioclient_mock.clear_requests()
    aioclient_mock.get(
        base,
        text='<a href="/de/angebote/ab-montag,-09.03.26/"><a href="/de/angebote/ab-montag,-16.03.26/">',
    )
    aioclient_mock.get(f"{base}ab-montag,-09.03.26/", text=page("Jetzt"))
    aioclient_mock.get(f"{base}ab-montag,-16.03.26/", text=page("Bald"))
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "norma"})
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    assert [o["product"] for o in state(hass, "norma_offers").attributes["discounts"]] == ["Jetzt"]
    assert [o["product"] for o in state(hass, "norma_offers_preview").attributes["discounts"]] == ["Bald"]


async def test_dennree(hass, march, aioclient_mock):
    def hit(title, start, end):
        return {"_source": {"title": title, "price": "1,99", "validfrom": start, "validto": end}}

    hits = [
        hit("Jetzt", "2026-03-04", "2026-03-17"),
        hit("Vorbei", "2026-03-01", "2026-03-03"),
        hit("Bald", "2026-03-18", "2026-03-31"),
    ]
    aioclient_mock.clear_requests()
    aioclient_mock.get("https://www.biomarkt.de/api/es/offer/_search/de", json={"hits": {"hits": hits}})
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "dennree"})
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    assert [o["product"] for o in state(hass, "dennree_offers").attributes["discounts"]] == ["Jetzt"]
    assert state(hass, "dennree_offers_preview").state == "1"


async def test_globus(hass, march, aioclient_mock):
    def leaflet(title, begin, end):
        article = {"article_id": "1", "title": title, "price": "1,11 €", "begin": begin, "end": end}
        full = article | {"menge": "je 1 kg", "dsp": "statt 1,89* € nur ", "mgprice": "0,99 €"}
        pages = [
            {"name": "OFB-Frische", "image": "https://g.example/1.jpg", "preview-image": "https://g.example/p.jpg"}
        ]
        pages[0]["articles"] = [full, full, {"article_id": "2", "title": "Ohne Preis", "price": ""}]
        return {"pages": pages}

    base = "https://www.globus.de"
    aioclient_mock.clear_requests()
    aioclient_mock.get(
        f"{base}/bochum/aktuelles-prospekt.php",
        text='<a data-available-in="kmd" tabindex="-1" href="/koeln-marsdorf/aktuelles-prospekt.php" class="x">',
    )
    now, later = leaflet("Klee", "2026-03-09", "2026-03-14"), leaflet("Bald", "2026-03-16", "2026-03-21")
    aioclient_mock.get(f"{base}/faltblatt_online/aktuelle_woche/kmd/pageitems.json", json=now)
    aioclient_mock.get(f"{base}/faltblatt_online/202612/kmd/pageitems.json", json=later)

    march.move_to("2026-03-10 11:00:00+00:00")  # Dienstag: nächste Woche noch nicht freigegeben
    flow = hass.config_entries.flow
    result = await flow.async_init(DOMAIN, context={"source": "user"})
    result = await flow.async_configure(result["flow_id"], {"next_step_id": "globus"})
    result = await flow.async_configure(result["flow_id"], {"market_id": "kmd"})
    assert result["type"] == "create_entry" and result["title"] == "GLOBUS Köln-Marsdorf"
    await hass.async_block_till_done()
    offers = state(hass, "globus_kmd_offers").attributes["discounts"]
    assert len(offers) == 1 and offers[0]["category"] == "Frische" and offers[0]["old_price"] == 1.89
    assert offers[0]["loyalty_price"] == 0.99
    assert state(hass, "globus_kmd_leaflet", "image").attributes["pages"] == ["https://g.example/1.jpg"]
    assert not any("202612" in str(call[1]) for call in aioclient_mock.mock_calls)

    march.move_to("2026-03-12 11:00:00+00:00")  # Donnerstag
    await result["result"].runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert state(hass, "globus_kmd_offers_preview").attributes["discounts"][0]["product"] == "Bald"


async def test_aldi_nord(hass, march, aioclient_mock):
    def next_data(props):
        return (
            f'<script id="__NEXT_DATA__" type="application/json">{json.dumps({"props": {"pageProps": props}})}</script>'
        )

    def offers(name, start, end):
        price = {"priceValue": 0.99, "strikePrice": {"strikePriceValue": 1.89}, "validFromLocalDate": start}
        price |= {"validUntilLocalDate": end, "basePrice": [{"basePriceValue": 4.95, "basePriceScale": "kg"}]}
        item = {"name": name, "brandName": "MARKE", "salesUnit": "200 g", "depositValue": 0.25}
        item |= {"promotionPrices": [price], "assets": [{"type": "primary", "url": "https://a.example/1.png"}]}
        groups = [{"content": [{"title": "Snacks", "productIds": ["1"]}]}]
        expired = item | {"promotionPrices": [price | {"validUntilLocalDate": "2026-03-01"}]}
        res = {"algoliaDataMap": {"1": item, "2": expired}, "categories": groups}
        return next_data({"apiData": json.dumps([["OFFER_GET", {"req": {}, "res": res}]])})

    magazine = "https://magazine.aldi-nord.de/heft/"
    settings = {"pages": [1, 2], "aws": {"url": "https://cdn.example/p/", "policy": "token=x&expires=1"}}
    base = "https://www.aldi-nord.de"
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{base}/angebote.html", text=offers("Cracker", "2026-03-09", "2026-03-14"))
    aioclient_mock.get(f"{base}/angebote-vorschau.html", text=offers("Kiwi", "2026-03-16", "2026-03-21"))
    aioclient_mock.get(f"{base}/prospekte/aldi-aktuell.html", text=next_data({"page": {"link": magazine}}))
    aioclient_mock.get(f"{base}/prospekte/aldi-vorschau.html", status=500)  # Angebote kommen trotzdem
    aioclient_mock.get(magazine, text=f"<script>window.staticSettings ={json.dumps(settings)};</script>")

    entry = MockConfigEntry(
        domain=DOMAIN,
        title="ALDI Nord",
        unique_id="aldi_nord",
        data={"type": "market", "provider": "aldi_nord"},
        options={"interval_hours": 24},
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    found = state(hass, "aldi_nord_offers").attributes["discounts"]
    assert found == [
        {
            "product": "MARKE Cracker",
            "price": 0.99,
            "base_price": "200 g (1 kg = 4.95) zzgl. 0,25 € Pfand",
            "category": "Snacks",
            "picture_link": "https://a.example/1.png",
            "valid_from": "2026-03-09",
            "valid_until": "2026-03-14",
            "brand": "MARKE",
            "old_price": 1.89,
        }
    ]
    pages = state(hass, "aldi_nord_leaflet", "image").attributes["pages"]
    assert pages == [f"https://cdn.example/p/Pages/{n}/Zoom.jpg?token=x&expires=1" for n in (1, 2)]
    assert state(hass, "aldi_nord_offers_preview").attributes["discounts"][0]["product"] == "MARKE Kiwi"
    assert entry.runtime_data.update_interval == timedelta(hours=12)  # Bildadressen laufen sonst ab


def test_translations_match():
    base = Path(__file__).parent.parent / "custom_components" / DOMAIN / "translations"

    def keys(value, prefix=""):
        return (
            {prefix} if not isinstance(value, dict) else {k for n, v in value.items() for k in keys(v, f"{prefix}.{n}")}
        )

    de, en = (keys(json.loads((base / f"{lang}.json").read_text("utf-8"))) for lang in ("de", "en"))
    assert de == en


async def test_rewe_preview_not_published(hass, march, stored_cert, aioclient_mock, raw_offers):
    raw_offers["nextWeekAvailableFrom"] = "saturday"
    raw_offers["next"] |= {"available": False, "handout": {"images": None}, "categories": []}
    mock_api(aioclient_mock, raw_offers)
    await setup_entry(hass)
    preview = state(hass, "0001_offers_preview")
    assert preview.state == "unknown"
    assert preview.attributes["available_from"] == "2026-03-14"
    assert state(hass, "0001_offers").state == "3"


async def test_card_switch(hass, march, stored_cert, aioclient_mock, raw_offers, hass_storage):
    """Der Schalter gilt für alle Einträge, übersteht einen Neustart und verschwindet mit dem letzten Eintrag."""
    mock_api(aioclient_mock, raw_offers)
    market = await setup_entry(hass, watch=["Butter"])
    bonus = await setup_entry(hass, "bonus")

    def loaded():
        return any("smart-offers-card.js" in url for url in hass.data["frontend_extra_module_url"].urls)

    async def options(entry, **values):
        flow = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(flow["flow_id"], values)
        assert result["type"] == "create_entry"
        await hass.async_block_till_done()

    assert loaded()
    await options(market, interval_hours=12, watch=["Butter"], card=False)
    assert not loaded()
    assert "card" not in market.options and market.options["watch"] == ["Butter"]
    assert hass_storage["smart_offers/settings"]["data"] == {"card": False}
    await options(bonus, folder="smart_offers/ebons")  # Vorgabe ist der gemeinsame Stand
    assert not loaded()
    await options(bonus, folder="smart_offers/ebons", card=True)
    assert loaded()

    await options(market, interval_hours=12, card=False)
    await hass.config_entries.async_remove(market.entry_id)
    assert not loaded()
    await hass.config_entries.async_remove(bonus.entry_id)
    assert loaded() and "smart_offers/settings" not in hass_storage


async def test_card_stays_off_after_restart(hass, config_dir, hass_storage):
    hass_storage["smart_offers/settings"] = {"version": 1, "key": "smart_offers/settings", "data": {"card": False}}
    await setup_entry(hass, "bonus")
    assert not any("smart-offers-card.js" in url for url in hass.data["frontend_extra_module_url"].urls)
