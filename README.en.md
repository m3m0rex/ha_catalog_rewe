[Deutsch](README.md) · **English**

<div align="center">

<img src="custom_components/smart_offers/brand/icon.png" alt="SmartOffers" width="110">

# SmartOffers

**Supermarket offers, leaflets and loyalty prices in Home Assistant**

[![HACS](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.10%2B-18BCF2.svg)](https://www.home-assistant.io)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

</div>

SmartOffers brings the offers of ten German retailers into Home Assistant as sensors, all in the same data format. The
bundled card lets you page through leaflets, search offers and put them on your shopping list.

![Paging through the leaflet in the card](docs/images/card-leaflet.png)

<sub>Screenshots from Home Assistant. Stores, products and images are sample data.</sub>

## Contents

- [Supported retailers](#supported-retailers)
- [Installation](#installation)
- [Setup](#setup)
- [Entities](#entities)
- [Offer fields](#offer-fields)
- [Card](#card)
- [Examples](#examples)
- [Troubleshooting](#troubleshooting)
- [Privacy](#privacy)
- [Legal](#legal)

## Supported retailers

| Retailer | Setup | Leaflet | Next week | Opening hours | Loyalty prices |
| --- | --- | :---: | :---: | :---: | --- |
| **ALDI Nord** | instant | ✅ | ✅ | – | – |
| **ALDI SÜD** | instant | ✅ | leaflet only | – | – |
| **denns BioMarkt** | instant | – | ✅ | – | app |
| **EDEKA** | find your store | – | – | ✅ | app |
| **GLOBUS** | choose your store | ✅ | from Thursday | – | mein GLOBUS |
| **Kaufland** | find your store | ✅ | ✅ | ✅ | Kaufland Card |
| **Lidl** | instant | ✅ | ✅ | – | – |
| **NORMA** | instant | – | ✅ | – | app |
| **PENNY** | instant | – | once published | – | app |
| **REWE** | [certificate required](#rewe) | ✅ | ✅ | ✅ | REWE Bonus |

- **Instant** means nationwide offers without choosing a store. Individual stores may differ.
- **Netto Marken-Discount** rejects requests from Home Assistant and is therefore not supported.

## Installation

**Requirement:** Home Assistant 2026.10 or newer

### HACS (recommended)

[![Open the repository in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=m3m0rex&repository=ha_smartoffers&category=integration)

1. HACS → ⋮ → **Custom repositories** → `https://github.com/m3m0rex/ha_smartoffers`, type **Integration**
2. Download **SmartOffers**
3. Restart Home Assistant

### Manual

Copy the folder `custom_components/smart_offers` to `config/custom_components/` and restart Home Assistant.

## Setup

[![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=smart_offers)

**Settings → Devices & services → Add integration → SmartOffers**, then choose the retailer. Every store becomes its own
entry with its own device. You can add several stores of EDEKA, GLOBUS, Kaufland and REWE.

### Options per store

| Option | Default | Description |
| --- | --- | --- |
| Update interval | 12 hours | 6 to 24 hours, at most 12 for ALDI Nord |
| Watch list | empty | Each search term creates a sensor with the lowest price. All words of a term must occur in the product name, brand or description. |

### REWE

The REWE interface only answers requests that present a client certificate. **It is not included, you have to provide it
yourself:** a certificate and its private key as PEM files without a password. Then search for your store by postcode,
town or street.

The independent project [rewerse-engineering](https://github.com/ByteSizedMarius/rewerse-engineering) documents the
interface and its certificate. It is affiliated with neither SmartOffers nor REWE; you have to check yourself whether
using it complies with REWE's terms.

### REWE Bonus

REWE Bonus is a separate entry and needs neither a certificate nor a login. The integration reads the balance, collected
bonus and used coupons from your eBons (PDF receipts).

- Put the PDFs into `config/smart_offers/ebons` or upload them in the card as an administrator
- The folder is checked every 30 minutes and can be changed in the options
- The balance is as of your last eBon
- Administrators can delete purchases in the card, one by one or all at once. The balance is kept, the monthly values
  drop accordingly, and PDFs in the folder stay where they are
- Showing or activating available coupons is not possible, REWE only hands those out to its own app

## Entities

Entity IDs consist of the store name and the entity name, for example `sensor.penny_offers`. They follow the language of
your Home Assistant.

### Per store

| Entity | Type | State | Available for |
| --- | --- | --- | --- |
| Offers | `sensor` | number of offers this week | all |
| Offers preview | `sensor` | number of offers next week | all |
| Bonus offers | `sensor` | number of offers with a loyalty price or bonus | all except ALDI and Lidl |
| Bonus offers preview | `sensor` | same for next week | all except ALDI and Lidl |
| Watch list *term* | `sensor` | lowest price in euros, otherwise `unknown` | all, per search term |
| Leaflet | `image` | cover page of the leaflet | ALDI Nord, ALDI SÜD, GLOBUS, Kaufland, Lidl, REWE |
| Leaflet preview | `image` | cover page for next week | ALDI Nord, ALDI SÜD, GLOBUS, Kaufland, Lidl, REWE |
| Store | `binary_sensor` | `on` = open, `off` = closed | EDEKA, Kaufland, REWE |
| Product recalls | `sensor` | number of recalls | REWE |
| Refresh now | `button` | fetches the offers immediately | all |

If a retailer has not published next week yet or has no preview, the preview sensor is `unknown`. REWE usually shows next
week from Saturday.

### Attributes

**Offers, Bonus offers** (each including preview)

| Attribute | Type | Description |
| --- | --- | --- |
| `discounts` | list | offers, see [offer fields](#offer-fields) |
| `valid_from` | date | first day of validity, e.g. `2026-12-28` |
| `valid_until` | date | last day of validity |
| `last_fetched` | timestamp | last successful fetch (UTC) |
| `available_from` | date | REWE preview only, while it is missing: day it is expected to appear |

**Watch list**

| Attribute | Type | Description |
| --- | --- | --- |
| `on_offer` | boolean | on offer this week |
| `on_offer_next_week` | boolean | on offer next week |
| `matches` | list | matching offers this week |
| `matches_preview` | list | matching offers next week |

**Leaflet, Store, Product recalls**

| Entity | Attribute | Type | Description |
| --- | --- | --- | --- |
| Leaflet | `pages` | list | image URLs of all pages |
| Leaflet | `valid_from`, `valid_until` | date | validity |
| Store | `opening_hours` | mapping | day → hours with German day names, e.g. `Mo: 07:00 - 22:00`; holidays as `31.12.` |
| Product recalls | `recalls` | list | `product`, `reason` and `url` per recall |

### REWE Bonus

| Entity | State | Attributes |
| --- | --- | --- |
| Balance | bonus balance in euros | `as_of`: time of the last eBon |
| Collected this month | collected bonus in euros | `purchases`: number of purchases<br>`spent`: amount spent<br>`coupons_used`: coupons used<br>`coupon_bonus`: bonus from them |
| Last purchase | total in euros | `date`: time<br>`bonus_earned`: collected bonus<br>`bonus_actions`: of which from promotions<br>`coupons`: list with `title` and `value` |

## Offer fields

Every entry in `discounts`, `matches` and `matches_preview` has the same fields, regardless of the retailer.

| Field | Type | Always present | Description |
| --- | --- | :---: | --- |
| `product` | text | ✅ | product name, usually including the brand |
| `price` | number | ✅ | offer price in euros without a loyalty program; may be `null` for REWE |
| `base_price` | text | ✅ | quantity, description and unit price; may be empty |
| `category` | text | ✅ | product group or promotion of the retailer |
| `picture_link` | text | ✅ | image URL; `null` if there is no image (e.g. GLOBUS) |
| `valid_from` | date | ✅ | first day of validity |
| `valid_until` | date | ✅ | last day of validity |
| `brand` | text | – | brand |
| `old_price` | number | – | previous or recommended retail price in euros |
| `loyalty_price` | number | – | price with app or loyalty card in euros |
| `loyalty_name` | text | – | loyalty program: `App`, `Card` or `mein GLOBUS` |
| `loyalty_bonus_value` | number | – | advantage over `price`; for REWE the bonus credit |
| `loyalty_bonus_type` | text | – | unit of `loyalty_bonus_value`, usually `cent` |

<details>
<summary><b>Example</b></summary>

```yaml
product: Musterhof Kräuterbutter
price: 1.29
base_price: je 100 g (1 kg = 12.90)
category: Molkereiprodukte
picture_link: https://example.com/kraeuterbutter.png
valid_from: "2026-12-28"
valid_until: "2027-01-02"
brand: Musterhof
old_price: 2.19
loyalty_price: 0.99
loyalty_name: Card
loyalty_bonus_value: 30
loyalty_bonus_type: cent
```

</details>

## Card

The card ships with the integration and loads itself, no dashboard resource needed: edit dashboard → **Add card** →
**Supermarket leaflet**. All options are also available in the visual editor.

If you only need the sensors, turn off **Load dashboard card** in the options of any entry. This applies to the whole
integration.

| Offers | Bonus |
| --- | --- |
| ![Offers with loyalty prices](docs/images/card-offers.png) | ![Bonus: balance and purchases](docs/images/card-bonus.png) |

| Option | Default | Description |
| --- | --- | --- |
| `type` | required | `custom:smart-offers-card` |
| `title` | – | title |
| `entries` | all stores | show only these stores; easiest to tick in the editor (`entry` for a single store still works) |
| `views` | all | sections: `leaflet`, `offers`, `bonus` |
| `week` | `current` | week shown first: `current` or `next` |
| `add_to` | – | to-do list; every offer then gets a **＋** that puts it on the list with store, price and validity |
| `search_all` | `false` | show and search the offers of all selected stores together, with the store on each offer |
| `filter` | – | only offers with one of these terms in the name or brand, e.g. `butter, coffee` |
| `categories` | all | only these categories; the beginning of a word is enough |
| `hide_categories` | – | hide these categories |
| `sort` | `default` | initial sorting: `default` (as in the leaflet), `price`, `discount` or `name` |
| `show_old_price` | `true` | show the old price and discount if the store provides one |
| `layout` | `grid` | `grid` (tiles), `list` (compact list) or `row` (one row to swipe) |
| `max_items` | – | show at most this many offers at first; “Show more” reveals the rest |
| `hide` | – | hide parts: `market`, `week`, `valid`, `search`, `category`, `sort`, `bonus`, `images`, `thumbs` |

All options can be set in the card editor. Tapping a leaflet page opens it full screen, tapping again enlarges it.

```yaml
type: custom:smart-offers-card
title: Offers
views:
  - offers
add_to: todo.shopping_list
```

Watch list across all stores, cheapest offers first:

![Watch list across all stores](docs/images/card-list.png)

```yaml
type: custom:smart-offers-card
title: Butter and coffee
views:
  - offers
search_all: true
filter: butter, kaffee
sort: price
layout: list
max_items: 10
```

## Examples

### Notification as soon as something is on offer

Requirement: the term “Butter” is on the watch list of PENNY.

```yaml
alias: Butter on offer
triggers:
  - trigger: template
    value_template: "{{ state_attr('sensor.penny_watch_list_butter', 'on_offer') }}"
actions:
  - action: notify.notify
    data:
      title: Butter on offer
      message: >
        {% set offer = state_attr('sensor.penny_watch_list_butter', 'matches') | first %}
        {{ offer.product }} for €{{ offer.price }}, valid until {{ offer.valid_until }}
```

### List of all app prices

```yaml
type: markdown
title: PENNY with app
content: >
  {% for o in state_attr('sensor.penny_bonus_offers', 'discounts') | sort(attribute='product') %}

  - **{{ o.product }}**: €{{ o.loyalty_price }} instead of €{{ o.price }}

  {% endfor %}
```

### Together with SmartDiscounts

[SmartDiscounts](https://github.com/m3m0rex/ha_smartdiscounts-card) recognises the sensors of all stores by itself with
`auto`, no field mapping needed.

```yaml
type: custom:smartdiscounts-card
list: todo.shopping_list
sources:
  - auto
add_to: todo.offers
```

### Together with SmartLists

If [SmartLists](https://github.com/m3m0rex/ha_smartlists) is set up, the card detects it automatically. Items you add to a
list with **＋** show store, price, old price, bonus and validity as badges there. On other to-do lists the same details
are readable in the note, provided the list supports notes.

## Troubleshooting

| Problem | Cause and solution |
| --- | --- |
| Notice “requests are being rejected” under **Repairs** | The retailer answered with HTTP 401, 403 or 429. The integration waits 6 hours, then twice as long each time (48 at most). Stored offers stay visible while they are valid. |
| EDEKA store missing from the search | Only stores with online offers are listed. Searching by town works best, a postcode has to match the store exactly. |
| Preview is `0` | The retailer has not published next week yet or has no preview. |
| Card shows the old version after an update | Clear the browser cache or restart the app. |

The diagnostics file helps with bug reports: **Settings → Devices & services → SmartOffers → ⋮ → Download diagnostics**.

## Privacy

- Requests only go to the respective retailer. Your browser loads leaflet and product images directly from its servers.
- eBons are only read locally. PDFs uploaded in the card are not kept, only the extracted result.
- The card shows individual purchases to administrators only. **All users can see the bonus sensors, though.**
- Certificates and results are stored in `config/.storage/smart_offers/`, are part of Home Assistant backups and are
  deleted on removal.
- The integration does not pose as an app or browser and does not circumvent blocks.

## Legal

SmartOffers is an unofficial project, neither endorsed nor reviewed by any of the retailers named here. All trademarks
belong to their owners. The interfaces used are not publicly documented and may change at any time. You have to check
yourself whether using them complies with the respective retailer's terms. All prices without guarantee.

Released under the [MIT License](LICENSE).
