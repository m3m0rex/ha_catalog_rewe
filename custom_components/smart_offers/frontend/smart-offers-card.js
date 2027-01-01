/* Lovelace-Karte „custom:smart-offers-card“: Prospekt blättern, Angebote durchsuchen, Bonus und eBons. Ohne Abhängigkeiten, alles per textContent. */
const TEXTS = {
  de: {
    title: "Prospekt", leaflet: "Prospekt", offers: "Angebote", bonus: "Bonus", this_week: "Diese Woche", next_week: "Nächste Woche",
    search: "Angebote durchsuchen", all: "Alle Kategorien", only_bonus: "Nur Bonus- und App-Preise", valid: "Gültig {from} – {until}", page: "Seite {n} von {total}",
    prev: "Zurückblättern", next: "Weiterblättern", no_pages: "Für diese Woche gibt es noch keinen Prospekt.", no_offers: "Keine passenden Angebote.",
    no_preview: "Für die nächste Woche gibt es noch keine Angebote.", from_day: "Die nächste Woche erscheint voraussichtlich ab {day}.",
    no_market: "Es ist noch kein Markt eingerichtet.", no_bonus: "REWE Bonus ist nicht eingerichtet oder nur für Administratoren sichtbar.",
    setup: "Einstellungen → Geräte & Dienste → Integration hinzufügen → „SmartOffers“", balance: "Guthaben", as_of: "Stand: letzter eBon vom {date}",
    no_balance: "Noch kein eBon mit Guthaben", upload: "eBons (PDF) hochladen", uploaded: "{n} von {total} eBons übernommen", receipts: "Einkäufe",
    from: "ab {day}", until: "bis {day}", del: "Einkauf löschen", del_all: "Alle Einkäufe löschen", del_sure: "Wirklich löschen?", del_hint: "Das Guthaben bleibt erhalten.", del_failed: "Löschen fehlgeschlagen",
    earned: "+{v} Bonus", coupons: "Genutzte Coupons", failed: "Daten konnten nicht geladen werden.", bonus_label: "{v} Bonus", loyalty_label: "{v} mit {name}", cfg_title: "Überschrift", cfg_views: "Bereiche", cfg_week: "Woche beim Öffnen", cfg_add: "Antippen setzt auf diese Liste", add: "Auf die Liste setzen", added: "Auf der Liste ({n})", desc: "Prospekt, Angebote und Bonus",
    not_an_ebon: "kein lesbarer REWE-eBon", too_large: "zu groß", other: "Fehler beim Hochladen", market: "Markt",
    all_markets: "Alle Märkte", more: "Weitere anzeigen ({n})", zoom: "{page} vergrößern", close: "Schließen", old_price: "vorher {v}",
    sort: "Sortierung", sort_default: "Wie im Prospekt", sort_price: "Preis", sort_discount: "Rabatt", sort_name: "Name",
    cfg_entries: "Märkte (leer = alle)", cfg_search_all: "Angebote aller Märkte gemeinsam zeigen", cfg_filter: "Nur diese Begriffe (mit Komma trennen)",
    cfg_categories: "Nur diese Kategorien", cfg_hide_categories: "Kategorien ausblenden", cfg_sort: "Sortierung beim Öffnen", cfg_show_old_price: "Alten Preis und Rabatt zeigen",
    cfg_layout: "Darstellung der Angebote", layout_grid: "Kacheln", layout_list: "Kompakte Liste", layout_row: "Eine Zeile zum Wischen", cfg_max_items: "Höchstens so viele Angebote", cfg_hide: "Ausblenden",
    sec_offers: "Angebote", sec_look: "Aussehen", hide_market: "Marktauswahl", hide_week: "Wochenwahl", hide_valid: "Gültigkeit", hide_search: "Suche", hide_category: "Kategorien", hide_sort: "Sortierung", hide_bonus: "Bonus-Filter", hide_images: "Produktbilder", hide_thumbs: "Vorschaubilder im Prospekt",
  },
  en: {
    title: "Leaflet", leaflet: "Leaflet", offers: "Offers", bonus: "Bonus", this_week: "This week", next_week: "Next week",
    search: "Search offers", all: "All categories", only_bonus: "Only bonus and app prices", valid: "Valid {from} – {until}", page: "Page {n} of {total}",
    prev: "Previous page", next: "Next page", no_pages: "There is no leaflet for this week yet.", no_offers: "No matching offers.",
    no_preview: "There are no offers for next week yet.", from_day: "Next week is expected to appear from {day}.",
    no_market: "No store has been set up yet.", no_bonus: "REWE Bonus is not set up or only visible to administrators.",
    setup: "Settings → Devices & services → Add integration → “SmartOffers”", balance: "Balance", as_of: "As of the last eBon on {date}",
    no_balance: "No eBon with a balance yet", upload: "Upload eBons (PDF)", uploaded: "{n} of {total} eBons imported", receipts: "Purchases",
    from: "from {day}", until: "until {day}", del: "Delete purchase", del_all: "Delete all purchases", del_sure: "Really delete?", del_hint: "The balance is kept.", del_failed: "Deleting failed",
    earned: "+{v} bonus", coupons: "Coupons used", failed: "Data could not be loaded.", bonus_label: "{v} bonus", loyalty_label: "{v} with {name}", cfg_title: "Title", cfg_views: "Sections", cfg_week: "Week shown first", cfg_add: "Tapping adds to this list", add: "Add to list", added: "On the list ({n})", desc: "Leaflet, offers and bonus",
    not_an_ebon: "not a readable REWE eBon", too_large: "too large", other: "upload failed", market: "Store",
    all_markets: "All stores", more: "Show more ({n})", zoom: "Enlarge {page}", close: "Close", old_price: "was {v}",
    sort: "Sort by", sort_default: "As in the leaflet", sort_price: "Price", sort_discount: "Discount", sort_name: "Name",
    cfg_entries: "Stores (empty = all)", cfg_search_all: "Show offers of all stores together", cfg_filter: "Only these terms (separate with commas)",
    cfg_categories: "Only these categories", cfg_hide_categories: "Hide categories", cfg_sort: "Initial sorting", cfg_show_old_price: "Show old price and discount",
    cfg_layout: "Offer layout", layout_grid: "Tiles", layout_list: "Compact list", layout_row: "One row to swipe", cfg_max_items: "Maximum number of offers", cfg_hide: "Hide",
    sec_offers: "Offers", sec_look: "Appearance", hide_market: "Store selection", hide_week: "Week selection", hide_valid: "Validity", hide_search: "Search", hide_category: "Categories", hide_sort: "Sorting", hide_bonus: "Bonus filter", hide_images: "Product pictures", hide_thumbs: "Leaflet thumbnails",
  },
};

