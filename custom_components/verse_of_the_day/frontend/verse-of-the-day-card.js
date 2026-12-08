/*
 * Verse of the Day card -- shipped with the Bible Verse of the Day
 * integration and loaded automatically, no HACS frontend plugin needed.
 *
 *   type: custom:verse-of-the-day-card
 *   entity: sensor.nvi_verse_of_the_day
 *   style: elegant        # classic | elegant | compact
 *   show_link: true
 *   show_copyright: true
 *   show_image: false    # the day's verse art, when YouVersion has one
 */
const STYLES = ["classic", "elegant", "compact"];

const LABELS = {
  en: { title: "Verse of the day", picker: "Bible - Verse of the Day", open: "open in the Bible", unavailable: "Verse unavailable",
        entity: "Verse sensor", style: "Style", classic: "Classic", elegant: "Elegant",
        compact: "Compact", show_link: "Show Bible link", show_copyright: "Show copyright", show_image: "Show verse image" },
  pt: { picker: "Bíblia - Versículo do Dia", title: "Versículo do dia", open: "abrir na Bíblia", unavailable: "Versículo indisponível",
        entity: "Sensor do versículo", style: "Estilo", classic: "Clássico", elegant: "Elegante",
        compact: "Compacto", show_link: "Mostrar link da Bíblia", show_copyright: "Mostrar copyright", show_image: "Mostrar imagem do versículo" },
};

function labels(hass) {
  const lang = (hass && hass.language) || "en";
  return lang.startsWith("pt") ? LABELS.pt : LABELS.en;
}

function plainText(value) {
  if (!value) return "";
  const doc = new DOMParser().parseFromString(String(value), "text/html");
  return (doc.body.textContent || "").replace(/\s+/g, " ").trim();
}

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
  ));
}

function safeUrl(value) {
  return typeof value === "string" && value.startsWith("https://") ? value : null;
}

const CSS = `
  :host { display: block; }
  ha-card { display: block; height: 100%; box-sizing: border-box; overflow: hidden; }
  .empty { padding: 16px; color: var(--secondary-text-color); }
  a { color: var(--primary-color); text-decoration: none; }
  .copy { display: block; opacity: .6; font-size: .72em; margin-top: 12px; }
  img.art { display: block; width: 100%; height: auto; }
  .classic img.art { width: calc(100% + 36px); margin: -16px -18px 12px; }
  .elegant img.art { width: calc(100% + 44px); margin: -22px -22px 14px; }
  .compact img.thumb { flex: 0 0 56px; width: 56px; height: 56px; border-radius: 10px; object-fit: cover; }

  /* classic */
  .classic { padding: 16px 18px; }
  .classic .hd { display: flex; gap: 8px; align-items: center; font-weight: 600; }
  .classic .hd ha-icon { color: var(--primary-color); }
  .classic .v { font-style: italic; font-size: 1.3em; line-height: 1.45; margin: 12px 0; }
  .classic .r { font-weight: 600; }

  /* elegant */
  ha-card.elegant {
    background: linear-gradient(135deg, #1e3a5f 0%, #3b2a5c 100%);
    color: #fdfaf3; border-radius: 20px; text-align: center; padding: 22px;
  }
  .elegant ha-icon { --mdc-icon-size: 32px; color: #f2c46d; }
  .elegant .v { font-family: Georgia, "Times New Roman", serif; font-style: italic;
                font-size: 1.45em; line-height: 1.45; margin: 12px 0; }
  .elegant .r { color: #f2c46d; font-weight: 600; letter-spacing: .5px; font-size: 1.1em; }
  .elegant a { color: #f2c46d; }

  /* compact */
  .compact { display: flex; gap: 12px; align-items: flex-start; padding: 12px; cursor: pointer; }
  .compact .ic { flex: 0 0 40px; height: 40px; border-radius: 50%;
                 background: rgba(255, 193, 7, .2); display: grid; place-items: center; }
  .compact .ic ha-icon { color: #ffc107; }
  .compact .r { font-weight: 600; font-size: .95em; }
  .compact .v { font-size: .85em; color: var(--secondary-text-color); line-height: 1.4; margin-top: 3px; }
`;

