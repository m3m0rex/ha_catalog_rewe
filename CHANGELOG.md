# Changelog

## [1.2.0] – 2027-01-02

- Optionen: Die Dashboard-Karte lässt sich abschalten, wenn nur die Entitäten gebraucht werden
- Karte: **＋** übernimmt Markt, Preis, alten Preis, Bonus und Gültigkeit auf die Liste; mit SmartLists erscheinen sie dort als Schild

## [1.1.1] – 2027-01-01

- Vorschau-Sensoren stehen auf „unbekannt“ statt auf 0, solange ein Händler die nächste Woche noch nicht veröffentlicht hat
- REWE: Karte und Sensor nennen den Tag, ab dem die nächste Woche erscheint

## [1.1.0] – 2026-12-30

- REWE Bonus: Einkäufe lassen sich in der Karte einzeln oder alle löschen; das Guthaben bleibt erhalten
- Karte: Nach dem Hochladen von eBons bleibt der Reiter „Bonus“ geöffnet, auch wenn Home Assistant die Karte neu aufbaut

## [1.0.1] – 2026-12-30

- Karte: Das Suchfeld verliert beim Tippen nicht mehr den Fokus; auch die Scrollposition bleibt beim Aktualisieren erhalten

## [1.0.0] – 2026-12-30

- Neuer Anbieter **PENNY** (Wochenangebote samt PENNY-App-Preis, ohne Konto); Kategorien und Starttag kommen von der Angebotsseite
- Neuer Anbieter **Kaufland** (Angebote dieser und der nächsten Woche je Filiale, Kaufland-Card-Preise, Öffnungszeiten); Filialsuche nach PLZ, Ort oder Straße
- Neuer Anbieter **EDEKA** (Angebote der laufenden Woche je Markt, App-Preise, Öffnungszeiten)
- Neue Anbieter **NORMA** (mit Vorschau auf nächste Woche) und **denns BioMarkt**, beide mit App-Preisen und ohne Konto
- Neuer Anbieter **GLOBUS** (Prospekt zum Blättern, Angebote je Markthalle, mein-GLOBUS-Preise); die nächste Woche erscheint ab Donnerstag
- Neuer Anbieter **ALDI Nord** (Prospekt zum Blättern und Angebote beider Wochen)
- Prospekt zum Blättern jetzt auch für **ALDI SÜD**, **Lidl** und **Kaufland**
- Karte: App- und Kartenpreise erscheinen als „2,99 € mit App“ bzw. „mit Card“ statt als Bonus
- Karte: mehrere Märkte (`entries`), Suche über alle Märkte (`search_all`), Begriffe (`filter`), Kategorien (`categories`, `hide_categories`), Sortierung (`sort`), alter Preis mit Rabatt (`show_old_price`), Darstellung (`layout`, `max_items`, `hide`)
- Karte: Prospektseiten öffnen sich im Vollbild und lassen sich vergrößern
- Nach einem Update lädt der Browser die neue Karte von selbst

## [0.2.0]

- Umbau auf eine Provider-Architektur (ein Baustein je Supermarkt)
- Neuer Anbieter **Lidl** (Wochenangebote über den Schwarz-Prospektdienst, ohne Konto); live geprüft
- Neuer Anbieter **ALDI SÜD** (Wochenangebote über die öffentliche Shop-API, ohne Zertifikat); live gegen die echte API geprüft
- Karte: optionaler **＋**-Knopf je Angebot setzt es auf eine To-do-Liste (`add_to`)
- Neuer Knopf **Jetzt aktualisieren** je Eintrag
- Neues Logo im SmartLists-Stil (Einkaufstasche mit %)
- Umbenannt von „Catalog for REWE" zu **SmartOffers** (Domain `smart_offers`)

## [0.1.0]

- REWE: Prospekt, Angebote, Bonus-Aktionen und Vorschau je Markt
- REWE Bonus: Guthaben, gesammelter Bonus und genutzte Coupons aus eBons (PDF)
- Merkliste mit eigenem Sensor je Begriff
- Lovelace-Karte zum Blättern, mit Editor
