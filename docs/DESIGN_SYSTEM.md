# Design System — EMUI OS 27 Liquid Glass Edition

![Liquid Glass Design System](sheets/design_system_sheet.png)

Machine-readable sources of truth:
- [`design-system/tokens.json`](../design-system/tokens.json)
- [`design-system/tokens.css`](../design-system/tokens.css)

---

## 1. Visual Philosophy

**Liquid Glass** pairs the crisp legibility of neo-grotesque typography with physically inspired optical refraction:
1. **Luminous Depth, Not Flat Opacity:** Every glass surface combines four pre-rendered optical cues inside a single lightweight PNG/9-patch — *translucent substrate tint*, *directional top meniscus sheen*, *Fresnel inner rim highlight*, and *subtle chromatic ambient shadow*.
2. **Dual Polarity Tuned for OLED:**
   - **Dark Liquid Glass** embraces deep obsidian (`#05070B`) for power efficiency and infinite contrast on the Huawei P30's 6.1" OLED panel, elevating cards into dark sapphire glass (`#B0141C2B`) with thin silver-blue specular rims.
   - **Light Liquid Glass** evokes frosted glacial crystal (`#F1F4F9` mist canvas, `#FFFFFF` pure cards, `#B8F6F9FE` frosted panels) with micro-tinted soft neutral drop shadows and razor-sharp dark ink (`#0D1420`).
3. **Zero Runtime Blur Overhead:** On stock EMUI 12, continuous custom shader loops drain battery. Liquid Glass instead delegates real-time backdrop blur strictly to **EMUI 12's native GPU blur compositor** (via official `theme.xml` blur color IDs) and pre-bakes supersampled Fresnel rims into static PNGs and compiled `npTc` `.9.png` assets.

---

## 2. Target Display Geometry — Huawei P30 (`ELE-L29`)

| Property | Value |
|---|---|
| Panel | 6.1" flat OLED, HDR10, DCI-P3 |
| Native Resolution | `1080 × 2340 px` (`19.5:9`) |
| Density Bucket | `xxhdpi` (`422 ppi`, `1 dp = 3.0 px` baseline) |
| Logical Canvas | `360 × 780 dp` |
| Camera Cutout | Centered top dewdrop notch (`Safe Zone 3: y = 0..140 px`) |
| Optical Fingerprint | Bottom-center in-display (`Safe Zone 2: x = 420..660, y = 1896..2316 px`, halo center `(540, 2106)`) |
| High FP Reserve | `Safe Zone 1: x = 420..660, y = 1386..1804 px` |

---

## 3. Continuous Geometry & Shape Language

Instead of harsh circular-arc `rounded_rectangle` corners where curvature jumps abruptly from `0` to `1/r`, icons use a **continuous superellipse (squircle) signed distance field** (`scripts/glass_renderer.py::squircle_sdf`):

$$\left(\frac{|x|}{a}\right)^{4.6} + \left(\frac{|y|}{a}\right)^{4.6} = 1$$

| Surface | Radius / Exponent | Output Asset Size |
|---|---|---|
| App icon plate | Squircle `n = 4.6`, supersampled `384 → 192 px` | `192 × 192 px` |
| Small folder tile | Squircle `n = 4.6`, semi-translucent rim | `192 × 192 px` |
| Large EMUI 12 folder | `56 px` outer radius (decorations within outer `24 px` rim) | `216 × 216 px` `.9.png` |
| Lock screen floating pill buttons | Perfect circle (`r = 69 px`) | `138 × 138 px` |
| Control Panel cards | `68–72 px` (`23–24 dp`) | Native blur container |
| Notification cards | `56–62 px` (`19–21 dp`) | Native + `.9.png` |
| Home screen dock | `82 px` (`27 dp`) floating pill | `com.huawei.android.launcher` |
| Dialogs & bottom sheets | `72–82 px` (`24–27 dp`) | `framework-res-hwext` `.9.png` |
| MMS chat bubbles | Asymmetric `48 px` corner + `16 px` tail corner | Compiled `.9.png` |
| T9 dialpad key | `152 × 167 px` frosted ellipse | `com.android.contacts` |

---

## 4. Optical Material Tiers (EMUI 12 Blur Rules)

Per Huawei's EMUI 12 upgrade rules, **blur-enabled color IDs** (`emui_dialog_bg_blur`, `qs_customize_background_color1`, `volume_background_color`) must carry **50%–80% opacity** (`0x80`–`0xCC`), while **non-blur fallback IDs** (`volume_background_lower_color`, `emui_card_bg`) must stay **≥ 90% opacity** (`0xE6`–`0xFF`) so cards stay readable when blur is disabled under power saving.

| Material Tier | Alpha | Hex Prefix | Dark ARGB | Light ARGB | Usage |
|---|---:|---|---|---|---|
| **Ultra-Thin Glass** | 50% | `#80` | `#80101724` | `#80F4F7FC` | Lock screen floating pills, subtle overlays |
| **Thin Glass (Blur)** | 55% | `#8C` | `#8C121A29` | `#8CF4F8FE` | Dock, small/large folder glass, ambient badges |
| **Regular Glass (Blur)** | 69% | `#B0` | `#B0141C2B` | `#B8F6F9FE` | Control Panel cards, volume blur, notifications |
| **Thick Glass (Blur)** | 80% | `#CC` | `#CC131B2A` | `#CCF8FAFF` | Dialogs, QS customize sheet, action menus |
| **Fallback Solid** | 95% | `#F2` | `#F2111827` | `#F5F8FAFE` | Low-end / power-saving non-blur fallback IDs |

---

## 5. Color Palette (ARGB `#AARRGGBB`)

