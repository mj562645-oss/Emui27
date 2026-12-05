# Theme Resource Inventory & EMUI 12 Package Structure

Machine-readable full inventory (with per-entry byte sizes & SHA-256 checksums): [`releases/manifest-inventory.json`](../releases/manifest-inventory.json).

---

## 1. Huawei EMUI 12.0 `.hwt` Archive Layout

Each Large Theme `.hwt` is a standard ZIP archive following Huawei's official compression rule:
- **Plain root files/directories** (readable directly without nested extraction): `description.xml`, `preview/`, `unlock/`, `wallpaper/`.
- **Nested extensionless DEFLATE ZIP archives** (stored inside the outer `.hwt` without double-compression for fast `HwThemeManager` mounting): `icons` + **18 system modules**.

```text
EMUI27_LiquidGlass_{Dark|Light|Adaptive}.hwt  (ZIP archive, < 12 MB, pure ASCII paths)
├── description.xml              # Plain UTF-8 <HwTheme> descriptor (version=12.0.0, screen=FHD)
├── preview/                     # 12 plain JPEGs (GMS-free; omits deprecated preview_mms_*.jpg)
│   ├── cover.jpg                # 1080×1920 clean lock cover (no shortcut bar per spec)
│   ├── icon_small.jpg           # Compact icon showcase 1
│   ├── icon_small_1.jpg         # Compact icon showcase 2
│   ├── preview_unlock_0.jpg     # 1080×2160 lock screen (depth effect + notifications + shortcuts)
│   ├── preview_unlock_1.jpg     # 1080×2160 mandatory charging animation preview
│   ├── preview_widget_0.jpg     # 1080×2160 home screen page 1 (2×2 glass widgets + 4×4 icons + dock)
│   ├── preview_widget_1.jpg     # 1080×2160 home screen page 2 (music card + large folder + battery)
│   ├── preview_icons_0.jpg      # 1080×2160 icon set preview
│   ├── preview_systemui_0.jpg   # 1080×2160 Control Panel & frosted notifications
│   ├── preview_contacts_0.jpg   # 1080×2160 T9 Liquid Glass dialer
│   ├── preview_contacts_1.jpg   # 1080×2160 contacts list
│   └── preview_contacts_2.jpg   # 1080×2160 contact detail card
├── unlock/                      # Plain HWThemeEngine dynamic lock screen
│   ├── theme.xml                # engineType="HWThemeEngine", supportChargingAnim="true"
│   └── lockscreen/
│       ├── manifest.xml         # Dynamic clock, depth crest, torch, secure camera, charging anim
│       ├── bg_lock.jpg          # 1080×2340 P30 native lock wallpaper (< 350 KB)
│       ├── depth_fg.png         # Trimmed foreground refractive glass crest (overlaps lower clock)
│       ├── ambient_sheen.png    # Half-resolution subtle atmospheric top light sheen
│       ├── ic_lock.png          # Minimalist glass padlock icon
│       ├── home_bar.png         # Floating swipe-up indicator bar
│       ├── btn_flashlight_off.png / btn_flashlight_on.png   # 138×138 px floating pill
│       ├── btn_camera.png / btn_camera_press.png            # 138×138 px floating pill
│       ├── fp_halo_outer.png / fp_halo_inner.png            # Transparent-center optical FP halo
│       ├── charge_ring_super.png / charge_ring_normal.png   # Charging animation rings
│       ├── charge_glow.png                                  # Radial emerald SuperCharge glow
│       └── time/t_0.png .. t_9.png, t_dot.png               # 320 px sculpted glass clock digits
├── wallpaper/                   # Plain JPEGs (every file strictly < 1,000,000 bytes!)
│   ├── home_wallpaper_0.jpg     # 2160×2160 scrollable square home wallpaper
│   ├── home_wallpaper_1.jpg     # 2160×2160 alternate refractive wave wallpaper
│   ├── home_dark_wallpaper_0.jpg# 2160×2160 dark-mode paired wallpaper (Dark & Adaptive)
│   ├── home_dark_wallpaper_1.jpg# 2160×2160 alternate dark wallpaper (Adaptive)
│   ├── unlock_wallpaper_0.jpg   # 1080×2160 static fallback lock wallpaper
│   └── unlock_wallpaper_1.jpg   # 1080×2160 alternate static fallback lock wallpaper
├── icons                        # Nested extensionless ZIP (130 root PNGs + dynamic_icons/)
├── framework-res                # Nested ZIP — core Android color/accent overrides
├── framework-res-hwext          # Nested ZIP — EMUI 12 master design tokens & 9 core assets
├── com.huawei.android.launcher  # Nested ZIP — dock, page dots, drawer & 10 launcher assets
├── com.android.systemui         # Nested ZIP — Control Panel blur/tints, thumbs, notifications
├── com.huawei.mediacontroller   # Nested ZIP — EMUI 12 separated Audio Control Panel (mirrors systemui)
├── com.android.contacts         # Nested ZIP — 24 T9 dialpad keys (152×167) + 7 contact/index assets
├── com.android.mms              # Nested ZIP — 16 compiled .9.png chat bubbles + theme.xml
├── com.android.phone            # Nested ZIP — call settings / SIM selection palette
├── com.huawei.phone.recorder    # Nested ZIP — voice/call recorder accent tokens
├── com.android.server.telecom   # Nested ZIP — telecom service palette
├── com.android.incallui         # Nested ZIP — in-call screen incl. answer_nornal_color typo alias
├── com.android.settings         # Nested ZIP — system Settings palette & grouped card tokens
├── com.android.gallery3d        # Nested ZIP — Huawei Gallery chrome & accent tokens
├── com.android.mediacenter      # Nested ZIP — Huawei Music chrome & player tint tokens
├── com.android.calendar         # Nested ZIP — Huawei Calendar chrome & event accent tokens
├── com.android.deskclock        # Nested ZIP — Huawei Clock chrome & timer accent tokens
├── com.huawei.calculator        # Nested ZIP — Huawei Calculator surface & operator key tokens
└── com.huawei.hidisk            # Nested ZIP — Huawei Files / File Manager chrome & card tokens
```

