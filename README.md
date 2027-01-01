**Deutsch** · [English](README.en.md)

<div align="center">

<img src="custom_components/smart_offers/brand/icon.png" alt="SmartOffers" width="110">

# SmartOffers

**Supermarkt-Angebote, Prospekte und Vorteilspreise in Home Assistant**

[![HACS](https://img.shields.io/badge/HACS-Benutzerdefiniert-41BDF5.svg)](https://hacs.xyz)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.10%2B-18BCF2.svg)](https://www.home-assistant.io)
[![Lizenz](https://img.shields.io/badge/Lizenz-MIT-green.svg)](LICENSE)

</div>

SmartOffers holt die Angebote von zehn Händlern als Sensoren nach Home Assistant, alle im selben Datenformat. Die
mitgelieferte Karte zeigt Prospekte zum Blättern, durchsucht Angebote und setzt sie auf deine Einkaufsliste.

![Prospekt zum Blättern in der Karte](docs/images/card-leaflet.png)

<sub>Screenshots aus Home Assistant. Märkte, Produkte und Bilder sind Beispieldaten.</sub>

## Inhalt

- [Unterstützte Händler](#unterstützte-händler)
- [Installation](#installation)
- [Einrichtung](#einrichtung)
- [Entitäten](#entitäten)
- [Datenfelder eines Angebots](#datenfelder-eines-angebots)
- [Karte](#karte)
- [Beispiele](#beispiele)
- [Fehlerbehebung](#fehlerbehebung)
- [Datenschutz](#datenschutz)
- [Rechtliches](#rechtliches)

## Unterstützte Händler

| Händler | Einrichtung | Prospekt | Nächste Woche | Öffnungszeiten | Vorteilspreise |
| --- | --- | :---: | :---: | :---: | --- |
| **ALDI Nord** | sofort | ✅ | ✅ | – | – |
| **ALDI SÜD** | sofort | ✅ | nur Prospekt | – | – |
| **denns BioMarkt** | sofort | – | ✅ | – | App |
| **EDEKA** | Markt suchen | – | – | ✅ | App |
| **GLOBUS** | Markthalle wählen | ✅ | ab Donnerstag | – | mein GLOBUS |
| **Kaufland** | Filiale suchen | ✅ | ✅ | ✅ | Kaufland Card |
| **Lidl** | sofort | ✅ | ✅ | – | – |
| **NORMA** | sofort | – | ✅ | – | App |
| **PENNY** | sofort | – | sobald veröffentlicht | – | App |
| **REWE** | [Zertifikat nötig](#rewe) | ✅ | ✅ | ✅ | REWE Bonus |

- **Sofort** heißt: bundesweite Angebote ohne Filialauswahl. Einzelne Filialen können abweichen.
- **Netto Marken-Discount** lehnt Anfragen von Home Assistant ab und wird deshalb nicht unterstützt.

## Installation

**Voraussetzung:** Home Assistant 2026.10 oder neuer

### HACS (empfohlen)

[![Repository in HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=m3m0rex&repository=ha_smartoffers&category=integration)

1. HACS → ⋮ → **Benutzerdefinierte Repositories** → `https://github.com/m3m0rex/ha_smartoffers`, Typ **Integration**
2. **SmartOffers** herunterladen
3. Home Assistant neu starten

### Manuell

Den Ordner `custom_components/smart_offers` nach `config/custom_components/` kopieren und Home Assistant neu starten.

## Einrichtung

[![Integration hinzufügen](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=smart_offers)

**Einstellungen → Geräte & Dienste → Integration hinzufügen → SmartOffers**, dann den Händler wählen. Jeder Markt wird
ein eigener Eintrag mit eigenem Gerät. Von EDEKA, GLOBUS, Kaufland und REWE lassen sich mehrere Märkte anlegen.

### Optionen je Markt

| Option | Standard | Beschreibung |
| --- | --- | --- |
| Abstand der Abfragen | 12 Stunden | 6 bis 24 Stunden, bei ALDI Nord höchstens 12 |
| Merkliste | leer | Je Suchbegriff entsteht ein Sensor mit dem günstigsten Preis. Alle Wörter eines Begriffs müssen im Produktnamen, in der Marke oder in der Beschreibung vorkommen. |

### REWE

Die REWE-Schnittstelle antwortet nur, wenn die Anfrage ein Client-Zertifikat vorlegt. **Es ist hier nicht enthalten, du
musst es selbst bereitstellen:** Zertifikat und zugehöriger privater Schlüssel als PEM-Dateien, ohne Passwort. Danach
suchst du deinen Markt nach Postleitzahl, Ort oder Straße.

Hintergrund zur Schnittstelle und zum Zertifikat dokumentiert das unabhängige Projekt
[rewerse-engineering](https://github.com/ByteSizedMarius/rewerse-engineering). Es gehört weder zu SmartOffers noch zu
REWE; ob die Nutzung mit den Bedingungen von REWE vereinbar ist, musst du selbst prüfen.

### REWE Bonus

REWE Bonus ist ein eigener Eintrag und braucht weder Zertifikat noch Anmeldung. Die Integration liest Guthaben,
gesammelten Bonus und genutzte Coupons aus deinen eBons (PDF).

- PDFs in den Ordner `config/smart_offers/ebons` legen oder als Administrator in der Karte hochladen
- Der Ordner wird alle 30 Minuten geprüft und lässt sich in den Optionen ändern
- Das Guthaben hat den Stand deines letzten eBons
- Administratoren können Einkäufe in der Karte einzeln oder alle löschen. Das Guthaben bleibt, die Monatswerte sinken
  entsprechend, und PDFs im Ordner bleiben liegen
- Verfügbare Coupons anzeigen oder aktivieren geht nicht, die gibt REWE nur an die eigene App heraus

## Entitäten

Die Entitäts-IDs setzen sich aus dem Namen des Markts und der Entität zusammen, zum Beispiel `sensor.penny_angebote`.
Sie richten sich nach der Sprache von Home Assistant.

### Je Markt

| Entität | Typ | Zustand | Verfügbar bei |
| --- | --- | --- | --- |
| Angebote | `sensor` | Anzahl der Angebote dieser Woche | allen |
| Angebote Vorschau | `sensor` | Anzahl der Angebote der nächsten Woche | allen |
| Bonus-Aktionen | `sensor` | Anzahl der Angebote mit Vorteilspreis oder Bonus | allen außer ALDI und Lidl |
| Bonus-Aktionen Vorschau | `sensor` | wie oben, für die nächste Woche | allen außer ALDI und Lidl |
| Merkliste *Begriff* | `sensor` | günstigster Preis in Euro, sonst `unknown` | allen, je Suchbegriff |
| Prospekt | `image` | Titelseite des Prospekts | ALDI Nord, ALDI SÜD, GLOBUS, Kaufland, Lidl, REWE |
| Prospekt Vorschau | `image` | Titelseite der nächsten Woche | ALDI Nord, ALDI SÜD, GLOBUS, Kaufland, Lidl, REWE |
| Markt | `binary_sensor` | `on` = geöffnet, `off` = geschlossen | EDEKA, Kaufland, REWE |
| Produktrückrufe | `sensor` | Anzahl der Rückrufe | REWE |
| Jetzt aktualisieren | `button` | ruft die Angebote sofort neu ab | allen |

Hat ein Händler die nächste Woche noch nicht veröffentlicht oder bietet er keine Vorschau an, ist der Vorschau-Sensor
`unknown`. REWE zeigt die nächste Woche in der Regel ab Samstag.

### Attribute

**Angebote, Bonus-Aktionen** (jeweils auch Vorschau)

| Attribut | Typ | Beschreibung |
| --- | --- | --- |
| `discounts` | Liste | Angebote, siehe [Datenfelder](#datenfelder-eines-angebots) |
| `valid_from` | Datum | erster Gültigkeitstag, z. B. `2026-12-28` |
| `valid_until` | Datum | letzter Gültigkeitstag |
| `last_fetched` | Zeitpunkt | letzter erfolgreicher Abruf (UTC) |
| `available_from` | Datum | nur REWE-Vorschau, solange sie fehlt: Tag, ab dem sie erscheinen soll |

**Merkliste**

| Attribut | Typ | Beschreibung |
| --- | --- | --- |
| `on_offer` | Wahrheitswert | diese Woche im Angebot |
| `on_offer_next_week` | Wahrheitswert | nächste Woche im Angebot |
| `matches` | Liste | passende Angebote dieser Woche |
| `matches_preview` | Liste | passende Angebote der nächsten Woche |

**Prospekt, Markt, Produktrückrufe**

| Entität | Attribut | Typ | Beschreibung |
| --- | --- | --- | --- |
| Prospekt | `pages` | Liste | Bildadressen aller Seiten |
| Prospekt | `valid_from`, `valid_until` | Datum | Gültigkeit |
| Markt | `opening_hours` | Zuordnung | Tag → Zeit, z. B. `Mo: 07:00 - 22:00`; Feiertage als `31.12.` |
| Produktrückrufe | `recalls` | Liste | je Rückruf `product`, `reason`, `url` |

### REWE Bonus

| Entität | Zustand | Attribute |
| --- | --- | --- |
| Guthaben | Bonus-Guthaben in Euro | `as_of`: Zeitpunkt des letzten eBons |
| Gesammelt diesen Monat | gesammelter Bonus in Euro | `purchases`: Einkäufe<br>`spent`: Ausgaben<br>`coupons_used`: genutzte Coupons<br>`coupon_bonus`: Bonus daraus |
| Letzter Einkauf | Summe in Euro | `date`: Zeitpunkt<br>`bonus_earned`: gesammelter Bonus<br>`bonus_actions`: davon aus Aktionen<br>`coupons`: Liste mit `title` und `value` |

## Datenfelder eines Angebots

Jeder Eintrag in `discounts`, `matches` und `matches_preview` hat dieselben Felder, unabhängig vom Händler.

| Feld | Typ | Immer dabei | Beschreibung |
| --- | --- | :---: | --- |
| `product` | Text | ✅ | Produktname, meist mit Marke |
| `price` | Zahl | ✅ | Angebotspreis in Euro ohne Vorteilsprogramm; bei REWE auch `null` |
| `base_price` | Text | ✅ | Menge, Beschreibung und Grundpreis; kann leer sein |
| `category` | Text | ✅ | Warengruppe oder Aktion des Händlers |
| `picture_link` | Text | ✅ | Bildadresse; `null`, wenn es kein Bild gibt (z. B. bei GLOBUS) |
| `valid_from` | Datum | ✅ | erster Gültigkeitstag |
| `valid_until` | Datum | ✅ | letzter Gültigkeitstag |
| `brand` | Text | – | Marke |
| `old_price` | Zahl | – | Streichpreis oder UVP in Euro |
| `loyalty_price` | Zahl | – | Preis mit App oder Kundenkarte in Euro |
| `loyalty_name` | Text | – | Vorteilsprogramm: `App`, `Card` oder `mein GLOBUS` |
| `loyalty_bonus_value` | Zahl | – | Vorteil gegenüber `price`, bei REWE die Bonus-Gutschrift |
| `loyalty_bonus_type` | Text | – | Einheit von `loyalty_bonus_value`, in der Regel `cent` |

<details>
<summary><b>Beispiel</b></summary>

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

## Karte

Die Karte kommt mit der Integration und lädt sich selbst, eine Dashboard-Ressource ist nicht nötig: Dashboard bearbeiten
→ **Karte hinzufügen** → **Supermarkt-Prospekt**. Alle Optionen gibt es auch im grafischen Editor.

Brauchst du nur die Sensoren, schaltest du in den Optionen eines beliebigen Eintrags **Dashboard-Karte laden** aus. Das
gilt für die ganze Integration.

| Angebote | Bonus |
| --- | --- |
| ![Angebote mit Vorteilspreisen](docs/images/card-offers.png) | ![Bonus: Guthaben und Einkäufe](docs/images/card-bonus.png) |

| Option | Standard | Beschreibung |
| --- | --- | --- |
| `type` | erforderlich | `custom:smart-offers-card` |
| `title` | – | Überschrift |
| `entries` | alle Märkte | nur diese Märkte zeigen; am einfachsten im Editor anhaken (`entry` für einen einzelnen Markt gilt weiter) |
| `views` | alle | Bereiche: `leaflet`, `offers`, `bonus` |
| `week` | `current` | Woche beim Öffnen: `current` oder `next` |
| `add_to` | – | To-do-Liste; jedes Angebot bekommt dann ein **＋**, das es mit Markt, Preis und Gültigkeit auf die Liste setzt |
| `search_all` | `false` | Angebote aller gewählten Märkte gemeinsam zeigen und durchsuchen, mit dem Markt am Angebot |
| `filter` | – | nur Angebote mit einem dieser Begriffe in Name oder Marke, z. B. `Butter, Kaffee` |
| `categories` | alle | nur diese Kategorien; der Anfang eines Wortes genügt (`Obst` trifft „Obst & Gemüse“) |
| `hide_categories` | – | diese Kategorien ausblenden |
| `sort` | `default` | Sortierung beim Öffnen: `default` (wie im Prospekt), `price`, `discount` oder `name` |
| `show_old_price` | `true` | alten Preis und Rabatt zeigen, wenn der Markt ihn nennt |
| `layout` | `grid` | `grid` (Kacheln), `list` (kompakte Liste) oder `row` (eine Zeile zum Wischen) |
| `max_items` | – | zunächst höchstens so viele Angebote zeigen; der Rest folgt über „Weitere anzeigen“ |
| `hide` | – | Teile ausblenden: `market`, `week`, `valid`, `search`, `category`, `sort`, `bonus`, `images`, `thumbs` |

Alle Optionen lassen sich im Karteneditor einstellen. Ein Tipp auf eine Prospektseite öffnet sie im Vollbild, ein
weiterer vergrößert sie.

```yaml
type: custom:smart-offers-card
title: Angebote
views:
  - offers
add_to: todo.einkaufsliste
```

Merkliste über alle Märkte, günstigste Angebote zuerst:

![Merkliste über alle Märkte](docs/images/card-list.png)

```yaml
type: custom:smart-offers-card
title: Butter und Kaffee
views:
  - offers
search_all: true
filter: Butter, Kaffee
sort: price
layout: list
max_items: 10
```

## Beispiele

### Benachrichtigung, sobald etwas im Angebot ist

Voraussetzung: Der Begriff „Butter“ steht in der Merkliste von PENNY.

```yaml
alias: Butter im Angebot
triggers:
  - trigger: template
    value_template: "{{ state_attr('sensor.penny_merkliste_butter', 'on_offer') }}"
actions:
  - action: notify.notify
    data:
      title: Butter im Angebot
      message: >
        {% set angebot = state_attr('sensor.penny_merkliste_butter', 'matches') | first %}
        {{ angebot.product }} für {{ angebot.price }} €, gültig bis {{ angebot.valid_until }}
```

### Alle App-Preise als Liste

```yaml
type: markdown
title: PENNY mit App
content: >
  {% for o in state_attr('sensor.penny_bonus_aktionen', 'discounts') | sort(attribute='product') %}

  - **{{ o.product }}**: {{ o.loyalty_price }} € statt {{ o.price }} €

  {% endfor %}
```

### Zusammen mit SmartDiscounts

[SmartDiscounts](https://github.com/m3m0rex/ha_smartdiscounts-card) erkennt die Sensoren aller Märkte mit `auto` von
selbst, eine Feld-Zuordnung ist nicht nötig.

```yaml
type: custom:smartdiscounts-card
list: todo.einkaufsliste
sources:
  - auto
add_to: todo.angebote
```

### Zusammen mit SmartLists

Ist [SmartLists](https://github.com/m3m0rex/ha_smartlists) eingerichtet, erkennt die Karte das von selbst. Artikel, die
du mit **＋** auf eine Liste setzt, zeigen dort Markt, Preis, alten Preis, Bonus und Gültigkeit als Schild. Auf anderen
To-do-Listen stehen dieselben Angaben lesbar in der Notiz, sofern die Liste Notizen unterstützt.

## Fehlerbehebung

| Problem | Ursache und Lösung |
| --- | --- |
| Hinweis „Anfragen werden abgelehnt“ unter **Reparaturen** | Der Händler hat mit HTTP 401, 403 oder 429 geantwortet. Die Integration wartet 6 Stunden, danach jeweils doppelt so lange (höchstens 48). Gespeicherte Angebote bleiben sichtbar, solange sie gelten. |
| EDEKA-Markt fehlt in der Suche | Es erscheinen nur Märkte mit Online-Angeboten. Am besten nach dem Ort suchen, eine Postleitzahl muss genau die des Markts sein. |
| Vorschau steht auf `0` | Der Händler hat die nächste Woche noch nicht veröffentlicht oder bietet keine Vorschau an. |
| Karte zeigt nach einem Update den alten Stand | Browser-Cache leeren oder die App neu starten. |

Für Fehlerberichte hilft die Diagnose-Datei: **Einstellungen → Geräte & Dienste → SmartOffers → ⋮ → Diagnose
herunterladen**.

## Datenschutz

- Anfragen gehen nur an den jeweiligen Händler. Prospekt- und Produktbilder lädt dein Browser direkt von dessen Servern.
- eBons werden nur lokal gelesen. In der Karte hochgeladene PDFs werden nicht aufbewahrt, nur das ausgewertete Ergebnis.
- Einzelne Einkäufe zeigt die Karte nur Administratoren. **Die Bonus-Sensoren sehen dagegen alle Benutzer.**
- Zertifikate und Auswertungen liegen unter `config/.storage/smart_offers/`, sind Teil der Home-Assistant-Backups und
  werden beim Entfernen gelöscht.
- Die Integration gibt sich nicht als App oder Browser aus und umgeht keine Sperren.

## Rechtliches

SmartOffers ist ein inoffizielles Projekt und wird von keinem der genannten Händler unterstützt oder geprüft. Alle Marken
gehören ihren Inhabern. Die genutzten Schnittstellen sind nicht öffentlich dokumentiert und können sich jederzeit ändern.
Ob die Nutzung mit den Bedingungen des jeweiligen Händlers vereinbar ist, musst du selbst prüfen. Alle Preise ohne Gewähr.

Veröffentlicht unter der [MIT-Lizenz](LICENSE).
