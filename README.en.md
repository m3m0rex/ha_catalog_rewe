[Deutsch](README.md) · **English**

# SmartOffers

Leaflet, offers and REWE Bonus in Home Assistant, with its own Lovelace card to page through.

> **Unofficial.** Not a REWE product, neither endorsed nor reviewed. “REWE” is a trademark of its respective owners.
> The API is not publicly documented and may change at any time. You have to check yourself whether using it complies
> with REWE's terms.

![Offers view of the card in Home Assistant](docs/images/multi-market.png)

All screenshots are from Home Assistant; stores, products and images are sample data.

## What works – and what does not

| Feature | Source | Requirement |
| --- | --- | --- |
| Leaflet, offers, bonus offers, preview | REWE API | client certificate |
| Opening hours, product recalls | REWE API | client certificate |
| Bonus balance, collected bonus, used coupons | your eBons (PDF receipts) | none |
| Showing or activating available coupons | – | **not possible** |

REWE only hands out available coupons to its own app. This integration does not sign in to your REWE account and never
asks for your password. The balance is therefore as of your last eBon.

## Installation

1. HACS → ⋮ → **Custom repositories** → `https://github.com/m3m0rex/ha_smartoffers`, type **Integration**
2. Download **SmartOffers** and restart Home Assistant
3. **Settings → Devices & services → Add integration → SmartOffers**

Requires Home Assistant 2026.10 or newer.

## Setup

Both parts are independent of each other.

**Store:** The API only answers requests that present a client certificate. **It is not included, you have to provide it
yourself**: a certificate and its private key as PEM files without a password. Then search for your store by postcode,
town or street. The options hold the update interval (6 to 24 hours, default 12) and the watch list, which creates one
sensor per term with the lowest price.

**REWE Bonus:** Put your eBons (PDF) into `config/smart_offers/ebons` or upload them in the card (administrators only).
The folder is checked every 30 minutes and can be changed in the options.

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
`valid_until`, plus `brand`, `old_price`, `loyalty_bonus_value` and `loyalty_bonus_type` if available.
[SmartDiscounts](https://github.com/m3m0rex/ha_smartdiscounts-card) recognises the sensors by itself with
`sources: [auto]`, no `map:` needed.

## Card

The card is loaded automatically: edit dashboard → **Add card** → **Supermarket leaflet**.

Three sections in one card:

| Leaflet | Bonus |
| --- | --- |
| ![Paging through the leaflet](docs/images/card-leaflet.png) | ![Bonus: balance and purchases](docs/images/card-bonus.png) |

<sub>Sample data – real views from Home Assistant.</sub>

| Option | Default | Meaning |
| --- | --- | --- |
| `title` | – | Title |
| `entry` | – | Only this store (selectable in the editor); empty = choose in the card |
| `views` | all | Sections: `leaflet`, `offers`, `bonus` |
| `week` | `current` | Week shown first: `current` or `next` |

```yaml
type: custom:smart-offers-card
```

## Privacy

- Requests only go to REWE. The browser loads leaflet and product images directly from REWE's servers.
- eBons are only read locally. PDFs uploaded in the card are not kept, only the extracted result.
- The card shows individual purchases to administrators only. **All users of your Home Assistant can see the bonus
  sensors**, though.
- Certificate and results are stored in `config/.storage/smart_offers/` and deleted on removal. They are part of Home
  Assistant backups.

## When REWE rejects requests

After a rejection (HTTP 401, 403 or 429) a notice appears under **Repairs**, and the integration waits at least 6 hours,
then twice as long each time (48 at most). The stored leaflet stays visible while it is valid. The integration does not
pose as an app or browser and does not circumvent blocks.

## License

[MIT](LICENSE)
