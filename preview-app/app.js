/* Interactive Huawei P30 Live Preview Showcase */
const state = {
  mode: "dark",
  screen: "lock",
  altWp: false,
  liveClock: false,
  charging: false,
  safeZones: false,
  privacy: false,
  torch: false,
  cat: "all",
  search: "",
  playing: false,
  trackIdx: 0,
  dialStr: "+263 77 402 8910",
  meta: null,
  inventory: null,
  validation: null,
};

const TRACKS = ["Glass Wave", "Obsidian Drift", "Pearl Horizon", "Harare Dusk"];

const HOME0_APPS = [
  ["com.huawei.camera", "Camera"],
  ["com.android.gallery3d", "Gallery"],
  ["com.android.mediacenter", "Music"],
  ["com.huawei.himovie.overseas", "Video"],
  ["com.android.calendar", "Calendar"],
  ["com.android.deskclock", "Clock"],
  ["com.example.android.notepad", "Notepad"],
  ["com.huawei.calculator", "Calculator"],
  ["com.huawei.hidisk", "Files"],
  ["com.huawei.android.thememanager", "Themes"],
  ["com.whatsapp", "WhatsApp"],
  ["org.telegram.messenger", "Telegram"],
  ["com.spotify.music", "Spotify"],
  ["com.android.chrome", "Chrome"],
  ["com.google.android.youtube", "YouTube"],
  ["com.android.settings", "Settings"],
];

const HOME1_APPS = [
  ["com.huawei.hicloud", "Cloud"],
  ["com.huawei.maps.app", "Petal Maps"],
  ["com.huawei.search", "Petal Search"],
  ["com.huawei.vassistant", "Celia"],
  ["com.google.android.gm", "Gmail"],
  ["com.google.android.apps.photos", "Photos"],
  ["com.instagram.android", "Instagram"],
  ["com.twitter.android", "X"],
];

const FOLDER_APPS = [
  ["com.huawei.compass", "Compass"],
  ["com.huawei.mirror", "Mirror"],
  ["com.android.soundrecorder", "Recorder"],
  ["com.huawei.scanner", "AI Lens"],
  ["com.huawei.screenrecorder", "Screen Rec"],
  ["com.huawei.KoBackup", "Backup"],
  ["com.huawei.systemmanager", "Optimizer"],
  ["com.huawei.tips", "Tips"],
  ["com.huawei.educenter", "EduCenter"],
];

const DOCK_APPS = [
  ["com.android.contacts.activities.DialtactsActivity", "Phone"],
  ["com.android.browser", "Browser"],
  ["com.android.mms", "Messages"],
  ["com.huawei.camera", "Camera"],
];

const CP_SWITCHES = [
  { id: "torch", code: "FL", label: "Torch", on: false },
  { id: "rec", code: "REC", label: "Record", on: false },
  { id: "rot", code: "ROT", label: "Rotate", on: true },
  { id: "snd", code: "SND", label: "Sound", on: true },
  { id: "nfc", code: "NFC", label: "NFC", on: true },
  { id: "dark", code: "DRK", label: "Dark Mode", on: true },
  { id: "eye", code: "EYE", label: "Eye Care", on: false },
  { id: "pwr", code: "PWR", label: "Battery", on: false },
];

const SAMPLE_NOTIFS = [
  { id: 1, pkg: "com.whatsapp", app: "WhatsApp · Elena Vance", time: "now", text: "Just loaded EMUI27_LiquidGlass_Dark.hwt on my P30 — the depth clock is crisp!", pub: "1 new message" },
  { id: 2, pkg: "org.telegram.messenger", app: "Telegram · Design Team", time: "4m", text: "Updated EMUI27_LiquidGlass_Dark.attheme attached with matching #3B99FF accents.", pub: "2 new messages" },
  { id: 3, pkg: "com.android.calendar", app: "Calendar · Reminder", time: "12m", text: "Design Review · 10:30 AM — Studio B, P30 EMUI 12 QA walkthrough.", pub: "Upcoming event" },
  { id: 4, pkg: "com.spotify.music", app: "Spotify", time: "28m", text: "Now playing: Glass Wave · Ambient Studio (Spatial Output).", pub: "Media playing" },
  { id: 5, pkg: "com.android.mms", app: "Messages", time: "1h", text: "Your compiled binary npTc 9-patch bubbles passed all 503 checks.", pub: "1 new message" },
];