const CSS = `
:host { display:block; }
* { box-sizing:border-box; }
ha-card { height:100%; overflow:hidden; color:var(--primary-text-color,#212121); }
h1 { font-size:var(--ha-card-header-font-size,24px); font-weight:400; line-height:1.2; margin:0; padding:16px 16px 4px; }
button,select,input { font:inherit; color:inherit; }
button { cursor:pointer; background:none; border:0; min-height:44px; min-width:44px; padding:0 14px; border-radius:8px; }
button:focus-visible,select:focus-visible,input:focus-visible { outline:2px solid currentColor; outline-offset:-2px; }
[aria-disabled=true] { opacity:.35; cursor:default; }
[role=tablist] { display:flex; padding:0 8px; overflow-x:auto; border-bottom:1px solid var(--divider-color,#ddd); }
[role=tab] { border-radius:0; border-bottom:3px solid transparent; opacity:.8; }
[role=tab][aria-selected=true] { border-color:var(--primary-color,#03a9f4); opacity:1; font-weight:500; }
main { padding:16px; }
.scroll { max-height:min(640px,75vh); overflow-y:auto; }
.tools { display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin-bottom:12px; }
.tools select,.tools input[type=search] { min-height:44px; min-width:0; max-width:100%; padding:0 12px; border:1px solid var(--divider-color,#ddd); border-radius:8px; background:var(--card-background-color,#fff); }
.tools input[type=search] { flex:1 1 200px; }
.tools label { display:inline-flex; align-items:center; gap:6px; min-height:44px; }
.seg { display:inline-flex; border:1px solid var(--divider-color,#ddd); border-radius:8px; background:var(--card-background-color,#fff); overflow:hidden; }
.seg button { border-radius:0; }
.seg [aria-pressed=true] { background:var(--primary-color,#03a9f4); color:var(--text-primary-color,#fff); }
.muted { color:var(--secondary-text-color,#666); }
.empty { padding:48px 16px; text-align:center; }
.book { display:flex; justify-content:center; gap:2px; touch-action:pan-y; }
.book img { display:block; min-width:0; max-width:100%; max-height:75vh; object-fit:contain; background:#fff; box-shadow:0 2px 8px rgba(0,0,0,.25); }
.book.two img { max-width:50%; }
.nav { display:flex; justify-content:center; align-items:center; gap:12px; margin:12px 0; }
.nav button { font-size:24px; background:var(--card-background-color,#fff); border:1px solid var(--divider-color,#ddd); }
.thumbs { display:flex; gap:6px; overflow-x:auto; padding:4px; }
.thumbs button { flex:none; padding:0; min-width:56px; height:80px; border:2px solid transparent; border-radius:4px; overflow:hidden; }
.thumbs button[aria-current=true] { border-color:var(--primary-color,#03a9f4); }
.thumbs img { height:100%; display:block; }
.grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(min(140px,100%),1fr)); gap:12px; }
.card { background:var(--card-background-color,#fff); border:1px solid var(--divider-color,#e0e0e0); border-radius:12px; padding:12px; min-width:0; overflow-wrap:anywhere; }
.offer { display:flex; flex-direction:column; gap:4px; }
.offer { position:relative; }
.add { position:absolute; top:8px; right:8px; width:40px; height:40px; min-width:0; padding:0; border-radius:50%; font-size:26px; line-height:1; display:flex; align-items:center; justify-content:center; background:var(--primary-color,#03a9f4); color:var(--text-primary-color,#fff); box-shadow:0 1px 4px rgba(0,0,0,.3); z-index:1; }
.add.on { background:var(--success-color,#43a047); font-size:16px; font-weight:700; gap:2px; }
.offer .pic { height:110px; display:flex; align-items:center; justify-content:center; background:#fff; border-radius:8px; }
.offer img { max-width:100%; max-height:110px; object-fit:contain; }
.offer .name { font-weight:500; }
.offer small { flex:1; line-height:1.35; }
.offer .info { flex:1; min-width:0; display:flex; flex-direction:column; gap:4px; }
.offer .cost { display:flex; flex-wrap:wrap; align-items:baseline; gap:2px 8px; }
.offer .cost s { color:var(--secondary-text-color,#666); font-size:14px; }
.offer .cut { font-size:13px; font-weight:600; color:var(--error-color,#c62828); }
.offer .store { font-size:13px; font-weight:500; color:var(--secondary-text-color,#666); }
.grid .nopic .info, .strip .nopic .info { padding-right:44px; }
.strip { display:flex; gap:12px; overflow-x:auto; padding-bottom:8px; scroll-snap-type:x proximity; }
.strip .name, .strip small { display:-webkit-box; -webkit-box-orient:vertical; -webkit-line-clamp:3; overflow:hidden; }
.strip .offer small { flex:none; }
.strip > * { flex:0 0 160px; scroll-snap-align:start; }
.list .offer { flex-direction:row; align-items:center; gap:12px; padding:8px 0; border:0; border-bottom:1px solid var(--divider-color,#e0e0e0); border-radius:0; }
.list .offer .pic { flex:none; width:52px; height:52px; }
.list .offer .pic img { max-height:52px; }
.list .offer .info { gap:2px; }
.list .offer .cost { flex:none; max-width:40%; flex-direction:column; align-items:flex-end; gap:0; }
.list .offer .add { position:static; flex:none; order:1; margin-right:4px; }
.more { display:block; margin:12px auto 0; border:1px solid var(--divider-color,#ddd); }
.book img { cursor:zoom-in; }
.book img:focus-visible { outline:3px solid var(--primary-color,#03a9f4); }
dialog { width:100vw; height:100vh; height:100dvh; max-width:none; max-height:none; margin:0; padding:0; border:0; background:#111; color:#fff; }
dialog[open] { display:flex; flex-direction:column; }
dialog .bar { display:flex; align-items:center; justify-content:center; gap:12px; padding:4px 8px; }
dialog .bar button { font-size:26px; }
dialog .bar .close { margin-left:auto; }
dialog .bar .fill { margin-right:auto; width:44px; }
dialog .stage { flex:1; min-height:0; overflow:auto; display:flex; }
dialog .stage img { margin:auto; max-width:100%; max-height:100%; object-fit:contain; cursor:zoom-in; }
dialog .stage.big img { max-width:none; max-height:none; cursor:zoom-out; }
.price { font-size:20px; font-weight:700; }
.badge { align-self:flex-start; padding:2px 8px; border-radius:6px; font-size:13px; font-weight:600; background:var(--warning-color,#ffa600); color:#1c1300; }
.big { font-size:40px; font-weight:700; }
.upload { display:inline-flex; align-items:center; min-height:44px; padding:0 16px; margin-top:12px; border-radius:8px; cursor:pointer; background:var(--primary-color,#03a9f4); color:var(--text-primary-color,#fff); }
.upload:focus-within { outline:2px solid var(--primary-text-color,#212121); outline-offset:2px; }
.upload input { position:absolute; opacity:0; width:1px; height:1px; }
h2 { font-size:18px; font-weight:500; margin:24px 0 8px; }
details.card { margin-bottom:8px; }
summary { display:flex; flex-wrap:wrap; gap:4px 12px; cursor:pointer; min-height:28px; align-items:center; }
summary b { margin-left:auto; }
.del { border:1px solid var(--divider-color,#ddd); margin-top:8px; }
.del.sure { background:var(--error-color,#c62828); border-color:transparent; color:#fff; }
.row { display:flex; justify-content:space-between; gap:12px; padding:3px 0; }
`;

