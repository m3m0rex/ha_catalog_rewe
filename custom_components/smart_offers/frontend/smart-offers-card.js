/* Lovelace-Karte „custom:smart-offers-card“: Prospekt blättern, Angebote durchsuchen, Bonus und eBons. Ohne Abhängigkeiten, alles per textContent. */
const TEXTS = {
  de: {
    title: "Prospekt", leaflet: "Prospekt", offers: "Angebote", bonus: "Bonus", this_week: "Diese Woche", next_week: "Nächste Woche",
    search: "Angebote durchsuchen", all: "Alle Kategorien", only_bonus: "Nur mit Bonus", valid: "Gültig {from} – {until}", page: "Seite {n} von {total}",
    prev: "Zurückblättern", next: "Weiterblättern", no_pages: "Für diese Woche gibt es noch keinen Prospekt.", no_offers: "Keine passenden Angebote.",
    no_market: "Es ist noch kein Markt eingerichtet.", no_bonus: "REWE Bonus ist nicht eingerichtet oder nur für Administratoren sichtbar.",
    setup: "Einstellungen → Geräte & Dienste → Integration hinzufügen → „SmartOffers“", balance: "Guthaben", as_of: "Stand: letzter eBon vom {date}",
    no_balance: "Noch kein eBon mit Guthaben", upload: "eBons (PDF) hochladen", uploaded: "{n} von {total} eBons übernommen", receipts: "Einkäufe",
    earned: "+{v} Bonus", coupons: "Genutzte Coupons", failed: "Daten konnten nicht geladen werden.", bonus_label: "{v} Bonus", loyalty_label: "{v} mit {name}", cfg_title: "Überschrift", cfg_entry: "Markt (leer = Auswahl in der Karte)", cfg_views: "Bereiche", cfg_week: "Woche beim Öffnen", cfg_add: "Antippen setzt auf diese Liste", add: "Auf die Liste setzen", added: "Auf der Liste ({n})", desc: "Prospekt, Angebote und Bonus",
    not_an_ebon: "kein lesbarer REWE-eBon", too_large: "zu groß", other: "Fehler beim Hochladen", market: "Markt",
  },
  en: {
    title: "Leaflet", leaflet: "Leaflet", offers: "Offers", bonus: "Bonus", this_week: "This week", next_week: "Next week",
    search: "Search offers", all: "All categories", only_bonus: "Only with bonus", valid: "Valid {from} – {until}", page: "Page {n} of {total}",
    prev: "Previous page", next: "Next page", no_pages: "There is no leaflet for this week yet.", no_offers: "No matching offers.",
    no_market: "No store has been set up yet.", no_bonus: "REWE Bonus is not set up or only visible to administrators.",
    setup: "Settings → Devices & services → Add integration → “SmartOffers”", balance: "Balance", as_of: "As of the last eBon on {date}",
    no_balance: "No eBon with a balance yet", upload: "Upload eBons (PDF)", uploaded: "{n} of {total} eBons imported", receipts: "Purchases",
    earned: "+{v} bonus", coupons: "Coupons used", failed: "Data could not be loaded.", bonus_label: "{v} bonus", loyalty_label: "{v} with {name}", cfg_title: "Title", cfg_entry: "Store (empty = choose in the card)", cfg_views: "Sections", cfg_week: "Week shown first", cfg_add: "Tapping adds to this list", add: "Add to list", added: "On the list ({n})", desc: "Leaflet, offers and bonus",
    not_an_ebon: "not a readable REWE eBon", too_large: "too large", other: "upload failed", market: "Store",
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
.row { display:flex; justify-content:space-between; gap:12px; padding:3px 0; }
`;

const VIEWS = ["leaflet", "offers", "bonus"];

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

class CatalogReweCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._s = { tab: "leaflet", market: 0, week: 0, page: 0, query: "", category: "", onlyBonus: false };
    this._data = null;
    this._added = {};
    this._wide = false;
    this._resize = new ResizeObserver(([entry]) => {
      const wide = entry.contentRect.width >= 700;
      if (wide !== this._wide) { this._wide = wide; this._render(); }
    });
    this.addEventListener("keydown", (ev) => {
      if (this._s.tab !== "leaflet" || /^(INPUT|SELECT)$/.test(ev.composedPath()[0].tagName)) return;
      if (ev.key === "ArrowLeft") this._turn(-1);
      if (ev.key === "ArrowRight") this._turn(1);
    });
  }

  static getStubConfig() { return {}; }

  static async getConfigForm() {
    const t = TEXTS[(document.querySelector("home-assistant")?.hass?.language || "de").startsWith("de") ? "de" : "en"];
    const labels = { title: t.cfg_title, entry: t.cfg_entry, views: t.cfg_views, week: t.cfg_week, add_to: t.cfg_add };
    const select = (options, multiple = false) => ({ select: { multiple, mode: "list", options: options.map(([value, label]) => ({ value, label })) } });
    return {
      schema: [
        { name: "title", selector: { text: {} } },
        { name: "entry", selector: { config_entry: { integration: "smart_offers" } } },
        { name: "views", selector: select(VIEWS.map((v) => [v, t[v]]), true) },
        { name: "week", selector: select([["current", t.this_week], ["next", t.next_week]]) },
        { name: "add_to", selector: { entity: { domain: "todo" } } },
      ],
      computeLabel: (field) => labels[field.name],
    };
  }

  setConfig(config) {
    const views = config.views?.length ? config.views : VIEWS;
    if (!Array.isArray(views) || views.some((v) => !VIEWS.includes(v))) throw new Error(`views: ${VIEWS.join(", ")}`);
    if (config.week && !["current", "next"].includes(config.week)) throw new Error("week: current, next");
    this._config = config;
    this._views = VIEWS.filter((v) => views.includes(v));
    if (!this._views.includes(this._s.tab)) this._s.tab = this._views[0];
    this._s.week = config.week === "next" ? 1 : 0;
    this._s.market = 0;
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

  connectedCallback() { this._resize.observe(this); }

  disconnectedCallback() { this._resize.disconnect(); }

  get _markets() {
    const { markets } = this._data;
    return this._config.entry ? markets.filter((m) => m.id === this._config.entry) : markets;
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
      this._error = true;
    }
    this._render();
  }

  _set(patch) { Object.assign(this._s, patch); this._render(); }

  get _week() { return this._markets[this._s.market]?.weeks[this._s.week]; }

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
    this.shadowRoot.replaceChildren(
      h("style", {}, CSS),
      h("ha-card", {},
        this._config.title && h("h1", {}, this._config.title),
        this._views.length > 1 && h("div", { role: "tablist" }, this._views.map(tab)),
        h("main", {}, this._error ? h("p", { class: "empty" }, this._t("failed")) : !this._data ? "" : this._s.tab === "bonus" ? this._bonusView() : this._marketView())));
    const strip = this.shadowRoot.querySelector(".thumbs");
    if (strip) {
      strip.scrollLeft = thumbs || 0;
      const active = strip.querySelector("[aria-current=true]");
      if (active && (active.offsetLeft < strip.scrollLeft || active.offsetLeft + active.offsetWidth > strip.scrollLeft + strip.clientWidth)) strip.scrollLeft = active.offsetLeft - strip.clientWidth / 2;
    }
    const box = this.shadowRoot.querySelector(".scroll");
    if (box && scroll) box.scrollTop = scroll;
    if (focus) {
      const el = this.shadowRoot.querySelector(`[data-key="${CSS_escape(focus)}"]`);
      el?.focus({ preventScroll: true });
      if (el?.type === "search" && caret != null) el.setSelectionRange(caret, caret);
    }
  }

  _marketView() {
    const markets = this._markets, week = this._week;
    if (!week) return h("p", { class: "empty" }, this._t("no_market"), h("br"), h("span", { class: "muted" }, this._t("setup")));
    const seg = (n, label) => h("button", { "data-key": `week-${n}`, "aria-pressed": String(this._s.week === n), onclick: () => this._set({ week: n, page: 0, category: "" }) }, this._t(label));
    return [
      h("div", { class: "tools" },
        markets.length > 1 && h("select", { "data-key": "market", "aria-label": this._t("market"), onchange: (ev) => this._set({ market: +ev.target.value, page: 0, category: "" }) },
          markets.map((m, i) => h("option", { value: i, selected: i === this._s.market }, m.title))),
        h("div", { class: "seg" }, seg(0, "this_week"), seg(1, "next_week")),
        week.valid_until && h("span", { class: "muted" }, this._t("valid", { from: this._day(week.valid_from), until: this._day(week.valid_until) }))),
      this._s.tab === "leaflet" ? this._leafletView(week) : this._offersView(week)];
  }

  _leafletView(week) {
    const { pages } = week, shown = this._spread;
    if (!shown.length) return h("p", { class: "empty" }, this._t("no_pages"));
    const first = pages.indexOf(shown[0]), last = first + shown.length - 1;
    const label = this._t("page", { n: first === last ? first + 1 : `${first + 1}–${last + 1}`, total: pages.length });
    let startX = null;
    return [
      h("div", { class: `book${shown.length > 1 ? " two" : ""}`,
        ontouchstart: (ev) => { startX = ev.touches.length === 1 ? ev.touches[0].clientX : null; },
        ontouchend: (ev) => { if (startX == null) return; const dx = ev.changedTouches[0].clientX - startX; startX = null; if (Math.abs(dx) > 50) this._turn(dx < 0 ? 1 : -1); } },
        shown.map((p, i) => picture(p.image, this._t("page", { n: first + i + 1, total: pages.length }), { loading: "eager" }))),
      h("div", { class: "nav" },
        h("button", { "data-key": "prev", "aria-label": this._t("prev"), "aria-disabled": String(first === 0), onclick: () => this._turn(-1) }, "‹"),
        h("span", { "aria-live": "polite" }, label),
        h("button", { "data-key": "next", "aria-label": this._t("next"), "aria-disabled": String(last >= pages.length - 1), onclick: () => this._turn(1) }, "›")),
      h("div", { class: "thumbs" }, pages.map((p, i) => h("button", { "data-key": `page-${i}`, "aria-label": this._t("page", { n: i + 1, total: pages.length }), "aria-current": String(shown.includes(p)), onclick: () => this._set({ page: i }) }, picture(p.thumbnail, ""))))];
  }

  _offersView(week) {
    const s = this._s, words = s.query.toLowerCase().split(/\s+/).filter(Boolean);
    const categories = [...new Set(week.offers.map((o) => o.category).filter(Boolean))];
    const list = week.offers.filter((o) => (!s.category || o.category === s.category) && (!s.onlyBonus || o.loyalty_bonus_value)
      && words.every((w) => `${o.product} ${o.brand || ""} ${o.base_price || ""} ${o.category || ""}`.toLowerCase().includes(w)));
    return [
      h("div", { class: "tools" },
        h("input", { type: "search", "data-key": "search", value: s.query, placeholder: this._t("search"), "aria-label": this._t("search"), oninput: (ev) => this._set({ query: ev.target.value }) }),
        h("select", { "data-key": "category", "aria-label": this._t("all"), onchange: (ev) => this._set({ category: ev.target.value }) },
          h("option", { value: "" }, this._t("all")), categories.map((c) => h("option", { value: c, selected: c === s.category }, c))),
        h("label", {}, h("input", { type: "checkbox", "data-key": "only-bonus", checked: s.onlyBonus, onchange: (ev) => this._set({ onlyBonus: ev.target.checked }) }), this._t("only_bonus"))),
      list.length ? h("div", { class: "grid scroll" }, list.map((o) => this._offer(o))) : h("p", { class: "empty" }, this._t("no_offers"))];
  }

  _offer(o) {
    const cent = /cent|ct/i.test(o.loyalty_bonus_type || ""), pct = /pro|perc|%/i.test(o.loyalty_bonus_type || "");
    const bonus = o.loyalty_bonus_value && (pct ? `${o.loyalty_bonus_value} %` : this._money(cent ? o.loyalty_bonus_value / 100 : o.loyalty_bonus_value));
    const count = this._added[o.product] || 0;
    return h("article", { class: "card offer" },
      h("div", { class: "pic" }, safeUrl(o.picture_link) && picture(o.picture_link, "")),
      this._config.add_to && h("button", { class: `add${count ? " on" : ""}`, "aria-label": count ? this._t("added", { n: count }) : this._t("add"), onclick: (ev) => { ev.stopPropagation(); this._add(o); } }, count ? `✓${count > 1 ? " " + count : ""}` : "+"),
      h("span", { class: "name" }, o.product),
      h("small", { class: "muted" }, o.base_price || ""),
      o.loyalty_price != null ? h("span", { class: "badge" }, this._t("loyalty_label", { v: this._money(o.loyalty_price), name: o.loyalty_name || "App" }))
        : bonus && h("span", { class: "badge" }, this._t("bonus_label", { v: bonus })),
      o.price != null && h("span", { class: "price" }, this._money(o.price)));
  }

  _add(o) {
    this._added = { ...this._added, [o.product]: (this._added[o.product] || 0) + 1 };
    if (this._hass && this._config.add_to) {
      this._hass.callService("todo", "add_item", { entity_id: this._config.add_to, item: o.product }).catch(() => {});
    }
    this._render();
  }

  _bonusView() {
    const b = this._data.bonus;
    if (!b) return h("p", { class: "empty" }, this._t("no_bonus"), h("br"), h("span", { class: "muted" }, this._t("setup")));
    return [
      h("section", { class: "card" },
        h("div", {}, this._t("balance")),
        b.balance != null ? h("div", { class: "big" }, this._money(b.balance)) : null,
        h("div", { class: "muted" }, b.balance != null ? this._t("as_of", { date: this._day(b.as_of) }) : this._t("no_balance")),
        h("label", { class: "upload" }, this._t("upload"), h("input", { type: "file", accept: "application/pdf,.pdf", multiple: true, onchange: (ev) => this._upload([...ev.target.files]) })),
        h("div", { role: "status" }, this._status || "")),
      b.receipts.length ? h("h2", {}, this._t("receipts")) : null,
      h("div", { class: "scroll" }, b.receipts.map((r) => h("details", { class: "card" },
        h("summary", {}, this._day(r.date), r.bonus_earned > 0 && h("span", { class: "badge" }, this._t("earned", { v: this._money(r.bonus_earned) })), h("b", {}, this._money(r.total))),
        r.coupons.length ? h("h2", {}, this._t("coupons")) : null,
        r.coupons.map((c) => h("div", { class: "row" }, h("span", {}, c.title), h("span", {}, this._money(c.value)))),
        r.coupons.length ? h("hr") : null,
        r.items.map((i) => h("div", { class: "row" }, h("span", {}, i.name), h("span", {}, this._money(i.price)))))))];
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
    await this._load();
  }
}

const CSS_escape = (value) => window.CSS.escape(value);
if (!customElements.get("smart-offers-card")) {
  customElements.define("smart-offers-card", CatalogReweCard);
  const de = (navigator.language || "de").startsWith("de");
  (window.customCards = window.customCards || []).push({
    type: "smart-offers-card", name: de ? "Supermarkt-Prospekt" : "Supermarket leaflet", description: TEXTS[de ? "de" : "en"].desc, preview: true,
    documentationURL: "https://github.com/m3m0rex/ha_smartoffers",
  });
}
