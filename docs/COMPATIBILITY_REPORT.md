# Compatibility & Firmware Limitations Report

**Target Device:** Huawei P30 (`ELE-L29` Global Dual-SIM, `ELE-L09` Single-SIM, `ELE-L04` North/Latin America)  
**Target Firmware:** Stock EMUI 12.0 (Android 10 base, HMS + GMS)  
**Display:** 6.1" Flat OLED HDR10, `1080 × 2340 px` (`19.5:9`, `422 ppi`, `xxhdpi`), top dewdrop notch  
**SoC / Battery:** Kirin 980, 6/8 GB RAM, `3650 mAh`, `22.5W` wired HUAWEI SuperCharge *(no native wireless charging coil)*  
**Biometrics:** Optical under-display fingerprint sensor (bottom-center)

---

## 1. Lock Screen Safe-Zone Engineering

![EMUI 12.0 Safe Zone Compliance](sheets/safe_zone_diagram.png)

Huawei EMUI 12 enforces strict interactive safe zones so lock-screen themes never collide with system cutouts, optical fingerprint illumination, or native notification cards:

| Zone | Pixel Coordinates (`1080 × 2340`) | EMUI 12 Requirement | Our Implementation | Status |
|---|---|---|---|---|
| **Safe Zone 3** (Status Bar & Dewdrop) | `y = 0 .. 140` | No critical text/controls colliding with dewdrop or carrier/battery icons | Dark padlock starts at `y = 433`; Light at `y = 326` | **PASS** |
| **Safe Zone 4** (Native Notifications) | `y ≈ 840 .. 1760` | Reserve vertical zone for up to **3.5 native cards** (`#notification = 1`, max `372 dp` wide) | Unobstructed translucent center corridor over dark/mist wave valley | **PASS** |
| **Safe Zone 1** (High Fingerprint Reserve) | `x = 420..660, y = 1386..1804` | No interactive `<Button>` hotspots (`536 px` above bottom) | Zero buttons or touch zones | **PASS** |
| **Safe Zone 2** (P30 Optical Fingerprint) | `x = 420..660, y = 1896..2316` | Keep center window transparent & free of touch hotspots (`24 px` above bottom) | Decorative halo centered at `(540, 2106)` with **`alpha = 0` clear center (`r < 0.40`)**; zero hotspots | **PASS** |
| **Left Shortcut (Flashlight)** | `x = 67..205, y = 2015..2153` | Must stay outside Safe Zone 2 (`x < 420`) | **215 px clear margin** to FP zone | **PASS** |
| **Right Shortcut (Camera)** | `x = 875..1013, y = 2015..2153` | Must stay outside Safe Zone 2 (`x > 660`) | **215 px clear margin** to FP zone | **PASS** |

---

## 2. Full EMUI 12 Feature Capability Matrix

Every component below is tagged honestly as **Fully Supported**, **Partially Supported (Closest Native Alternative)**, or **Firmware-Locked (Unsupported on Stock EMUI 12)**.

