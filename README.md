# EMUI OS 27 — Liquid Glass Edition

**A flagship, 100% stock-compatible Huawei EMUI 12.0 theme suite crafted specifically for the Huawei P30 (`ELE-L29` / `ELE-L09` / `ELE-L04`).**

![EMUI OS 27 Liquid Glass Showcase](docs/sheets/hero_showcase.jpg)

Inspired by the luminous refraction, depth-effect typography, and optical material hierarchy of Apple's **iOS 27 Liquid Glass** direction, **EMUI OS 27** brings sculpted obsidian dark glass and frosted glacial light glass to stock Huawei P30 devices — with **zero root**, **zero bootloader unlocking**, **zero system app replacement**, and **zero continuous background blur services**.

> **Honest Engineering Note:** Huawei's stock EMUI 12 theme engine (`HwThemeManager` + `HWThemeEngine`) permits deep customization of the lock screen, home screen icons/folders/dock, wallpapers, fonts, native Control Panel & notification blur/accent tokens, system framework 9-patches, and core Huawei system apps — while intentionally protecting certain firmware layers (e.g., optical fingerprint LED beam, hardware flashlight LED toggle from lock screen, Control Panel layout rearrangement, and third-party app internal UIs). Every limitation is honestly documented in [`docs/COMPATIBILITY_REPORT.md`](docs/COMPATIBILITY_REPORT.md), and closest stock-compatible alternatives are engineered in place.

---

## Installable `.hwt` Release Packages

All packages are built from source via `scripts/build_all.py`, verified across **227 automated checks (0 failures)** in `tests/validate_hwt.py`, and use pure ASCII filenames, well-formed UTF-8 XML, wallpapers strictly under 1 MB, and compiled binary `npTc` `.9.png` assets.

| Package | Variant | Size | Nested Modules | Compiled `.9.png` | SHA-256 (prefix) |
|---|---|---:|---:|---:|---|
| [`releases/EMUI27_LiquidGlass_Dark.hwt`](releases/EMUI27_LiquidGlass_Dark.hwt) | **Dark Liquid Glass** (OLED obsidian + sapphire refraction) | **11.21 MB** | 19 | 133 | `7b6cd8332ae1011f…` |
| [`releases/EMUI27_LiquidGlass_Light.hwt`](releases/EMUI27_LiquidGlass_Light.hwt) | **Light Liquid Glass** (frosted pearl + crystal highlights) | **9.30 MB** | 19 | 133 | `12ffe06857ac0ff8…` |
| [`releases/EMUI27_LiquidGlass_Adaptive.hwt`](releases/EMUI27_LiquidGlass_Adaptive.hwt) | **Adaptive Dual-Mode** (`drawable-xxhdpi` + `drawable-night-xxhdpi`, light & dark wallpapers/folders) | **11.31 MB** | 19 | 237 | `2840cf41932610f6…` |
| [`releases/EMUI27_Inter_Font.hwt`](releases/EMUI27_Inter_Font.hwt) | **Standalone Inter v4.1 Font** (SIL OFL 1.1; preserves CJK/Arabic/Emoji fallback) | **2.28 MB** | 0 (`fonts/`) | 0 | `1262a9dc698a620a…` |

Full SHA-256 digests and per-entry byte counts are recorded in [`releases/manifest-inventory.json`](releases/manifest-inventory.json).

> **Store Naming Compliance:** Because Huawei Themes review rejects `OS` or `Win` inside `<title>` tags in `description.xml`, the packaged metadata titles are `EMUI 27 Liquid Glass Dark`, `EMUI 27 Liquid Glass Light`, `EMUI 27 Liquid Glass Adaptive`, and `EMUI 27 Inter Glass Font`.

---

## Quick-Start Installation (Huawei P30 · Stock EMUI 12)

### Method A — USB / On-Device Copy (No PC Tools Required)
1. Copy one or more `.hwt` files from `releases/` into `Internal storage/Huawei/Themes/` on your Huawei P30.
2. Open the stock **Huawei Themes** app → tap **Me** → **Themes**.
3. Select **EMUI 27 Liquid Glass Dark** (or **Light** / **Adaptive**) and tap **Apply**.
4. *(Recommended)* For **Dark**, also turn on **Settings → Display & brightness → Dark mode**.
5. *(Optional)* To apply **Inter v4.1** typography, open **Themes → Me → Text styles** and apply **EMUI 27 Inter Glass Font**.

### Method B — Non-Root ADB Script
```bash
# Push all 3 themes + optional Inter font + Telegram/WhatsApp/Widget extras
./scripts/install_adb.sh all --with-font --with-extras

# Or push just Dark mode
./scripts/install_adb.sh dark
```

See [`docs/INSTALLATION.md`](docs/INSTALLATION.md) for full steps, component mixing (`Me → Customise`), Telegram `.attheme` import, WhatsApp chat wallpapers, KWGT glass widgets, and clean rollback instructions.

---

## Key Highlights

