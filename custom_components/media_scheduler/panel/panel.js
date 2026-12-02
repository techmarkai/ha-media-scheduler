const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const FONTS = "https://fonts.googleapis.com/css2?family=Marcellus&family=IBM+Plex+Sans+Arabic:wght@300;400;500;600&display=swap";
const ENQUEUE = 2097152; // MediaPlayerEntityFeature.MEDIA_ENQUEUE

const GRAIN =
  "data:image/svg+xml;charset=utf-8," +
  encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="140" height="140"><filter id="n"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="3"/><feColorMatrix type="saturate" values="0"/></filter><rect width="140" height="140" filter="url(#n)" opacity="0.5"/></svg>`
  );

const CSS = `
/* Obsidian & brass by night, parchment & bronze by day. The palette is one
   set of tokens; only their values change between themes. */
:host, :host([data-theme="dark"]) {
  --obsidian:#0B0C0E; --veil:#111317;
  --brass:#C8A96A; --brass-lit:#E8D3A2; --brass-deep:#8A7140;
  --cream:#EFE8DC; --muted:#8B8578; --faint:#5C5952;
  --line:rgba(200,169,106,.16); --line-soft:rgba(239,232,220,.07);
  --danger:#C96A5C; --danger-lit:#F2A99E; --good:#86B08A;
  --card-a:rgba(22,25,30,.92); --card-b:rgba(13,15,18,.92);
  --shelf-a:rgba(22,25,30,.7); --shelf-b:rgba(12,14,17,.7);
  --menu-bg:#0F1114; --sheet-a:#14171B; --sheet-b:#0C0E11;
  --toast-a:#181B20; --toast-b:#0E1013;
  --sunk:rgba(0,0,0,.2); --tint:rgba(239,232,220,.03); --tint-hi:rgba(239,232,220,.05);
  --scrim:rgba(5,6,7,.82);
  --shadow-lg:0 46px 100px -34px #000; --shadow-md:0 26px 54px -20px rgba(0,0,0,.92);
  --shadow-sm:0 22px 44px -22px #000;
  --page:
    radial-gradient(1100px 620px at 78% -8%, rgba(200,169,106,.13), transparent 62%),
    radial-gradient(760px 520px at 4% 108%, rgba(138,113,64,.10), transparent 64%),
    linear-gradient(180deg,#0B0C0E 0%,#0E1013 48%,#0A0B0D 100%);
  --grain-op:.05; --grain-blend:overlay;
  --display:'Marcellus', 'Hoefler Text', Georgia, serif;
  --body:'IBM Plex Sans Arabic', 'Segoe UI', system-ui, sans-serif;
  color-scheme:dark;
}
:host([data-theme="light"]) {
  --obsidian:#F7F3EB; --veil:#FFFFFF;
  --brass:#8A6B2E; --brass-lit:#6E5520; --brass-deep:#C0A468;
  --cream:#1D1A14; --muted:#6B6355; --faint:#9A9384;
  --line:rgba(138,107,46,.26); --line-soft:rgba(29,26,20,.10);
  --danger:#A6412F; --danger-lit:#7E2F20; --good:#4C7A52;
  --card-a:rgba(255,253,249,.96); --card-b:rgba(246,241,232,.96);
  --shelf-a:rgba(255,253,249,.82); --shelf-b:rgba(246,241,232,.82);
  --menu-bg:#FFFDF9; --sheet-a:#FFFDF9; --sheet-b:#F4EEE3;
  --toast-a:#FFFDF9; --toast-b:#F4EEE3;
  --sunk:rgba(29,26,20,.035); --tint:rgba(29,26,20,.025); --tint-hi:rgba(29,26,20,.05);
  --scrim:rgba(60,52,38,.42);
  --shadow-lg:0 42px 92px -36px rgba(72,60,38,.5);
  --shadow-md:0 22px 48px -22px rgba(72,60,38,.38);
  --shadow-sm:0 18px 38px -20px rgba(72,60,38,.34);
  --page:
    radial-gradient(1100px 620px at 78% -8%, rgba(192,164,104,.24), transparent 62%),
    radial-gradient(760px 520px at 4% 108%, rgba(160,135,82,.16), transparent 64%),
    linear-gradient(180deg,#FBF8F2 0%,#F5F0E6 52%,#F8F4EC 100%);
  --grain-op:.045; --grain-blend:multiply;
  color-scheme:light;
}
:host {
  display:block; min-height:100vh; position:relative; isolation:isolate;
  background:var(--obsidian); color:var(--cream); font-family:var(--body);
  font-size:15px; line-height:1.55; -webkit-font-smoothing:antialiased;
}
*,*::before,*::after { box-sizing:border-box; }
:host::before {
  content:''; position:fixed; inset:0; z-index:-2; pointer-events:none; background:var(--page);
}
:host::after {
  content:''; position:fixed; inset:0; z-index:-1; pointer-events:none;
  background-image:url("${GRAIN}"); opacity:var(--grain-op); mix-blend-mode:var(--grain-blend);
}

/* ── chrome ───────────────────────────────────────────── */
header {
  position:sticky; top:0; z-index:20; padding:22px 34px 0;
  background:linear-gradient(180deg, color-mix(in srgb, var(--obsidian) 96%, transparent) 62%, transparent);
  backdrop-filter:blur(14px);
}
.bar { display:flex; align-items:flex-end; gap:28px; flex-wrap:wrap; padding-bottom:16px; }
.mark { flex:1; min-width:210px; }
.mark .eyebrow {
  font-size:10px; letter-spacing:.42em; text-transform:uppercase;
  color:var(--brass); opacity:.8; margin-bottom:5px;
}
.mark h1 {
  margin:0; font-family:var(--display); font-weight:400;
  font-size:clamp(27px,3.4vw,40px); line-height:1; letter-spacing:.012em;
  background:linear-gradient(94deg,var(--cream) 18%,var(--brass-lit) 58%,var(--brass) 94%);
  -webkit-background-clip:text; background-clip:text; color:transparent;
}
nav { display:flex; gap:4px; align-self:center; }
nav button {
  font:inherit; font-size:12px; letter-spacing:.17em; text-transform:uppercase;
  background:none; border:none; color:var(--muted); cursor:pointer;
  padding:9px 16px; border-radius:2px; position:relative; transition:color .35s ease;
}
nav button::after {
  content:''; position:absolute; left:16px; right:16px; bottom:2px; height:1px;
  background:var(--brass); transform:scaleX(0); transform-origin:left;
  transition:transform .42s cubic-bezier(.2,.7,.3,1);
}
nav button:hover { color:var(--cream); }
nav button[aria-selected="true"] { color:var(--brass-lit); }
nav button[aria-selected="true"]::after { transform:scaleX(1); }
.rule { height:1px; background:linear-gradient(90deg,transparent,var(--line) 14%,var(--line) 86%,transparent); }

.wrap { padding:34px; max-width:1180px; margin:0 auto; }

/* ── buttons ──────────────────────────────────────────── */
button { font:inherit; cursor:pointer; }
.btn {
  border:1px solid var(--line); background:var(--tint); color:var(--cream);
  padding:11px 20px; border-radius:2px; font-size:12px; letter-spacing:.15em;
  text-transform:uppercase; position:relative; overflow:hidden;
  transition:border-color .35s ease, color .35s ease, background .35s ease, transform .18s ease;
}
.btn:hover { border-color:var(--brass); color:var(--brass-lit); background:color-mix(in srgb, var(--brass) 10%, transparent); }
.btn:active { transform:translateY(1px); }
.btn:disabled { opacity:.35; cursor:not-allowed; transform:none; }
.btn.gold {
  border-color:var(--brass-deep);
  background:linear-gradient(135deg,var(--brass-lit),var(--brass) 56%,var(--brass-deep));
  font-weight:600; color:var(--veil); box-shadow:0 6px 22px -12px color-mix(in srgb, var(--brass) 75%, transparent);
}
.btn.gold:hover { color:var(--veil); filter:brightness(1.08); }
.btn.quiet { border-color:transparent; color:var(--muted); padding:9px 12px; }
.btn.quiet:hover { color:var(--cream); background:var(--tint-hi); }
.btn.peril { color:var(--danger); border-color:color-mix(in srgb, var(--danger) 32%, transparent); }
.btn.peril:hover { color:var(--danger-lit); border-color:var(--danger); background:color-mix(in srgb, var(--danger) 10%, transparent); }
.btn.tiny { padding:7px 11px; font-size:11px; letter-spacing:.1em; }

/* ── schedule cards ───────────────────────────────────── */
.grid { display:grid; gap:20px; grid-template-columns:repeat(auto-fill,minmax(336px,1fr)); }
.enter > * { opacity:0; animation:rise .72s cubic-bezier(.16,.84,.26,1) forwards; }
.enter > *:nth-child(1){animation-delay:.04s} .enter > *:nth-child(2){animation-delay:.1s}
.enter > *:nth-child(3){animation-delay:.16s} .enter > *:nth-child(4){animation-delay:.22s}
.enter > *:nth-child(5){animation-delay:.28s} .enter > *:nth-child(n+6){animation-delay:.34s}
@keyframes rise { from{opacity:0;transform:translateY(16px)} to{opacity:1;transform:none} }
@media (prefers-reduced-motion:reduce){ .enter > *{animation:none;opacity:1} }

.card {
  position:relative; padding:24px 24px 20px; border:1px solid var(--line-soft);
  background:linear-gradient(158deg, var(--card-a), var(--card-b));
  display:flex; flex-direction:column; gap:14px; overflow:hidden;
  transition:border-color .45s ease, transform .45s cubic-bezier(.2,.7,.3,1);
}
.card::before {
  content:''; position:absolute; left:0; top:0; bottom:0; width:2px;
  background:linear-gradient(180deg,var(--brass),transparent 78%);
  opacity:.55; transition:opacity .45s ease;
}
.card:hover { border-color:var(--line); transform:translateY(-3px); }
.card:hover::before { opacity:1; }
.card.paused { opacity:.62; }
.card.paused::before { background:linear-gradient(180deg,var(--faint),transparent 78%); }

.card .top { display:flex; align-items:flex-start; gap:12px; }
.card h3 {
  margin:0; flex:1; font-family:var(--display); font-weight:400;
  font-size:21px; letter-spacing:.015em; line-height:1.25;
}
.state { font-size:10px; letter-spacing:.2em; text-transform:uppercase; color:var(--good); white-space:nowrap; padding-top:5px; }
.state.off { color:var(--faint); }
.state i { display:inline-block; width:5px; height:5px; border-radius:50%; background:currentColor; margin-right:6px; vertical-align:middle; }
.card.live .state i { box-shadow:0 0 0 0 currentColor; animation:pulse 2.6s ease-out infinite; }
@keyframes pulse { 0%{box-shadow:0 0 0 0 color-mix(in srgb,var(--good) 55%,transparent)} 70%{box-shadow:0 0 0 7px transparent} 100%{box-shadow:0 0 0 0 transparent} }

.clock { display:flex; align-items:baseline; gap:10px; font-family:var(--display); }
.clock .t { font-size:34px; line-height:1; letter-spacing:.01em; color:var(--brass-lit); }
.clock .sep { color:var(--faint); font-size:17px; }
.clock .e { font-size:21px; color:var(--muted); }

.tags { display:flex; gap:6px; flex-wrap:wrap; }
.tag {
  font-size:10px; letter-spacing:.14em; text-transform:uppercase;
  padding:4px 10px; border:1px solid var(--line-soft); color:var(--muted); border-radius:2px;
}
.tag.lead { border-color:color-mix(in srgb, var(--brass) 40%, transparent); color:var(--brass); }

.lines { font-size:13px; color:var(--muted); display:flex; flex-direction:column; gap:3px; }
.lines b { color:var(--cream); font-weight:500; }
.tracks { margin:0; padding:0; list-style:none; font-size:12.5px; color:var(--muted);
  max-height:104px; overflow:auto; border-top:1px solid var(--line-soft); padding-top:10px; }
.tracks li { padding:2px 0; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.tracks li::before { content:'—'; color:var(--brass-deep); margin-right:8px; }
.acts { display:flex; gap:6px; flex-wrap:wrap; margin-top:auto; padding-top:6px; }

/* ── empty ────────────────────────────────────────────── */
.empty { text-align:center; padding:90px 20px; }
.empty .orn { font-family:var(--display); font-size:42px; color:var(--brass-deep); letter-spacing:.3em; }
.empty h2 { font-family:var(--display); font-weight:400; font-size:27px; margin:14px 0 8px; }
.empty p { color:var(--muted); margin:0 0 26px; }

/* ── folder dropdown ──────────────────────────────────── */
.picker { position:relative; }
.picker > .face {
  width:100%; display:flex; align-items:center; gap:12px; text-align:left;
  background:var(--tint); border:1px solid var(--line-soft); color:var(--cream);
  padding:13px 16px; border-radius:2px; transition:border-color .3s ease, background .3s ease;
}
.picker > .face:hover, .picker.open > .face { border-color:var(--brass-deep); background:color-mix(in srgb, var(--brass) 8%, transparent); }
.face .ic { color:var(--brass); font-size:13px; }
.face .nm { flex:1; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.face .ct { font-size:11px; letter-spacing:.12em; color:var(--faint); text-transform:uppercase; }
.face .cv { color:var(--brass); transition:transform .36s cubic-bezier(.2,.7,.3,1); font-size:11px; }
.picker.open .face .cv { transform:rotate(180deg); }
.picker .menu {
  position:absolute; left:0; right:0; top:calc(100% + 6px); z-index:30;
  background:var(--menu-bg); border:1px solid var(--line); border-radius:2px;
  box-shadow:var(--shadow-md); max-height:290px; overflow:auto;
  animation:drop .3s cubic-bezier(.16,.84,.26,1);
}
@keyframes drop { from{opacity:0;transform:translateY(-7px)} to{opacity:1;transform:none} }
.picker .menu button {
  width:100%; display:flex; align-items:center; gap:10px; text-align:left;
  background:none; border:none; color:var(--cream); padding:11px 16px; font-size:14px;
  border-bottom:1px solid var(--line-soft); transition:background .22s ease, color .22s ease;
}
.picker .menu button:last-child { border-bottom:none; }
.picker .menu button:hover { background:color-mix(in srgb, var(--brass) 12%, transparent); color:var(--brass-lit); }
.picker .menu button[aria-current="true"] { color:var(--brass); }
.picker .menu button[aria-current="true"]::after { content:'✓'; color:var(--brass); }
.picker .menu .lbl { flex:1; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.picker .menu .n { font-size:11px; color:var(--faint); letter-spacing:.08em; }

/* ── library ──────────────────────────────────────────── */
.libtop { display:flex; gap:12px; align-items:center; flex-wrap:wrap; margin-bottom:22px; }
.libtop .picker { flex:1; min-width:250px; }
.shelf { border:1px solid var(--line-soft); background:linear-gradient(170deg,var(--shelf-a),var(--shelf-b)); }
.shelf .head {
  display:flex; align-items:center; gap:10px; padding:14px 20px;
  border-bottom:1px solid var(--line-soft);
  font-size:10px; letter-spacing:.26em; text-transform:uppercase; color:var(--brass);
}
.shelf .head span { flex:1; }
.row { display:flex; align-items:center; gap:14px; padding:13px 20px;
  border-bottom:1px solid var(--line-soft); transition:background .26s ease; }
.row:last-child { border-bottom:none; }
.row:hover { background:color-mix(in srgb, var(--brass) 7%, transparent); }
.row .idx { font-family:var(--display); font-size:13px; color:var(--brass-deep); width:26px; }
.row .nm { flex:1; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; font-size:14.5px; }
.row .sz { font-size:12px; color:var(--faint); letter-spacing:.06em; white-space:nowrap; }
.row .kill { opacity:0; transition:opacity .26s ease; }
.row:hover .kill, .row:focus-within .kill { opacity:1; }
.blank { padding:46px 20px; text-align:center; color:var(--faint); font-size:14px; }

/* ── dialog ───────────────────────────────────────────── */
dialog {
  border:none; padding:0; width:min(720px,94vw); max-height:92vh; color:var(--cream);
  background:linear-gradient(162deg,var(--sheet-a),var(--sheet-b)); border:1px solid var(--line);
  box-shadow:var(--shadow-lg);
}
dialog::backdrop { background:var(--scrim); backdrop-filter:blur(5px); }
dialog[open] { animation:lift .4s cubic-bezier(.16,.84,.26,1); }
@keyframes lift { from{opacity:0;transform:translateY(20px) scale(.985)} to{opacity:1;transform:none} }
.dhead { padding:24px 30px 18px; border-bottom:1px solid var(--line-soft); }
.dhead .eyebrow { font-size:10px; letter-spacing:.34em; text-transform:uppercase; color:var(--brass); margin-bottom:5px; }
.dhead h2 { margin:0; font-family:var(--display); font-weight:400; font-size:25px; letter-spacing:.01em; }
.dbody { padding:24px 30px; overflow:auto; max-height:64vh; display:flex; flex-direction:column; gap:20px; }
.dfoot { padding:18px 30px; border-top:1px solid var(--line-soft); display:flex; justify-content:flex-end; gap:10px; }
label.lb { display:block; font-size:10px; letter-spacing:.22em; text-transform:uppercase; color:var(--brass); margin-bottom:9px; }
input, select {
  width:100%; font:inherit; font-size:15px; padding:12px 14px; color:var(--cream);
  background:var(--tint); border:1px solid var(--line-soft); border-radius:2px;
  transition:border-color .3s ease, background .3s ease;
}
input:focus, select:focus { outline:none; border-color:var(--brass); background:color-mix(in srgb, var(--brass) 9%, transparent); }
select { appearance:none; background-image:linear-gradient(45deg,transparent 50%,var(--brass) 50%),linear-gradient(135deg,var(--brass) 50%,transparent 50%);
  background-position:calc(100% - 19px) 21px, calc(100% - 14px) 21px; background-size:5px 5px,5px 5px; background-repeat:no-repeat; padding-right:40px; }
select option { background:var(--sheet-a); color:var(--cream); }
input[type=time],input[type=date],input[type=number] { font-family:var(--display); font-size:17px; letter-spacing:.03em; }
.cols { display:grid; gap:16px; grid-template-columns:repeat(auto-fit,minmax(168px,1fr)); }
.chips { display:flex; gap:6px; flex-wrap:wrap; }
.chips button {
  padding:9px 14px; border-radius:2px; border:1px solid var(--line-soft);
  background:none; color:var(--muted); font-size:11px; letter-spacing:.13em; text-transform:uppercase;
  transition:all .3s ease;
}
.chips button:hover { color:var(--cream); border-color:var(--line); }
.chips button[aria-pressed="true"] { background:linear-gradient(135deg,var(--brass),var(--brass-deep)); color:var(--veil); border-color:transparent; font-weight:600; }
.sw { display:flex; align-items:center; gap:10px; font-size:14px; color:var(--cream); cursor:pointer; padding:11px 0; }
.sw input { width:auto; accent-color:var(--brass); width:17px; height:17px; }
.files { border:1px solid var(--line-soft); max-height:212px; overflow:auto; background:var(--sunk); }
.files .f { display:flex; align-items:center; gap:11px; padding:10px 15px; font-size:14px; cursor:pointer; transition:background .22s ease; }
.files .f:hover { background:color-mix(in srgb, var(--brass) 10%, transparent); }
.files .f input { width:auto; accent-color:var(--brass); width:16px; height:16px; }
.files .f span { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.files .blank { padding:28px; }
.queue { list-style:none; margin:0; padding:0; display:flex; flex-direction:column; gap:5px; }
.queue li { display:flex; align-items:center; gap:9px; font-size:13.5px; padding:9px 12px;
  background:color-mix(in srgb, var(--brass) 10%, transparent); border-left:2px solid var(--brass-deep); }
.queue .n { flex:1; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.queue .ord { font-family:var(--display); color:var(--brass); font-size:12px; width:18px; }
.queue button { background:none; border:none; color:var(--muted); padding:3px 7px; font-size:13px; transition:color .22s ease; }
.queue button:hover:not(:disabled) { color:var(--brass-lit); }
.queue button:disabled { opacity:.25; }
.note { font-size:12.5px; color:var(--muted); margin:0; }
.warn { font-size:12.5px; color:var(--brass); margin:0; padding:10px 13px; border-left:2px solid var(--brass-deep); background:color-mix(in srgb, var(--brass) 9%, transparent); }
.bad { font-size:13px; color:var(--danger); margin:0; padding:10px 13px; border-left:2px solid var(--danger); background:color-mix(in srgb, var(--danger) 9%, transparent); }

/* ── toasts ───────────────────────────────────────────── */
.toasts { position:fixed; right:26px; bottom:26px; z-index:60; display:flex; flex-direction:column; gap:9px; align-items:flex-end; }
.toast {
  display:flex; align-items:center; gap:11px; padding:13px 19px; font-size:13.5px;
  background:linear-gradient(140deg,var(--toast-a),var(--toast-b)); border:1px solid var(--line);
  border-left:2px solid var(--brass); box-shadow:var(--shadow-sm); max-width:400px;
  animation:slip .42s cubic-bezier(.16,.84,.26,1);
}
.toast.err { border-left-color:var(--danger); }
.toast.err .mk { color:var(--danger); }
.toast .mk { color:var(--brass); font-size:14px; }
@keyframes slip { from{opacity:0;transform:translateX(26px)} to{opacity:1;transform:none} }

.bar-progress { height:2px; background:color-mix(in srgb, var(--brass) 20%, transparent); overflow:hidden; margin-top:12px; }
.bar-progress i { display:block; height:100%; width:38%; background:linear-gradient(90deg,transparent,var(--brass),transparent); animation:sweep 1.15s linear infinite; }
@keyframes sweep { from{transform:translateX(-100%)} to{transform:translateX(360%)} }

@media (max-width:620px) {
  header { padding:18px 18px 0; } .wrap { padding:22px 18px; }
  .bar { gap:14px; } nav { width:100%; overflow:auto; }
  .dbody,.dhead,.dfoot { padding-left:20px; padding-right:20px; }
  .toasts { left:18px; right:18px; bottom:18px; align-items:stretch; }
}
`;

const esc = (s) =>
  String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const kb = (n) => (n >= 1048576 ? `${(n / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`);

class MediaSchedulerPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._view = "schedules";
    this._schedules = [];
    this._files = [];
    this._folders = [];
    this._root = "/media/media";
    this._folder = "";
    this._pickerOpen = false;
    this._draft = null;
    this._busy = "";
    this._animate = true;
    this._ready = false;
  }

  set hass(hass) {
    this._hass = hass;
    // Follow Home Assistant's own light/dark switch, falling back to the OS.
    const dark =
      hass.themes?.darkMode ??
      window.matchMedia?.("(prefers-color-scheme: dark)").matches ??
      true;
    const theme = dark ? "dark" : "light";
    if (this.getAttribute("data-theme") !== theme) this.setAttribute("data-theme", theme);
    if (!this._ready) {
      this._ready = true;
      this._boot();
    }
  }

  async _boot() {
    if (!document.getElementById("ms-fonts")) {
      const link = document.createElement("link");
      link.id = "ms-fonts";
      link.rel = "stylesheet";
      link.href = FONTS;
      document.head.appendChild(link);
    }
    this.shadowRoot.innerHTML = `<style>${CSS}</style><div id="root"></div><div class="toasts" id="toasts"></div>`;
    this._onDocClick = () => {
      if (this._pickerOpen) { this._pickerOpen = false; this._render(); }
    };
    this.addEventListener("click", (e) => e.stopPropagation());
    document.addEventListener("click", this._onDocClick);
    await this._refresh();
    this._timer = setInterval(() => this._refresh(), 60000);
  }

  disconnectedCallback() {
    clearInterval(this._timer);
    document.removeEventListener("click", this._onDocClick);
  }

  // ── data ───────────────────────────────────────────────
  _api(method, path, body) {
    return this._hass.callApi(method, `media_scheduler/${path}`, body);
  }

  async _refresh(animate = false) {
    try {
      const [schedules, media] = await Promise.all([
        this._api("GET", "schedules"),
        this._api("GET", "files"),
      ]);
      this._schedules = schedules;
      this._files = media.files;
      this._folders = media.folders;
      this._root = media.root;
      if (!this._folders.some((f) => f.path === this._folder)) this._folder = "";
      this._animate = animate;
      this._render();
    } catch (err) {
      this._toast(this._why(err, "Could not reach Home Assistant"), true);
    }
  }

  _why(err, fallback) {
    return err?.body?.error || err?.error || err?.message || fallback;
  }

  _toast(text, bad = false) {
    const box = this.shadowRoot.getElementById("toasts");
    const el = document.createElement("div");
    el.className = `toast${bad ? " err" : ""}`;
    el.innerHTML = `<span class="mk">${bad ? "✕" : "✓"}</span><span>${esc(text)}</span>`;
    box.appendChild(el);
    setTimeout(() => {
      el.style.transition = "opacity .4s ease, transform .4s ease";
      el.style.opacity = "0";
      el.style.transform = "translateX(20px)";
      setTimeout(() => el.remove(), 420);
    }, bad ? 6000 : 3400);
  }

  _players() {
    return Object.keys(this._hass.states)
      .filter((id) => id.startsWith("media_player."))
      .map((id) => ({
        id,
        name: this._hass.states[id].attributes.friendly_name || id,
        queues: !!(this._hass.states[id].attributes.supported_features & ENQUEUE),
      }))
      .sort((a, b) => (b.queues - a.queues) || a.name.localeCompare(b.name));
  }

  _inFolder(folder) {
    return this._files.filter((f) => {
      const cut = f.path.lastIndexOf("/");
      return (cut === -1 ? "" : f.path.slice(0, cut)) === folder;
    });
  }

  // ── shell ──────────────────────────────────────────────
  _render() {
    const root = this.shadowRoot.getElementById("root");
    root.innerHTML = `
      <header>
        <div class="bar">
          <div class="mark">
            <div class="eyebrow">B A I T</div>
            <h1>Media Scheduler</h1>
          </div>
          <nav>
            <button data-view="schedules" aria-selected="${this._view === "schedules"}">Schedules</button>
            <button data-view="library" aria-selected="${this._view === "library"}">Library</button>
          </nav>
          ${this._view === "schedules"
            ? `<button class="btn gold" id="new">New Schedule</button>`
            : `<button class="btn gold" id="upload">Upload Media</button>`}
        </div>
        <div class="rule"></div>
      </header>
      <div class="wrap">${this._view === "schedules" ? this._schedulesView() : this._libraryView()}</div>
      <input type="file" id="picker-input" accept=".mp3,.m4a,.wav,.flac,.aac,.ogg,.opus,.mp4,.mkv,.webm,.mov" multiple hidden>`;

    root.querySelectorAll("[data-view]").forEach((b) => (b.onclick = () => {
      this._view = b.dataset.view;
      this._pickerOpen = false;
      this._animate = true;
      this._render();
    }));
    const add = root.querySelector("#new");
    if (add) add.onclick = () => this._openEditor();
    const up = root.querySelector("#upload");
    if (up) up.onclick = () => this._chooseFiles();

    if (this._view === "schedules") this._wireSchedules(root);
    else this._wireLibrary(root);
    this._animate = false;
  }

  // ── schedules ──────────────────────────────────────────
  _playback(s) {
    if (s.repeat === "count") return `Repeats ${s.repeat_count}×`;
    if (s.repeat === "forever") return "Repeats to end";
    return "Plays once";
  }

  _cadence(s) {
    if (s.recurrence === "once") return `Once on ${s.date}`;
    if (s.recurrence === "daily") return "Every day";
    return s.days.map((d) => DAYS[d]).join(" · ");
  }

  _next(s) {
    if (!s.enabled) return "Paused";
    if (!s.next_run) return "No upcoming run";
    return new Date(s.next_run).toLocaleString(undefined, {
      weekday: "short", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit",
    });
  }

  _schedulesView() {
    if (!this._schedules.length) {
      return `<div class="empty">
          <div class="orn">· ◆ ·</div>
          <h2>Nothing scheduled</h2>
          <p>Compose your first playback from the media library.</p>
          <button class="btn gold" id="new2">New Schedule</button>
        </div>`;
    }
    return `<div class="grid${this._animate ? " enter" : ""}">${this._schedules.map((s) => {
      const st = this._hass.states[s.media_player];
      return `
      <article class="card${s.enabled ? " live" : " paused"}">
        <div class="top">
          <h3>${esc(s.name)}</h3>
          <div class="state${s.enabled ? "" : " off"}"><i></i>${s.enabled ? "Active" : "Paused"}</div>
        </div>
        <div class="clock">
          <span class="t">${esc(s.start_time)}</span>
          ${s.end_time ? `<span class="sep">—</span><span class="e">${esc(s.end_time)}</span>` : ""}
        </div>
        <div class="tags">
          <span class="tag lead">${esc(this._playback(s))}</span>
          ${s.shuffle ? `<span class="tag">Shuffled</span>` : ""}
          <span class="tag">${s.files.length} track${s.files.length === 1 ? "" : "s"}</span>
        </div>
        <div class="lines">
          <span>${esc(this._cadence(s))}</span>
          <span>On <b>${esc(st?.attributes.friendly_name || s.media_player)}</b></span>
          <span>Next <b>${esc(this._next(s))}</b></span>
          ${s.start_date || s.end_date ? `<span>${esc(s.start_date || "—")} → ${esc(s.end_date || "—")}</span>` : ""}
        </div>
        <ul class="tracks">${s.files.map((f) => `<li>${esc(f)}</li>`).join("")}</ul>
        <div class="acts">
          <button class="btn tiny" data-edit="${s.id}">Edit</button>
          <button class="btn tiny" data-toggle="${s.id}">${s.enabled ? "Pause" : "Resume"}</button>
          <button class="btn tiny peril" data-del="${s.id}">Delete</button>
        </div>
      </article>`;
    }).join("")}</div>`;
  }

  _wireSchedules(root) {
    const add2 = root.querySelector("#new2");
    if (add2) add2.onclick = () => this._openEditor();
    root.querySelectorAll("[data-edit]").forEach((b) => (b.onclick = () =>
      this._openEditor(this._schedules.find((s) => s.id === b.dataset.edit))));
    root.querySelectorAll("[data-toggle]").forEach((b) => (b.onclick = async () => {
      const s = this._schedules.find((x) => x.id === b.dataset.toggle);
      try {
        await this._api("PUT", `schedules/${s.id}`, { ...s, enabled: !s.enabled });
        this._toast(`“${s.name}” ${s.enabled ? "paused" : "resumed"}`);
        this._refresh();
      } catch (err) { this._toast(this._why(err, "Could not update"), true); }
    }));
    root.querySelectorAll("[data-del]").forEach((b) => (b.onclick = async () => {
      const s = this._schedules.find((x) => x.id === b.dataset.del);
      const ok = await this._confirm({
        eyebrow: "Delete schedule", title: s.name,
        body: `<p class="note">This removes the schedule and its timer. The media files stay in your library.</p>`,
        action: "Delete schedule",
      });
      if (!ok) return;
      try {
        await this._api("DELETE", `schedules/${s.id}`);
        this._toast(`“${s.name}” deleted`);
        this._refresh();
      } catch (err) { this._toast(this._why(err, "Could not delete"), true); }
    }));
  }

  // ── folder dropdown ────────────────────────────────────
  _pickerHtml(current, { id = "picker" } = {}) {
    const cur = this._folders.find((f) => f.path === current) || this._folders[0];
    return `
      <div class="picker${this._pickerOpen ? " open" : ""}" id="${id}">
        <button type="button" class="face" data-toggle-picker>
          <span class="ic">▤</span>
          <span class="nm">${esc(cur ? (cur.path || this._root) : this._root)}</span>
          <span class="ct">${cur ? cur.files : 0} file${cur && cur.files === 1 ? "" : "s"}</span>
          <span class="cv">▾</span>
        </button>
        ${this._pickerOpen ? `<div class="menu">${this._folders.map((f) => `
          <button type="button" data-folder="${esc(f.path)}" aria-current="${f.path === current}">
            <span class="lbl" style="padding-left:${f.depth * 14}px">${esc(f.path ? f.name : this._root)}</span>
            <span class="n">${f.files}</span>
          </button>`).join("")}</div>` : ""}
      </div>`;
  }

  _wirePicker(scope, onPick) {
    const face = scope.querySelector("[data-toggle-picker]");
    if (face) face.onclick = (e) => { e.stopPropagation(); this._pickerOpen = !this._pickerOpen; onPick(null); };
    scope.querySelectorAll("[data-folder]").forEach((b) => (b.onclick = (e) => {
      e.stopPropagation();
      this._pickerOpen = false;
      onPick(b.dataset.folder);
    }));
  }

  // ── library ────────────────────────────────────────────
  _libraryView() {
    const here = this._inFolder(this._folder);
    return `
      <div class="libtop">
        ${this._pickerHtml(this._folder)}
        <button class="btn" id="mkdir">New Folder</button>
        ${this._folder ? `<button class="btn peril" id="rmdir">Delete Folder</button>` : ""}
      </div>
      ${this._busy ? `<div class="warn">${esc(this._busy)}<div class="bar-progress"><i></i></div></div>` : ""}
      <div class="shelf${this._animate ? " enter" : ""}">
        <div class="head"><span>${esc(this._folder || this._root)}</span><span style="flex:0">${here.length} file${here.length === 1 ? "" : "s"}</span></div>
        ${here.length
          ? here.map((f, i) => `
            <div class="row">
              <span class="idx">${String(i + 1).padStart(2, "0")}</span>
              <span class="nm">${esc(f.name)}</span>
              <span class="sz">${kb(f.size)}</span>
              <button class="btn tiny peril kill" data-rm="${esc(f.path)}">Delete</button>
            </div>`).join("")
          : `<div class="blank">This folder holds no media yet.</div>`}
      </div>`;
  }

  _wireLibrary(root) {
    this._wirePicker(root, (folder) => {
      if (folder !== null) this._folder = folder;
      this._render();
    });
    root.querySelector("#mkdir").onclick = () => this._newFolder();
    const rm = root.querySelector("#rmdir");
    if (rm) rm.onclick = () => this._deletePath(this._folder, "folder");
    root.querySelectorAll("[data-rm]").forEach((b) => (b.onclick = () => this._deletePath(b.dataset.rm, "file")));
  }

  async _newFolder() {
    const name = await this._prompt({
      eyebrow: "New folder", title: `Inside ${this._folder || this._root}`,
      label: "Folder name", placeholder: "Quran", action: "Create folder",
    });
    if (!name) return;
    try {
      const res = await this._api("POST", "media/folder", { parent: this._folder, name });
      this._toast(`Folder “${name}” created`);
      await this._refresh();
      this._folder = res.path;
      this._render();
    } catch (err) { this._toast(this._why(err, "Could not create folder"), true); }
  }

  _chooseFiles() {
    const input = this.shadowRoot.getElementById("picker-input");
    input.value = "";
    input.onchange = () => input.files.length && this._upload([...input.files]);
    input.click();
  }

  async _upload(files) {
    const dest = this._folder || this._root;
    let done = 0;
    for (const file of files) {
      this._busy = `Uploading ${file.name} (${done + 1} of ${files.length}) to ${dest}…`;
      this._render();
      const form = new FormData();
      form.append("folder", this._folder);
      form.append("file", file, file.name);
      try {
        const res = await fetch("/api/media_scheduler/media/upload", {
          method: "POST",
          headers: { Authorization: `Bearer ${this._hass.auth.data.access_token}` },
          body: form,
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw data;
        done++;
      } catch (err) {
        this._toast(this._why(err, `Could not upload ${file.name}`), true);
      }
    }
    this._busy = "";
    if (done) this._toast(`${done} file${done === 1 ? "" : "s"} uploaded to ${dest}`);
    await this._refresh();
  }

  // Asks the backend first: it reports folder contents and schedule usage,
  // and only deletes once `confirm` comes back true.
  async _deletePath(path, kind, confirm = false) {
    try {
      await this._api("POST", "media/delete", { path, confirm });
      this._toast(`${kind === "folder" ? "Folder" : "File"} “${path}” deleted`);
      if (kind === "folder" && this._folder === path) this._folder = "";
      await this._refresh();
      return;
    } catch (err) {
      const info = err?.body || err;
      if (!info?.confirm_required) {
        this._toast(this._why(err, "Could not delete"), true);
        return;
      }
      const parts = [];
      if (info.files) parts.push(`${info.files} file${info.files === 1 ? "" : "s"}`);
      if (info.folders) parts.push(`${info.folders} sub-folder${info.folders === 1 ? "" : "s"}`);
      const ok = await this._confirm({
        eyebrow: `Delete ${info.kind}`,
        title: path,
        body: `
          ${parts.length ? `<p class="bad">This folder is not empty — it contains ${parts.join(" and ")}. All of it will be permanently deleted.</p>` : ""}
          ${info.used_by?.length ? `<p class="warn">Still used by ${info.used_by.length} schedule${info.used_by.length === 1 ? "" : "s"}: ${esc(info.used_by.join(", "))}. Those schedules will skip the missing media.</p>` : ""}
          <p class="note">This cannot be undone.</p>`,
        action: `Delete permanently`,
      });
      if (ok) await this._deletePath(path, kind, true);
    }
  }

  // ── generic dialogs ────────────────────────────────────
  _dialog(html, wire) {
    let dlg = this.shadowRoot.getElementById("dlg");
    if (!dlg) {
      dlg = document.createElement("dialog");
      dlg.id = "dlg";
      this.shadowRoot.appendChild(dlg);
    }
    dlg.innerHTML = html;
    wire(dlg);
    if (!dlg.open) dlg.showModal();
    return dlg;
  }

  _confirm({ eyebrow, title, body, action }) {
    return new Promise((resolve) => {
      const dlg = this._dialog(
        `<div class="dhead"><div class="eyebrow">${esc(eyebrow)}</div><h2>${esc(title)}</h2></div>
         <div class="dbody">${body}</div>
         <div class="dfoot"><button class="btn" id="no">Cancel</button><button class="btn peril" id="yes">${esc(action)}</button></div>`,
        (d) => {
          d.querySelector("#no").onclick = () => { d.close(); resolve(false); };
          d.querySelector("#yes").onclick = () => { d.close(); resolve(true); };
        }
      );
      dlg.oncancel = () => resolve(false);
    });
  }

  _prompt({ eyebrow, title, label, placeholder, action }) {
    return new Promise((resolve) => {
      const dlg = this._dialog(
        `<div class="dhead"><div class="eyebrow">${esc(eyebrow)}</div><h2>${esc(title)}</h2></div>
         <div class="dbody"><div><label class="lb" for="v">${esc(label)}</label>
           <input id="v" placeholder="${esc(placeholder)}" autocomplete="off"></div></div>
         <div class="dfoot"><button class="btn" id="no">Cancel</button><button class="btn gold" id="yes">${esc(action)}</button></div>`,
        (d) => {
          const input = d.querySelector("#v");
          const go = () => { const v = input.value.trim(); d.close(); resolve(v || null); };
          d.querySelector("#no").onclick = () => { d.close(); resolve(null); };
          d.querySelector("#yes").onclick = go;
          input.onkeydown = (e) => { if (e.key === "Enter") { e.preventDefault(); go(); } };
          setTimeout(() => input.focus(), 60);
        }
      );
      dlg.oncancel = () => resolve(null);
    });
  }

  // ── schedule editor ────────────────────────────────────
  _openEditor(existing) {
    const today = new Date().toISOString().slice(0, 10);
    this._draft = existing
      ? { ...existing, files: [...existing.files] }
      : {
          name: "", enabled: true, media_player: this._players()[0]?.id || "", files: [],
          repeat: "once", repeat_count: 2, shuffle: false, recurrence: "daily",
          start_time: "08:00", end_time: "", days: [], date: today, start_date: "", end_date: "",
        };
    this._editorFolder = this._folder;
    this._editorError = "";
    this._renderEditor();
  }

  _renderEditor() {
    const d = this._draft;
    const players = this._players();
    const chosen = this._hass.states[d.media_player];
    const cantQueue = chosen && d.files.length > 1 && !(chosen.attributes.supported_features & ENQUEUE);
    const here = this._inFolder(this._editorFolder);

    const dlg = this._dialog(
      `<div class="dhead">
         <div class="eyebrow">${d.id ? "Edit schedule" : "New schedule"}</div>
         <h2>${esc(d.name || "Untitled")}</h2>
       </div>
       <div class="dbody">
         ${this._editorError ? `<p class="bad">${esc(this._editorError)}</p>` : ""}

         <div><label class="lb" for="f-name">Name</label>
           <input id="f-name" value="${esc(d.name)}" placeholder="Morning azkar"></div>

         <div><label class="lb" for="f-player">Play on</label>
           <select id="f-player">
             ${players.map((p) => `<option value="${esc(p.id)}" ${p.id === d.media_player ? "selected" : ""}>${esc(p.name)}${p.queues ? "" : "  (no queue)"}</option>`).join("")
               || `<option value="">No media players found</option>`}
           </select></div>
         ${cantQueue ? `<p class="warn">${esc(chosen.attributes.friendly_name || d.media_player)} cannot queue media — only the first track would play. Choose a player marked without “no queue”.</p>` : ""}

         <div>
           <label class="lb">Playlist</label>
           ${d.files.length
             ? `<ol class="queue">${d.files.map((f, i) => `
                 <li><span class="ord">${String(i + 1).padStart(2, "0")}</span><span class="n">${esc(f)}</span>
                   <button data-up="${i}" ${i === 0 ? "disabled" : ""} title="Move up">↑</button>
                   <button data-down="${i}" ${i === d.files.length - 1 ? "disabled" : ""} title="Move down">↓</button>
                   <button data-rm="${i}" title="Remove">✕</button></li>`).join("")}</ol>`
             : `<p class="note">Nothing chosen yet — pick a folder and tick tracks below.</p>`}
         </div>

         <div>
           <label class="lb">Browse folder</label>
           ${this._pickerHtml(this._editorFolder, { id: "epicker" })}
           <div class="files" style="margin-top:10px">
             ${here.length
               ? here.map((f) => `<label class="f"><input type="checkbox" data-file="${esc(f.path)}" ${d.files.includes(f.path) ? "checked" : ""}><span>${esc(f.name)}</span></label>`).join("")
               : `<div class="blank">No media in this folder.</div>`}
           </div>
         </div>

         <div class="cols">
           <div><label class="lb" for="f-repeat">Playback</label>
             <select id="f-repeat">
               <option value="once" ${d.repeat === "once" ? "selected" : ""}>Play once</option>
               <option value="count" ${d.repeat === "count" ? "selected" : ""}>Repeat N times</option>
               <option value="forever" ${d.repeat === "forever" ? "selected" : ""}>Repeat until end</option>
             </select></div>
           ${d.repeat === "count"
             ? `<div><label class="lb" for="f-count">How many times</label><input id="f-count" type="number" min="2" max="100" value="${esc(d.repeat_count || 2)}"></div>`
             : ""}
           <div><label class="lb">Order</label>
             <label class="sw"><input type="checkbox" id="f-shuffle" ${d.shuffle ? "checked" : ""}> Shuffle tracks</label></div>
         </div>
         ${d.repeat === "forever" ? `<p class="warn">Repeat-until-end needs an end time — that is what stops it.</p>` : ""}

         <div class="cols">
           <div><label class="lb" for="f-start">Start</label><input id="f-start" type="time" value="${esc(d.start_time)}"></div>
           <div><label class="lb" for="f-end">End (optional)</label><input id="f-end" type="time" value="${esc(d.end_time || "")}"></div>
           <div><label class="lb" for="f-rec">Repeats on</label>
             <select id="f-rec">
               <option value="once" ${d.recurrence === "once" ? "selected" : ""}>A single date</option>
               <option value="daily" ${d.recurrence === "daily" ? "selected" : ""}>Every day</option>
               <option value="weekly" ${d.recurrence === "weekly" ? "selected" : ""}>Chosen weekdays</option>
             </select></div>
         </div>

         ${d.recurrence === "once"
           ? `<div><label class="lb" for="f-date">Date</label><input id="f-date" type="date" value="${esc(d.date || "")}"></div>`
           : `${d.recurrence === "weekly"
                ? `<div><label class="lb">Days</label><div class="chips">${DAYS.map((n, i) => `<button type="button" data-day="${i}" aria-pressed="${d.days.includes(i)}">${n}</button>`).join("")}</div></div>`
                : ""}
              <div class="cols">
                <div><label class="lb" for="f-sd">First day (optional)</label><input id="f-sd" type="date" value="${esc(d.start_date || "")}"></div>
                <div><label class="lb" for="f-ed">Last day (optional)</label><input id="f-ed" type="date" value="${esc(d.end_date || "")}"></div>
              </div>`}

         <label class="sw"><input type="checkbox" id="f-enabled" ${d.enabled ? "checked" : ""}> Active</label>
       </div>
       <div class="dfoot">
         <button class="btn" id="cancel">Cancel</button>
         <button class="btn gold" id="save">${d.id ? "Save changes" : "Create schedule"}</button>
       </div>`,
      (dl) => this._wireEditor(dl)
    );
    return dlg;
  }

  _wireEditor(dlg) {
    const d = this._draft;
    const g = (sel) => dlg.querySelector(sel);
    const sync = () => {
      d.name = g("#f-name").value;
      d.media_player = g("#f-player").value;
      d.start_time = g("#f-start").value;
      d.end_time = g("#f-end").value;
      d.recurrence = g("#f-rec").value;
      d.repeat = g("#f-repeat").value;
      d.shuffle = g("#f-shuffle").checked;
      d.enabled = g("#f-enabled").checked;
      if (g("#f-count")) d.repeat_count = Number(g("#f-count").value);
      if (g("#f-date")) d.date = g("#f-date").value;
      if (g("#f-sd")) d.start_date = g("#f-sd").value;
      if (g("#f-ed")) d.end_date = g("#f-ed").value;
    };
    const redraw = () => { sync(); this._renderEditor(); };

    ["#f-rec", "#f-repeat", "#f-player"].forEach((s) => (g(s).onchange = redraw));
    g("#f-name").oninput = () => { d.name = g("#f-name").value; };

    this._wirePicker(dlg, (folder) => {
      sync();
      if (folder !== null) this._editorFolder = folder;
      this._renderEditor();
    });

    dlg.querySelectorAll("[data-day]").forEach((b) => (b.onclick = () => {
      sync();
      const i = Number(b.dataset.day);
      d.days = d.days.includes(i) ? d.days.filter((x) => x !== i) : [...d.days, i].sort();
      this._renderEditor();
    }));
    dlg.querySelectorAll("[data-rm]").forEach((b) => (b.onclick = () => {
      sync(); d.files.splice(Number(b.dataset.rm), 1); this._renderEditor();
    }));
    dlg.querySelectorAll("[data-up]").forEach((b) => (b.onclick = () => {
      sync(); const i = Number(b.dataset.up);
      [d.files[i - 1], d.files[i]] = [d.files[i], d.files[i - 1]]; this._renderEditor();
    }));
    dlg.querySelectorAll("[data-down]").forEach((b) => (b.onclick = () => {
      sync(); const i = Number(b.dataset.down);
      [d.files[i + 1], d.files[i]] = [d.files[i], d.files[i + 1]]; this._renderEditor();
    }));
    dlg.querySelectorAll("[data-file]").forEach((cb) => (cb.onchange = () => {
      sync();
      const p = cb.dataset.file;
      d.files = cb.checked ? [...d.files, p] : d.files.filter((x) => x !== p);
      this._renderEditor();
    }));

    g("#cancel").onclick = () => dlg.close();
    g("#save").onclick = async () => {
      sync();
      try {
        if (d.id) await this._api("PUT", `schedules/${d.id}`, d);
        else await this._api("POST", "schedules", d);
        dlg.close();
        this._toast(`“${d.name}” saved`);
        this._view = "schedules";
        this._refresh(true);
      } catch (err) {
        this._editorError = this._why(err, "Could not save");
        this._renderEditor();
        this.shadowRoot.getElementById("dlg").showModal();
      }
    };
  }
}

// A page that already loaded an older build of this module (e.g. straight after
// a redeploy) would otherwise throw on the second define and show nothing.
if (!customElements.get("media-scheduler-panel")) {
  customElements.define("media-scheduler-panel", MediaSchedulerPanel);
}
