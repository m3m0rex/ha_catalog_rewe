[Deutsch](README.md) · **English**

# SmartOffers

Supermarket leaflets, offers and loyalty prices for German stores in Home Assistant, with its own Lovelace card to page
through. One building block per supermarket, all sharing the same card and data format.

> **Unofficial.** Not a product of the retailers named here, neither endorsed nor reviewed. All trademarks belong to their
> owners. The interfaces are not publicly documented and may change at any time. You have to check yourself whether using
> them complies with the respective retailer's terms.

![Paging through the leaflet in the card](docs/images/card-leaflet.png)

<sub>Screenshots from Home Assistant. Stores, products and images are sample data.</sub>

## Supported stores

| Store | Setup | Leaflet | Next week | Opening hours | Loyalty prices |
| --- | --- | --- | --- | --- | --- |
| **ALDI SÜD** | instant | – | – | – | – |
| **denns BioMarkt** | instant | – | ✅ | – | app |
| **EDEKA** | find your store | – | – | ✅ | app |
| **GLOBUS** | choose your store | ✅ | from Thursday | – | mein GLOBUS |
| **Kaufland** | find your store | – | ✅ | ✅ | Kaufland Card |
| **Lidl** | instant | – | ✅ | – | – |
| **NORMA** | instant | – | ✅ | – | app |
| **PENNY** | instant | – | once published | – | app |
| **REWE** | [certificate required](#setup-rewe) | ✅ | ✅ | ✅ | REWE Bonus |

“Instant” uses the nationwide offers; individual stores may differ. ALDI Nord is planned. Netto Marken-Discount rejects
requests from Home Assistant and is therefore not included.

## Installation

1. HACS → ⋮ → **Custom repositories** → `https://github.com/m3m0rex/ha_smartoffers`, type **Integration**
2. Download **SmartOffers** and restart Home Assistant
3. **Settings → Devices & services → Add integration → SmartOffers**

Requires Home Assistant 2026.10 or newer.

## Setup: REWE

Both parts are independent of each other.

**Store:** The API only answers requests that present a client certificate. **It is not included, you have to provide it
yourself**: a certificate and its private key as PEM files without a password. Then search for your store by postcode,
town or street. The options hold the update interval (6 to 24 hours, default 12) and the watch list, which creates one
sensor per term with the lowest price.

**REWE Bonus:** Put your eBons (PDF) into `config/smart_offers/ebons` or upload them in the card (administrators only).
The folder is checked every 30 minutes and can be changed in the options. Showing or activating available coupons is not
possible, REWE only hands those out to its own app.

## Entities

| Entity | State | Main attributes |
| --- | --- | --- |
| Offers, Offers preview | count | `discounts`, `valid_from`, `valid_until` |
| Bonus offers, Bonus offers preview | count | same, only offers with a bonus |
| Watch list … | lowest price | `on_offer`, `on_offer_next_week`, `matches`, `matches_preview` |
| Store | open / closed | `opening_hours` |
| Leaflet, Leaflet preview (image) | cover page | `pages` |
| Product recalls | count | `recalls` |
| Balance | euro | `as_of` |
| Collected this month | euro | `purchases`, `spent`, `coupons_used`, `coupon_bonus` |
| Last purchase | euro | `date`, `bonus_earned`, `bonus_actions`, `coupons` |

Fields per offer in `discounts`: `product`, `price`, `base_price`, `category`, `picture_link`, `valid_from`,
`valid_until`, plus `brand`, `old_price`, `loyalty_price`, `loyalty_name`, `loyalty_bonus_value` and `loyalty_bonus_type` if available.
[SmartDiscounts](https://github.com/m3m0rex/ha_smartdiscounts-card) recognises the sensors by itself with
`sources: [auto]`, no `map:` needed.

## Card

The card is loaded automatically: edit dashboard → **Add card** → **Supermarket leaflet**.

Besides the leaflet there are two more sections:

| Offers | Bonus |
| --- | --- |
| ![Offers with loyalty prices](docs/images/card-offers.png) | ![Bonus: balance and purchases](docs/images/card-bonus.png) |

| Option | Default | Meaning |
| --- | --- | --- |
| `title` | – | Title |
| `entry` | – | Only this store (selectable in the editor); empty = choose in the card |
| `views` | all | Sections: `leaflet`, `offers`, `bonus` |
| `week` | `current` | Week shown first: `current` or `next` |
| `add_to` | – | To-do list; adds a **＋** to every offer that puts it on the list |

```yaml
type: custom:smart-offers-card
```

## Privacy

- Requests only go to the respective retailer. The browser loads leaflet and product images directly from its servers.
- eBons are only read locally. PDFs uploaded in the card are not kept, only the extracted result.
- The card shows individual purchases to administrators only. **All users of your Home Assistant can see the bonus
  sensors**, though.
- Certificate and results are stored in `config/.storage/smart_offers/` and deleted on removal. They are part of Home
  Assistant backups.

## When a retailer rejects requests

After a rejection (HTTP 401, 403 or 429) a notice appears under **Repairs**, and the integration waits at least 6 hours,
then twice as long each time (48 at most). The stored leaflet stays visible while it is valid. The integration does not
pose as an app or browser and does not circumvent blocks.

## License

[MIT](LICENSE)