- **Priority #1 — Depth-Effect Dynamic Lock Screen (`HWThemeEngine`):**
  - Oversized sculpted **Liquid Glass clock digits** (`320 px` tall, 2× supersampled with top meniscus sheen & Fresnel bevel) nestled behind a precision-extracted foreground glass wave crest (`depth_fg.png`).
  - Dynamic date, minimalist lock indicator, and EMUI 12 native frosted notification cards (Safe Zone 4, up to 3.5 cards).
  - Floating **138×138 px** translucent glass **Flashlight** & **Camera** pills positioned **215 px clear** of the P30's optical fingerprint sensor (`Safe Zone 2`).
    - *Camera* fires Huawei's security-whitelisted `STILL_IMAGE_CAMERA_SECURE` intent (no forced unlock).
    - *Flashlight* toggles an instant `#torch_on` full-screen soft-light glass screen-torch (honest fallback because EMUI 12 blocks direct hardware LED camera-torch intents from lock-screen themes).
  - Transparent-center **decorative optical fingerprint halo** (`alpha=0` over the sensor window) — zero interference with the P30's green optical beam.
  - Custom **22.5W HUAWEI SuperCharge** glowing emerald/cyan animation (`supportChargingAnim="true"`, `chargeAnimTime="7"` ≤ 9 s review cap) plus persistent `Charging` / `BatteryFull` / `BatteryLow` status pill.
- **Home Screen & 121-Icon Liquid Glass System:**
  - 2× supersampled (`384 → 192 px`) continuous squircle (`n = 4.6`) icons across **110 distinct apps** (121 packaged PNGs including activity/regional aliases) in both Dark & Light material treatments.
  - Inverted-alpha fallback mask (`icon_mask.png`, opaque center = keep), Fresnel rim (`icon_border.png`), and glass tile (`icon_background_01.png`) so uncataloged apps inherit consistent geometry.
  - **EMUI 12 small & large folders** in both Light & Dark (`portal_ring_inner_holo*.png`, compiled `.9.png` large folders, and strictly opaque `icon_stack_largefolder_background.png` per EMUI 12 upgrade spec).
  - Live **Dynamic Calendar** & **Dynamic Analog Clock** (`dynamic_icons/`).
- **Control Centre & Notification System (EMUI 12 Native Limits):**
  - Themes both `com.android.systemui` **and** EMUI 12's separated `com.huawei.mediacontroller` audio panel with matching blur/tint tokens (`50%–80%` alpha on blur IDs; `≥90%` alpha on non-blur fallback IDs).
  - Sculpted Fresnel brightness/volume seekbar thumbs (`hwseekbar_slider_thumb_*_emui.png`), shortcut glyphs, and frosted notification card containers.
