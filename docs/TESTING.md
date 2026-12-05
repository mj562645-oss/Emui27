# Testing & Verification Documentation

Quality assurance for **EMUI OS 27 — Liquid Glass Edition** combines **(1) automated structural/binary verification** (`tests/validate_hwt.py`), **(2) pixel-level visual inspection**, and **(3) an on-device Huawei P30 QA test plan**.

---

## 1. Automated Validation Suite (`tests/validate_hwt.py`)

Run after any script or asset change:
```bash
.venv/bin/python tests/validate_hwt.py
```

Latest machine-readable output: [`tests/validation-report.json`](../tests/validation-report.json).

### Latest Execution Summary (2026-12-04)

```text
================================================================
VALIDATION COMPLETE: 227 PASSED | 0 FAILED | 0 WARNINGS
================================================================
```

| Category | Checks Performed | Result |
|---|---|---|
| **Outer `.hwt` ZIP integrity & size** | `zipfile.testzip() == None`; every package strictly `< 50 MB` (`Dark` 11.21 MB, `Light` 9.30 MB, `Adaptive` 11.31 MB, `Font` 2.28 MB) | **PASS** |
| **Filename & hygiene rules** | 100% printable ASCII paths across outer & nested ZIPs; zero `.DS_Store`, `Thumbs.db`, `desktop.ini`, `__MACOSX` | **PASS** |
| **`description.xml` metadata** | UTF-8 well-formed XML, `<HwTheme>` root, `version=12.0.0`, `screen=FHD`, Huawei store-safe `<title>` (no forbidden `OS`/`Win` token), `<wallpaper-dark>true</wallpaper-dark>` on Adaptive | **PASS** |
| **Preview compliance (`preview/`)** | 12 JPEGs (within official 11–15 window), `cover.jpg` & charging `preview_unlock_1.jpg` present, deprecated `preview_mms_*.jpg` omitted, zero GMS icons in preview shots | **PASS** |
| **Wallpapers (`wallpaper/`)** | Every JPEG strictly `< 1,000,000 bytes`; exact `2160×2160` home & `1080×2160` unlock dimensions; paired `home_dark_wallpaper_0.jpg` in Adaptive | **PASS** |
| **Lock screen (`unlock/`)** | Valid `theme.xml` & `lockscreen/manifest.xml`; `supportChargingAnim="true"`, `chargeAnimTime="7"` (`≤ 9 s`), `STILL_IMAGE_CAMERA_SECURE` intent, `#torch_on` soft-light fallback | **PASS** |
| **Safe-zone geometry check** | Evaluates every `<Button>` rect against SZ1 (`x=420..660, y=1386..1804`), SZ2 (`x=420..660, y=1896..2316`), and SZ3 (`y=0..140`); confirms `fp_halo_outer.png` center `alpha == 0` | **PASS** |
| **Nested extensionless ZIPs** | All 19 nested module ZIPs (`icons` + 18 system modules) present and pass `testzip()` | **PASS** |
| **XML well-formedness** | 34 XMLs (`Dark`), 34 XMLs (`Light`), 51 XMLs (`Adaptive`), 1 XML (`Font`) — every single XML parsed via `xml.etree.ElementTree` | **PASS** |
| **Binary `npTc` `.9.png` chunks** | **503 total compiled `.9.png` files** (`133 Dark` + `133 Light` + `237 Adaptive`) verified for PNG signature, CRC32 on every chunk, `npTc` located *before* `IDAT`, valid 32-byte big-endian `Res_png_9patch` header & exact chunk byte length | **PASS** |
| **Deprecated EMUI 11 files** | Zero deprecated files across all nested modules | **PASS** |
| **Icon module rules** | 130 root files (passes EMUI zip-bomb guard `≤ 300`), `icon_mask.png` center opaque (`255`) / corner transparent (`0`), `icon_stack_largefolder_background.png` center opaque (`255`), dynamic clock & calendar present | **PASS** |
| **Huawei firmware quirks** | `com.android.incallui` declares both `answer_nornal_color` (typo) and `answer_normal_color`; `com.huawei.mediacontroller` populated; blur tokens `50%–85%` alpha; non-blur fallback `≥ 90%` alpha | **PASS** |
| **Dual-mode Adaptive resources** | `drawable-night-xxhdpi/` night resources present inside `EMUI27_LiquidGlass_Adaptive.hwt` | **PASS** |
| **Inter font module** | Valid TrueType headers, SIL OFL 1.1 `LICENSE.txt` included, `DroidSansChinese.ttf` omitted (preserves CJK fallback) | **PASS** |
| **Companion extras** | Both `.attheme` files contain ≥ 70 valid signed 32-bit ARGB integers; WhatsApp JPEGs are `1080×2340`; 8 widget glass plates + valid `kwgt_blueprints.json` | **PASS** |
| **WCAG 2.1 contrast audit** | All 6 primary/secondary Dark & Light text/surface pairs meet AAA (`≥ 7.0:1`) / AA (`≥ 4.5:1`) | **PASS** |

---

## 2. Defects Caught & Fixed During Build Verification

