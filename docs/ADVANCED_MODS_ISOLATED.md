# Isolated Optional Advanced Customizations

> **IMPORTANT ISOLATION NOTICE:**
> Everything in `releases/*.hwt` and `extras/` works **100% on stock, locked, unrooted Huawei P30 devices running EMUI 12**.
>
> **None of the techniques mentioned below are required, bundled, or applied by EMUI OS 27.** They are documented in isolation purely as an honest architectural reference explaining *why* certain deep iOS-like visual behaviors lie beyond `.hwt` and what the trade-offs are if an advanced user ever researches third-party options.

---

## Tier 1 — Non-Root User-Space Additions (Safe, Reversible, No System Modification)

These standard Play Store apps run inside Android's normal sandbox without unlocking the bootloader or tripping SafetyNet/Play Integrity:

| Goal | Mechanism | Trade-offs |
|---|---|---|
| **Custom Floating Detached Dock / Custom Grid Spacing** | Third-party launcher (e.g., Nova Launcher, Lawnchair, Smart Launcher) | Replaces EMUI 12 stock launcher gestures slightly (Android 10 third-party launcher gesture animation quirks on EMUI). Stock EMUI Large Folders & `HwTheme` icon pack still require exporting icons to an Android APK icon pack. |
| **Interactive Glass Home Widgets** | **KWGT Kustom Widget Maker** using our bundled `extras/widgets/*.png` + `kwgt_blueprints.json` | Negligible battery impact when update interval is conservative (do **not** enable high-frequency live blur shaders or per-second scripts). |
| **Per-App Display Font Size / Scaling** | EMUI stock **Settings → Display & brightness → Text and display size** | Built-in, zero overhead. |
| **Customizing Always-On Display (AOD)** | EMUI stock **Settings → Home screen & wallpaper → Always On Display** or official Huawei Themes store AOD packages | Separate format from standard Large Theme `.hwt`. |

---

## Tier 2 — Non-Root ADB Shell (`shizuku` / `adb`, Developer-Only)

| Action | Risk Level | Notes |
|---|---|---|
| `adb shell settings put global window_animation_scale 0.85` (and `transition` / `animator`) | Low (reversible via Developer Options) | Optional subtle polish if you prefer crisper iOS-like spring snappiness. Reset to `1.0` anytime. |
| `adb shell am force-stop com.huawei.android.thememanager` | None | Used in `scripts/install_adb.sh` solely to refresh the Themes picker cache after copying `.hwt` files. |

*Note: **DO NOT** run `pm uninstall` on `com.huawei.android.thememanager`, `com.android.systemui`, or `com.huawei.systemmanager` — disabling core EMUI packages breaks theme rendering, notifications, and OTA stability.*

---

## Tier 3 — Root / Bootloader / Repackaged APK Modifications (NOT RECOMMENDED — DO NOT USE)

For transparency, the **only** technical way to alter the firmware-locked items listed in `docs/COMPATIBILITY_REPORT.md` (custom optical fingerprint beam color, hardware LED lock-screen torch intent inside a custom lockscreen, arbitrary Control Panel grid rearrangement, or internal WhatsApp/Spotify/YouTube UI layouts) involves system-level tampering that we **explicitly advise against** on a Huawei P30:

1. **Huawei Bootloader Status:** Huawei officially ended public bootloader unlock codes in 2018; the Huawei P30 (`ELE-L29`, Kirin 980) cannot be officially unlocked. Paid/unofficial unlock services involve invasive hardware test-point flashing and carry severe bricking and security risks.
2. **Root / Magisk / LSPosed / Substratum RRO:** Void security guarantees, can break Widevine L1 HDR/Netflix HD, break banking / Google Pay / Wallet attestation, and risk bootloops on EMUI 12 `SystemUI.apk` updates.
3. **Modded Third-Party APKs (e.g., modified WhatsApp / Spotify / YouTube):**
   - Break official cryptographic APK signature verification.
   - Expose private messages, credentials, and tokens to untrusted third-party binaries.
   - Cause **account suspensions/bans** (notably WhatsApp anti-mod enforcement).
   - Break automatic Play Store security updates.

**Our Engineering Recommendation:** Stay on **stock, locked EMUI 12** using our verified `releases/*.hwt` packages + official companion assets (`extras/telegram/*.attheme`, `extras/whatsapp/*.jpg`, `extras/widgets/`). You get **90%+ of the Liquid Glass visual experience** with **100% device security, banking compatibility, OTA safety, and native battery life**.