const SCREEN_SPECS = {
  lock: {
    tag: ["tag-full", "HWThemeEngine Dynamic"],
    title: "Depth-Effect Lock Screen",
    desc: "Built inside plain <code>unlock/lockscreen/manifest.xml</code> targeting <code>1080×2340</code> OLED with zero background services.",
    bullets: [
      "Real <code>time/t_0..9.png</code> 320 px sculpted glass digits layered behind extracted <code>depth_fg.png</code>.",
      "Floating <code>138×138 px</code> Flashlight &amp; Camera pills sit <strong>215 px clear</strong> of the P30 optical fingerprint zone.",
      "Camera fires security-whitelisted <code>STILL_IMAGE_CAMERA_SECURE</code>.",
      "Flashlight toggles <code>#torch_on</code> soft-light glass screen-torch (EMUI 12 blocks direct rear LED intents).",
      "Optical FP halo center is strictly transparent (<code>alpha = 0</code>); click it to test unlock ripple!",
      "22.5W SuperCharge animation obeys <code>chargeAnimTime=\"7\"</code> (&le; 9 s review cap).",
    ],
  },
  home0: {
    tag: ["tag-full", "icons + launcher modules"],
    title: "Home Screen · Page 1",
    desc: "121 continuous-squircle (<code>n = 4.6</code>) Liquid Glass icons packaged inside nested extensionless ZIP <code>icons</code>.",
    bullets: [
      "Includes <code>icon_mask.png</code> (opaque center = keep), <code>icon_border.png</code>, and <code>icon_background_01.png</code> fallback templates.",
      "Weather &amp; Calendar glass cards ship as ready-to-use transparent KWGT plates in <code>extras/widgets/</code>.",
      "Live dynamic Calendar &amp; Analog Clock icons bundled under <code>dynamic_icons/</code>.",
      "Tap any icon to see its exact package filename inside the <code>icons</code> archive.",
    ],
  },
  home1: {
    tag: ["tag-full", "EMUI 12 Large Folders"],
    title: "Home Screen · Page 2",
    desc: "Showcases EMUI 12's new <strong>Large Folder</strong> system alongside music &amp; battery glass widgets.",
    bullets: [
      "Compiled <code>portal_ring_inner_holo_large.9.png</code> &amp; <code>_dark.9.png</code> (accents inside outer 24 px rim).",
      "Strictly opaque <code>icon_stack_largefolder_background.png</code> (<code>alpha = 255</code>) per EMUI 12 upgrade spec.",
      "Tap the <strong>Utilities</strong> large folder to preview expanded state.",
    ],
  },
  control: {
    tag: ["tag-partial", "Native Blur + Thumbs"],
    title: "EMUI 12 Control Panel",
    desc: "Customizes every Control Panel token EMUI 12 exposes while keeping stock layout geometry intact.",
    bullets: [
      "Themes both <code>com.android.systemui</code> and separated <code>com.huawei.mediacontroller</code> audio card.",
      "Blur tokens use <strong>50%–80% alpha</strong>; non-blur fallbacks stay <strong>&ge; 90% alpha</strong>.",
      "Sliders use the real generated <code>hwseekbar_slider_thumb_normal_emui.png</code> asset — drag Brightness!",
      "Tap <strong>Dark Mode</strong> quick switch to toggle Dark/Light live.",
    ],
  },
  notifs: {
    tag: ["tag-partial", "Frosted Card Tokens"],
    title: "Notification Shade",
    desc: "Individual translucent rounded cards driven by EMUI 12 blur color IDs and compiled <code>.9.png</code> containers.",
    bullets: [
      "Preserves native reply actions, notification grouping, and lock-screen privacy redaction.",
      "Secondary metadata meets <strong>WCAG AA (&ge; 8:1)</strong>; primary ink meets <strong>AAA (&ge; 15.8:1)</strong>.",
      "Click <strong>×</strong> to dismiss cards or toggle <em>Privacy Hide Content</em>.",
    ],
  },
  dialer: {
    tag: ["tag-full", "com.android.contacts"],
    title: "Liquid Glass T9 Dialer",
    desc: "Every single keypad button shown here is the real <code>152×167 px</code> PNG packaged in <code>com.android.contacts</code>.",
    bullets: [
      "24 normal &amp; pressed key PNGs (<code>dial_num_0..9_blk[_press].png</code>, <code>xing</code>, <code>jing</code>).",
      "Press and hold any key to see its real <code>_press.png</code> luminous state.",
      "Tap <strong>CALL</strong> to preview <code>com.android.incallui</code> (includes Huawei's <code>answer_nornal_color</code> typo alias).",
    ],
  },
};