| # | Defect Discovered | Detection Method | Fix Applied |
|---|---|---|---|
| 1 | Missing Unicode glyph `𝕏` (`U+1D54F`) in `Inter-Bold.ttf` for X icon (`com.twitter.android`) | Font `cmap` audit across all Python scripts | Added geometric double-struck vector polygon glyph `x_mark` in `scripts/icon_catalog.py` |
| 2 | NumPy array ambiguity in `_smoothstep()` when computing meniscus curve | Build execution (`scripts/glass_renderer.py`) | Replaced Python `max()` with `np.maximum()` |
| 3 | Pillow `ImageDraw.Draw(rgba)` replaced pixels instead of alpha-blending translucent footer pills & Control Panel inactive toggle circles | Visual inspection of `docs/sheets/hero_showcase.jpg` | Switched to dedicated RGBA overlay canvases + `Image.alpha_composite()`; added vector media transport icons & uniform 6-device frame heights |
| 4 | Minor caption truncation (`"Screen Recorde"`, `"Digital Balanc"`) on icon contact sheets | Visual inspection of `icons_sheet_{dark,light}.png` | Expanded label display slice from 14 to 18 characters |
| 5 | Unescaped `&` in `<briefinfo>` inside `description.xml` | `tests/validate_hwt.py` XML parser | Wrapped all XML fields in `xml.sax.saxutils.escape()` inside `scripts/hwt_packager.py` |
| 6 | `icon_stack_largefolder_background.png` center alpha was `250` (`0.98`) instead of strictly `255` | `tests/validate_hwt.py` opacity check | Changed `fill_alpha=1.0` (`alpha=255`) in `scripts/icon_catalog.py` |

---

## 3. On-Device Huawei P30 Manual QA Checklist

> **Note:** Build & automated validation ran in an isolated sandbox without a physical Huawei P30 attached. Complete the quick checklist below once loaded on hardware (`ELE-L29`/`L09`/`L04`, EMUI 12.0):

### Installation & Discovery
- [ ] Copy `.hwt` into `Internal storage/Huawei/Themes/` → appears under **Themes → Me → Themes** with crisp `cover.jpg` and all 12 preview cards.
- [ ] Apply **Dark**, **Light**, and **Adaptive** cleanly with zero `HwThemeManager` crash or "corrupted theme" dialog.
- [ ] Reject *"Keep Magazine Unlock"* so dynamic lock screen activates.

### Lock Screen (`unlock/`)
- [ ] Verify oversized `09:41` / live time renders cleanly behind the `depth_fg.png` glass wave crest in both 12-hour and 24-hour formats.
- [ ] Check date string & padlock icon sit well below the P30 dewdrop notch (`Safe Zone 3`).
- [ ] Receive 1, 2, 3, and 4+ test notifications → confirm frosted glass cards remain readable, swipe-to-dismiss works, and privacy content hiding works.
- [ ] Tap bottom-left **Flashlight** pill → soft-light glass screen-torch illuminates cleanly; tap again to dismiss.
- [ ] Tap bottom-right **Camera** pill from locked state → opens secure camera without exposing unlocked gallery.
- [ ] Unlock via **optical in-display fingerprint** → sensor recognizes at normal speed/accuracy through the transparent halo center (`alpha = 0`).
- [ ] Plug in `22.5W` HUAWEI SuperCharge cable → verify glowing emerald/cyan ring plays smoothly (stops within 7 s) and persistent charging pill updates percentage. Test standard 5V/2A charger as well.

### Home Screen & Icons
- [ ] Verify 1st-party Huawei apps + WhatsApp, Telegram, Spotify, Chrome, YouTube, and Google apps display crisp continuous-squircle Liquid Glass icons (no rough aliasing or black squares).
- [ ] Verify an uncataloged third-party app receives `icon_mask.png` + `icon_border.png` cleanly.
- [ ] Verify dynamic **Clock** icon hands tick accurately and dynamic **Calendar** shows today's day/date.
- [ ] Create a **Small Folder** and convert to a **Large Folder** (long-press → *Enlarge*) → check rim crispness, opaque lower-right stack tile, and Dark Mode swap.
- [ ] Scroll across multiple home pages → confirm `2160×2160` wallpaper pans smoothly with zero stutter.

### Control Panel, Notifications & System Apps
- [ ] Swipe down from top-right → verify Control Panel blur translucency, Wi-Fi/BT/4G active blue/green tints, `com.huawei.mediacontroller` audio card, and sculpted brightness/volume slider thumbs.
- [ ] Press hardware volume rocker → verify frosted volume overlay & fallback contrast when **Power saving mode** reduces system blur.
- [ ] Swipe down from top-left → inspect notification shade card hierarchy, action buttons, and quick reply input contrast.
- [ ] Open **Phone** dialer → press every key (`0–9`, `*`, `#`) to confirm both normal & pressed `152×167` states render with zero clipping.
- [ ] Place a test call → verify **InCallUI** answer/decline colors (`answer_nornal_color` / `answer_normal_color`).
- [ ] Open **Messages** → confirm sent & received `.9.png` bubbles stretch cleanly on 1-line and 6-line messages (no stretched corners or visible black 1 px lines!).
- [ ] Open **Settings**, **Gallery**, **Music**, **Calendar**, **Clock**, **Calculator**, and **Files** → check contrast, dialogs, switches, and Dark/Light toggling on `Adaptive`.

### Typography & International Scripts (if `EMUI27_Inter_Font.hwt` applied)
- [ ] Verify English, accented European (`é ñ ü ç`), Cyrillic, Greek, Vietnamese, CJK (`中文 / 日本語 / 한국어`), Arabic, and Emoji render with **zero missing-glyph tofu boxes**.

### Companion Extras & Battery Soak
- [ ] Import `EMUI27_LiquidGlass_Dark.attheme` & `_Light.attheme` in Telegram → check chat header, bubbles, unread badge, composer, and Auto-Night switch.
- [ ] Apply WhatsApp chat wallpaper → verify bubble text & timestamp contrast.
- [ ] 24-hour standby soak: confirm idle drain matches stock default theme (`±0.5%`).
- [ ] Revert to stock **Default** theme → confirm 100% clean rollback.