const VIEWS = ["leaflet", "offers", "bonus"];
const LAYOUTS = ["grid", "list", "row"];
const SORTS = ["default", "price", "discount", "name"];
const HIDE = ["market", "week", "valid", "search", "category", "sort", "bonus", "images", "thumbs"];
const STEP = 200; // so viele Angebote auf einmal, damit große Märkte flüssig bleiben

const terms = (value) => (Array.isArray(value) ? value : String(value ?? "").split(",")).map((v) => String(v).trim().toLowerCase()).filter(Boolean);
const wordsOf = (text) => ` ${String(text || "").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim()}`;
// „Obst“ trifft „Obst & Gemüse“, „Wein“ aber nicht „Schwein“
const inCategories = (offer, list) => list.some((c) => wordsOf(offer.category).includes(wordsOf(c)));
const discount = (o) => (o.old_price > o.price && o.price > 0 ? 1 - o.price / o.old_price : 0);
const cost = (o) => o.price ?? o.loyalty_price ?? Infinity;

const h = (tag, props = {}, ...kids) => {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value == null || value === false) continue;
    if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
    else el.setAttribute(key, value === true ? "" : value);
  }
  el.append(...kids.flat(Infinity).filter((k) => k != null && k !== false));
  return el;
};
const safeUrl = (url) => (typeof url === "string" && url.startsWith("https://") ? url : null);
const picture = (url, alt, extra = {}) => h("img", { src: safeUrl(url), alt, loading: "lazy", referrerpolicy: "no-referrer", ...extra });

// Home Assistant baut Karten nach einem Verbindungsabbruch neu auf, am Handy oft schon durch die Dateiauswahl.
// Damit man dabei nicht wieder auf dem ersten Reiter landet, merkt sich der Browser die Stelle eine Weile.
const PLACES = "smart-offers-card", KEEP = 30 * 60 * 1000;
const places = () => {
  try {
    return Object.fromEntries(Object.entries(JSON.parse(localStorage.getItem(PLACES)) || {}).filter(([, p]) => Date.now() - p.at < KEEP));
  } catch (err) { return {}; }
};
const CARDS = new Set();

class SmartOffersCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._s = { tab: "leaflet", market: 0, week: 0, page: 0, query: "", category: "", onlyBonus: false, sort: "default", limit: 0 };
    this._data = null;
    // Der Rahmen bleibt bestehen: Ein neuer ha-card zeigt seinen Inhalt erst verzögert, Fokus und Scrollposition gingen verloren
    this._root = h("ha-card");
    this._zoom = h("dialog", { onclose: () => { this._zoomPage = null; } });
    this.shadowRoot.append(h("style", {}, CSS), this._root, this._zoom);
    this._added = {};
    this._open = new Set();
    this._wide = false;
    this._resize = new ResizeObserver(([entry]) => {
      const wide = entry.contentRect.width >= 700;
      if (wide !== this._wide) { this._wide = wide; this._render(); }
    });
    this.addEventListener("keydown", (ev) => {
      if (this._s.tab !== "leaflet" || /^(INPUT|SELECT)$/.test(ev.composedPath()[0].tagName)) return;
      const dir = { ArrowLeft: -1, ArrowRight: 1 }[ev.key];
      if (dir) { if (this._zoom.open) this._zoomTo(this._zoomPage + dir); else this._turn(dir); }
    });
  }

  static getStubConfig() { return {}; }

  static async getConfigForm() {
    const t = TEXTS[(document.querySelector("home-assistant")?.hass?.language || "de").startsWith("de") ? "de" : "en"];
    const hass = document.querySelector("home-assistant")?.hass;
    const { markets } = await hass.callWS({ type: "smart_offers/catalog" }).catch(() => ({ markets: [] }));
    const categories = [...new Set(markets.flatMap((m) => m.weeks.flatMap((w) => w.offers.map((o) => o.category))).filter(Boolean))].sort((x, y) => x.localeCompare(y));
    const select = (options, extra = {}) => ({ select: { mode: "list", ...extra, options: options.map(([value, label]) => ({ value, label })) } });
    const category = select(categories.map((c) => [c, c]), { multiple: true, custom_value: true, mode: "dropdown" });
    return {
      schema: [
        { name: "title", selector: { text: {} } },
        { name: "entries", selector: select(markets.map((m) => [m.id, m.title]), { multiple: true }) },
        { name: "views", selector: select(VIEWS.map((v) => [v, t[v]]), { multiple: true }) },
        { name: "week", selector: select([["current", t.this_week], ["next", t.next_week]]) },
        { name: "add_to", selector: { entity: { domain: "todo" } } },
        { name: "", type: "expandable", flatten: true, title: t.sec_offers, schema: [
          { name: "search_all", selector: { boolean: {} } },
          { name: "filter", selector: { text: {} } },
          { name: "categories", selector: category },
          { name: "hide_categories", selector: category },
          { name: "sort", selector: select(SORTS.map((v) => [v, t[`sort_${v}`]]), { mode: "dropdown" }) },
          { name: "show_old_price", default: true, selector: { boolean: {} } },
        ] },
        { name: "", type: "expandable", flatten: true, title: t.sec_look, schema: [
          { name: "layout", selector: select(LAYOUTS.map((v) => [v, t[`layout_${v}`]])) },
          { name: "max_items", selector: { number: { min: 1, max: 500, mode: "box" } } },
          { name: "hide", selector: select(HIDE.map((v) => [v, t[`hide_${v}`]]), { multiple: true }) },
        ] },
      ],
      computeLabel: (field) => field.title || t[field.name === "add_to" ? "cfg_add" : `cfg_${field.name}`],
    };
  }

  setConfig(config) {
    const views = config.views?.length ? config.views : VIEWS;
    if (!Array.isArray(views) || views.some((v) => !VIEWS.includes(v))) throw new Error(`views: ${VIEWS.join(", ")}`);
    if (config.week && !["current", "next"].includes(config.week)) throw new Error("week: current, next");
    if (config.layout && !LAYOUTS.includes(config.layout)) throw new Error(`layout: ${LAYOUTS.join(", ")}`);
    if (config.sort && !SORTS.includes(config.sort)) throw new Error(`sort: ${SORTS.join(", ")}`);
    const hide = terms(config.hide);
    if (hide.some((v) => !HIDE.includes(v))) throw new Error(`hide: ${HIDE.join(", ")}`);
    this._config = config;
    this._hide = new Set(hide);
    this._entries = config.entries?.length ? [config.entries].flat() : config.entry ? [config.entry] : null;
    this._views = VIEWS.filter((v) => views.includes(v));
    if (!this._views.includes(this._s.tab)) this._s.tab = this._views[0];
    this._s.week = config.week === "next" ? 1 : 0;
    Object.assign(this._s, { market: config.search_all ? "all" : 0, sort: config.sort || "default", limit: 0 });
    this._key = location.pathname + JSON.stringify(config);
    const place = places()[this._key];
    if (place && this._views.includes(place.state.tab)) { Object.assign(this._s, place.state); this._status = place.status; }
    this._render();
  }

  getCardSize() { return 10; }

  getGridOptions() { return { columns: 12, min_columns: 6 }; }

  set hass(hass) {
    this._hass = hass;
    // Nur neu laden, wenn sich an den eigenen Entitäten etwas geändert hat
    const own = Object.values(hass.entities || {}).filter((e) => e.platform === "smart_offers").map((e) => hass.states[e.entity_id]);
    if (this._own && own.length === this._own.length && own.every((s, i) => s === this._own[i])) return;
    this._own = own;
    this._load();
  }

  connectedCallback() { this._resize.observe(this); CARDS.add(this); }

  disconnectedCallback() { this._resize.disconnect(); CARDS.delete(this); }

  get _markets() {
    const { markets } = this._data;
    return this._entries ? markets.filter((m) => this._entries.includes(m.id)) : markets;
  }

  get _lang() { return (this._hass?.language || "de").startsWith("de") ? "de" : "en"; }

  _t(key, values = {}) { return TEXTS[this._lang][key].replace(/\{(\w+)\}/g, (_, k) => values[k] ?? ""); }

  _money(value) { return new Intl.NumberFormat(this._lang, { style: "currency", currency: "EUR" }).format(value); }

  _day(iso) { return iso ? new Date(`${iso.slice(0, 10)}T12:00:00`).toLocaleDateString(this._lang, { day: "2-digit", month: "2-digit", year: "numeric" }) : "?"; }

  async _load() {
    try {
      this._data = await this._hass.callWS({ type: "smart_offers/catalog" });
      this._error = false;
      if (this._s.market >= this._markets.length) this._s.market = 0;
    } catch (err) {
      this._error = !this._data; // vorhandene Daten bei einer kurzen Störung stehen lassen
    }
    this._render();
  }

  _set(patch) { Object.assign(this._s, patch); this._confirm = null; this._remember(); this._render(); }

  _remember() {
    try { localStorage.setItem(PLACES, JSON.stringify({ ...places(), [this._key]: { at: Date.now(), state: this._s, status: this._status } })); } catch (err) { /* ohne Speicher geht es auch */ }
  }

  // „Alle Märkte“ gibt es nur bei den Angeboten; der Prospekt zeigt dann den ersten Markt
  get _all() { return this._s.market === "all" && this._s.tab === "offers" && this._markets.length > 1; }

  get _week() {
    if (this._all) return { offers: this._markets.flatMap((m) => m.weeks[this._s.week].offers.map((o) => ({ ...o, store: m.title, chain: m.store }))), pages: [] };
    return this._markets[this._s.market === "all" ? 0 : this._s.market]?.weeks[this._s.week];
  }

  // Breiter Bildschirm: Titelseite allein, danach Doppelseiten
  get _spread() {
    const pages = this._week?.pages || [];
    if (!this._wide || this._s.page === 0) return pages.slice(this._s.page, this._s.page + 1);
    const start = this._s.page % 2 ? this._s.page : this._s.page - 1;
    return pages.slice(start, start + 2);
  }

  _turn(dir) {
    const pages = this._week?.pages || [], shown = this._spread;
    if (!shown.length) return;
    const page = dir > 0 ? pages.indexOf(shown[shown.length - 1]) + 1 : Math.max(0, pages.indexOf(shown[0]) - 1);
    if (page < pages.length && page !== this._s.page) this._set({ page });
  }

  _render() {
    if (!this._hass || !this._config) return;
    const focus = this.shadowRoot.activeElement?.dataset?.key;
    const caret = this.shadowRoot.activeElement?.selectionStart;
    const thumbs = this.shadowRoot.querySelector(".thumbs")?.scrollLeft;
    const tab = (id) => h("button", { role: "tab", "data-key": `tab-${id}`, "aria-selected": String(this._s.tab === id), onclick: () => this._set({ tab: id }) }, this._t(id));
    const scroll = this.shadowRoot.querySelector(".scroll")?.scrollTop;
    const across = this.shadowRoot.querySelector(".strip")?.scrollLeft;
    this._root.replaceChildren(
      ...[this._config.title && h("h1", {}, this._config.title),
        this._views.length > 1 && h("div", { role: "tablist" }, this._views.map(tab)),
        h("main", {}, this._error ? h("p", { class: "empty" }, this._t("failed")) : !this._data ? "" : this._s.tab === "bonus" ? this._bonusView() : this._marketView())].filter(Boolean));
    const strip = this.shadowRoot.querySelector(".thumbs");
    if (strip) {
      strip.scrollLeft = thumbs || 0;
      const active = strip.querySelector("[aria-current=true]");
      if (active && (active.offsetLeft < strip.scrollLeft || active.offsetLeft + active.offsetWidth > strip.scrollLeft + strip.clientWidth)) strip.scrollLeft = active.offsetLeft - strip.clientWidth / 2;
    }
    const box = this.shadowRoot.querySelector(".scroll");
    if (box && scroll) box.scrollTop = scroll;
    const row = this.shadowRoot.querySelector(".strip");
    if (row && across) row.scrollLeft = across;
    if (focus) {
      const el = this.shadowRoot.querySelector(`[data-key="${CSS_escape(focus)}"]`);
      el?.focus({ preventScroll: true });
      if (el?.type === "search" && caret != null) el.setSelectionRange(caret, caret);
    }
  }

  _marketView() {
    const markets = this._markets, week = this._week;
    if (!week) return h("p", { class: "empty" }, this._t("no_market"), h("br"), h("span", { class: "muted" }, this._t("setup")));
    const seg = (n, label) => h("button", { "data-key": `week-${n}`, "aria-pressed": String(this._s.week === n), onclick: () => this._set({ week: n, page: 0, category: "", limit: 0 }) }, this._t(label));
    return [
      h("div", { class: "tools" },
        markets.length > 1 && !this._hide.has("market") && h("select", { "data-key": "market", "aria-label": this._t("market"), onchange: (ev) => this._set({ market: ev.target.value === "all" ? "all" : +ev.target.value, page: 0, category: "", limit: 0 }) },
          this._config.search_all && this._s.tab === "offers" && h("option", { value: "all", selected: this._all }, this._t("all_markets")),
          markets.map((m, i) => h("option", { value: i, selected: i === this._s.market }, m.title))),
        !this._hide.has("week") && h("div", { class: "seg" }, seg(0, "this_week"), seg(1, "next_week")),
        week.valid_until && !this._hide.has("valid") && h("span", { class: "muted" }, this._t("valid", { from: this._day(week.valid_from), until: this._day(week.valid_until) }))),
      this._s.tab === "leaflet" ? this._leafletView(week) : this._offersView(week)];
  }

  _empty(week, text) {
    if (this._s.week !== 1 || week.offers.length) return this._t(text);
    if (!week.available_from) return this._t(text === "no_offers" ? "no_preview" : text);
    return this._t("from_day", { day: new Date(`${week.available_from}T12:00:00`).toLocaleDateString(this._lang, { weekday: "long", day: "numeric", month: "long" }) });
  }

  _leafletView(week) {
    const { pages } = week, shown = this._spread;
    if (!shown.length) return h("p", { class: "empty" }, this._empty(week, "no_pages"));
    const first = pages.indexOf(shown[0]), last = first + shown.length - 1;
    const label = this._t("page", { n: first === last ? first + 1 : `${first + 1}–${last + 1}`, total: pages.length });
    let startX = null;
    return [
      h("div", { class: `book${shown.length > 1 ? " two" : ""}`,
        ontouchstart: (ev) => { startX = ev.touches.length === 1 ? ev.touches[0].clientX : null; },
        ontouchend: (ev) => { if (startX == null) return; const dx = ev.changedTouches[0].clientX - startX; startX = null; if (Math.abs(dx) > 50) this._turn(dx < 0 ? 1 : -1); } },
        shown.map((p, i) => picture(p.image, this._t("page", { n: first + i + 1, total: pages.length }), {
          loading: "eager", role: "button", tabindex: "0", "data-key": `zoom-${first + i}`, "aria-label": this._t("zoom", { page: this._t("page", { n: first + i + 1, total: pages.length }) }),
          onclick: () => this._zoomTo(first + i), onkeydown: (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); this._zoomTo(first + i); } } }))),
      h("div", { class: "nav" },
        h("button", { "data-key": "prev", "aria-label": this._t("prev"), "aria-disabled": String(first === 0), onclick: () => this._turn(-1) }, "‹"),
        h("span", { "aria-live": "polite" }, label),
        h("button", { "data-key": "next", "aria-label": this._t("next"), "aria-disabled": String(last >= pages.length - 1), onclick: () => this._turn(1) }, "›")),
      !this._hide.has("thumbs") && h("div", { class: "thumbs" }, pages.map((p, i) => h("button", { "data-key": `page-${i}`, "aria-label": this._t("page", { n: i + 1, total: pages.length }), "aria-current": String(shown.includes(p)), onclick: () => this._set({ page: i }) }, picture(p.thumbnail, ""))))];
  }

  // Prospektseite im Vollbild; Antippen schaltet zwischen „ganze Seite“ und Vergrößerung um
  _zoomTo(page) {
    const pages = this._week?.pages || [];
    if (!pages[page]) return;
    this._zoomPage = page;
    const label = this._t("page", { n: page + 1, total: pages.length });
    const nav = (dir, sign, text) => h("button", { "data-dir": dir, "aria-label": this._t(text), "aria-disabled": String(!pages[page + dir]), onclick: () => this._zoomTo(page + dir) }, sign);
    let startX = null;
    const stage = h("div", { class: "stage",
      ontouchstart: (ev) => { startX = ev.touches.length === 1 && !stage.classList.contains("big") ? ev.touches[0].clientX : null; },
      ontouchend: (ev) => { if (startX == null) return; const dx = ev.changedTouches[0].clientX - startX; startX = null; if (Math.abs(dx) > 50) this._zoomTo(page + (dx < 0 ? 1 : -1)); } });
    const image = picture(pages[page].image, label, { loading: "eager", onclick: (ev) => {
      const box = image.getBoundingClientRect(), x = (ev.clientX - box.left) / box.width, y = (ev.clientY - box.top) / box.height;
      const big = stage.classList.toggle("big");
      image.style.width = big ? `${Math.max(box.width * 2.2, image.naturalWidth)}px` : "";
      if (big) stage.scrollTo(image.offsetWidth * x - stage.clientWidth / 2, image.offsetHeight * y - stage.clientHeight / 2);
    } });
    stage.append(image);
    const focus = this.shadowRoot.activeElement?.dataset?.dir;
    this._zoom.replaceChildren(
      h("div", { class: "bar" }, h("span", { class: "fill" }), nav(-1, "‹", "prev"), h("span", { "aria-live": "polite" }, label), nav(1, "›", "next"),
        h("button", { class: "close", "aria-label": this._t("close"), onclick: () => this._zoom.close() }, "×")),
      stage);
    if (!this._zoom.open) this._zoom.showModal();
    if (focus) this._zoom.querySelector(`[data-dir="${focus}"]`)?.focus();
    if (page !== this._s.page) this._set({ page });
  }

  // Beim Tippen nur die Treffer erneuern; das Suchfeld bleibt unberührt (Bildschirmtastatur, Wortvorschläge)
  _search(query) {
    Object.assign(this._s, { query, limit: 0 });
    this._remember();
    this.shadowRoot.querySelector(".results")?.replaceWith(this._offersView(this._week).at(-1));
  }

  _offersView(week) {
    const s = this._s, c = this._config, shown = (name) => !this._hide.has(name);
    const words = s.query.toLowerCase().split(/\s+/).filter(Boolean);
    const only = terms(c.categories), without = terms(c.hide_categories), wanted = terms(c.filter);
    const text = (o) => `${o.product} ${o.brand || ""} ${o.base_price || ""} ${o.category || ""}`.toLowerCase();
    const base = week.offers.filter((o) => (!only.length || inCategories(o, only)) && !inCategories(o, without)
      && (!wanted.length || wanted.some((w) => `${o.product} ${o.brand || ""}`.toLowerCase().includes(w))));
    const categories = [...new Set(base.map((o) => o.category).filter(Boolean))];
    const list = base.filter((o) => (!s.category || o.category === s.category) && (!s.onlyBonus || o.loyalty_bonus_value || o.loyalty_price != null)
      && words.every((w) => text(o).includes(w)));
    const order = { price: (x, y) => cost(x) - cost(y) || 0, discount: (x, y) => discount(y) - discount(x), name: (x, y) => x.product.localeCompare(y.product, this._lang) }[s.sort];
    if (order) list.sort(order);
    const limit = s.limit || c.max_items || (c.layout === "row" ? 30 : STEP);
    const layout = { list: "list scroll", row: "strip" }[c.layout] || "grid scroll";
    return [
      ["search", "category", "sort", "bonus"].some(shown) && h("div", { class: "tools" },
        shown("search") && h("input", { type: "search", "data-key": "search", value: s.query, placeholder: this._t("search"), "aria-label": this._t("search"), oninput: (ev) => this._search(ev.target.value) }),
        shown("category") && h("select", { "data-key": "category", "aria-label": this._t("all"), onchange: (ev) => this._set({ category: ev.target.value, limit: 0 }) },
          h("option", { value: "" }, this._t("all")), categories.map((name) => h("option", { value: name, selected: name === s.category }, name))),
        shown("sort") && h("select", { "data-key": "sort", "aria-label": this._t("sort"), onchange: (ev) => this._set({ sort: ev.target.value, limit: 0 }) },
          SORTS.map((v) => h("option", { value: v, selected: v === s.sort }, this._t(`sort_${v}`)))),
        shown("bonus") && h("label", {}, h("input", { type: "checkbox", "data-key": "only-bonus", checked: s.onlyBonus, onchange: (ev) => this._set({ onlyBonus: ev.target.checked, limit: 0 }) }), this._t("only_bonus"))),
      h("div", { class: "results" }, list.length ? h("div", { class: layout }, list.slice(0, limit).map((o) => this._offer(o))) : h("p", { class: "empty" }, this._empty(week, "no_offers")),
        list.length > limit && h("button", { class: "more", "data-key": "more", onclick: () => this._set({ limit: limit + STEP }) }, this._t("more", { n: list.length - limit })))];
  }

  _offer(o) {
    const { value, percent } = this._credit(o), bonus = value && (percent ? `${value} %` : this._money(value));
    const count = this._added[o.product] || 0, image = !this._hide.has("images") && safeUrl(o.picture_link);
    const cut = this._config.show_old_price !== false ? Math.round(discount(o) * 100) : 0;
    return h("article", { class: `card offer${image ? "" : " nopic"}` },
      image && h("div", { class: "pic" }, picture(image, "")),
      this._config.add_to && h("button", { class: `add${count ? " on" : ""}`, "aria-label": count ? this._t("added", { n: count }) : this._t("add"), onclick: (ev) => { ev.stopPropagation(); this._add(o); } }, count ? `✓${count > 1 ? " " + count : ""}` : "+"),
      h("div", { class: "info" },
        o.store && h("span", { class: "store" }, o.store),
        h("span", { class: "name" }, o.product),
        h("small", { class: "muted" }, o.base_price || ""),
        o.loyalty_price != null ? h("span", { class: "badge" }, this._t("loyalty_label", { v: this._money(o.loyalty_price), name: o.loyalty_name || "App" }))
          : bonus && h("span", { class: "badge" }, this._t("bonus_label", { v: bonus }))),
      h("div", { class: "cost" },
        o.price != null && h("span", { class: "price" }, this._money(o.price)),
        cut > 0 && [h("s", { "aria-label": this._t("old_price", { v: this._money(o.old_price) }) }, this._money(o.old_price)), h("span", { class: "cut" }, `−${cut} %`)]));
  }

  async _add(o) {
    const count = (n) => { this._added = { ...this._added, [o.product]: Math.max(0, (this._added[o.product] || 0) + n) }; this._render(); };
    const entity_id = this._config.add_to, note = this._note(o);
    // Nicht jede Liste kann Notizen (TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM)
    const notes = (Number(this._hass.states[entity_id]?.attributes?.supported_features) & 64) !== 0;
    count(1);
    try {
      await this._hass.callService("todo", "add_item", { entity_id, item: o.product, ...(notes && note ? { description: note } : {}) });
    } catch (err) {
      count(-1);
    }
  }

  // Markt, Preis und Gültigkeit als Notiz: mit SmartLists in dessen Format (erscheint dort als Schild), sonst lesbar
  _note(o) {
    const store = o.chain || this._markets[this._s.market === "all" ? 0 : this._s.market]?.store;
    if (!store) return "";
    const price = o.price ?? o.loyalty_price, today = new Date().toLocaleDateString("sv");
    const soon = o.valid_from && o.valid_from > today, old = o.old_price > price ? o.old_price : null;
    const app = o.loyalty_price != null && o.price != null ? this._t("loyalty_label", { v: this._money(o.loyalty_price), name: o.loyalty_name || "App" }) : "";
    const { value, percent } = this._credit(o);
    if (this._hass.config?.components?.includes("smartlists")) {
      const data = { s: store, p: price ?? undefined, o: old ?? undefined, e: o.valid_until || undefined, v: soon ? o.valid_from : undefined, c: o.category ? o.category.slice(0, 60) : undefined,
        ...(value && !app ? { b: value, ...(percent ? { bk: "pct" } : {}) } : {}), a: Math.floor(Date.now() / 1000) };
      return [app, `⚙OFFER:${JSON.stringify(data)}`].filter(Boolean).join("\n");
    }
    return ["🏷️ " + store, price != null && this._money(price), app || (value && this._t("bonus_label", { v: percent ? `${value} %` : this._money(value) })),
      soon && this._t("from", { day: this._day(o.valid_from) }), o.valid_until && this._t("until", { day: this._day(o.valid_until) }), o.product].filter(Boolean).join(" · ");
  }

  // Bonus-Guthaben in Euro oder Prozent
  _credit(o) {
    const type = o.loyalty_bonus_type || "", percent = /pro|perc|%/i.test(type), value = Number(o.loyalty_bonus_value) || 0;
    return { percent, value: /cent|ct/i.test(type) && !percent ? value / 100 : value };
  }

  _bonusView() {
    const b = this._data.bonus;
    if (!b) return h("p", { class: "empty" }, this._t("no_bonus"), h("br"), h("span", { class: "muted" }, this._t("setup")));
    return [
      h("section", { class: "card" },
        h("div", {}, this._t("balance")),
        b.balance != null ? h("div", { class: "big" }, this._money(b.balance)) : null,
        h("div", { class: "muted" }, b.balance != null ? this._t("as_of", { date: this._day(b.as_of) }) : this._t("no_balance")),
        h("label", { class: "upload" }, this._t("upload"), h("input", { type: "file", accept: "application/pdf,.pdf", multiple: true, onclick: () => this._remember(), onchange: (ev) => this._upload([...ev.target.files]) })),
        h("div", { role: "status" }, this._status || "")),
      b.receipts.length ? h("h2", {}, this._t("receipts")) : null,
      h("div", { class: "scroll" }, b.receipts.map((r) => h("details", { class: "card", open: this._open.has(r.id), ontoggle: (ev) => this._open[ev.target.open ? "add" : "delete"](r.id) },
        h("summary", {}, this._day(r.date), r.bonus_earned > 0 && h("span", { class: "badge" }, this._t("earned", { v: this._money(r.bonus_earned) })), h("b", {}, this._money(r.total))),
        r.coupons.length ? h("h2", {}, this._t("coupons")) : null,
        r.coupons.map((c) => h("div", { class: "row" }, h("span", {}, c.title), h("span", {}, this._money(c.value)))),
        r.coupons.length ? h("hr") : null,
        r.items.map((i) => h("div", { class: "row" }, h("span", {}, i.name), h("span", {}, this._money(i.price)))),
        this._delButton(r.id, "del")))),
      b.receipts.length ? h("div", {}, this._delButton(null, "del_all"), " ", h("span", { class: "muted" }, this._t("del_hint"))) : null];
  }

  // Erst der zweite Tipp löscht
  _delButton(id, label) {
    const sure = this._confirm?.id === id;
    return h("button", { class: `del${sure ? " sure" : ""}`, "data-key": `del-${id}`, onclick: () => {
      if (sure) return this._delete(id);
      this._confirm = { id };
      this._render();
    } }, this._t(sure ? "del_sure" : label));
  }

  async _delete(id) {
    this._confirm = null;
    this._status = "";
    try {
      await this._hass.callWS({ type: "smart_offers/receipts/delete", receipt_id: id });
    } catch (err) {
      this._status = this._t("del_failed");
    }
    await this._load();
  }

  async _upload(files) {
    let done = 0;
    const errors = [];
    for (const file of files) {
      try {
        const resp = await this._hass.fetchWithAuth("/api/smart_offers/ebon", { method: "POST", headers: { "Content-Type": "application/pdf" }, body: file });
        if (resp.ok) { done += 1; continue; }
        const { message } = await resp.json().catch(() => ({}));
        errors.push(`${file.name}: ${this._t(["not_an_ebon", "too_large"].includes(message) ? message : "other")}`);
      } catch (err) {
        errors.push(`${file.name}: ${this._t("other")}`);
      }
    }
    this._status = [this._t("uploaded", { n: done, total: files.length }), ...errors].join(" · ");
    this._remember();
    // Wurde die Karte währenddessen neu aufgebaut, gehört das Ergebnis der neuen
    for (const card of new Set([this, ...CARDS])) {
      if (card._key === this._key) { card._status = this._status; card._load(); }
    }
  }
}

const CSS_escape = (value) => window.CSS.escape(value);
if (!customElements.get("smart-offers-card")) {
  customElements.define("smart-offers-card", SmartOffersCard);
  const de = (navigator.language || "de").startsWith("de");
  (window.customCards = window.customCards || []).push({
    type: "smart-offers-card", name: de ? "Supermarkt-Prospekt" : "Supermarket leaflet", description: TEXTS[de ? "de" : "en"].desc, preview: true,
    documentationURL: "https://github.com/m3m0rex/ha_smartoffers",
  });
}