### A. Lock Screen (`unlock/` · `HWThemeEngine`)
| Feature | Support | Technical Reality & Implementation |
|---|---|---|
| Oversized sculpted Liquid Glass clock (`320 px`) | **Fully Supported** | Pre-rendered 2× supersampled `time/t_0..9.png` + `t_dot.png` driven by live `#hour12/#hour24` & `#minute` variables |
| Dynamic localized date & day-of-week | **Fully Supported** | Native `HWThemeEngine` `<DateTime>` text element synced with system locale |
| Depth-effect wallpaper foreground overlapping clock | **Partially Supported (Static Curated)** | True real-time ML segmentation on arbitrary user photos is firmware-locked on EMUI 12. Implemented via **precision-extracted foreground glass crest `depth_fg.png`** layered *above* the clock digits on the bundled Dark & Light wallpapers (zero CPU cost!). |
| Floating Camera shortcut | **Fully Supported** | Fires Huawei's security-whitelisted `android.media.action.STILL_IMAGE_CAMERA_SECURE` via `IntentCommand` without bypassing lock PIN |
| Floating Flashlight shortcut | **Partially Supported (Soft-Light Fallback)** | Huawei's EMUI 12 `HWThemeEngine` security allowlist **blocks direct hardware LED torch/camera-flash intents** from themes. Tapping our floating Flashlight pill toggles `#torch_on` — an instant **high-luminance frosted soft-light OLED screen-torch** (hardware rear LED remains 1 swipe away in EMUI's bottom shortcut tray / Control Panel). |
| Custom 22.5W SuperCharge animation | **Fully Supported** | Uses official `supportChargingAnim="true"`, `#charge_anim`, `#charge_type_value`, and `chargeAnimTime="7"` (`≤ 9 s` Huawei limit) + persistent charging pill |
| Optical fingerprint halo styling | **Partially Supported** | We render a delicate concentric glass halo around `(540, 2106)` with a strictly transparent optical window (`alpha = 0`). The **bright green optical recognition beam & ripple animation** are rendered in protected `SystemUI` / TEE firmware and **cannot** be altered by `.hwt`. |
| Lock screen frosted notification cards | **Partially Supported** | Card translucency, tint, border, and ink tokens are controlled by `com.android.systemui` & `framework-res-hwext`; individual notification sorting, reply actions, privacy redaction, and swipe physics stay under native EMUI 12 control. |
| Always-On Display (AOD) | **Firmware-Locked in `.hwt`** | EMUI 12 AOD themes use a separate `.hwt` AOD package format / **Settings → Home screen & wallpaper → Always On Display**; standard Large Theme `.hwt` packages cannot override AOD directly. |

### B. Home Screen (`icons` + `com.huawei.android.launcher`)
| Feature | Support | Technical Reality & Implementation |
|---|---|---|
| Bespoke Dark & Light 192×192 squircle icons | **Fully Supported** | 121 catalog icons + `icon_mask.png` (opaque=keep) + `icon_border.png` + `icon_background_01.png` |
| Live Dynamic Clock & Dynamic Calendar icons | **Fully Supported** | `dynamic_icons/com.android.deskclock/` & `com.android.calendar/` |
| Small & Large folders (Light & Dark) | **Fully Supported** | Official EMUI 12 `portal_ring_inner_holo*.png`, compiled `.9.png` large folders, and opaque `icon_stack_largefolder_background.png` |
| Translucent dock strip | **Partially Supported** | Dock backdrop tint & `.9.png` supplied; true iOS floating pill margin/Detached dock geometry is bounded by Huawei Launcher's fixed layout padding |
| Home screen icon spacing / spring animations | **Firmware-Locked** | Controlled by Huawei Launcher grid settings (`4×6`, `5×5`, `5×6` under **Home screen settings → Layout**) |
| Custom Liquid Glass widgets | **Partially Supported** | `.hwt` cannot bundle executable APK `AppWidgetProvider` code; we include 8 transparent Fresnel-rimmed glass widget plates + `kwgt_blueprints.json` for zero-root KWGT placement |
| Automatic Dark Mode wallpaper switching | **Fully Supported** (`Adaptive` & `Dark`) | Official `<wallpaper-dark>true</wallpaper-dark>` + `home_dark_wallpaper_0.jpg` |

### C. Control Centre & Notifications (`com.android.systemui` + `com.huawei.mediacontroller`)
| Feature | Support | Technical Reality & Implementation |
|---|---|---|
| Control Panel backdrop blur tint & opacity | **Fully Supported** | Official blur color IDs (`qs_customize_background_color1`, `volume_background_color`, `50%–80%` alpha) + fallback IDs (`≥90%` alpha) |
| Audio Control Panel (EMUI 12 separated module) | **Fully Supported** | Dedicated `com.huawei.mediacontroller` nested ZIP mirroring `com.android.systemui` glass tokens |
| Active/inactive toggle accent tints (Wi-Fi, BT, 4G, etc.) | **Fully Supported** | Controlled via `emui_accent` & SystemUI color overrides |
| Brightness & Volume slider thumbs | **Fully Supported** | Custom sculpted Fresnel `hwseekbar_slider_thumb_{normal,pressed}_emui.png` & `ic_seekbar_thumb.png` |
| Rearranging Control Panel into arbitrary iOS grid shapes | **Firmware-Locked** | EMUI 12 enforces its split Swipe-Right Control Panel card geometry (`Device+` / `Super Device`, Audio, Switches, Shortcuts) in compiled `SystemUI.apk` |
| Status bar battery icon bitmap override | **Deprecated / Firmware-Locked** | `ic_statusbar_battery.png` and `ic_statusbar_battery_figure.png` were removed by Huawei in EMUI 12; status bar vector tint adapts automatically to dark/light polarity |
| Notification frosted glass cards & typography | **Partially Supported** | Color, translucency, ink hierarchy, and `.9.png` containers are themed; grouping, Smart Notifications, and lock-screen privacy hiding remain stock |