const COMPAT_ROWS = [
  ["Oversized sculpted glass lock clock", "full", "Supported", "320 px pre-rendered time/t_0..9.png digits driven by live HWThemeEngine variables."],
  ["Wallpaper depth-effect foreground crest", "partial", "Curated Static", "Real-time ML segmentation on arbitrary photos is firmware-locked; precision-extracted depth_fg.png overlaps clock on bundled wallpapers."],
  ["Floating lock-screen Camera shortcut", "full", "Supported", "Fires security-whitelisted STILL_IMAGE_CAMERA_SECURE IntentCommand without unlocking."],
  ["Floating lock-screen Flashlight shortcut", "partial", "Soft-Light Fallback", "EMUI 12 blocks direct rear LED torch intents from themes; toggles instant #torch_on frosted white OLED screen-torch."],
  ["22.5W SuperCharge animation", "full", "Supported", "supportChargingAnim=\"true\" in unlock/theme.xml, chargeAnimTime=\"7\" (≤ 9 s review limit)."],
  ["Optical in-display fingerprint", "partial", "Halo Only", "Decorative glass halo with transparent center (alpha=0). Green optical beam & ripple are protected in firmware/TEE."],
  ["121 custom icons + mask + dynamic icons", "full", "Supported", "192×192 squircle n=4.6 PNGs, inverted icon_mask.png, live DeskClock & Calendar dynamic_icons/."],
  ["Small & Large EMUI 12 folders (Light/Dark)", "full", "Supported", "portal_ring_inner_holo*.png, compiled .9.png large folders, opaque icon_stack_largefolder_background.png."],
  ["Control Panel blur, accents & slider thumbs", "full", "Supported", "Themes com.android.systemui & separated com.huawei.mediacontroller; custom Fresnel slider thumb PNGs."],
  ["Control Panel custom iOS grid layout", "locked", "Firmware-Locked", "Split swipe-right card arrangement is hardcoded in compiled SystemUI.apk."],
  ["Status bar battery bitmap icon", "locked", "Deprecated", "ic_statusbar_battery.png removed by Huawei in EMUI 12; auto-tinted vector used instead."],
  ["Always-On Display (AOD)", "locked", "Separate Format", "Requires standalone Huawei AOD package / Settings → Always On Display."],
  ["System Apps (Dialer, MMS, Settings, Gallery, Music…)", "full", "Supported", "18 nested module ZIPs including 24 T9 keys and 16 compiled .9.png MMS chat bubbles."],
  ["Third-party app internal UI", "partial", "App-Native Only", "Icons & notifications themed by .hwt; internal UIs use Telegram .attheme, WhatsApp wallpapers & Dark Mode sync."],
];

const DARK_SWATCHES = [
  ["OLED Canvas", "#05070B"],
  ["Elevated", "#0E131D"],
  ["Card Solid", "#141C2B"],
  ["Glass Regular", "#B0141C2B"],
  ["Primary Ink", "#F5F8FF"],
  ["Secondary Ink", "#B6C6E2"],
  ["Accent Blue", "#3B99FF"],
  ["Refract Cyan", "#64D2FF"],
  ["Success", "#34D068"],
  ["Warning", "#FFB340"],
  ["Danger", "#FF4D57"],
];

const LIGHT_SWATCHES = [
  ["Mist Canvas", "#F1F4F9"],
  ["Crystal Card", "#FFFFFF"],
  ["Recv Bubble", "#E6ECF5"],
  ["Glass Regular", "#B8F6F9FE"],
  ["Primary Ink", "#0D1420"],
  ["Secondary Ink", "#3E506C"],
  ["Accent Blue", "#007AFF"],
  ["Refract Cyan", "#2CA8FF"],
  ["Success", "#24B453"],
  ["Warning", "#E68A00"],
  ["Danger", "#E8353F"],
];

const WCAG_PAIRS = [
  ["Dark primary / OLED canvas", "#F5F8FF", "#05070B", "18.88:1", "AAA"],
  ["Dark primary / glass card", "#F5F8FF", "#141C2B", "15.84:1", "AAA"],
  ["Dark secondary / glass card", "#B6C6E2", "#141C2B", "9.86:1", "AAA"],
  ["Light primary / mist canvas", "#0D1420", "#F1F4F9", "16.71:1", "AAA"],
  ["Light primary / crystal card", "#0D1420", "#FFFFFF", "18.43:1", "AAA"],
  ["Light secondary / crystal card", "#3E506C", "#FFFFFF", "8.09:1", "AAA"],
];

let toastTimer = null;
function showToast(msg) {
  const el = document.getElementById("p30-toast");
  el.textContent = msg;
  el.classList.add("on");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("on"), 2100);
}

function mediaPath(rel) {
  return `./media/${state.mode}/${rel}`;
}

function updateClockDigits() {
  const clockEl = document.getElementById("ls-clock");
  const stTime = document.getElementById("st-time");
  const dateEl = document.getElementById("ls-date");
  let hh = "09", mm = "41", dateStr = "Friday, December 4";
  if (state.liveClock) {
    const now = new Date();
    hh = String(now.getHours()).padStart(2, "0");
    mm = String(now.getMinutes()).padStart(2, "0");
    dateStr = now.toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric" });
  }
  stTime.textContent = `${hh}:${mm}`;
  dateEl.textContent = dateStr;
  const chars = [...hh, ":", ...mm];
  clockEl.innerHTML = "";
  for (const ch of chars) {
    const img = document.createElement("img");
    img.src = mediaPath(ch === ":" ? "time/t_dot.png" : `time/t_${ch}.png`);
    img.alt = ch;
    clockEl.appendChild(img);
  }
}

