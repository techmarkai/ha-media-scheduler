/* Media Scheduler Lovelace cards — mushroom-style player cards.
 *   custom:media-scheduler-card       normal / flagship player
 *   custom:media-scheduler-mini-card  one-row minimal player
 * Plain custom elements: DOM is built once per config and patched on state
 * change, so a dashboard full of them stays cheap on wall tablets and phones. */
(() => {
  if (customElements.get("media-scheduler-card")) return;

  const F = { PAUSE: 1, SEEK: 2, VOLUME_SET: 4, MUTE: 8, PREV: 16, NEXT: 32, STOP: 4096, PLAY: 16384, SHUFFLE: 32768, REPEAT: 262144 };
  const REPEAT_NEXT = { off: "all", all: "one", one: "off" };
  const REPEAT_ICON = { off: "mdi:repeat-off", all: "mdi:repeat", one: "mdi:repeat-once" };

  // One shared, short-lived fetch for every card on the page.
  let meta = null;
  let metaAt = 0;
  const loadMeta = (hass, force) => {
    if (!meta || force || Date.now() - metaAt > 60000) {
      metaAt = Date.now();
      meta = hass.callApi("GET", "media_scheduler/card").catch(() => ({ players: [], playlists: [] }));
    }
    return meta;
  };

  let files = null;
  let filesAt = 0;
  const loadFiles = (hass, force) => {
    if (!files || force || Date.now() - filesAt > 60000) {
      filesAt = Date.now();
      files = hass.callApi("GET", "media_scheduler/files");
      files.catch(() => { files = null; });
    }
    return files;
  };

  const fmt = (s) => {
    if (!isFinite(s) || s < 0) return "0:00";
    s = Math.floor(s);
    const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), sec = String(s % 60).padStart(2, "0");
    return h ? `${h}:${String(m).padStart(2, "0")}:${sec}` : `${m}:${sec}`;
  };
  // HA theme colour names (red, amber, …) or any CSS colour.
  const cssColor = (c) => (!c ? "var(--primary-color)" : c === "gold" ? "#c8a96a" : /^[a-z-]+$/.test(c) ? `var(--${c}-color, ${c})` : c);

  const CSS = `
  :host { --ms-accent: var(--primary-color); display: block; }
  ha-card { user-select: none; -webkit-user-select: none; -webkit-touch-callout: none; position: relative; overflow: hidden; height: 100%; box-sizing: border-box;
    padding: var(--ms-pad, 12px); display: flex; flex-direction: column; justify-content: center; gap: 12px; }
  .bg { position: absolute; inset: -24px; background: center / cover no-repeat; filter: blur(30px) saturate(1.4);
    opacity: .32; transform: scale(1.15); pointer-events: none; transition: background-image .4s; }
  .bg[hidden] { display: none; }
  .row { position: relative; display: flex; align-items: center; gap: 12px; min-width: 0; }
  .shape { flex: none; width: 42px; height: 42px; border-radius: 50%; display: grid; place-items: center;
    background: color-mix(in srgb, var(--ms-accent) 20%, transparent); color: var(--ms-accent); overflow: hidden; }
  .shape img { width: 100%; height: 100%; object-fit: cover; }
  .shape.art { border-radius: 12px; background: var(--secondary-background-color); }
  .normal .shape.art { width: 64px; height: 64px; border-radius: 14px; }
  .info { flex: 1; min-width: 0; }
  .title, .sub { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .title { font-weight: 600; font-size: 14px; line-height: 20px; color: var(--primary-text-color); }
  .normal .title { font-size: 16px; line-height: 22px; }
  .sub { font-size: 12px; line-height: 16px; color: var(--secondary-text-color); }
  button { font: inherit; color: inherit; border: 0; padding: 0; margin: 0; background: none; cursor: pointer;
    -webkit-tap-highlight-color: transparent; }
  button:focus-visible, .slider:focus-visible, .bar:focus-visible { outline: 2px solid var(--ms-accent); outline-offset: 2px; }
  .ctl { flex: none; width: 40px; height: 40px; border-radius: 12px; display: grid; place-items: center;
    color: var(--primary-text-color); background: rgba(var(--rgb-primary-text-color, 0,0,0), .05); transition: background .15s, transform .1s; }
  .ctl:active { transform: scale(.94); }
  .ctl.on { color: var(--ms-accent); background: color-mix(in srgb, var(--ms-accent) 18%, transparent); }
  .ctl.main { color: var(--text-primary-color, #fff); background: var(--ms-accent); }
  .normal .ctl.main { width: 52px; height: 52px; border-radius: 16px; --mdc-icon-size: 30px; }
  .ctl[disabled] { opacity: .35; pointer-events: none; }
  [hidden] { display: none !important; }
  .controls { position: relative; display: flex; align-items: center; justify-content: space-between; gap: 6px; }
  .pick { flex: none; max-width: 40%; font: inherit; font-size: 12px; color: var(--primary-text-color);
    background: rgba(var(--rgb-primary-text-color, 0,0,0), .06); border: 0; border-radius: 10px; padding: 6px 8px; }
  .prog { position: relative; display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: 10px;
    font-size: 11px; color: var(--secondary-text-color); font-variant-numeric: tabular-nums; }
  .bar { position: relative; height: 6px; border-radius: 3px; background: rgba(var(--rgb-primary-text-color, 0,0,0), .1); touch-action: none; }
  .bar.seek { cursor: pointer; }
  .bar .fill { position: absolute; inset: 0 auto 0 0; width: 0; border-radius: inherit; background: var(--ms-accent); }
  .vol { position: relative; display: flex; align-items: center; gap: 8px; }
  .slider { position: relative; flex: 1; height: 40px; border-radius: 12px; overflow: hidden; cursor: pointer; touch-action: none;
    background: color-mix(in srgb, var(--ms-accent) 20%, transparent); user-select: none; -webkit-user-select: none; }
  .mini .slider { height: 32px; border-radius: 10px; }
  .slider .fill { position: absolute; inset: 0 auto 0 0; width: 0; background: var(--ms-accent); transition: width .18s ease-out; }
  .slider.drag .fill { transition: none; }
  .slider .pct { position: absolute; right: 12px; top: 50%; transform: translateY(-50%); font-size: 12px; font-weight: 600;
    color: var(--primary-text-color); font-variant-numeric: tabular-nums; }
  .chips { position: relative; display: flex; gap: 8px; overflow-x: auto; scrollbar-width: none; margin: 0 -2px; padding: 2px; }
  .chips::-webkit-scrollbar { display: none; }
  .chip { flex: none; display: inline-flex; align-items: center; gap: 6px; height: 32px; padding: 0 12px; border-radius: 16px;
    font-size: 12px; font-weight: 500; background: rgba(var(--rgb-primary-text-color, 0,0,0), .06); --mdc-icon-size: 16px; }
  .chip:active { transform: scale(.96); }
  .chip.busy { opacity: .5; }
  .eq { display: inline-flex; gap: 2px; align-items: flex-end; height: 12px; margin-left: 4px; }
  .eq i { width: 3px; background: var(--ms-accent); border-radius: 1px; animation: eq 1s ease-in-out infinite; }
  .eq i:nth-child(2) { animation-delay: -.3s; } .eq i:nth-child(3) { animation-delay: -.6s; }
  @keyframes eq { 0%,100% { height: 3px; } 50% { height: 12px; } }
  .off .eq { display: none; }
  .warn { color: var(--error-color); font-size: 13px; }
  .browse { position: relative; display: flex; flex-direction: column; gap: 6px; border-top: 1px solid var(--divider-color); padding-top: 10px; }
  .crumbs { display: flex; align-items: center; gap: 6px; min-width: 0; font-size: 12px; color: var(--secondary-text-color); }
  .crumbs .path { flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .crumbs .ctl { width: 32px; height: 32px; border-radius: 10px; --mdc-icon-size: 18px; }
  .crumbs .all { flex: none; height: 32px; padding: 0 12px; border-radius: 10px; font-size: 12px; font-weight: 600;
    color: var(--text-primary-color, #fff); background: var(--ms-accent); }
  .list { max-height: 260px; overflow-y: auto; overscroll-behavior: contain; -webkit-overflow-scrolling: touch; display: flex; flex-direction: column; gap: 2px; }
  .item { display: flex; align-items: center; gap: 10px; width: 100%; min-height: 40px; padding: 4px 8px; border-radius: 10px;
    text-align: left; font-size: 13px; color: var(--primary-text-color); --mdc-icon-size: 20px; }
  .item:hover { background: rgba(var(--rgb-primary-text-color, 0,0,0), .05); }
  .item ha-icon { flex: none; color: var(--ms-accent); }
  .item span { flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .item small { flex: none; color: var(--secondary-text-color); font-size: 11px; }
  .item.busy { opacity: .5; }
  .item.picked { background: color-mix(in srgb, var(--ms-accent) 14%, transparent); }
  /* Normal card: the browser and radio open over the card, so its size never changes. */
  .normal .browse { position: absolute; inset: 0; z-index: 3; padding: var(--ms-pad, 12px); border-top: 0;
    background: var(--ha-card-background, var(--card-background-color, #fff)); }
  .normal .browse .list { flex: 1; min-height: 0; max-height: none; }
  .mini .x { display: none; }
  .crumbs .ctl.on { color: var(--ms-accent); background: color-mix(in srgb, var(--ms-accent) 18%, transparent); }
  .selbar { display: flex; align-items: center; gap: 6px; font-size: 12px; color: var(--secondary-text-color); }
  .selbar .n { flex: 1; min-width: 0; font-weight: 600; color: var(--primary-text-color); }
  .selbar button { height: 32px; padding: 0 12px; border-radius: 10px; font-size: 12px; font-weight: 600;
    background: rgba(var(--rgb-primary-text-color, 0,0,0), .06); }
  .selbar .go { color: var(--text-primary-color, #fff); background: var(--ms-accent); }
  .selbar button[disabled] { opacity: .4; pointer-events: none; }
  .item img.logo { flex: none; width: 30px; height: 30px; border-radius: 8px; object-fit: contain; background: #fff; }
  .item.now { background: color-mix(in srgb, var(--ms-accent) 14%, transparent); font-weight: 600; }
  .grp { padding: 8px 8px 2px; font-size: 11px; font-weight: 700; letter-spacing: .04em; text-transform: uppercase; color: var(--secondary-text-color); }
  .empty-list { padding: 12px 8px; font-size: 12px; color: var(--secondary-text-color); }
  @media (prefers-reduced-motion: reduce) { .eq i, .bg, .slider .fill { animation: none; transition: none; } }
  `;

  // Local files report their path/URL as the title: show only the file name.
  const clean = (t) => {
    const ext = /\.(mp3|m4a|aac|flac|wav|ogg|opus|wma|mp4|mkv|webm|mov|m4v|avi)$/i;
    if (!t || !(/^(\/|[a-z-]+:\/\/)/i.test(t) || ext.test(t.split(/[?#]/)[0]))) return t;
    let n = t.split(/[?#]/)[0].split(/[\/]/).filter(Boolean).pop() || t;
    try { n = decodeURIComponent(n); } catch (_) { /* keep raw */ }
    return n.replace(ext, "").replace(/[_]+/g, " ").trim() || t;
  };
  const icon = (i) => `<ha-icon icon="${String(i).replace(/[^\w:-]/g, "")}"></ha-icon>`;

  class MediaSchedulerCard extends HTMLElement {
    static get layout() { return "normal"; }

    static getStubConfig(hass) {
      const ent = Object.keys(hass.states).find((e) => e.startsWith("media_player."));
      return { entity: ent || "" };
    }

    static getConfigForm() {
      return {
        schema: [
          { name: "entity", selector: { entity: { domain: "media_player" } } },
          {
            type: "grid", name: "", schema: [
              { name: "name", selector: { text: {} } },
              { name: "icon", selector: { icon: {} } },
              { name: "layout", selector: { select: { mode: "dropdown", options: [
                { value: "normal", label: "Normal" }, { value: "minimal", label: "Minimal" }] } } },
              { name: "color", selector: { ui_color: { include_none: true } } },
            ],
          },
          {
            type: "expandable", name: "", title: "Show", icon: "mdi:eye-outline", schema: [{
              type: "grid", name: "", schema: [
                { name: "show_art", selector: { boolean: {} } },
                { name: "art_background", selector: { boolean: {} } },
                { name: "show_progress", selector: { boolean: {} } },
                { name: "show_volume", selector: { boolean: {} } },
                { name: "show_shuffle_repeat", selector: { boolean: {} } },
                { name: "show_playlists", selector: { boolean: {} } },
                { name: "show_player_picker", selector: { boolean: {} } },
                { name: "show_browse", selector: { boolean: {} } },
                { name: "show_radio", selector: { boolean: {} } },
              ],
            }],
          },
          { name: "browse_timeout", selector: { number: { min: 0, max: 600, step: 5, mode: "box", unit_of_measurement: "s" } } },
          { name: "volume_step", selector: { number: { min: 1, max: 20, mode: "box", unit_of_measurement: "%" } } },
        ],
        computeLabel: (s) => ({
          entity: "Player (empty = first allowed player)", name: "Name", icon: "Icon", layout: "Layout", color: "Accent colour",
          show_art: "Album art", art_background: "Art backdrop", show_progress: "Progress bar", show_volume: "Volume slider",
          show_shuffle_repeat: "Shuffle & repeat", show_playlists: "Playlists", show_player_picker: "Player picker", show_browse: "Media browser", show_radio: "Radio stations", browse_timeout: "Media browser / radio auto-hide (0 = never)",
          volume_step: "Volume step",
        }[s.name]),
      };
    }

    setConfig(config) {
      if (!config) throw new Error("Invalid configuration");
      const mini = (config.layout || this.constructor.layout) === "minimal";
      this._cfg = {
        layout: mini ? "minimal" : "normal",
        show_art: true,
        art_background: !mini,
        show_progress: !mini,
        show_volume: !mini,
        show_shuffle_repeat: !mini,
        show_playlists: !mini,
        show_player_picker: false,
        show_browse: true,
        show_radio: true,
        browse_timeout: 30,
        volume_step: 5,
        ...config,
      };
      this._cfg.layout = mini ? "minimal" : "normal";
      this._picked = null;
      this._st = undefined;
      this._pic = undefined;
      this._metaLoading = false;
      this._metaAt = 0;
      this._lib = null;
      this._folder = "";
      this._sel = null;
      this._build();
      if (this._hass) this.hass = this._hass;
    }

    getCardSize() { return this._cfg?.layout === "minimal" ? 1 : 4; }

    getGridOptions() {
      return this._cfg?.layout === "minimal"
        ? { columns: 6, rows: this._cfg.show_volume ? 2 : 1, min_columns: 4, min_rows: 1 }
        : { columns: 12, rows: "auto", min_columns: 6 };
    }

    // Follows the integration: a configured player it no longer allows falls back to its first allowed one.
    get _entity() {
      const allowed = this._meta?.players || [], ent = this._cfg.entity;
      if (this._picked && (!allowed.length || allowed.includes(this._picked))) return this._picked;
      if (ent && (!allowed.length || allowed.includes(ent))) return ent;
      return allowed[0] || ent || "";
    }

    _build() {
      const c = this._cfg;
      const mini = c.layout === "minimal";
      if (!this.shadowRoot) this.attachShadow({ mode: "open" });
      this.style.setProperty("--ms-accent", cssColor(c.color));
      this.shadowRoot.innerHTML = `<style>${CSS}</style>
      <ha-card class="${mini ? "mini" : "normal"}">
        <div class="bg" hidden></div>
        <div class="row">
          <div class="shape" id="shape">${icon(c.icon || "mdi:speaker")}</div>
          <div class="info" id="info">
            <div class="title" id="title"></div>
            <div class="sub"><span id="sub"></span><span class="eq"><i></i><i></i><i></i></span></div>
          </div>
          <select class="pick" id="pick" hidden aria-label="Player"></select>
          <button class="ctl" id="radioBtn" aria-label="Radio" title="Radio" hidden>${icon("mdi:radio")}</button>
          <button class="ctl" id="browseBtn" aria-label="Browse media" title="Browse media">${icon("mdi:folder-music-outline")}</button>
          ${mini ? `<button class="ctl" id="stop" aria-label="Stop" title="Stop">${icon("mdi:stop")}</button>
          <button class="ctl main" id="play" aria-label="Play/pause">${icon("mdi:play")}</button>` : ""}
        </div>
        ${mini ? "" : `
        <div class="prog" id="prog"><span id="pos">0:00</span><div class="bar" id="bar" role="slider" aria-label="Position" tabindex="-1"><div class="fill"></div></div><span id="dur">0:00</span></div>
        <div class="controls">
          <button class="ctl" id="shuffle" aria-label="Shuffle">${icon("mdi:shuffle-variant")}</button>
          <button class="ctl" id="prev" aria-label="Previous">${icon("mdi:skip-previous")}</button>
          <button class="ctl main" id="play" aria-label="Play/pause">${icon("mdi:play")}</button>
          <button class="ctl" id="next" aria-label="Next">${icon("mdi:skip-next")}</button>
          <button class="ctl" id="stop" aria-label="Stop" title="Stop">${icon("mdi:stop")}</button>
          <button class="ctl" id="repeat" aria-label="Repeat">${icon("mdi:repeat-off")}</button>
        </div>`}
        <div class="vol" id="vol">
          <button class="ctl" id="mute" aria-label="Mute">${icon("mdi:volume-high")}</button>
          <div class="slider" id="slider" role="slider" tabindex="0" aria-label="Volume" aria-valuemin="0" aria-valuemax="100">
            <div class="fill"></div><span class="pct" id="pct"></span>
          </div>
        </div>
        <div class="chips" id="chips" hidden></div>
        <div class="browse" id="browse" hidden>
          <div class="crumbs">
            <button class="ctl" id="up" aria-label="Up one folder">${icon("mdi:arrow-up")}</button>
            <span class="path" id="path"></span>
            <button class="ctl" id="selBtn" aria-label="Select tracks" title="Select tracks">${icon("mdi:checkbox-multiple-marked-circle-outline")}</button>
            <button class="all" id="playAll">Play all</button>
            <button class="ctl x" id="bClose" aria-label="Close" title="Close">${icon("mdi:close")}</button>
          </div>
          <div class="selbar" id="selbar" hidden>
            <span class="n" id="selN"></span>
            <button id="selClear">Clear</button>
            <button id="selQueue">Queue</button>
            <button class="go" id="selPlay">Play</button>
          </div>
          <div class="list" id="list"></div>
        </div>
        <div class="browse" id="radio" hidden>
          <div class="crumbs x"><span class="path">${icon("mdi:radio")} Radio</span>
            <button class="ctl" id="rClose" aria-label="Close" title="Close">${icon("mdi:close")}</button></div>
          <div class="list" id="rlist"></div>
        </div>
        <div class="warn" id="warn" hidden></div>
      </ha-card>`;
      const $ = (id) => this.shadowRoot.getElementById(id);
      this._el = {
        card: this.shadowRoot.querySelector("ha-card"), bg: this.shadowRoot.querySelector(".bg"),
        shape: $("shape"), info: $("info"), title: $("title"), sub: $("sub"), pick: $("pick"), play: $("play"),
        prog: $("prog"), bar: $("bar"), pos: $("pos"), dur: $("dur"), shuffle: $("shuffle"), prev: $("prev"),
        next: $("next"), stop: $("stop"), repeat: $("repeat"), vol: $("vol"), mute: $("mute"), slider: $("slider"), pct: $("pct"),
        chips: $("chips"), warn: $("warn"), browseBtn: $("browseBtn"), browse: $("browse"), up: $("up"),
        path: $("path"), playAll: $("playAll"), list: $("list"), selBtn: $("selBtn"), selbar: $("selbar"),
        selN: $("selN"), selClear: $("selClear"), selQueue: $("selQueue"), selPlay: $("selPlay"),
        radioBtn: $("radioBtn"), radio: $("radio"), rlist: $("rlist"), bClose: $("bClose"), rClose: $("rClose"),
      };
      this._el.vol.hidden = !c.show_volume;
      if (this._el.prog) this._el.prog.hidden = !c.show_progress;
      this._wire();
    }

    _wire() {
      const e = this._el;
      const svc = (s, d = {}) => this._hass.callService("media_player", s, { entity_id: this._entity, ...d });
      // Card body does nothing on tap/double-tap/hold; only the controls act.
      // Stop HA's card-level tap/hold handlers (e.g. from a wrapping card) from opening more-info.
      for (const t of ["click", "dblclick", "contextmenu"]) {
        e.card.addEventListener(t, (ev) => { if (t === "contextmenu") ev.preventDefault(); ev.stopPropagation(); });
      }
      // Nothing inside this card may open more-info or run a card action.
      for (const t of ["hass-more-info", "hass-action", "ll-custom"]) {
        this.addEventListener(t, (ev) => ev.stopPropagation());
      }
      e.browseBtn.hidden = !this._cfg.show_browse;
      for (const b of [e.bClose, e.rClose]) b.addEventListener("click", () => this._closeBrowse());
      e.radioBtn.addEventListener("click", () => {
        const open = e.radio.hidden;
        this._closeBrowse();
        if (!open) return;
        e.radio.hidden = false;
        e.radioBtn.classList.add("on");
        this._markRadio();
        this._armBrowse();
      });
      for (const t of ["pointerdown", "wheel", "keydown"]) e.radio.addEventListener(t, () => this._armBrowse(), { passive: true });
      e.rlist.addEventListener("scroll", () => this._armBrowse(), { passive: true });
      e.browseBtn.addEventListener("click", () => {
        if (!e.browse.hidden) { this._closeBrowse(); return; }
        this._closeBrowse();
        e.browse.hidden = false;
        e.browseBtn.classList.add("on");
        this._openFolder(this._folder || "");
        this._armBrowse();
      });
      // Any use of the browser restarts its auto-hide countdown.
      for (const t of ["pointerdown", "wheel", "keydown", "scroll"]) {
        (t === "scroll" ? e.list : e.browse).addEventListener(t, () => this._armBrowse(), { passive: true });
      }
      e.up.addEventListener("click", () => {
        const f = this._folder || "";
        this._openFolder(f.includes("/") ? f.slice(0, f.lastIndexOf("/")) : "");
      });
      // Select mode: tick tracks across folders, then play or queue them as one playlist.
      e.selBtn.addEventListener("click", () => this._setSelect(this._sel ? null : []));
      e.selClear.addEventListener("click", () => { this._sel = []; this._openFolder(this._folder || ""); });
      e.selPlay.addEventListener("click", () => this._playFiles(this._sel, `${this._sel.length} tracks`, e.selPlay));
      e.selQueue.addEventListener("click", () => this._playFiles(this._sel, `${this._sel.length} tracks queued`, e.selQueue, "add"));
      e.playAll.addEventListener("click", () => {
        const pre = this._folder ? this._folder + "/" : "";
        const all = (this._lib?.files || []).filter((f) => f.path.startsWith(pre)).map((f) => f.path);
        this._playFiles(all, this._folder ? this._base(this._folder) : "All media", e.playAll);
      });
      e.play.addEventListener("click", () => {
        const st = this._st;
        if (!st) return;
        const playing = st.state === "playing";
        // optimistic flip; the next state push confirms it
        e.play.firstElementChild.setAttribute("icon", playing ? "mdi:play" : "mdi:pause");
        if (st.state === "off") svc("turn_on");
        else if (playing && !(st.attributes.supported_features & F.PAUSE)) svc("media_stop");
        else svc("media_play_pause");
      });
      e.prev?.addEventListener("click", () => svc("media_previous_track"));
      // Stop: media_stop where supported, else pause (some players have no stop).
      e.stop.addEventListener("click", () => {
        const f = this._st?.attributes.supported_features || 0;
        e.play.firstElementChild.setAttribute("icon", "mdi:play");
        svc(f & F.STOP ? "media_stop" : "media_pause");
      });
      e.next?.addEventListener("click", () => svc("media_next_track"));
      e.shuffle?.addEventListener("click", () => svc("shuffle_set", { shuffle: !this._st?.attributes.shuffle }));
      e.repeat?.addEventListener("click", () => svc("repeat_set", { repeat: REPEAT_NEXT[this._st?.attributes.repeat || "off"] }));
      e.mute.addEventListener("click", () => svc("volume_mute", { is_volume_muted: !this._st?.attributes.is_volume_muted }));
      e.pick.addEventListener("change", () => { this._picked = e.pick.value; this._st = undefined; this.hass = this._hass; });

      // Volume: drag anywhere on the bar; throttled while dragging, exact on release.
      let last = 0, timer = 0;
      const send = (v) => svc("volume_set", { volume_level: Math.round(v) / 100 });
      const at = (ev) => {
        const r = e.slider.getBoundingClientRect();
        return Math.max(0, Math.min(100, ((ev.clientX - r.left) / r.width) * 100));
      };
      const show = (v) => {
        e.slider.firstElementChild.style.width = `${v}%`;
        e.pct.textContent = `${Math.round(v)}%`;
        e.slider.setAttribute("aria-valuenow", Math.round(v));
      };
      e.slider.addEventListener("pointerdown", (ev) => {
        if (ev.button > 0) return;
        e.slider.setPointerCapture(ev.pointerId);
        e.slider.classList.add("drag");
        this._drag = at(ev);
        show(this._drag);
      });
      e.slider.addEventListener("pointermove", (ev) => {
        if (this._drag == null) return;
        this._drag = at(ev);
        show(this._drag);
        const now = Date.now();
        clearTimeout(timer);
        if (now - last > 250) { last = now; send(this._drag); }
        else timer = setTimeout(() => { last = Date.now(); send(this._drag); }, 250);
      });
      const end = () => {
        if (this._drag == null) return;
        clearTimeout(timer);
        send(this._drag);
        e.slider.classList.remove("drag");
        // keep the dragged value on screen until the player reports back
        this._hold = Date.now() + 1500;
        this._drag = null;
      };
      e.slider.addEventListener("pointerup", end);
      e.slider.addEventListener("pointercancel", end);
      e.slider.addEventListener("keydown", (ev) => {
        const d = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[ev.key];
        if (!d || !this._st) return;
        ev.preventDefault();
        const v = Math.max(0, Math.min(100, (this._st.attributes.volume_level || 0) * 100 + d * this._cfg.volume_step));
        show(v);
        this._hold = Date.now() + 1500;
        send(v);
      });

      e.bar?.addEventListener("click", (ev) => {
        const a = this._st?.attributes;
        if (!a || !(a.supported_features & F.SEEK) || !a.media_duration) return;
        const r = e.bar.getBoundingClientRect();
        const pos = ((ev.clientX - r.left) / r.width) * a.media_duration;
        svc("media_seek", { seek_position: Math.max(0, Math.round(pos)) });
      });
    }

    set hass(hass) {
      this._hass = hass;
      if (!this._el) return;
      // Re-read the integration's players, playlists and stations every minute (one shared request per page).
      if (!this._metaLoading && Date.now() - (this._metaAt || 0) > 60000) {
        this._metaLoading = true;
        this._metaAt = Date.now();
        loadMeta(hass).then((m) => {
          this._meta = m;
          this._metaLoading = false;
          this._st = undefined;
          this._renderMeta();
          this.hass = this._hass;
        });
      }
      const st = hass.states[this._entity];
      if (st === this._st) return; // nothing changed for this card
      this._st = st;
      this._update();
    }

    _renderMeta() {
      const m = this._meta, e = this._el, c = this._cfg;
      const players = m.players || [];
      e.pick.hidden = !(c.show_player_picker && players.length > 1);
      if (!e.pick.hidden) {
        e.pick.replaceChildren(...players.map((p) => {
          const o = document.createElement("option");
          o.value = p;
          o.textContent = this._hass.states[p]?.attributes.friendly_name || p;
          return o;
        }));
        e.pick.value = this._entity;
      }
      const lists = (m.playlists || []).filter((p) => p.files?.length);
      e.chips.hidden = !(c.show_playlists && lists.length);
      e.chips.replaceChildren(...lists.map((p) => {
        const b = document.createElement("button");
        b.className = "chip";
        b.innerHTML = icon("mdi:playlist-play");
        b.append(p.name);
        b.addEventListener("click", async () => {
          b.classList.add("busy");
          try {
            const r = await this._hass.callApi("POST", "media_scheduler/play", {
              media_player: this._entity, files: p.files, shuffle: p.shuffle, volume: p.volume, repeat: "off",
            });
            this._toast(`“${p.name}” · ${r.queued} track${r.queued === 1 ? "" : "s"}`);
          } catch (err) {
            this._toast(err?.body?.error || err?.error || "Could not play this playlist");
          }
          b.classList.remove("busy");
        });
        return b;
      }));
      this._renderRadio();
    }

    // Built-in stations the integration has enabled, grouped, with their logos.
    _renderRadio() {
      const e = this._el, list = this._meta?.radio || [];
      e.radioBtn.hidden = !(this._cfg.show_radio && list.length);
      if (e.radioBtn.hidden) { e.radio.hidden = true; return; }
      const rows = [];
      let grp = null;
      for (const s of list) {
        if (s.group !== grp) { grp = s.group; rows.push(Object.assign(document.createElement("div"), { className: "grp", textContent: grp })); }
        const b = this._row("mdi:radio", s.name, s.name_ar, async () => {
          b.classList.add("busy");
          try {
            await this._hass.callApi("POST", "media_scheduler/radio", { media_player: this._entity, station: s.id });
            this._toast(`📻 ${s.name}`);
            this._closeBrowse();
          } catch (err) {
            this._toast(err?.body?.error || err?.error || "Could not play this station");
          }
          b.classList.remove("busy");
        });
        b.dataset.id = s.id;
        if (s.logo) {
          const img = Object.assign(document.createElement("img"), { className: "logo", alt: "", loading: "lazy", decoding: "async", referrerPolicy: "no-referrer" });
          img.onerror = () => img.replaceWith(Object.assign(document.createElement("ha-icon"), { icon: "mdi:radio" }));
          img.src = s.logo;
          b.firstElementChild.replaceWith(img);
        }
        rows.push(b);
      }
      e.rlist.replaceChildren(...rows);
    }

    // The station playing on this player, if it is one of ours.
    _station() {
      const a = this._st?.attributes;
      if (!a) return null;
      const id = `${a.media_content_id || ""} ${a.media_title || ""}`;
      return (this._meta?.radio || []).find((s) => id.includes(s.url)) || null;
    }

    _markRadio() {
      const now = this._station()?.id;
      for (const b of this._el.rlist.querySelectorAll(".item")) b.classList.toggle("now", b.dataset.id === now);
    }

    _base(p) { return p.slice(p.lastIndexOf("/") + 1); }

    _armBrowse() {
      clearTimeout(this._browseTimer);
      const s = Number(this._cfg.browse_timeout);
      if (!(this._el.browse.hidden && this._el.radio.hidden) && s > 0) this._browseTimer = setTimeout(() => this._closeBrowse(), s * 1000);
    }

    _closeBrowse() {
      clearTimeout(this._browseTimer);
      this._el.browse.hidden = this._el.radio.hidden = true;
      this._el.browseBtn.classList.remove("on");
      this._el.radioBtn.classList.remove("on");
    }

    _setSelect(sel) {
      this._sel = sel;
      this._el.selBtn.classList.toggle("on", !!sel);
      this._openFolder(this._folder || "");
    }

    async _playFiles(list, label, btn, mode) {
      if (!list.length) { this._toast("No media files here"); return; }
      btn?.classList.add("busy");
      try {
        const r = await this._hass.callApi("POST", "media_scheduler/play", { media_player: this._entity, files: list, repeat: "off", ...(mode ? { mode } : {}) });
        this._toast(`“${label}” · ${r.queued} track${r.queued === 1 ? "" : "s"}`);
        if (btn && this._el.browse.contains(btn)) {
          if (this._sel) this._setSelect(null);
          this._closeBrowse();
        }
      } catch (err) {
        this._toast(err?.body?.error || err?.error || "Could not play");
      }
      btn?.classList.remove("busy");
    }

    // Browses only the integration's own media folder (its /files API), nothing else.
    async _openFolder(folder) {
      const e = this._el;
      this._folder = folder;
      e.path.textContent = folder ? folder.split("/").join(" › ") : "Media";
      e.up.disabled = !folder;
      if (!this._lib) {
        e.list.replaceChildren(Object.assign(document.createElement("div"), { className: "empty-list", textContent: "Loading…" }));
        try { this._lib = await loadFiles(this._hass); } catch (_) {
          e.list.replaceChildren(Object.assign(document.createElement("div"), { className: "empty-list", textContent: "Could not load the media folder" }));
          return;
        }
        if (this._folder !== folder) return;
      }
      const pre = folder ? folder + "/" : "";
      const depth = folder ? folder.split("/").length + 1 : 1;
      const rows = [];
      for (const d of this._lib.folders || []) {
        if (!d.path || !d.path.startsWith(pre) || d.path.split("/").length !== depth) continue;
        const n = (this._lib.files || []).filter((f) => f.path.startsWith(d.path + "/")).length;
        rows.push(this._row("mdi:folder", d.name, `${n}`, () => this._openFolder(d.path)));
      }
      for (const f of this._lib.files || []) {
        if (!f.path.startsWith(pre) || f.path.slice(pre.length).includes("/")) continue;
        const base = /\.(mp4|mkv|avi|mov|webm|m4v)$/i.test(f.name) ? "mdi:movie-play-outline" : "mdi:music-note";
        const mark = () => {
          const on = !!this._sel?.includes(f.path);
          b.classList.toggle("picked", on);
          b.firstElementChild.setAttribute("icon", this._sel ? (on ? "mdi:check-circle" : "mdi:circle-outline") : base);
        };
        const b = this._row(base, clean("/" + f.name), "", () => {
          if (!this._sel) { this._playFiles([f.path], clean("/" + f.name), b); return; }
          const i = this._sel.indexOf(f.path);
          if (i < 0) this._sel.push(f.path); else this._sel.splice(i, 1);
          mark();
          this._selCount();
        });
        mark();
        rows.push(b);
      }
      e.playAll.hidden = !!this._sel || !(this._lib.files || []).some((f) => f.path.startsWith(pre));
      e.selbar.hidden = !this._sel;
      this._selCount();
      e.list.replaceChildren(...(rows.length ? rows : [Object.assign(document.createElement("div"), { className: "empty-list", textContent: "This folder is empty" })]));
      e.list.scrollTop = 0;
    }

    _selCount() {
      const n = this._sel?.length || 0;
      this._el.selN.textContent = n ? `${n} selected` : "Tap tracks to add";
      this._el.selPlay.disabled = this._el.selQueue.disabled = this._el.selClear.disabled = !n;
    }

    _row(ic, label, note, onClick) {
      const b = document.createElement("button");
      b.className = "item";
      b.innerHTML = icon(ic);
      const t = document.createElement("span");
      t.textContent = label;
      b.append(t);
      if (note) b.append(Object.assign(document.createElement("small"), { textContent: note }));
      b.addEventListener("click", onClick);
      return b;
    }

    _toast(message) {
      this.dispatchEvent(new CustomEvent("hass-notification", { bubbles: true, composed: true, detail: { message } }));
    }

    _update() {
      const e = this._el, c = this._cfg, st = this._st;
      if (!st) {
        e.title.textContent = c.name || "Media Scheduler";
        e.sub.textContent = this._entity ? `${this._entity} not found` : "Pick a player in the card settings";
        e.card.classList.add("off");
        e.bg.hidden = true;
        for (const k of ["play", "prev", "next", "stop", "shuffle", "repeat", "mute"]) if (e[k]) e[k].disabled = true;
        this._tick(false);
        return;
      }
      const a = st.attributes, f = a.supported_features || 0;
      const on = !["off", "unavailable", "unknown", "standby"].includes(st.state);
      const playing = st.state === "playing";
      const name = c.name || a.friendly_name || this._entity;
      const sta = this._station();
      const live = sta && a.media_title && !a.media_title.includes("://") && a.media_title !== sta.name ? a.media_title : "";
      const track = sta ? sta.name : clean(a.media_title);
      if (!e.radio.hidden) this._markRadio();
      const artist = sta ? live || sta.name_ar || "Live radio" : clean(a.media_artist || a.media_album_name || a.app_name);
      e.card.classList.toggle("off", !playing);
      e.title.textContent = track && on ? track : name;
      const stateTxt = this._hass.formatEntityState ? this._hass.formatEntityState(st) : st.state;
      e.sub.textContent = track && on ? [artist, c.layout === "minimal" ? "" : name].filter(Boolean).join(" · ") || stateTxt : stateTxt;

      // art / icon
      const pic = c.show_art && on ? (sta && sta.logo) || a.entity_picture_local || a.entity_picture : "";
      if (pic !== this._pic) {
        this._pic = pic;
        e.shape.classList.toggle("art", !!pic);
        e.shape.innerHTML = pic ? `<img alt="" loading="lazy" decoding="async">` : icon(c.icon || a.icon || (playing ? "mdi:speaker-play" : "mdi:speaker"));
        if (pic) {
          const img = e.shape.firstElementChild;
          img.onerror = () => { e.shape.classList.remove("art"); e.shape.innerHTML = icon(c.icon || "mdi:speaker"); };
          img.src = pic;
        }
        e.bg.hidden = !(pic && c.art_background && c.layout !== "minimal");
        if (!e.bg.hidden) e.bg.style.backgroundImage = `url("${pic.replace(/"/g, "%22")}")`;
      }

      // transport
      e.play.disabled = st.state === "unavailable";
      e.play.firstElementChild.setAttribute("icon", st.state === "off" ? "mdi:power" : playing ? (f & F.PAUSE ? "mdi:pause" : "mdi:stop") : "mdi:play");
      const active = playing || st.state === "paused" || st.state === "buffering";
      e.stop.disabled = !active || !(f & (F.STOP | F.PAUSE));
      if (c.layout === "minimal") e.stop.hidden = !active;
      if (e.prev) {
        e.prev.disabled = !on || !(f & F.PREV);
        e.next.disabled = !on || !(f & F.NEXT);
        e.shuffle.hidden = !c.show_shuffle_repeat || !(f & F.SHUFFLE);
        e.repeat.hidden = !c.show_shuffle_repeat || !(f & F.REPEAT);
        e.shuffle.classList.toggle("on", !!a.shuffle);
        e.repeat.classList.toggle("on", !!a.repeat && a.repeat !== "off");
        e.repeat.firstElementChild.setAttribute("icon", REPEAT_ICON[a.repeat || "off"]);
        e.shuffle.disabled = e.repeat.disabled = !on;
      }

      // volume
      e.vol.hidden = !c.show_volume || !(f & F.VOLUME_SET);
      e.mute.hidden = !(f & F.MUTE);
      e.mute.disabled = !on;
      const vol = (a.volume_level || 0) * 100;
      e.mute.classList.toggle("on", !!a.is_volume_muted);
      e.mute.firstElementChild.setAttribute("icon", a.is_volume_muted ? "mdi:volume-off" : vol < 34 ? "mdi:volume-low" : vol < 67 ? "mdi:volume-medium" : "mdi:volume-high");
      if (this._drag == null && !(this._hold > Date.now())) {
        e.slider.firstElementChild.style.width = `${vol}%`;
        e.pct.textContent = `${Math.round(vol)}%`;
        e.slider.setAttribute("aria-valuenow", Math.round(vol));
      }

      // progress
      if (e.prog) {
        e.prog.hidden = !c.show_progress || !on || !a.media_duration;
        e.bar.classList.toggle("seek", !!(f & F.SEEK));
        e.dur.textContent = fmt(a.media_duration);
      }
      this._tick(playing);
      this._progress();
    }

    _progress() {
      const a = this._st?.attributes;
      if (!this._el.prog || !a?.media_duration) return;
      let pos = a.media_position || 0;
      if (this._st.state === "playing" && a.media_position_updated_at) {
        pos += (Date.now() - new Date(a.media_position_updated_at).getTime()) / 1000;
      }
      pos = Math.min(pos, a.media_duration);
      this._el.bar.firstElementChild.style.width = `${(pos / a.media_duration) * 100}%`;
      this._el.pos.textContent = fmt(pos);
    }

    _tick(run) {
      run = run && this.isConnected && this._cfg.show_progress && this._cfg.layout !== "minimal";
      if (run && !this._timer) this._timer = setInterval(() => this._progress(), 1000);
      if (!run && this._timer) { clearInterval(this._timer); this._timer = 0; }
    }

    connectedCallback() { if (this._st) this._tick(this._st.state === "playing"); }

    disconnectedCallback() { this._tick(false); clearTimeout(this._browseTimer); }
  }

  class MediaSchedulerMiniCard extends MediaSchedulerCard {
    static get layout() { return "minimal"; }
  }

  customElements.define("media-scheduler-card", MediaSchedulerCard);
  customElements.define("media-scheduler-mini-card", MediaSchedulerMiniCard);

  window.customCards = window.customCards || [];
  window.customCards.push(
    { type: "media-scheduler-card", name: "Media Scheduler Player", preview: true,
      description: "Flagship player: art, progress, transport, volume and one-tap playlists.",
      documentationURL: "https://github.com/techmarkai/ha-media-scheduler" },
    { type: "media-scheduler-mini-card", name: "Media Scheduler Mini Player", preview: true,
      description: "One-row minimal player with play/pause and an optional volume slider.",
      documentationURL: "https://github.com/techmarkai/ha-media-scheduler" },
  );
  console.info("%c MEDIA-SCHEDULER-CARDS %c loaded", "background:#c8a96a;color:#111;font-weight:700", "");
})();
