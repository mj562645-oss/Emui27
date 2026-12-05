# Third-Party Application Customization Strategy

> **Transparency Principle:** On stock Android 10 / EMUI 12 without root or repackaged APKs, **no `.hwt` theme can directly rewrite the internal compiled layouts, colors, or code of arbitrary third-party applications**. Android sandboxes every app's resources and enforces APK signature integrity to protect authentication, end-to-end encryption, and automatic Play Store / AppGallery updates.
>
> **We never recommend or ship modded APKs** (e.g., GBWhatsApp, unofficial Spotify/YouTube patches) because they break security, violate Terms of Service, risk account bans, and block official updates.

Below is the **legitimate, zero-root, update-safe** customization specification for all 8 requested applications, pairing what `.hwt` handles automatically (home-screen icon, system share sheet, font, notification card wrapper, status/nav bar tints) with each app's official built-in theming controls and our bundled companion assets in [`extras/`](../extras/).

---

## Summary Matrix

| Application | Package Name | Custom Icon in `.hwt` | Notification Card Themed | Inter Font Module | Internal App UI Strategy (Stock-Safe) | Bundled Companion File |
|---|---|:---:|:---:|:---:|---|---|
| **1. WhatsApp** | `com.whatsapp` | Yes | Yes | Partial | Built-in Dark/Light theme + official custom chat wallpaper | `extras/whatsapp/whatsapp_bg_{dark,light}_1080x2340.jpg` |
| **2. Telegram** | `org.telegram.messenger` | Yes | Yes | Partial | **Full native `.attheme` engine** (80+ ARGB keys!) | `extras/telegram/EMUI27_LiquidGlass_{Dark,Light}.attheme` |
| **3. Spotify** | `com.spotify.music` | Yes | Yes + Audio Card | Partial | Native dark obsidian UI aligns directly with Dark Liquid Glass; `com.huawei.mediacontroller` skins its Control Panel card | — |
| **4. Chrome** | `com.android.chrome` | Yes | Yes | Yes (UI chrome) | Built-in System Default / Dark / Light theme flag syncs with EMUI Dark Mode | — |
| **5. YouTube** | `com.google.android.youtube` | Yes | Yes + Audio Card | Partial | Built-in Appearance (`Use device theme` / Dark / Light) + Ambient Mode glow | — |
| **6. Google Apps** | `com.google.android.*` | Yes (13 icons) | Yes | Partial | System Dark Mode sync across Gmail, Maps, Photos, Drive, Docs, Keep, Meet, Calendar, Translate, Play Store | — |
| **7. Gallery** | `com.android.gallery3d` | Yes | Yes | Yes | **Direct EMUI `.hwt` overlay module** (`com.android.gallery3d` + `framework-res-hwext`) | Packaged inside `.hwt` |
| **8. Music Player** | `com.android.mediacenter` | Yes | Yes + Audio Card | Yes | **Direct EMUI `.hwt` overlay module** (`com.android.mediacenter` + `com.huawei.mediacontroller`) | Packaged inside `.hwt` |

---

## App-by-App Specifications

### 1. WhatsApp (`com.whatsapp`)
- **Automated by `.hwt`:** Liquid Glass emerald phone-bubble squircle icon (`192 × 192 px`), frosted lock-screen & shade notification cards, system share dialog, status/navigation bar blending.
- **Bundled Companion Assets:**
  - Dark OLED subtle wave wallpaper: [`extras/whatsapp/whatsapp_bg_dark_1080x2340.jpg`](../extras/whatsapp/whatsapp_bg_dark_1080x2340.jpg) (`1080 × 2340`, `65 KB`)
  - Light mist glass wallpaper: [`extras/whatsapp/whatsapp_bg_light_1080x2340.jpg`](../extras/whatsapp/whatsapp_bg_light_1080x2340.jpg) (`1080 × 2340`, `68 KB`)
- **Official Setup Steps:**
  1. Open **WhatsApp → ⋮ → Settings → Chats → Theme** → select **Dark** (for Dark edition), **Light** (for Light edition), or **System default** (for Adaptive).
  2. Go to **Settings → Chats → Wallpaper → Change → My photos**.
  3. Select `whatsapp_bg_dark_1080x2340.jpg` (or `_light_`). In Dark mode, set wallpaper dimming slider to `10–20%` for optimal bubble contrast.
  4. *(If available in your WhatsApp version)* Under **Settings → Chats → Default chat theme**, pick the neutral cool-blue/slate bubble preset to harmonize with `#3B99FF` / `#007AFF`.
- **Firm Boundary:** WhatsApp's compiled message-bubble `.9.png` drawables and top bar color cannot be altered externally without violating WhatsApp's APK signature and E2EE attestation.

### 2. Telegram (`org.telegram.messenger`)
- **Automated by `.hwt`:** Sculpted azure paper-plane Liquid Glass icon, frosted notification shade cards, system share sheet.
- **Full Native Deep Theme (`.attheme`):** Telegram officially supports signed 32-bit ARGB theme files controlling backgrounds, glass-tinted chat bars, incoming/outgoing bubbles, accent blues, dividers, switch tracks, unread pills, call UI, and profile headers.
- **Bundled Files:**
  - [`extras/telegram/EMUI27_LiquidGlass_Dark.attheme`](../extras/telegram/EMUI27_LiquidGlass_Dark.attheme) — Obsidian `#05070B` canvas, `#141C2B` elevated panels, `#3B99FF` primary accents, translucent action bar scrims, matching Dark Liquid Glass tokens.
  - [`extras/telegram/EMUI27_LiquidGlass_Light.attheme`](../extras/telegram/EMUI27_LiquidGlass_Light.attheme) — Mist `#F1F4F9` canvas, `#FFFFFF` cards, `#E6ECF5` received bubbles, `#007AFF` outgoing accents.