And the standalone typography package:
```text
EMUI27_Inter_Font.hwt  (2.28 MB, plain ZIP)
├── description.xml              # <font>Inter Glass</font>
├── preview/
│   ├── cover.jpg                # 1080×1920 typography specimen
│   └── preview_fonts_0.jpg      # 1080×1920 weight ramp specimen
└── fonts/
    ├── Roboto-Thin.ttf / Roboto-ThinItalic.ttf
    ├── Roboto-Light.ttf / Roboto-LightItalic.ttf
    ├── Roboto-Regular.ttf / Roboto-Italic.ttf
    ├── Roboto-Medium.ttf / Roboto-MediumItalic.ttf
    ├── Roboto-Bold.ttf / Roboto-BoldItalic.ttf
    ├── DroidSans.ttf / DroidSans-Bold.ttf
    └── LICENSE.txt              # SIL Open Font License 1.1
    # (DroidSansChinese.ttf intentionally OMITTED to preserve native CJK fallback!)
```

---

## 2. Package Summary Table

| Package | Bytes | Size | Root Entries | Nested Modules | Root Icons | Compiled `.9.png` | XML Files |
|---|---:|---:|---:|---:|---:|---:|---:|
| `EMUI27_LiquidGlass_Dark.hwt` | 11,756,544 | 11.21 MB | 67 | 19 | 130 | 133 | 34 |
| `EMUI27_LiquidGlass_Light.hwt` | 9,752,454 | 9.30 MB | 66 | 19 | 130 | 133 | 34 |
| `EMUI27_LiquidGlass_Adaptive.hwt` | 11,860,608 | 11.31 MB | 68 | 19 | 130 | 237 | 51 |
| `EMUI27_Inter_Font.hwt` | 2,390,656 | 2.28 MB | 16 | 0 | — | 0 | 1 |

---

## 3. Binary `.9.png` Nine-Patch Assets

Uncompiled 1 px black-bordered `.9.png` files fail on stock EMUI 12. Every `.9.png` packaged inside `releases/*.hwt` is compiled directly to Android's binary `Res_png_9patch` **`npTc` chunk** (32-byte big-endian header, stretch divs, 9-region color array, placed immediately before `IDAT` with exact CRC32) via [`scripts/ninepatch.py`](../scripts/ninepatch.py).

For designers opening the project in **Huawei Theme Studio**, the matching uncompiled 1 px-bordered source files are exported in [`theme-src/ninepatch-sources/`](../theme-src/ninepatch-sources/).

Key 9-patch categories:
- **Folders:** `portal_ring_inner_holo_large.9.png`, `portal_ring_inner_holo_large_dark.9.png`
- **Framework Controls (`framework-res-hwext`):** dialogs, buttons, popups, toast bubbles, cards, list selectors, scrollbar tracks, switches, text fields
- **Launcher (`com.huawei.android.launcher`):** translucent dock strip, app drawer card, search bar, folder expanded pane
- **SystemUI (`com.android.systemui`):** notification card plates, QS container plates, volume panel sheet
- **Contacts (`com.android.contacts`):** fast-scroll letter pill, grouped card container, index bar
- **Messaging (`com.android.mms`):** 16 bubbles (`send`/`recv` × `normal`/`pressed` × `light`/`dark` + MMS group cards)