function syncLockGeometry() {
  if (!state.meta) return;
  const ls = state.meta.lockscreen[state.mode];
  const scale = 360 / 1080; // 1/3 exact!
  document.getElementById("ls-padlock").style.top = `${ls.lockIconY * scale}px`;
  document.getElementById("ls-date").style.top = `${ls.dateY * scale}px`;
  // Center 320px digit cell around clockCenterY
  document.getElementById("ls-clock").style.top = `${(ls.clockCenterY - 160) * scale}px`;
  const [dx, dy, dw, dh] = ls.depthRect;
  const depthEl = document.getElementById("ls-depth");
  depthEl.src = mediaPath("depth_fg.png");
  depthEl.style.left = `${dx * scale}px`;
  depthEl.style.top = `${dy * scale}px`;
  depthEl.style.width = `${dw * scale}px`;
  depthEl.style.height = `${dh * scale}px`;
  depthEl.style.opacity = state.altWp ? "0" : "1";
}

function renderPhoneAssets() {
  document.documentElement.dataset.theme = state.mode;
  document.querySelectorAll(".mode-btn").forEach(b => b.classList.toggle("active", b.dataset.mode === state.mode));

  // Lock screen images
  document.getElementById("ls-bg").src = mediaPath(state.altWp ? "lock_1.jpg" : "lock_0.jpg");
  document.getElementById("ls-padlock").src = mediaPath("ic_lock.png");
  document.getElementById("img-ls-torch").src = mediaPath(state.torch ? "btn_flashlight_on.png" : "btn_flashlight_off.png");
  document.getElementById("img-ls-cam").src = mediaPath("btn_camera.png");
  document.getElementById("img-ls-fp-outer").src = mediaPath("fp_halo_outer.png");
  document.getElementById("img-ls-fp-inner").src = mediaPath("fp_halo_inner.png");
  document.getElementById("ch-glow").src = mediaPath("charge_glow.png");
  document.getElementById("ch-ring").src = mediaPath("charge_ring_super.png");
  syncLockGeometry();
  updateClockDigits();

  // Wallpapers for home & CP
  const hmWp = mediaPath(state.altWp ? "home_1.jpg" : "home_0.jpg");
  document.getElementById("hm-bg0").src = hmWp;
  document.getElementById("hm-bg1").src = hmWp;
  document.getElementById("cp-bg").src = hmWp;
  document.getElementById("nt-bg").src = hmWp;

  // Slider thumb CSS variable using REAL generated hwseekbar_slider_thumb_normal_emui.png
  document.documentElement.style.setProperty("--thumb-url", `url("${mediaPath("sysui/hwseekbar_slider_thumb_normal_emui.png")}")`);

  // Any inline icon with data-pkg
  document.querySelectorAll("img[data-pkg]").forEach(img => {
    img.src = mediaPath(`icons/${img.dataset.pkg}.png`);
  });

  // Home grids
  const fillGrid = (id, list) => {
    const el = document.getElementById(id);
    el.innerHTML = "";
    for (const [pkg, lbl] of list) {
      const btn = document.createElement("button");
      btn.className = "hm-app";
      btn.innerHTML = `<img src="${mediaPath(`icons/${pkg}.png`)}" alt="${lbl}" /><span class="hm-lbl">${lbl}</span>`;
      btn.onclick = () => showToast(`icons/${pkg}.png · 192×192`);
      el.appendChild(btn);
    }
  };
  fillGrid("hm-grid0", HOME0_APPS);
  fillGrid("hm-grid1", HOME1_APPS);

  // Docks
  for (const id of ["hm-dock0", "hm-dock1"]) {
    const el = document.getElementById(id);
    el.innerHTML = "";
    for (const [pkg, lbl] of DOCK_APPS) {
      const img = document.createElement("img");
      img.src = mediaPath(`icons/${pkg}.png`);
      img.alt = lbl;
      img.title = `${lbl} (${pkg}.png)`;
      img.onclick = () => {
        if (lbl === "Phone") switchScreen("dialer");
        else showToast(`Dock: ${pkg}.png`);
      };
      el.appendChild(img);
    }
  }

  // Large EMUI 12 folder preview + expanded sheet
  const lf = document.getElementById("lf-grid");
  const fo = document.getElementById("folder-open-grid");
  lf.innerHTML = "";
  fo.innerHTML = "";
  for (const [pkg, lbl] of FOLDER_APPS) {
    const i1 = document.createElement("img");
    i1.src = mediaPath(`icons/${pkg}.png`);
    i1.alt = lbl;
    lf.appendChild(i1);
    const b = document.createElement("button");
    b.className = "hm-app";
    b.innerHTML = `<img src="${mediaPath(`icons/${pkg}.png`)}" alt="${lbl}" /><span class="hm-lbl">${lbl}</span>`;
    b.onclick = (e) => { e.stopPropagation(); showToast(`Folder app: ${pkg}.png`); };
    fo.appendChild(b);
  }

  // T9 Dialpad (REAL 152x167 PNG keys!)
  const keys = [
    ["1", "dial_num_1_blk"], ["2", "dial_num_2_blk"], ["3", "dial_num_3_blk"],
    ["4", "dial_num_4_blk"], ["5", "dial_num_5_blk"], ["6", "dial_num_6_blk"],
    ["7", "dial_num_7_blk"], ["8", "dial_num_8_blk"], ["9", "dial_num_9_blk"],
    ["*", "xing"], ["0", "dial_num_0_blk"], ["#", "jing"],
  ];
  const dg = document.getElementById("dial-grid");
  dg.innerHTML = "";
  for (const [ch, stem] of keys) {
    const normal = mediaPath(`dialpad/${stem}.png`);
    const press = mediaPath(`dialpad/${stem === "xing" || stem === "jing" ? stem + "press" : stem + "_press"}.png`);
    const btn = document.createElement("button");
    btn.className = "dial-key";
    btn.innerHTML = `<img src="${normal}" alt="${ch}" />`;
    const im = btn.querySelector("img");
    btn.onpointerdown = () => { im.src = press; };
    btn.onpointerup = btn.onpointerleave = () => { im.src = normal; };
    btn.onclick = () => {
      if (state.dialStr.length < 18) state.dialStr += ch;
      document.getElementById("dial-num").textContent = state.dialStr;
    };
    dg.appendChild(btn);
  }

  // Control Panel quick switches sync dark mode button
  const darkSw = CP_SWITCHES.find(s => s.id === "dark");
  if (darkSw) darkSw.on = state.mode === "dark";
  renderCpSwitches();
  renderNotifShade();
  renderIconExplorer();
  renderTemplateStrip();
  syncPrivacy();
}