### Dark Liquid Glass
| Token | Hex | Role |
|---|---|---|
| `canvas.oled` | `#FF05070B` | Primary OLED dark canvas (Settings, Contacts, Phone, Calendar) |
| `surface.elevated` | `#FF0E131D` | Grouped section surfaces, navigation chrome |
| `surface.card` | `#FF141C2B` | Opaque fallback card containers |
| `glass.regular` | `#B0141C2B` | Control Panel, notifications, audio controller blur |
| `ink.primary` | `#FFF5F8FF` | Headlines, body text, lock screen digits |
| `ink.secondary` | `#FFB6C6E2` | Subtitles, timestamps, metadata |
| `accent.primary` | `#FF3B99FF` | Active toggles, links, sliders, selected tab, send bubble |
| `accent.refract` | `#FF64D2FF` | Specular cyan highlights, optical tint accents |
| `semantic.success` | `#FF34D068` | Call answer button, battery healthy, SuperCharge ring |
| `semantic.warning` | `#FFFFB340` | Charging caution, low-power highlights |
| `semantic.danger` | `#FFFF4D57` | Call hangup, destructive actions, calendar badge |

### Light Liquid Glass
| Token | Hex | Role |
|---|---|---|
| `canvas.mist` | `#FFF1F4F9` | Primary misty crystal background |
| `surface.card` | `#FFFFFFFF` | Elevated pure white grouped cards |
| `surface.bubble_recv` | `#FFE6ECF5` | Incoming SMS/MMS & chat bubble |
| `glass.regular` | `#B8F6F9FE` | Frosted white Control Panel, notifications, dialogs |
| `ink.primary` | `#FF0D1420` | Primary crisp slate-black ink |
| `ink.secondary` | `#FF3E506C` | Secondary metadata & labels |
| `accent.primary` | `#FF007AFF` | Active toggles, links, sliders, selected tab, send bubble |
| `accent.refract` | `#FF2CA8FF` | Crisp ice-blue refraction highlight |
| `semantic.success` | `#FF24B453` | Call answer, healthy battery indicator |
| `semantic.warning` | `#FFE68A00` | Caution states |
| `semantic.danger` | `#FFE8353F` | Hangup, destructive actions |

---

## 6. Typography — Inter v4.1 (SIL OFL 1.1)

Bundled in [`assets/fonts/`](../assets/fonts/) (11 static TrueType weights: `Thin` through `BoldItalic`, **2,901–2,937 glyphs** each covering Extended Latin, Cyrillic, Greek, Vietnamese, math operators, and tabular lining numerals).

| Style Role | Weight | Size (`sp` / `px @3x`) | Line Height | Tracking |
|---|---|---:|---:|---:|
| Lock Screen Clock (`time/t_*.png`) | Bold (sculpted glass) | `104 sp` / `312 px` (`320 px` cell) | `1.00` | `-0.03em` |
| Large Title (Settings, Contacts) | Bold 700 | `32 sp` / `96 px` | `1.12` | `-0.02em` |
| Title 1 (Control Panel, Sections) | Bold 700 | `24 sp` / `72 px` | `1.18` | `-0.015em` |
| Headline (Notifications, Dialogs) | SemiBold 600 | `16 sp` / `48 px` | `1.28` | `-0.01em` |
| Body (Messages, Descriptions) | Regular 400 | `15 sp` / `45 px` | `1.38` | `0.00em` |
| Subhead / Metadata | Medium 500 | `13 sp` / `39 px` | `1.30` | `0.005em` |
| Caption / Micro Label | SemiBold 600 | `11.5 sp` / `34 px` | `1.25` | `0.02em` |

**International Fallback Safety:** `EMUI27_Inter_Font.hwt` intentionally ships as a **separate optional module** and omits `DroidSansChinese.ttf`, so Android/EMUI's native `NotoSansCJK`, Arabic, Devanagari, Hebrew, and system Emoji fallback chain remain 100% intact.

---

## 7. WCAG 2.1 Contrast Verification

Every critical text/surface pair is automatically verified on every build by `tests/validate_hwt.py`:

| Pair | Foreground | Background | Ratio | Threshold | Result |
|---|---|---|---:|---:|---|
| Dark primary ink / OLED canvas | `#F5F8FF` | `#05070B` | **18.88 : 1** | `7.0 : 1` (AAA) | **PASS** |
| Dark primary ink / glass card | `#F5F8FF` | `#141C2B` | **15.84 : 1** | `7.0 : 1` (AAA) | **PASS** |
| Dark secondary ink / glass card | `#B6C6E2` | `#141C2B` | **9.86 : 1** | `4.5 : 1` (AA) | **PASS** |
| Light primary ink / mist canvas | `#0D1420` | `#F1F4F9` | **16.71 : 1** | `7.0 : 1` (AAA) | **PASS** |
| Light primary ink / crystal card | `#0D1420` | `#FFFFFF` | **18.43 : 1** | `7.0 : 1` (AAA) | **PASS** |
| Light secondary ink / crystal card | `#3E506C` | `#FFFFFF` | **8.09 : 1** | `4.5 : 1` (AA) | **PASS** |

---

## 8. Spacing & Elevation Grid

Base unit: **`4 dp` (`12 px` @ `xxhdpi`)**.
- Screen horizontal margin: `18–21 dp` (`54–64 px`)
- Card vertical gap: `14 dp` (`42 px`)
- Card internal padding: `16–18 dp` (`48–54 px`)
- Notification vertical stack gap: `10 dp` (`30 px`)
- Home icon grid (`4 × 6`): `58 dp` (`174 px`) visual tile inside `64 dp` (`192 px`) padded canvas
- Lock screen bottom shortcuts: `46 × 46 dp` (`138 × 138 px`), `22 dp` (`67 px`) outer edge margin, `71.6 dp` (`215 px`) clear of optical fingerprint zone