### D. System Applications (18 Nested Modules)
| App / Module | Support | Notes |
|---|---|---|
| Phone / Dialer (`com.android.contacts`) | **Fully Supported** | 24 custom `152×167` T9 Liquid Glass keypad PNGs + index bars + card `.9.png`s + `theme.xml` |
| In-Call Screen (`com.android.incallui`) | **Fully Supported** | Custom accents including both `answer_nornal_color` (Huawei firmware typo) and `answer_normal_color` |
| Messages (`com.android.mms`) | **Fully Supported** | 16 compiled binary `npTc` `.9.png` send/receive/pressed/dark bubbles + `theme.xml` |
| Settings, Gallery, Music, Calendar, Clock, Calculator, Files | **Supported (Palette & Framework Chrome)** | Each carries its own module `theme.xml` inheriting `framework-res-hwext` dialogs, switches, cards, and accent blues. Firmware components using hardcoded Jetpack/Material colors retain neutral stock styling. |
| HMS Account / Biometrics / Lock PIN / Banking | **Intentionally Unmodified** | Protected security boundaries preserve authentication integrity. |

### E. Third-Party Applications
See [`docs/THIRD_PARTY_APPS.md`](THIRD_PARTY_APPS.md) — **icons, notification containers, share sheets, and system font** are themed natively; internal UI requires app-native mechanisms (Telegram `.attheme` included, WhatsApp chat wallpapers included, Chrome/YouTube/Google Dark Mode sync documented).

### F. Other Huawei Devices
| Device | Expected Compatibility |
|---|---|
| **Huawei P30 (`ELE-L29`/`L09`/`L04`, EMUI 12)** | **Primary target — pixel-exact `1080×2340` alignment** |
| Huawei P30 Pro (`VOG-L29`, EMUI 12, `1080×2340`) | High — same resolution & optical FP position (curved edges may subtly wrap outer rim of lock shortcuts) |
| Huawei P30 Lite (`MAR-LX1A`, EMUI 12, `1080×2312`) | High — rear capacitive FP; lock screen `#screen_height` scales dynamically (`28 px` shorter) |
| Huawei Mate 20 / P40 / Nova 5T (EMUI 12, `FHD+`) | Good — relative `#screen_height` expressions adapt cleanly; verify FP halo alignment if sensor differs |
| EMUI 11 / 10.1 devices | Partial — `com.huawei.mediacontroller` and large folders are ignored safely on older EMUI |
| HarmonyOS 2 / 3 / 4 devices | Partial — `.hwt` format is backwards-compatible for icons/wallpapers/colors; check `description.xml` version gating if needed |

---

## 3. Performance, OLED Health & Battery Impact

- **Zero background services or wake locks:** A `.hwt` theme is purely passive resource data read by `HwThemeManager` + `HWThemeEngine`.
- **OLED Burn-In & Power Mitigation:** `Dark` uses `#05070B` near-true-black background pixels (minimal OLED emitter current on the P30's 3650 mAh battery) and caps lock-screen SuperCharge animation at `7 s` (`frameRate="30"`).
- **Pre-rendered Optical Assets:** All Gaussian drops, meniscus sheens, and Fresnel bevels are pre-baked during build time; total wallpaper payload per file stays strictly `< 920 KB` to prevent launcher bitmap stalls.
- **No Uncompiled `.9.png` Crashes:** Every 9-patch ships with a compiled big-endian `npTc` chunk before `IDAT`.
- **Safe Typography Fallback:** Inter v4.1 (`EMUI27_Inter_Font.hwt`) omits `DroidSansChinese.ttf`, preventing tofu boxes in Chinese, Japanese, Korean, Arabic, Thai, Indic, and Emoji strings.