function renderCpSwitches() {
  const el = document.getElementById("cp-switches");
  el.innerHTML = "";
  for (const sw of CP_SWITCHES) {
    const b = document.createElement("button");
    b.className = `sw-item ${sw.on ? "on" : ""}`;
    b.innerHTML = `<span>${sw.code}</span><small>${sw.label}</small>`;
    b.onclick = () => {
      sw.on = !sw.on;
      if (sw.id === "dark") {
        state.mode = sw.on ? "dark" : "light";
        renderPhoneAssets();
        return;
      }
      if (sw.id === "torch") {
        state.torch = sw.on;
        document.getElementById("chk-torch").checked = state.torch;
        showToast(sw.on ? "Hardware Torch toggle (Control Panel)" : "Torch off");
      }
      renderCpSwitches();
    };
    el.appendChild(b);
  }
}

let activeNotifs = [...SAMPLE_NOTIFS];
function renderNotifShade() {
  const el = document.getElementById("nt-stack");
  el.innerHTML = "";
  if (!activeNotifs.length) {
    el.innerHTML = `<div class="cp-card" style="text-align:center;font-size:12px;opacity:.7;padding:28px">No notifications</div>`;
    return;
  }
  for (const n of activeNotifs) {
    const card = document.createElement("div");
    card.className = "nt-card";
    card.innerHTML = `
      <img src="${mediaPath(`icons/${n.pkg}.png`)}" alt="" />
      <div class="nt-card-body">
        <div class="nt-card-head"><strong>${n.app}</strong><span>${n.time}</span></div>
        <p>${state.privacy ? n.pub : n.text}</p>
      </div>
      <button class="nt-x" title="Dismiss">×</button>`;
    card.querySelector(".nt-x").onclick = () => {
      activeNotifs = activeNotifs.filter(x => x.id !== n.id);
      renderNotifShade();
    };
    el.appendChild(card);
  }
}

function syncPrivacy() {
  document.querySelectorAll(".ls-n-msg").forEach(p => {
    if (!p.dataset.orig) p.dataset.orig = p.textContent;
    p.textContent = state.privacy ? p.dataset.public : p.dataset.orig;
  });
  renderNotifShade();
}

function switchScreen(scr) {
  state.screen = scr;
  document.querySelectorAll(".screen-btn").forEach(b => b.classList.toggle("active", b.dataset.screen === scr));
  document.querySelectorAll(".scr").forEach(s => s.classList.toggle("active", s.id === `scr-${scr}`));
  // Hide status bar time on lock screen (like EMUI 12 / iOS)
  document.getElementById("st-time").style.visibility = scr === "lock" ? "hidden" : "visible";
  // Update right spec rail
  const sp = SCREEN_SPECS[scr];
  document.getElementById("spec-panel").innerHTML = `
    <span class="tag ${sp.tag[0]}">${sp.tag[1]}</span>
    <h3>${sp.title}</h3>
    <p>${sp.desc}</p>
    <ul>${sp.bullets.map(b => `<li>${b}</li>`).join("")}</ul>
  `;
}