- **18 System App & Framework Modules:**
  - All 11 mandatory EMUI 12 Large Theme modules (`framework-res`, `framework-res-hwext`, `launcher`, `systemui`, `mediacontroller`, `contacts`, `mms`, `phone`, `phone.recorder`, `telecom`, `incallui` incl. Huawei's `answer_nornal_color` typo alias) + 7 optional system app overlays (`settings`, `gallery3d`, `mediacenter`, `calendar`, `deskclock`, `calculator`, `hidisk`).
  - Complete 24-key Liquid Glass T9 dialpad (`152×167 px`) and 16 compiled `.9.png` MMS chat bubbles (normal/dark × send/recv × pressed).
- **Legitimate Third-Party Companion Packs (`extras/`):**
  - Native **Telegram Android `.attheme`** files (Dark & Light, 80+ signed 32-bit ARGB keys).
  - Matching **WhatsApp 1080×2340** subtle Liquid Glass OLED Dark & Mist Light chat wallpapers.
  - **8 transparent Fresnel-rimmed KWGT widget glass plates** + `kwgt_blueprints.json` formulas (Clock, Weather, Battery, Music).

---

## Complete 14-Deliverable Matrix

| # | Requested Deliverable | Primary Location(s) |
|---|---|---|
| 1 | Complete design system | [`docs/DESIGN_SYSTEM.md`](docs/DESIGN_SYSTEM.md), [`design-system/tokens.json`](design-system/tokens.json), [`design-system/tokens.css`](design-system/tokens.css), [`docs/sheets/design_system_sheet.png`](docs/sheets/design_system_sheet.png) |
| 2 | Theme resource inventory | [`docs/RESOURCE_INVENTORY.md`](docs/RESOURCE_INVENTORY.md), [`releases/manifest-inventory.json`](releases/manifest-inventory.json) |
| 3 | Huawei P30-compatible theme structure | [`theme-src/`](theme-src/), [`scripts/hwt_packager.py`](scripts/hwt_packager.py) |
| 4 | Custom lock-screen assets | `unlock/` inside `releases/*.hwt`, [`scripts/lockscreen_builder.py`](scripts/lockscreen_builder.py), [`theme-src/dark/unlock/`](theme-src/dark/unlock/) |
| 5 | Home-screen icons | `icons` module inside `releases/*.hwt`, [`scripts/icon_catalog.py`](scripts/icon_catalog.py), [`docs/sheets/icons_sheet_dark.png`](docs/sheets/icons_sheet_dark.png), [`docs/sheets/icons_sheet_light.png`](docs/sheets/icons_sheet_light.png) |
| 6 | System interface assets | 18 nested modules inside `releases/*.hwt`, [`scripts/system_ui_builder.py`](scripts/system_ui_builder.py), [`theme-src/ninepatch-sources/`](theme-src/ninepatch-sources/) |
| 7 | Notification designs | `com.android.systemui` & `framework-res-hwext` `theme.xml` + compiled `.9.png`s, [`docs/DESIGN_SYSTEM.md`](docs/DESIGN_SYSTEM.md) |
| 8 | Control-centre designs (where supported) | `com.android.systemui` & `com.huawei.mediacontroller` modules, [`docs/COMPATIBILITY_REPORT.md`](docs/COMPATIBILITY_REPORT.md) |
| 9 | Application-specific customization specs | [`docs/THIRD_PARTY_APPS.md`](docs/THIRD_PARTY_APPS.md), [`extras/`](extras/) |
| 10 | Light and dark theme assets | Separate `Dark`, `Light`, and dual-mode `Adaptive` builds + paired wallpapers in [`assets/wallpapers_raw/`](assets/wallpapers_raw/) |
| 11 | Installable EMUI-compatible `.hwt` packages | [`releases/`](releases/) (4 verified `.hwt` packages) |
| 12 | Installation instructions | [`docs/INSTALLATION.md`](docs/INSTALLATION.md), [`scripts/install_adb.sh`](scripts/install_adb.sh) |
| 13 | Compatibility report | [`docs/COMPATIBILITY_REPORT.md`](docs/COMPATIBILITY_REPORT.md), [`docs/sheets/safe_zone_diagram.png`](docs/sheets/safe_zone_diagram.png) |
| 14 | Testing documentation | [`docs/TESTING.md`](docs/TESTING.md), [`tests/validate_hwt.py`](tests/validate_hwt.py), [`tests/validation-report.json`](tests/validation-report.json) |
| *Opt.* | Isolated advanced mods (excluded from stock themes) | [`docs/ADVANCED_MODS_ISOLATED.md`](docs/ADVANCED_MODS_ISOLATED.md) |

---

## Interactive Huawei P30 Live Preview App

Inspect the real generated lock screen (depth effect, live clock, soft-light flashlight toggle, charging animation simulation, safe-zone overlay), home screen, Control Panel, notifications, T9 dialpad, full searchable 110-app icon explorer, design tokens, and live `.hwt` archive inspector in your browser:

```bash
node preview-app/server.mjs
# Listens on http://0.0.0.0:4173
```

---

## Rebuilding from Source

```bash
python3 -m venv .venv
.venv/bin/pip install pillow numpy fonttools brotli
.venv/bin/python scripts/build_all.py
.venv/bin/python tests/validate_hwt.py
```

### Repository Structure
```text
Emui27/
├── assets/
│   ├── fonts/               # 11 static Inter v4.1 TTF weights + SIL OFL 1.1 license
│   └── wallpapers_raw/      # 6 master Liquid Glass PNG renders (Dark/Light/Alt/Home)
├── design-system/
│   ├── tokens.json          # Machine-readable tokens (display, radii, colors, WCAG)
│   └── tokens.css           # CSS custom properties ([data-theme="dark"|"light"])
├── docs/
│   ├── sheets/              # Hero showcase, icon contact sheets, design & safe-zone diagrams
│   ├── DESIGN_SYSTEM.md
│   ├── RESOURCE_INVENTORY.md
│   ├── THIRD_PARTY_APPS.md
│   ├── INSTALLATION.md
│   ├── COMPATIBILITY_REPORT.md
│   ├── TESTING.md
│   └── ADVANCED_MODS_ISOLATED.md
├── extras/
│   ├── telegram/            # Dark & Light native Telegram .attheme files
│   ├── whatsapp/            # Dark & Light 1080×2340 WhatsApp chat wallpapers
│   └── widgets/             # 8 transparent glass widget plates + kwgt_blueprints.json
├── preview-app/             # Interactive Huawei P30 browser showcase & .hwt inspector
├── releases/                # 4 installable EMUI 12 .hwt files + manifest-inventory.json
├── scripts/                 # Modular Python optical renderer, npTc compiler & .hwt packager
├── tests/                   # 227-check automated compliance validator + JSON report
└── theme-src/               # Git-friendly XML descriptors & uncompiled 1px-border .9.png sources
```

---

## Licenses & Attribution

- **Typography:** Inter v4.1 by Rasmus Andersson — licensed under the [SIL Open Font License 1.1](assets/fonts/INTER_OFL_LICENSE.txt).
- **Theme Engine Specification:** Built to comply with Huawei Consumer Developer EMUI 12.0 Large Theme Design Guidelines.
- **Trademarks:** Huawei, EMUI, AppGallery, and SuperCharge are trademarks of Huawei Technologies Co., Ltd. App icons depicted are stylized Liquid Glass interpretations for personal device theming.