class VerseOfTheDayCard extends HTMLElement {
  setConfig(config) {
    if (!config || !config.entity) throw new Error("entity is required");
    if (config.style && !STYLES.includes(config.style)) {
      throw new Error(`style must be one of: ${STYLES.join(", ")}`);
    }
    this._config = { style: "elegant", show_link: true, show_copyright: true, ...config };
    this._lastKey = null;
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  getCardSize() {
    return this._config && this._config.style === "compact" ? 2 : 4;
  }

  getGridOptions() {
    const compact = this._config && this._config.style === "compact";
    return { columns: 12, min_columns: 6, rows: compact ? 2 : "auto" };
  }

  static getConfigForm() {
    return {
      schema: [
        { name: "entity", required: true,
          selector: { entity: { filter: { integration: "verse_of_the_day", domain: "sensor" } } } },
        { name: "style", selector: { select: { mode: "dropdown", options: STYLES } } },
        { name: "show_link", selector: { boolean: {} } },
        { name: "show_copyright", selector: { boolean: {} } },
        { name: "show_image", selector: { boolean: {} } },
      ],
      computeLabel: (schema, hass) => labels(hass)[schema.name] || schema.name,
    };
  }

  static getStubConfig(hass) {
    const entity = ourSensors(hass)[0] || Object.keys(hass.states).find(
      (id) => id.startsWith("sensor.") && id.endsWith("verse_of_the_day")
    ) || "";
    return { entity, style: "elegant" };
  }

  // Prefer the image entity of the same device: Home Assistant proxies it,
  // so it loads even when the browser can't reach YouVersion directly.
  _imageSrc(stateObj) {
    const h = this._hass;
    const reg = h.entities || {};
    const dev = reg[this._config.entity] && reg[this._config.entity].device_id;
    const imgId = dev && Object.keys(reg).find((id) => id.startsWith("image.")
      && reg[id].platform === "verse_of_the_day" && reg[id].device_id === dev);
    const pic = imgId && h.states[imgId] && h.states[imgId].attributes.entity_picture;
    if (pic && h.states[imgId].state !== "unavailable") return pic;
    return safeUrl(stateObj.attributes.image_url);
  }

  _render() {
    if (!this._config || !this._hass) return;
    const stateObj = this._hass.states[this._config.entity];
    const key = JSON.stringify([stateObj && stateObj.last_updated, this._config, this._hass.language]);
    if (key === this._lastKey) return;
    this._lastKey = key;

    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    const t = labels(this._hass);
    const c = this._config;

    if (!stateObj || ["unavailable", "unknown"].includes(stateObj.state)) {
      this.shadowRoot.innerHTML = `<style>${CSS}</style><ha-card><div class="empty">${esc(t.unavailable)}</div></ha-card>`;
      return;
    }

    const a = stateObj.attributes;
    const text = esc(plainText(a.text) || stateObj.state);
    const ref = esc(a.reference || stateObj.state);
    const url = c.show_link ? safeUrl(a.url) : null;
    const img = c.show_image ? this._imageSrc(stateObj) : null;
    const credit = img && a.image_attribution ? plainText(a.image_attribution) : "";
    const copy = c.show_copyright
      ? esc([plainText(a.copyright), credit].filter(Boolean).join(" · ")) : "";
    const art = img ? `<img class="art" src="${esc(img)}" alt="">` : "";
    const link = url ? `<a href="${esc(url)}" target="_blank" rel="noopener">${esc(t.open)}</a>` : "";
    const copyHtml = copy ? `<span class="copy">${copy}</span>` : "";

    let body;
    if (c.style === "classic") {
      body = `<ha-card class="classic">${art}
        <div class="hd"><ha-icon icon="mdi:book-open-variant"></ha-icon>${esc(t.title)}</div>
        <div class="v">“${text}”</div>
        <div><span class="r">— ${ref}</span>${link ? " · " + link : ""}</div>${copyHtml}</ha-card>`;
    } else if (c.style === "compact") {
      body = `<ha-card class="compact">
        ${img ? `<img class="thumb" src="${esc(img)}" alt="">`
              : `<div class="ic"><ha-icon icon="mdi:book-open-variant"></ha-icon></div>`}
        <div><div class="r">${ref}</div><div class="v">${text}</div></div></ha-card>`;
    } else {
      body = `<ha-card class="elegant">
        ${art || '<ha-icon icon="mdi:book-cross"></ha-icon>'}
        <div class="v">“${text}”</div>
        <div class="r">${ref}</div>
        ${link ? `<div style="margin-top:6px">${link}</div>` : ""}${copyHtml}</ha-card>`;
    }
    this.shadowRoot.innerHTML = `<style>${CSS}</style>${body}`;

    if (c.style === "compact") {
      this.shadowRoot.querySelector("ha-card").addEventListener("click", () => {
        const ev = new Event("hass-more-info", { bubbles: true, composed: true });
        ev.detail = { entityId: c.entity };
        this.dispatchEvent(ev);
      });
    }
  }
}

// Sensors created by this integration, from the entity registry.
function ourSensors(hass) {
  return Object.values((hass && hass.entities) || {})
    .filter((e) => e.platform === "verse_of_the_day" && e.entity_id.startsWith("sensor."))
    .map((e) => e.entity_id)
    .filter((id) => hass.states[id]);
}

// "By entity" tab of the card picker: when the user picks one of our
// entities (the sensor or the verse image), offer the card in each style.
function getEntitySuggestion(hass, entityId) {
  const ent = hass.entities && hass.entities[entityId];
  if (!ent || ent.platform !== "verse_of_the_day") return null;
  let sensor = entityId.startsWith("sensor.") ? entityId : null;
  if (!sensor) {
    const sensors = ourSensors(hass);
    sensor = sensors.find((id) => ent.device_id && hass.entities[id].device_id === ent.device_id)
      || sensors[0];
  }
  if (!sensor) return null;
  const t = labels(hass);
  return ["elegant", "classic", "compact"].map((style) => ({
    label: `${t.picker} (${t[style] || style})`,
    config: { type: "custom:verse-of-the-day-card", entity: sensor, style },
  }));
}

// The card picker is registered before Home Assistant hands us its
// language, so use the browser's.
const PICKER_PT = (navigator.language || "").toLowerCase().startsWith("pt");

if (!customElements.get("verse-of-the-day-card")) {
  customElements.define("verse-of-the-day-card", VerseOfTheDayCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "verse-of-the-day-card",
    name: PICKER_PT ? "Bíblia - Versículo do Dia" : "Bible - Verse of the Day",
    description: PICKER_PT
      ? "Versículo bíblico do dia em três estilos: clássico, elegante ou compacto."
      : "Bible verse of the day in three styles: classic, elegant or compact.",
    preview: true,
    getEntitySuggestion,
    documentationURL: "https://github.com/gugahdl/Bible-Home-Assistant",
  });
}
