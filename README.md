**Deutsch** · [English](README.en.md)

# Catalog for REWE

Prospekt, Angebote und REWE Bonus in Home Assistant, mit eigener Lovelace-Karte zum Blättern.

> **Inoffiziell.** Kein Produkt von REWE, weder unterstützt noch geprüft. „REWE“ ist eine Marke der jeweiligen Inhaber.
> Die Schnittstelle ist nicht öffentlich dokumentiert und kann sich jederzeit ändern. Ob die Nutzung mit den
> Bedingungen von REWE vereinbar ist, musst du selbst prüfen.

![Prospekt blättern](docs/images/card-leaflet.png)

| Angebote | Bonus |
| --- | --- |
| ![Angebote](docs/images/card-offers.png) | ![Bonus](docs/images/card-bonus.png) |

Alle Bilder zeigen erfundene Daten.

## Was geht – und was nicht

| Funktion | Quelle | Voraussetzung |
| --- | --- | --- |
| Prospekt, Angebote, Bonus-Aktionen, Vorschau | REWE-Schnittstelle | Client-Zertifikat |
| Öffnungszeiten, Produktrückrufe | REWE-Schnittstelle | Client-Zertifikat |
| Bonus-Guthaben, gesammelter Bonus, genutzte Coupons | deine eBons (PDF) | keine |
| Verfügbare Coupons anzeigen oder aktivieren | – | **nicht möglich** |

Verfügbare Coupons gibt REWE nur an die eigene App heraus. Diese Integration meldet sich nicht bei deinem REWE-Konto an
und fragt nie nach deinem Passwort. Das Guthaben hat deshalb den Stand deines letzten eBons.

## Installation

1. HACS → ⋮ → **Benutzerdefinierte Repositories** → `https://github.com/m3m0rex/ha_catalog_rewe`, Typ **Integration**
2. **Catalog for REWE** herunterladen und Home Assistant neu starten
3. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Catalog for REWE**

Benötigt Home Assistant 2026.10 oder neuer.

## Einrichten

Beide Teile sind unabhängig voneinander.

### Markt

Die Schnittstelle antwortet nur, wenn die Anfrage ein Client-Zertifikat vorlegt. **Es ist hier nicht enthalten, du musst
es selbst bereitstellen**: ein Zertifikat und der zugehörige private Schlüssel als PEM-Dateien, ohne Passwort. Danach
suchst du den Markt nach Postleitzahl, Ort oder Straße.

Unter **Konfigurieren** stellst du ein:

- **Abstand der Abfragen:** 6 bis 24 Stunden, Standard 12
- **Merkliste:** je Begriff ein Sensor mit dem günstigsten Preis

### REWE Bonus

Lege deine eBons (PDF) in `config/catalog_rewe/ebons` oder lade sie in der Karte hoch (nur Administratoren). Der Ordner
wird alle 30 Minuten geprüft und lässt sich in den Optionen ändern.

## Entitäten

| Entität | Zustand | Wichtige Attribute |
| --- | --- | --- |
| Angebote, Angebote Vorschau | Anzahl | `discounts`, `valid_from`, `valid_until` |
| Bonus-Aktionen, Bonus-Aktionen Vorschau | Anzahl | wie oben, nur Angebote mit Bonus |
| Merkliste … | günstigster Preis | `on_offer`, `on_offer_next_week`, `matches`, `matches_preview` |
| Markt | geöffnet / geschlossen | `opening_hours` |
| Prospekt, Prospekt Vorschau (Bild) | Titelseite | `pages` |
| Produktrückrufe | Anzahl | `recalls` |
| Guthaben | Euro | `as_of` |
| Gesammelt diesen Monat | Euro | `purchases`, `spent`, `coupons_used`, `coupon_bonus` |
| Letzter Einkauf | Euro | `date`, `bonus_earned`, `bonus_actions`, `coupons` |

Felder je Angebot in `discounts`: `product`, `price`, `base_price`, `category`, `picture_link`, `valid_from`,
`valid_until`, dazu falls vorhanden `brand`, `old_price`, `loyalty_bonus_value` und `loyalty_bonus_type`.

### Mit SmartDiscounts

[SmartDiscounts](https://github.com/m3m0rex/ha_smartdiscounts-card) erkennt die Sensoren mit `auto` von selbst, eine
Feld-Zuordnung (`map:`) ist nicht nötig:

```yaml
type: custom:smartdiscounts-card
list: todo.einkauf
sources:
  - auto
add_to: todo.angebote
shop_view: smartlists
all_view: list
```

Wer die Sensoren lieber einzeln angibt:

```yaml
sources:
  - entity: sensor.MEIN_MARKT_angebote
    store: REWE
    map:
      name: product
      price: price
      old_price: old_price
      image: picture_link
      until: valid_until
preview_entities:
  - sensor.MEIN_MARKT_angebote_vorschau
```

Den alten Preis gibt es nur, wenn REWE ihn nennt. Oft steht dort bloß „Aktion“.

## Karte

Die Karte kommt mit der Integration und wird automatisch geladen: Dashboard bearbeiten → **Karte hinzufügen** →
**Prospekt (REWE)**. Blättern per Wischen, Pfeiltasten, Knöpfen oder Vorschaubildern.

```yaml
type: custom:catalog-rewe-card
```

| Option | Standard | Bedeutung |
| --- | --- | --- |
| `title` | – | Überschrift |
| `entry` | – | Nur dieser Markt (im Editor auswählbar); leer = Auswahl in der Karte |
| `views` | alle | Bereiche: `leaflet`, `offers`, `bonus` |
| `week` | `current` | Woche beim Öffnen: `current` oder `next` |

**Nur der Prospekt der nächsten Woche:**

```yaml
type: custom:catalog-rewe-card
title: Nächste Woche
views:
  - leaflet
week: next
```

**Benachrichtigen, wenn etwas von der Merkliste im Angebot ist:**

```yaml
triggers:
  - trigger: state
    entity_id: sensor.DEINE_MERKLISTE_BUTTER
    attribute: on_offer
    to: true
actions:
  - action: notify.notify
    data:
      message: "Butter ist im Angebot: {{ states(trigger.entity_id) }} €"
```

## Datenschutz

- Anfragen gehen nur an REWE. Der Browser lädt Prospekt- und Produktbilder direkt von den REWE-Servern.
- eBons werden nur lokal gelesen. Über die Karte hochgeladene PDFs werden nicht aufbewahrt, nur das ausgewertete Ergebnis.
- Einzelne Einkäufe zeigt die Karte nur Administratoren. **Die Bonus-Sensoren sehen dagegen alle Benutzer** deines
  Home Assistant.
- Zertifikat und Auswertungen liegen unter `config/.storage/catalog_rewe/` und werden beim Entfernen gelöscht.
  Sie sind in Home-Assistant-Sicherungen enthalten.

## Wenn REWE ablehnt

Bei einer Ablehnung (HTTP 401, 403 oder 429) erscheint ein Hinweis unter **Reparaturen**, und die Integration wartet
mindestens 6 Stunden, danach jeweils doppelt so lange (höchstens 48). Der gespeicherte Prospekt bleibt sichtbar, solange
er gilt. Die Integration gibt sich nicht als App oder Browser aus und umgeht keine Sperren.

## Lizenz

[MIT](LICENSE)