*(In `Adaptive`, `drawable-night-xxhdpi/` adds an extra 104 dark compiled `.9.png` variants alongside the light `drawable-xxhdpi/` set, bringing total compiled 9-patches to 237.)*

---

## 4. Complete Icon System (`icons` Nested Module)

**121 catalog icon PNGs** (`192 × 192 px`, 2× supersampled from `384 × 384 px`, continuous squircle `n = 4.6`) covering **110 distinct apps** + regional/activity aliases, plus **9 template/folder PNGs** = **130 root files** (well below Huawei's zip-bomb file-count threshold).

### Dark Liquid Glass Icons
![Dark Liquid Glass Icons](sheets/icons_sheet_dark.png)

### Light Liquid Glass Icons
![Light Liquid Glass Icons](sheets/icons_sheet_light.png)

### Fallback Mask & EMUI 12 Folder Files
| Filename | Dimensions | Rule / Purpose |
|---|---|---|
| `icon_mask.png` | `192 × 192` | Inverted EMUI alpha convention: **opaque center (`255`) = keep**, transparent outside (`0`) |
| `icon_border.png` | `192 × 192` | Fresnel specular glass bezel composited over third-party app icons |
| `icon_background_01.png` | `192 × 192` | Translucent Liquid Glass backing plate for transparent icons |
| `portal_ring_inner_holo.png` | `192 × 192` | Small folder glass tile (primary mode) |
| `portal_ring_inner_holo_dark.png` | `192 × 192` | Small folder glass tile (Dark Mode) |
| `portal_ring_inner_holo_large.9.png` | `216 × 216` `.9.png` | EMUI 12 Large Folder (3×3 preview, accents inside outer 24 px rim) |
| `portal_ring_inner_holo_large_dark.9.png` | `216 × 216` `.9.png` | EMUI 12 Large Folder — Dark Mode |
| `icon_stack_largefolder_background.png` | `192 × 192` | Strictly opaque (`alpha=255`) stacked corner tile inside large folders |

### Dynamic Icons (`dynamic_icons/`)
- `dynamic_icons/com.android.deskclock/` — live analog dial + hour, minute, and second hand layers (`ic_deskclock_{dial,hour,minute,second}.png`).
- `dynamic_icons/com.android.calendar/` — live calendar date plate & `manifest` digits rendered automatically by Huawei Launcher.

### Deprecated EMUI 11 Files Explicitly Excluded
Per the EMUI 11 → 12 Upgrade Specification, all deprecated legacy files are omitted (and blocked by `tests/validate_hwt.py`):
`folder_open_shadow.9.png`, `ic_statusbar_battery{,_figure}.png`, `progress_{primary,bg}_emui.9.png`, `search_bg_{normal,actived}.9.png`, `contact_detail_list_background.9.png`, `duoqu_menu_bg.9.png`, `com.huawei.android.hwouc.png`, `huawei.com.android.manager.png`, `com.huawei.hnreader.png`, `com.huawei.honorclub.android.png`, `com.huawei.phoneservice.png`, and `preview_mms_*.jpg`.

---

## 5. Companion Third-Party Assets (`extras/`)

| Path | Size | SHA-256 (prefix) | Purpose |
|---|---:|---|---|
| `extras/telegram/EMUI27_LiquidGlass_Dark.attheme` | 4,082 B | `9fb9218d61277357` | Native Telegram Android dark theme (80+ signed 32-bit ARGB keys) |
| `extras/telegram/EMUI27_LiquidGlass_Light.attheme` | 4,093 B | `f16d9f397ce61469` | Native Telegram Android light theme (80+ signed 32-bit ARGB keys) |
| `extras/whatsapp/whatsapp_bg_dark_1080x2340.jpg` | 65,243 B | `c636b2a87cfca26a` | OLED obsidian subtle Liquid Glass chat background |
| `extras/whatsapp/whatsapp_bg_light_1080x2340.jpg` | 68,668 B | `6710cffb67fcd212` | Frosted mist subtle Liquid Glass chat background |
| `extras/widgets/widget_{clock,weather,battery,music}_{dark,light}.png` | 10–17 KB ea. | *(see manifest)* | 8 transparent Fresnel-rimmed glass widget plates |
| `extras/widgets/kwgt_blueprints.json` | 3,535 B | `43d4ac64f9671dea` | Ready-to-paste KWGT layer coordinates & dynamic Kustom formulas |