- **Official Setup Steps:**
  1. Send the `.attheme` file to your own **Saved Messages** chat in Telegram (or open it from Huawei **Files**).
  2. Tap the `.attheme` attachment directly inside Telegram → preview the live UI → tap **Apply**.
  3. *(Optional)* Pair with **Settings → Chat Settings → Auto-Night Mode** set to **System Default**, selecting `EMUI27_LiquidGlass_Dark` as the night theme and `EMUI27_LiquidGlass_Light` as the day theme!
  4. Enable **Settings → Chat Settings → Blur in Chat** (if shown) for real-time in-app translucency behind Telegram's header & composer bar.

### 3. Spotify (`com.spotify.music`)
- **Automated by `.hwt`:** Dark/Light emerald acoustic-wave Liquid Glass icon, frosted media notification container, and **EMUI 12 Control Panel Audio card** styled via our `com.huawei.mediacontroller` module (tinted backdrop, seekbar thumb, Inter metadata when font module applied).
- **Internal UI Notes:** Spotify hardcodes its signature dark theme (`#121212` / `#1DB954`) and does not offer a light mode or user theme API on stock Android. In **Dark Liquid Glass**, Spotify blends seamlessly with our `#05070B` / `#141C2B` palette.
- **Recommended Settings:**
  - Leave **Canvas** enabled on Wi-Fi or disable under **Data Saver** for cleaner album-art refraction on the Now Playing screen.
  - Place our transparent **4×2 Music Glass Widget plate** (`extras/widgets/widget_music_{dark,light}.png`) in KWGT (`$mi(title)$`, `$mi(artist)$`, `$mi(cover)$`) for a Liquid Glass home-screen Spotify controller.

### 4. Google Chrome (`com.android.chrome`)
- **Automated by `.hwt`:** Glossy four-quadrant Liquid Glass Chrome icon, frosted download/tab notification cards, system share sheet.
- **Official Setup Steps:**
  1. Open **Chrome → ⋮ → Settings → Theme** → choose **System default** (syncs automatically with EMUI Dark Mode, ideal for `Adaptive`), **Dark**, or **Light**.
  2. Optional subtle web tint: keep **Address bar** clean and disable cluttered Discover cards on the New Tab page (`⚙ → Turn off Discover`) for a minimalist iOS-inspired glass start page.
- **Firm Boundary:** Android 10's Chrome predates Android 12+ Material You dynamic color hooks, so Chrome's toolbar stays neutral slate (`#202124` dark / `#FFFFFF` light) — visually harmonious with both Liquid Glass modes.

### 5. YouTube (`com.google.android.youtube`)
- **Automated by `.hwt`:** Ruby-glass play icon, frosted playback notification, Control Panel `mediacontroller` audio card.
- **Official Setup Steps:**
  1. Open **YouTube → Profile avatar → Settings → General → Appearance** → select **Use device theme** (or explicitly **Dark theme** / **Light theme**).
  2. Enable **Ambient mode** (tap gear icon on any video → **Additional settings → Ambient mode: On**) — YouTube natively projects soft refracted color glow from the video behind the player chrome, closely mirroring Liquid Glass!

### 6. Google Apps Suite (`com.google.android.*`)
The Huawei P30 (`ELE-L29`/`L09`/`L04`) ships with **full Google Mobile Services (GMS)** alongside HMS.
- **13 Dedicated Liquid Glass Icons Packaged:** Chrome, YouTube, YT Music, Gmail, Google Maps, Google Photos, Google Drive, Google Play Store, Google Search, Google Keep, Google Meet, Google Translate, Google Docs, and Google Calendar (plus `icon_mask.png` + `icon_border.png` automatically shaping all other Google apps!).
- **Recommended Sync:** Set each app's internal **Settings → Theme** to **System default** so flipping EMUI 12's Control Panel Dark Mode toggle transitions Gmail, Maps, Photos, Drive, Docs, Keep, Calendar, and Play Store together with `EMUI27_LiquidGlass_Adaptive.hwt`.
- **Preview Policy Compliance:** Per Huawei EMUI 12 review rules, GMS icons are packaged inside `icons` so they theme automatically on your P30, while `preview/*.jpg` store preview cards display only stock Huawei apps.

### 7. Huawei Gallery (`com.android.gallery3d`)
- **Direct `.hwt` Module Included:** Unlike third-party apps, stock Huawei Gallery is a first-party EMUI app directly themed by our nested `com.android.gallery3d` overlay module + inherited `framework-res-hwext` tokens:
  - Canvas background (`#05070B` OLED dark / `#F1F4F9` mist light)
  - Elevated toolbar & tab chrome
  - Primary selection & album highlight accent (`#3B99FF` / `#007AFF`)
  - Translucent dialog blur plates & compiled 9-patch buttons/menus
  - Bespoke multi-petal chromatic glass Gallery icon (`192 × 192 px`)
- **Note:** Image rendering, HDR10 tone-mapping, AI photo sorting, and Private/Hidden album encryption remain completely untouched.

### 8. Huawei Music Player (`com.android.mediacenter`)
- **Direct `.hwt` Module Included:** Themed via both `com.android.mediacenter` **and** `com.huawei.mediacontroller`:
  - Matching OLED Obsidian Dark / Pearl Light list & library canvases
  - Frosted bottom mini-player & dialog blur colors
  - Custom Liquid Glass seekbar thumb & accent progress bar
  - Bespoke luminous ruby-note Music icon (`192 × 192 px`)
- **Boundary Note:** Dynamic full-screen album-art-derived color gradients inside the Now Playing screen are computed at runtime by the Music app and supersede static theme tint colors while a track with embedded cover art is playing.