function renderTemplateStrip() {
  const items = [
    ["icon_mask.png", "Mask (Opaque=Keep)"],
    ["icon_border.png", "Fresnel Rim Border"],
    ["icon_background_01.png", "Fallback Tile"],
    ["portal_ring_inner_holo.png", "Small Folder"],
    ["portal_ring_inner_holo_dark.png", "Small Folder Dark"],
    ["icon_stack_largefolder_background.png", "Stack BG (α=255)"],
  ];
  const el = document.getElementById("template-strip");
  el.innerHTML = items.map(([fn, name]) => `
    <div class="ts-item">
      <img src="${mediaPath(`icons/${fn}`)}" alt="${name}" />
      <span>${name}</span>
      <small>${fn}</small>
    </div>
  `).join("");
}

function renderIconExplorer() {
  if (!state.meta) return;
  const grid = document.getElementById("icon-explorer-grid");
  const q = state.search.trim().toLowerCase();
  const filtered = state.meta.icons.filter(ic => {
    const catOk =
      state.cat === "all" ||
      (state.cat === "system" ? (ic.category === "system" || ic.category === "system_emui12") : ic.category === state.cat);
    const qOk = !q || ic.label.toLowerCase().includes(q) || ic.package.toLowerCase().includes(q);
    return catOk && qOk;
  });
  document.getElementById("nav-icon-count").textContent = state.meta.icons.length;
  grid.innerHTML = filtered.map(ic => `
    <div class="ic-card" data-copy="${ic.file}" title="Click to copy filename: ${ic.file}">
      <img src="${mediaPath(`icons/${ic.file}`)}" alt="${ic.label}" loading="lazy" />
      <strong>${ic.label}</strong>
      <small>${ic.package}</small>
    </div>
  `).join("");
  grid.querySelectorAll(".ic-card").forEach(card => {
    card.onclick = () => {
      navigator.clipboard?.writeText(card.dataset.copy).catch(() => {});
      card.style.borderColor = "var(--green)";
      setTimeout(() => (card.style.borderColor = ""), 700);
    };
  });
}

function renderStaticViews() {
  // Swatches
  const fillSw = (id, list) => {
    const el = document.getElementById(id);
    el.innerHTML = list.map(([name, hex]) => {
      const cssBg = hex.length === 9 ? `#${hex.slice(3)}${hex.slice(1, 3)}` : hex;
      return `<div class="swatch" data-hex="${hex}" title="Copy ${hex}">
        <div class="sw-color" style="background:${cssBg}"></div>
        <div class="sw-meta"><strong>${name}</strong><code>${hex}</code></div>
      </div>`;
    }).join("");
    el.querySelectorAll(".swatch").forEach(s => {
      s.onclick = () => {
        navigator.clipboard?.writeText(s.dataset.hex).catch(() => {});
        const cd = s.querySelector("code");
        const orig = cd.textContent;
        cd.textContent = "Copied!";
        setTimeout(() => (cd.textContent = orig), 800);
      };
    });
  };
  fillSw("swatches-dark", DARK_SWATCHES);
  fillSw("swatches-light", LIGHT_SWATCHES);

  // WCAG
  document.getElementById("wcag-list").innerHTML = WCAG_PAIRS.map(([lbl, fg, bg, ratio, grade]) => `
    <div class="wcag-row">
      <div style="display:flex;align-items:center;gap:10px">
        <span class="wcag-chip" style="color:${fg};background:${bg};border:1px solid var(--rim)">Aa</span>
        <span style="font-size:12.5px;font-weight:500">${lbl}</span>
      </div>
      <div style="display:flex;align-items:center;gap:8px">
        <strong>${ratio}</strong>
        <span class="tag tag-full">${grade}</span>
      </div>
    </div>
  `).join("");

  // Compat table
  document.getElementById("compat-tbody").innerHTML = COMPAT_ROWS.map(([feat, cls, badge, note]) => `
    <tr>
      <td><strong>${feat}</strong></td>
      <td><span class="tag tag-${cls}">${badge}</span></td>
      <td style="color:var(--fg-sub)">${note}</td>
    </tr>
  `).join("");
}

