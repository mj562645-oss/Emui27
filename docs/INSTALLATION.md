# Installation Guide — Huawei P30 (Stock EMUI 12)

No root, no bootloader unlocking, no Huawei ID downgrade, and no third-party patchers are required. All packages use Huawei's official **Themes** app (`com.huawei.android.thememanager`).

---

## Which Package Should I Choose?

| File (`releases/`) | Size | Best For |
|---|---:|---|
| `EMUI27_LiquidGlass_Dark.hwt` | 11.21 MB | Full-time Dark Mode users; deepest OLED contrast & lowest power draw |
| `EMUI27_LiquidGlass_Light.hwt` | 9.30 MB | Full-time Light Mode users; luminous frosted crystal & pearl icons |
| `EMUI27_LiquidGlass_Adaptive.hwt` | 11.31 MB | Users who toggle EMUI 12 Dark Mode (or use Sunset-to-Sunrise schedule); carries dual light/dark wallpapers, folders & `drawable-night-xxhdpi` assets |
| `EMUI27_Inter_Font.hwt` *(optional)* | 2.28 MB | Clean neo-grotesque **Inter v4.1** typography (safe CJK/Arabic/Emoji fallback) |

---

## Step 1 — Copy `.hwt` Files to Your Huawei P30

Choose **one** of three methods:

### Option A: USB Cable (Windows / macOS / Linux)
1. Connect your Huawei P30 via USB-C and choose **Transfer files (MTP)** on the phone prompt.
2. Navigate to **`Internal storage → Huawei → Themes`**.
   - *(If the `Themes` folder doesn't exist, create it — exact capitalization `Huawei/Themes`.)*
3. Copy your chosen `.hwt` file(s) from `releases/` directly into `Internal storage/Huawei/Themes/` (do **not** unzip or rename the `.hwt` extension).
   - *(Verify your browser didn't append `.zip` — if you see `.hwt.zip`, rename back to `.hwt`.)*

### Option B: On-Device Download (Huawei Files App)
1. Download the `.hwt` file(s) directly on your P30 (they land in `Downloads`).
2. Open stock Huawei **Files** → **Browse → Phone → Download**.
3. Long-press the `.hwt` file(s) → **Move** → **`Huawei → Themes`**.

### Option C: Non-Root ADB Helper Script (macOS / Linux)
Enable **Settings → System & updates → Developer options → USB debugging**, connect via USB, and run:
```bash
# Push all 3 editions + Inter v4.1 font + Telegram/WhatsApp/KWGT extras
./scripts/install_adb.sh all --with-font --with-extras

# Or push only one edition (dark | light | adaptive)
./scripts/install_adb.sh dark --with-font
```
The script verifies device identity, pushes to `/sdcard/Huawei/Themes/`, copies companion extras to `/sdcard/Download/EMUI27_LiquidGlass/`, and safely clears the Themes app UI cache (`am force-stop com.huawei.android.thememanager`) so the new themes appear immediately.

---

## Step 2 — Apply the Theme in Huawei Themes

1. Fully close **Huawei Themes** from Recents if it was already open, then reopen it.
2. Tap **Me** (bottom-right tab) → **Themes**.
3. Scroll to **EMUI 27 Liquid Glass Dark** (or **Light** / **Adaptive**).
   - *Don't see it?* Tap **Settings → Apps → Apps → Themes → Force stop**, reopen **Themes → Me → Themes**, and verify the file sits in `Huawei/Themes/` (not inside a subfolder).
4. Tap the theme → verify the preview cards → tap **Apply**.
5. When prompted *"Keep Magazine Unlock?"*, choose **Don't keep** (or **Replace**) so the custom **Liquid Glass depth-effect lock screen & SuperCharge animation** activates!

### Recommended Pairing with EMUI 12 System Dark Mode
- **Dark edition:** Enable **Settings → Display & brightness → Dark mode** so native webviews, Gmail, Chrome, YouTube, and system sheets match `#05070B`.
- **Light edition:** Disable **Dark mode** for pure frosted glacial surfaces.
- **Adaptive edition:** Enable **Settings → Display & brightness → Dark mode → Scheduled** (Sunset to Sunrise) or toggle freely from the Control Panel.

### Mixing Components (Optional — `Me → Customise`)
Want the **Dark Lock Screen** with **Light Icons**, or vice versa?
1. Copy both `Dark.hwt` and `Light.hwt` into `Huawei/Themes/`.
2. Open **Themes → Me → Customise**.
3. Mix **Lock screen style**, **Lock screen wallpaper**, **Home screen wallpaper**, and **Icons** independently.

---

## Step 3 — Apply Optional Inter v4.1 Typography

1. Ensure `releases/EMUI27_Inter_Font.hwt` is inside `Huawei/Themes/`.
2. Open **Themes → Me → Text styles** (in some regions: **Me → Customise → Text style**).
3. Select **EMUI 27 Inter Glass Font** → tap **Apply**.
4. *(Optional)* Reboot once so already-cached system processes pick up the updated weight ramp.

> **Region Note:** On certain EMUI 12 regional firmwares where **Text styles** is hidden for sideloaded fonts, simply skip this step — all three Liquid Glass themes already bundle sculpted Inter lock-screen clock digits (`time/t_*.png`) and specify `<font>Default</font>` so the theme remains 100% compatible with stock **HarmonyOS Sans / Roboto**.

---

## Step 4 — Install Companion Third-Party Assets (Optional)

### Telegram Native Theme (`.attheme`)
1. Copy `extras/telegram/EMUI27_LiquidGlass_Dark.attheme` (and/or `_Light.attheme`) to your phone.
2. Open Telegram → forward/upload the file to **Saved Messages** → tap the file → tap **Apply**.
3. Optionally link both files inside **Telegram → Settings → Chat Settings → Auto-Night Mode → System Default**.

### WhatsApp Matching Wallpaper
1. Open **WhatsApp → ⋮ → Settings → Chats → Theme** → match **Dark** / **Light** / **System default**.
2. Tap **Wallpaper → Change → My photos** → select `whatsapp_bg_dark_1080x2340.jpg` (or `_light_`).

### KWGT Liquid Glass Home Widgets (Optional)
1. Install **KWGT Kustom Widget Maker** from Google Play Store (stock user app, no root).
2. Place a 2×2 or 4×2 KWGT widget on your EMUI home screen.
3. Add an **Image** layer pointing to the matching transparent Fresnel plate in `extras/widgets/widget_{clock,weather,battery,music}_{dark,light}.png`.
4. Add text layers using the exact coordinates & Kustom formulas inside `extras/widgets/kwgt_blueprints.json`.

---

## Step 5 — Checksum Verification (Optional)

```bash
sha256sum releases/*.hwt
```
Compare with `releases/manifest-inventory.json`:
- `EMUI27_LiquidGlass_Dark.hwt`: `7b6cd8332ae1011feaf729683ed14e58e29b3525c56114bfffe327c5533b42fa`
- `EMUI27_LiquidGlass_Light.hwt`: `12ffe06857ac0ff8ecd8390be2766f90307118afd63315c7a084788b5d93c936`
- `EMUI27_LiquidGlass_Adaptive.hwt`: `2840cf41932610f63dbd96e5232fe1db71566b7fcce4033f5c8b90c817b38126`
- `EMUI27_Inter_Font.hwt`: `1262a9dc698a620a284f3b48b2cfaa4d6eeb65a7837378e3fa017a3d7c933793`

---

## Clean Rollback & Uninstall

1. Open **Huawei Themes → Me → Themes** → apply the stock **Default** EMUI 12 preset.
2. If you applied Inter font: **Themes → Me → Text styles → Default → Apply**.
3. Delete `EMUI27_*.hwt` from `Internal storage/Huawei/Themes/` using **Files**.
4. Zero residual system modifications remain — rebooting is optional and safe.
