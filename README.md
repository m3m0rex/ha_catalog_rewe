**Deutsch** · [English](README.en.md)

# SmartOffers

Supermarkt-Prospekte, Angebote und Treue-Vorteile in Home Assistant – mit eigener Lovelace-Karte zum Blättern. Ein Baustein je Supermarkt, alle über dieselbe Karte und dasselbe Datenformat.

> **Inoffiziell.** Kein Produkt der genannten Händler, weder unterstützt noch geprüft. Alle Marken gehören ihren Inhabern.
> Die Schnittstellen sind nicht öffentlich dokumentiert und können sich jederzeit ändern. Ob die Nutzung mit den
> Bedingungen des jeweiligen Händlers vereinbar ist, musst du selbst prüfen.

![Angebote-Ansicht der Karte in Home Assistant](docs/images/multi-market.png)

<sub>Screenshots aus Home Assistant. Märkte, Produkte und Bilder sind Beispieldaten.</sub>

## Unterstützte Märkte

Jeder Markt ist ein eigener Baustein. Weitere kommen nach und nach dazu – alle liefern dasselbe Format, sodass Karte und [SmartDiscounts](https://github.com/m3m0rex/ha_smartdiscounts-card) sie ohne Anpassung lesen.

| Markt | Status | Angebots-Quelle | Treue-Vorteile |
| --- | --- | --- | --- |
| **REWE** | ✅ verfügbar | eigene Schnittstelle (Client-Zertifikat) | REWE Bonus aus eBons |
| **ALDI SÜD** | ✅ verfügbar | öffentliche JSON-API (asl.api.aldi-sued.de) | – |
| ALDI Nord | 🔜 geplant | – | – |
| **PENNY** | ✅ verfügbar | Angebotsseite penny.de, ohne Marktauswahl | PENNY-App-Preis |
| **Lidl** | ✅ verfügbar | Prospekt-API (leaflets.schwarz) | Lidl Plus (geplant) |
| **EDEKA** | ✅ verfügbar | Angebotsseite deines Markts, mit Öffnungszeiten | EDEKA-App-Preis |
| Netto MD | 🔜 geplant | je Markt | – |
| **Kaufland** | ✅ verfügbar | Angebotsseite deiner Filiale, mit Öffnungszeiten | Kaufland-Card-Preis |
| **NORMA** | ✅ verfügbar | Angebotsseite norma-online.de, ohne Filialauswahl | NORMA-App-Preis |
| **denns BioMarkt** | ✅ verfügbar | öffentliche JSON-API (biomarkt.de) | App-Preis |
| **GLOBUS** | ✅ verfügbar | Online-Faltblatt deiner Markthalle, mit Prospekt zum Blättern | mein-GLOBUS-Preis |
| tegut | 🔜 geplant | – | – |

Wünsche und Reihenfolge gern über die [Issues](https://github.com/m3m0rex/ha_smartoffers/issues).

## So funktioniert's

Pro Markt entstehen Sensoren mit den Angeboten dieser und der nächsten Woche, ein Bild des Prospekts und – wo möglich – die Treue-Vorteile. Manche Märkte verlangen ein Zugangszertifikat oder ein Konto, andere nicht. Das steht je Markt bei der Einrichtung.

## Installation

1. HACS → ⋮ → **Benutzerdefinierte Repositories** → `https://github.com/m3m0rex/ha_smartoffers`, Typ **Integration**
2. **SmartOffers** herunterladen und Home Assistant neu starten
3. **Einstellungen → Geräte & Dienste → Integration hinzufügen → SmartOffers**

Benötigt Home Assistant 2026.10 oder neuer.

## Einrichten: REWE

Prospekt und Bonus sind unabhängig voneinander – du kannst auch nur eins einrichten.

### Prospekt und Angebote

Die REWE-Schnittstelle antwortet nur, wenn die Anfrage ein Client-Zertifikat vorlegt. **Es ist hier nicht enthalten, du
musst es selbst bereitstellen**: ein Zertifikat und der zugehörige private Schlüssel als PEM-Dateien, ohne Passwort.
Danach suchst du den Markt nach Postleitzahl, Ort oder Straße.

Unter **Konfigurieren**: Abstand der Abfragen (6–24 Stunden, Standard 12) und eine Merkliste – je Begriff ein Sensor mit
dem günstigsten Preis.

### REWE Bonus

Braucht kein Zertifikat und keine Anmeldung. Lege deine eBons (PDF) in `config/smart_offers/ebons` oder lade sie in der
Karte hoch (nur Administratoren). Daraus liest die Integration Guthaben, gesammelten Bonus und genutzte Coupons. Der
Ordner wird alle 30 Minuten geprüft.

> Verfügbare Coupons sehen oder aktivieren ist nicht möglich – die gibt REWE nur an die eigene App heraus. Das Guthaben
> hat den Stand deines letzten eBons.

## Entitäten (je Markt)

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
`valid_until`, dazu falls vorhanden `brand`, `old_price`, `loyalty_bonus_value` und `loyalty_bonus_type`. Diese Felder
erkennt auch [SmartDiscounts](https://github.com/m3m0rex/ha_smartdiscounts-card).

## Karte

Die Karte kommt mit der Integration und wird automatisch geladen: Dashboard bearbeiten → **Karte hinzufügen** →
**Supermarkt-Prospekt**. Oben wählst du den Markt, darunter blätterst du den Prospekt (Wischen, Pfeiltasten, Knöpfe,
Vorschaubilder) oder durchsuchst die Angebote.

Drei Bereiche in einer Karte:

| Prospekt | Bonus |
| --- | --- |
| ![Prospekt blättern](docs/images/card-leaflet.png) | ![Bonus: Guthaben und Einkäufe](docs/images/card-bonus.png) |

<sub>Beispieldaten – echte Ansichten aus Home Assistant.</sub>

```yaml
type: custom:smart-offers-card
```

| Option | Standard | Bedeutung |
| --- | --- | --- |
| `title` | – | Überschrift |
| `entry` | – | Nur dieser Markt (im Editor auswählbar); leer = Auswahl in der Karte |
| `views` | alle | Bereiche: `leaflet`, `offers`, `bonus` |
| `week` | `current` | Woche beim Öffnen: `current` oder `next` |
| `add_to` | – | To-do-Liste; dann erscheint je Angebot ein **＋**, Antippen setzt es auf die Liste |

**Angebote direkt auf die Einkaufsliste:**

```yaml
type: custom:smart-offers-card
views:
  - offers
add_to: todo.einkauf
```

## Mit SmartDiscounts

[SmartDiscounts](https://github.com/m3m0rex/ha_smartdiscounts-card) erkennt die Sensoren mit `auto` von selbst – über
alle Märkte hinweg, ohne Feld-Zuordnung:

```yaml
type: custom:smartdiscounts-card
list: todo.einkauf
sources:
  - auto
add_to: todo.angebote
```

## Datenschutz

- Anfragen gehen nur an den jeweiligen Händler. Der Browser lädt Prospekt- und Produktbilder direkt von dessen Servern.
- eBons werden nur lokal gelesen. Über die Karte hochgeladene PDFs werden nicht aufbewahrt, nur das ausgewertete Ergebnis.
- Einzelne Einkäufe zeigt die Karte nur Administratoren. **Die Bonus-Sensoren sehen dagegen alle Benutzer.**
- Zertifikate und Auswertungen liegen unter `config/.storage/smart_offers/` und werden beim Entfernen gelöscht.

## Wenn ein Händler ablehnt

Bei einer Ablehnung (HTTP 401, 403 oder 429) erscheint ein Hinweis unter **Reparaturen**, und die Integration wartet
mindestens 6 Stunden, danach jeweils doppelt so lange (höchstens 48). Der gespeicherte Prospekt bleibt sichtbar, solange
er gilt. Die Integration gibt sich nicht als App oder Browser aus und umgeht keine Sperren.

## Lizenz

[MIT](LICENSE)