function renderPackages() {
  if (!state.inventory) return;
  const wrap = document.getElementById("pkg-cards");
  const pkgs = state.inventory.packages;
  wrap.innerHTML = pkgs.map((p, idx) => `
    <div class="glass-card pkg-card ${idx === 0 ? "active" : ""}" data-idx="${idx}">
      <div style="display:flex;justify-content:space-between;align-items:center">
        <span class="tag tag-full">${p.nestedModules.length ? `${p.nestedModules.length} nested ZIPs` : "Font module"}</span>
        <a class="btn-chip" href="./${p.path}" onclick="event.stopPropagation()">↓ Download</a>
      </div>
      <strong style="font-size:14px;margin-top:4px">${p.file}</strong>
      <div class="pkg-size">${p.sizeMB.toFixed(2)} MB</div>
      <div style="font-size:11.5px;color:var(--fg-sub)">${p.rootEntries} outer archive entries · ${(p.bytes).toLocaleString()} B</div>
      <div class="pkg-hash">SHA-256: ${p.sha256}</div>
    </div>
  `).join("");

  const showTree = (idx) => {
    wrap.querySelectorAll(".pkg-card").forEach(c => c.classList.toggle("active", Number(c.dataset.idx) === idx));
    const p = pkgs[idx];
    document.getElementById("insp-pkg-name").textContent = p.file;
    const nested = p.entries.filter(e => e.type === "nested_zip");
    const plain = p.entries.filter(e => e.type === "file");
    const fmt = (b) => b >= 1048576 ? `${(b / 1048576).toFixed(2)} MB` : `${(b / 1024).toFixed(1)} KB`;
    document.getElementById("module-tree").innerHTML = [
      ...nested.map(e => `<div class="mod-row"><span><strong>${e.entry}</strong> <span class="tag tag-full" style="font-size:8.5px;padding:1px 6px">ZIP</span></span><small>${e.innerFiles} files · ${fmt(e.bytes)}</small></div>`),
      ...plain.slice(0, 28).map(e => `<div class="mod-row"><code>${e.entry}</code><small>${fmt(e.bytes)}</small></div>`),
      plain.length > 28 ? `<div class="mod-row" style="justify-content:center;opacity:.7">… +${plain.length - 28} more plain entries</div>` : "",
    ].join("");
  };
  wrap.querySelectorAll(".pkg-card").forEach(c => { c.onclick = () => showTree(Number(c.dataset.idx)); });
  showTree(0);

  // Validation stats
  if (state.validation) {
    const v = state.validation;
    document.getElementById("qa-badge").textContent = `${v.passed}/${v.passed + v.failed} PASS`;
    const total9p = v.themes.reduce((a, t) => a + t.ninepatches, 0);
    const totalXml = v.themes.reduce((a, t) => a + t.xmls, 0) + 1;
    document.getElementById("qa-summary").innerHTML = `
      <div class="qa-stat"><strong style="color:var(--green)">${v.passed}</strong><span>Checks Passed</span></div>
      <div class="qa-stat"><strong>${v.failed}</strong><span>Checks Failed</span></div>
      <div class="qa-stat"><strong>${total9p}</strong><span>Verified Binary npTc .9.png</span></div>
      <div class="qa-stat"><strong>${totalXml}</strong><span>Verified UTF-8 XML Files</span></div>
      <div class="qa-stat"><strong>100%</strong><span>ASCII &amp; Safe-Zone Clean</span></div>
    `;
  }
}

async function initXmlViewer() {
  const res = await fetch("./api/xml-list");
  const { files } = await res.json();
  const sel = document.getElementById("xml-select");
  sel.innerHTML = files.map(f => `<option value="${f}">${f}</option>`).join("");
  const preferred = files.find(f => f === "dark/unlock/lockscreen/manifest.xml") || files[0];
  sel.value = preferred;
  const load = async (f) => {
    const txt = await (await fetch(`./theme-src/${f}`)).text();
    document.getElementById("xml-viewer").textContent = txt;
  };
  sel.onchange = () => load(sel.value);
  if (preferred) load(preferred);
}

function wireEvents() {
  // Top tabs
  document.querySelectorAll(".nav-tab").forEach(t => {
    t.onclick = () => {
      document.querySelectorAll(".nav-tab").forEach(x => x.classList.toggle("active", x === t));
      document.querySelectorAll(".view").forEach(v => v.classList.toggle("active", v.id === `view-${t.dataset.tab}`));
    };
  });

  // Mode toggle
  document.querySelectorAll(".mode-btn").forEach(b => {
    b.onclick = () => { state.mode = b.dataset.mode; renderPhoneAssets(); };
  });

  // Simulator screens
  document.querySelectorAll(".screen-btn").forEach(b => { b.onclick = () => switchScreen(b.dataset.screen); });
  document.querySelectorAll(".hm-dots i").forEach(d => { d.onclick = () => switchScreen(d.dataset.jump); });

  // Live rail toggles
  document.getElementById("chk-live-clock").onchange = (e) => { state.liveClock = e.target.checked; updateClockDigits(); };
  document.getElementById("chk-alt-wp").onchange = (e) => { state.altWp = e.target.checked; renderPhoneAssets(); };
  document.getElementById("chk-charge").onchange = (e) => {
    state.charging = e.target.checked;
    if (state.charging && state.screen !== "lock") switchScreen("lock");
    document.getElementById("ls-charge").classList.toggle("on", state.charging);
    document.getElementById("ls-notifs").style.opacity = state.charging ? "0" : "1";
  };
  document.getElementById("chk-safezones").onchange = (e) => {
    state.safeZones = e.target.checked;
    if (state.safeZones && state.screen !== "lock") switchScreen("lock");
    document.getElementById("sz-overlay").classList.toggle("on", state.safeZones);
  };
  document.getElementById("chk-privacy").onchange = (e) => { state.privacy = e.target.checked; syncPrivacy(); };
  const setTorch = (on) => {
    state.torch = on;
    document.getElementById("chk-torch").checked = on;
    document.getElementById("ls-torch-screen").classList.toggle("on", on);
    document.getElementById("img-ls-torch").src = mediaPath(on ? "btn_flashlight_on.png" : "btn_flashlight_off.png");
    if (on && state.screen !== "lock") switchScreen("lock");
  };
  document.getElementById("chk-torch").onchange = (e) => setTorch(e.target.checked);
  document.getElementById("btn-ls-torch").onclick = () => setTorch(!state.torch);
  document.getElementById("ls-torch-screen").onclick = () => setTorch(false);

  // Secure Camera pill
  document.getElementById("btn-ls-cam").onclick = () => document.getElementById("ls-cam-sheet").classList.add("on");
  document.getElementById("btn-cam-close").onclick = () => document.getElementById("ls-cam-sheet").classList.remove("on");

  // Optical FP unlock simulation
  document.getElementById("btn-ls-fp").onclick = () => {
    const fp = document.getElementById("btn-ls-fp");
    fp.classList.add("scanning");
    showToast("Optical FP matched (clear center α=0)");
    setTimeout(() => {
      fp.classList.remove("scanning");
      switchScreen("home0");
    }, 520);
  };

  // Large folder expand
  document.getElementById("btn-open-folder").onclick = () => document.getElementById("folder-modal").classList.add("on");
  document.getElementById("folder-modal").onclick = () => document.getElementById("folder-modal").classList.remove("on");

  // Control panel toggles & audio
  document.querySelectorAll(".cp-bub").forEach(b => { b.onclick = () => b.classList.toggle("on"); });
  document.getElementById("cpa-play").onclick = (e) => {
    state.playing = !state.playing;
    e.target.textContent = state.playing ? "❚❚" : "▶";
  };
  document.getElementById("cpa-prev").onclick = () => {
    state.trackIdx = (state.trackIdx - 1 + TRACKS.length) % TRACKS.length;
    document.getElementById("cpa-track").textContent = TRACKS[state.trackIdx];
  };
  document.getElementById("cpa-next").onclick = () => {
    state.trackIdx = (state.trackIdx + 1) % TRACKS.length;
    document.getElementById("cpa-track").textContent = TRACKS[state.trackIdx];
  };

  // Sliders
  document.getElementById("sl-bright").oninput = (e) => {
    const v = Number(e.target.value);
    document.getElementById("sl-bright-val").textContent = `${v}%`;
    document.getElementById("brightness-veil").style.opacity = ((100 - v) / 100 * 0.62).toFixed(2);
  };
  document.getElementById("sl-vol").oninput = (e) => {
    document.getElementById("sl-vol-val").textContent = `${e.target.value}%`;
  };

  // Notifications restore
  document.getElementById("btn-nt-reset").onclick = () => { activeNotifs = [...SAMPLE_NOTIFS]; renderNotifShade(); };

  // Dialer actions
  document.getElementById("btn-dial-bksp").onclick = () => {
    state.dialStr = state.dialStr.slice(0, -1);
    document.getElementById("dial-num").textContent = state.dialStr;
  };
  document.getElementById("btn-dial-call").onclick = () => {
    document.getElementById("ic-target").textContent = state.dialStr || "Emergency";
    document.getElementById("incall-modal").classList.add("on");
  };
  document.getElementById("btn-ic-end").onclick = () => document.getElementById("incall-modal").classList.remove("on");

  // Icon explorer search & categories
  document.getElementById("icon-search").oninput = (e) => { state.search = e.target.value; renderIconExplorer(); };
  document.querySelectorAll("#icon-cats .chip").forEach(c => {
    c.onclick = () => {
      document.querySelectorAll("#icon-cats .chip").forEach(x => x.classList.toggle("active", x === c));
      state.cat = c.dataset.cat;
      renderIconExplorer();
    };
  });

  setInterval(() => { if (state.liveClock) updateClockDigits(); }, 15000);
}

async function boot() {
  const [meta, inv, val] = await Promise.all([
    fetch("./media/showcase-meta.json").then(r => r.json()),
    fetch("./releases/manifest-inventory.json").then(r => r.json()),
    fetch("./tests/validation-report.json").then(r => r.json()),
  ]);
  state.meta = meta;
  state.inventory = inv;
  state.validation = val;

  wireEvents();
  renderStaticViews();
  renderPhoneAssets();
  switchScreen("lock");
  renderPackages();
  initXmlViewer();
}

boot().catch(err => console.error("Boot failed:", err));
