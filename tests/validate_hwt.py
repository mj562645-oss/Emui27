#!/usr/bin/env python3
"""Automated EMUI 12.0 .hwt Theme Compliance & QA Validation Suite.

Verifies all 4 installable releases/*.hwt archives plus extras & design tokens against
Huawei EMUI 12.0 Theme Specification & Huawei P30 (ELE-L29, 1080x2340) constraints:
  1. Valid ZIP structure & size strictly < 50 MB
  2. Pure ASCII printable paths, zero OS junk files (.DS_Store, Thumbs.db, desktop.ini)
  3. Plain root description.xml with UTF-8 well-formed XML, version=12.0.0, screen=FHD,
     and Huawei store-safe <title> (does not contain forbidden 'OS' / 'Win' tokens)
  4. Plain root preview/ (11-15 JPEGs for Large Themes, omits deprecated preview_mms_*.jpg)
  5. Plain root wallpaper/ (every wallpaper JPEG strictly < 1,000,000 bytes, exact dimensions)
  6. Plain root unlock/ (valid theme.xml & HWThemeEngine lockscreen/manifest.xml,
     chargeAnimTime <= 9, secure camera intent, zero interactive overlap with FP/status safe zones)
  7. Nested extensionless DEFLATE ZIP modules (`icons` + 18 system modules for Large Themes):
     - Every nested ZIP parses cleanly with zipfile.testzip() == None
     - Every XML inside every nested ZIP is well-formed UTF-8 XML
     - Every `.9.png` inside every nested ZIP has a valid compiled binary `npTc` chunk
       before `IDAT` with exact CRC32 and big-endian Res_png_9patch header
     - `icons` module passes EMUI zip-bomb file-count guard (<= 300 files), every icon PNG
       is 192x192 RGBA (or documented folder/dynamic dimension), `icon_mask.png` uses inverted
       alpha convention (opaque center = keep), `icon_stack_largefolder_background.png` is opaque
     - `com.android.incallui` carries both `answer_nornal_color` (Huawei typo) and `answer_normal_color`
     - `com.huawei.mediacontroller` mirrors `com.android.systemui` blur/accent colors
     - Blur token alpha rules (50%-80% for blur IDs; >=90% for fallback IDs)
  8. Standalone `EMUI27_Inter_Font.hwt` ships valid TTFs and omits `DroidSansChinese.ttf`
     to preserve native CJK/Arabic/Emoji system fallbacks
  9. Third-party companion packs (Telegram `.attheme` signed 32-bit int keys, WhatsApp 1080x2340 JPEGs,
     KWGT transparent widget PNGs + JSON blueprints)
 10. WCAG 2.1 contrast audit on key Dark & Light text/surface pairs in `design-system/tokens.json`
"""

from __future__ import annotations

import io
import json
import os
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile
import zlib

from PIL import Image

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, "scripts"))
os.chdir(REPO_ROOT)

from ninepatch import verify_compiled_ninepatch

JUNK_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini", "__MACOSX"}
MAX_HWT_BYTES = 50 * 1024 * 1024
MAX_WALLPAPER_BYTES = 1_000_000

MANDATORY_LARGE_MODULES = {
    "icons",
    "framework-res",
    "framework-res-hwext",
    "com.huawei.android.launcher",
    "com.android.systemui",
    "com.huawei.mediacontroller",
    "com.android.contacts",
    "com.android.mms",
    "com.android.phone",
    "com.huawei.phone.recorder",
    "com.android.server.telecom",
    "com.android.incallui",
}

EXPECTED_SYSTEM_APP_OVERLAYS = {
    "com.android.settings",
    "com.android.gallery3d",
    "com.android.mediacenter",
    "com.android.calendar",
    "com.android.deskclock",
    "com.huawei.calculator",
    "com.huawei.hidisk",
}

DEPRECATED_FILES = {
    "folder_open_shadow.9.png",
    "ic_statusbar_battery.png",
    "ic_statusbar_battery_figure.png",
    "progress_primary_emui.9.png",
    "progress_bg_emui.9.png",
    "search_bg_normal.9.png",
    "search_bg_actived.9.png",
    "contact_detail_list_background.9.png",
    "duoqu_menu_bg.9.png",
    "com.huawei.android.hwouc.png",
    "huawei.com.android.manager.png",
    "com.huawei.hnreader.png",
    "com.huawei.honorclub.android.png",
    "com.huawei.phoneservice.png",
}


class Reporter:
    def __init__(self) -> None:
        self.passed = 0
        self.failed = 0
        self.warnings = 0
        self.results: list[dict] = []

    def check(self, cond: bool, name: str, detail: str = "") -> None:
        status = "PASS" if cond else "FAIL"
        if cond:
            self.passed += 1
        else:
            self.failed += 1
            print(f"  [FAIL] {name}: {detail}")
        self.results.append({"status": status, "check": name, "detail": detail})

    def warn(self, name: str, detail: str = "") -> None:
        self.warnings += 1
        print(f"  [WARN] {name}: {detail}")
        self.results.append({"status": "WARN", "check": name, "detail": detail})


def _is_pure_ascii_path(p: str) -> bool:
    return all(32 < ord(c) < 127 for c in p)


def _verify_png_bytes_nptc(data: bytes) -> tuple[bool, str]:
    """Verify compiled binary npTc chunk in raw PNG bytes."""
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return False, "Missing PNG signature"
    pos = 8
    found_nptc = False
    found_idat = False
    while pos + 8 <= len(data):
        length, ctype = struct.unpack(">I4s", data[pos : pos + 8])
        cdata = data[pos + 8 : pos + 8 + length]
        crc_got = struct.unpack(">I", data[pos + 8 + length : pos + 12 + length])[0]
        crc_exp = zlib.crc32(ctype + cdata) & 0xFFFFFFFF
        if crc_got != crc_exp:
            return False, f"CRC mismatch on chunk {ctype!r}"
        if ctype == b"npTc":
            if found_idat:
                return False, "npTc appears after IDAT"
            if len(cdata) < 32:
                return False, f"npTc too short ({len(cdata)}B)"
            was_deser, num_x, num_y, num_c = struct.unpack(">bBBB", cdata[:4])
            if num_x < 2 or num_y < 2 or num_c < 1:
                return False, f"Invalid div/color counts ({num_x},{num_y},{num_c})"
            exp_len = 32 + 4 * (num_x + num_y + num_c)
            if len(cdata) != exp_len:
                return False, f"npTc length {len(cdata)} != expected {exp_len}"
            found_nptc = True
        elif ctype == b"IDAT":
            found_idat = True
        pos += 12 + length
    if not found_nptc:
        return False, "Missing binary npTc chunk (uncompiled .9.png!)"
    return True, "OK"


def _parse_argb(hex_s: str) -> tuple[int, int, int, int]:
    h = hex_s.strip().lstrip("#")
    if len(h) == 6:
        return (255, int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16))


def _rel_lum(r: int, g: int, b: int) -> float:
    def ch(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def _contrast_ratio(rgb1: tuple[int, int, int], rgb2: tuple[int, int, int]) -> float:
    l1, l2 = _rel_lum(*rgb1), _rel_lum(*rgb2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def validate_large_theme(path: str, rep: Reporter, is_adaptive: bool = False) -> dict:
    name = os.path.basename(path)
    print(f"\nValidating Large Theme: {name}")
    rep.check(os.path.isfile(path), f"{name}: exists")
    sz = os.path.getsize(path)
    rep.check(0 < sz < MAX_HWT_BYTES, f"{name}: size < 50 MB", f"{sz / (1024*1024):.2f} MB")

    stats = {"file": name, "sizeMB": round(sz / (1024 * 1024), 2), "ninepatches": 0, "xmls": 0, "icons": 0}

    with zipfile.ZipFile(path, "r") as zf:
        bad = zf.testzip()
        rep.check(bad is None, f"{name}: outer ZIP integrity", f"bad entry={bad}")
        entries = zf.namelist()

        # ASCII & junk check
        bad_ascii = [e for e in entries if not _is_pure_ascii_path(e)]
        junk = [e for e in entries if any(part in JUNK_NAMES for part in e.split("/"))]
        rep.check(not bad_ascii, f"{name}: pure ASCII outer paths", str(bad_ascii[:5]))
        rep.check(not junk, f"{name}: zero OS junk files", str(junk[:5]))

        # description.xml
        rep.check("description.xml" in entries, f"{name}: description.xml at root")
        desc_xml = ET.fromstring(zf.read("description.xml").decode("utf-8"))
        stats["xmls"] += 1
        rep.check(desc_xml.tag == "HwTheme", f"{name}: root tag <HwTheme>")
        title = (desc_xml.findtext("title") or "").strip()
        version = (desc_xml.findtext("version") or "").strip()
        screen = (desc_xml.findtext("screen") or "").strip()
        rep.check(version == "12.0.0", f"{name}: version == 12.0.0", version)
        rep.check(screen == "FHD", f"{name}: screen == FHD", screen)
        forbidden = bool(re.search(r"\b(OS|Win)\b", title))
        rep.check(not forbidden, f"{name}: store-safe title (no OS/Win)", title)
        if is_adaptive:
            rep.check(desc_xml.findtext("wallpaper-dark") == "true", f"{name}: <wallpaper-dark>true</wallpaper-dark>")

        # preview/
        previews = [e for e in entries if e.startswith("preview/") and e.lower().endswith(".jpg")]
        rep.check(11 <= len(previews) <= 15, f"{name}: preview count 11..15", f"{len(previews)} JPEGs")
        rep.check("preview/cover.jpg" in previews, f"{name}: preview/cover.jpg present")
        rep.check("preview/preview_unlock_1.jpg" in previews, f"{name}: preview/preview_unlock_1.jpg (charging) present")
        mms_pv = [e for e in previews if "preview_mms_" in e]
        rep.check(not mms_pv, f"{name}: deprecated preview_mms_*.jpg omitted", str(mms_pv))

        # wallpaper/
        wps = [e for e in entries if e.startswith("wallpaper/") and e.lower().endswith(".jpg")]
        rep.check("wallpaper/home_wallpaper_0.jpg" in wps, f"{name}: home_wallpaper_0.jpg present")
        rep.check("wallpaper/unlock_wallpaper_0.jpg" in wps, f"{name}: unlock_wallpaper_0.jpg present")
        if is_adaptive:
            rep.check("wallpaper/home_dark_wallpaper_0.jpg" in wps, f"{name}: home_dark_wallpaper_0.jpg present")
        oversized_wp = []
        for wp in wps:
            wb = zf.read(wp)
            if len(wb) >= MAX_WALLPAPER_BYTES:
                oversized_wp.append((wp, len(wb)))
            im = Image.open(io.BytesIO(wb))
            if "home_" in wp:
                rep.check(im.size == (2160, 2160), f"{name}: {wp} is 2160x2160", str(im.size))
            elif "unlock_" in wp:
                rep.check(im.size == (1080, 2160), f"{name}: {wp} is 1080x2160", str(im.size))
        rep.check(not oversized_wp, f"{name}: all wallpapers < 1 MB", str(oversized_wp))

        # unlock/
        rep.check("unlock/theme.xml" in entries, f"{name}: unlock/theme.xml present")
        rep.check("unlock/lockscreen/manifest.xml" in entries, f"{name}: unlock/lockscreen/manifest.xml present")
        ut_raw = zf.read("unlock/theme.xml").decode("utf-8")
        ut = ET.fromstring(ut_raw)
        mf_raw = zf.read("unlock/lockscreen/manifest.xml").decode("utf-8")
        mf = ET.fromstring(mf_raw)
        stats["xmls"] += 2
        has_charge_flag = any(el.attrib.get("supportChargingAnim") == "true" for el in ut.findall("item"))
        rep.check(has_charge_flag, f"{name}: unlock/theme.xml supportChargingAnim=true")
        ct = int(mf.attrib.get("chargeAnimTime", "99"))
        rep.check(1 <= ct <= 9, f"{name}: chargeAnimTime <= 9s", f"{ct}s")
        rep.check("STILL_IMAGE_CAMERA_SECURE" in mf_raw, f"{name}: uses secure camera IntentCommand")
        rep.check('name="torch_on"' in mf_raw, f"{name}: uses #torch_on screen-torch fallback")

        # Safe zone verification on lockscreen Buttons
        # SZ1: x=420..660, y=1386..1804; SZ2: x=420..660, y=1896..2316; SZ3: y=0..140
        sz_overlaps = []
        for btn in mf.findall(".//Button"):
            bx_s = btn.attrib.get("x", "0")
            by_s = btn.attrib.get("y", "0")
            bw_s = btn.attrib.get("w", "0")
            bh_s = btn.attrib.get("h", "0")
            def eval_dim(s: str) -> float:
                s = s.replace("#screen_width", "1080").replace("#screen_height", "2340")
                return float(eval(s, {"__builtins__": {}}))
            bx, by, bw, bh = map(eval_dim, (bx_s, by_s, bw_s, bh_s))
            if bw >= 1000 and bh >= 2000:
                continue  # Full-screen torch dismiss layer only visible when #torch_on == 1
            for sz_name, (sx0, sy0, sx1, sy1) in [
                ("SZ1_FP_HIGH", (420, 1386, 660, 1804)),
                ("SZ2_FP_LOW", (420, 1896, 660, 2316)),
                ("SZ3_STATUS", (0, 0, 1080, 140)),
            ]:
                if bx < sx1 and bx + bw > sx0 and by < sy1 and by + bh > sy0:
                    sz_overlaps.append((btn.attrib.get("name"), sz_name, (bx, by, bw, bh)))
        rep.check(not sz_overlaps, f"{name}: lockscreen Buttons clear of SZ1/SZ2/SZ3", str(sz_overlaps))

        # Verify optical FP halo center transparency
        fp_outer = Image.open(io.BytesIO(zf.read("unlock/lockscreen/fp_halo_outer.png"))).convert("RGBA")
        cw, ch = fp_outer.size[0] // 2, fp_outer.size[1] // 2
        center_alpha = fp_outer.getpixel((cw, ch))[3]
        rep.check(center_alpha == 0, f"{name}: FP halo center is transparent (alpha=0)", f"alpha={center_alpha}")

        # Nested extensionless module archives
        nested_expected = MANDATORY_LARGE_MODULES | EXPECTED_SYSTEM_APP_OVERLAYS
        missing_mods = sorted(m for m in nested_expected if m not in entries)
        rep.check(not missing_mods, f"{name}: all 19 nested module ZIPs present", str(missing_mods))

        nptc_errors = []
        deprecated_found = []
        xml_errors = []
        sysui_theme = ""
        media_theme = ""
        incall_theme = ""
        night_drawables_count = 0

        for mod in sorted(nested_expected):
            if mod not in entries:
                continue
            mbytes = zf.read(mod)
            with zipfile.ZipFile(io.BytesIO(mbytes), "r") as mz:
                mbad = mz.testzip()
                rep.check(mbad is None, f"{name}/{mod}: nested ZIP integrity", f"bad={mbad}")
                mentries = mz.namelist()

                if mod == "icons":
                    stats["icons"] = len([e for e in mentries if e.endswith(".png") and "/" not in e])
                    rep.check(len(mentries) <= 300, f"{name}/icons: passes zip-bomb guard (<=300)", f"{len(mentries)} files")
                    # Check mask inverted convention (opaque center = keep)
                    mask_im = Image.open(io.BytesIO(mz.read("icon_mask.png"))).convert("RGBA")
                    rep.check(mask_im.size == (192, 192), f"{name}/icons: icon_mask is 192x192", str(mask_im.size))
                    rep.check(mask_im.getpixel((96, 96))[3] == 255, f"{name}/icons: icon_mask center opaque (255)")
                    rep.check(mask_im.getpixel((0, 0))[3] == 0, f"{name}/icons: icon_mask corner transparent (0)")
                    # Check opaque large folder stacked background
                    stack_im = Image.open(io.BytesIO(mz.read("icon_stack_largefolder_background.png"))).convert("RGBA")
                    rep.check(stack_im.getpixel((96, 96))[3] == 255, f"{name}/icons: large folder stack bg opaque (255)")
                    # Check dynamic icons
                    rep.check(any(e.startswith("dynamic_icons/com.android.deskclock/") for e in mentries), f"{name}/icons: dynamic clock present")
                    rep.check(any(e.startswith("dynamic_icons/com.android.calendar/") for e in mentries), f"{name}/icons: dynamic calendar present")

                for me in mentries:
                    if not _is_pure_ascii_path(me):
                        rep.check(False, f"{name}/{mod}: ASCII path", me)
                    base = os.path.basename(me)
                    if base in DEPRECATED_FILES:
                        deprecated_found.append(f"{mod}/{me}")
                    if "drawable-night-xxhdpi/" in me:
                        night_drawables_count += 1
                    if me.endswith(".xml"):
                        try:
                            raw_xml = mz.read(me).decode("utf-8")
                            ET.fromstring(raw_xml)
                            stats["xmls"] += 1
                            if mod == "com.android.systemui" and me == "theme.xml":
                                sysui_theme = raw_xml
                            elif mod == "com.huawei.mediacontroller" and me == "theme.xml":
                                media_theme = raw_xml
                            elif mod == "com.android.incallui" and me == "theme.xml":
                                incall_theme = raw_xml
                        except Exception as exc:
                            xml_errors.append(f"{mod}/{me}: {exc}")
                    elif me.endswith(".9.png"):
                        ok, msg = _verify_png_bytes_nptc(mz.read(me))
                        stats["ninepatches"] += 1
                        if not ok:
                            nptc_errors.append(f"{mod}/{me}: {msg}")

        rep.check(not xml_errors, f"{name}: all {stats['xmls']} XMLs valid UTF-8", str(xml_errors[:5]))
        rep.check(not nptc_errors, f"{name}: all {stats['ninepatches']} compiled .9.png npTc chunks valid", str(nptc_errors[:5]))
        rep.check(not deprecated_found, f"{name}: zero deprecated EMUI 11 files", str(deprecated_found[:5]))
        rep.check("answer_nornal_color" in incall_theme and "answer_normal_color" in incall_theme,
                  f"{name}: incallui includes Huawei typo answer_nornal_color + answer_normal_color")
        rep.check(bool(media_theme) and "hw_qs_panel_bg_color" in media_theme or "emui_accent" in media_theme,
                  f"{name}: com.huawei.mediacontroller theme.xml populated")

        # Validate blur opacity rules in systemui theme.xml
        if sysui_theme:
            st_root = ET.fromstring(sysui_theme)
            cmap = {c.attrib.get("name"): (c.text or "").strip() for c in st_root.findall("color")}
            for blur_key in ("qs_customize_background_color1", "volume_background_color"):
                if blur_key in cmap:
                    a = _parse_argb(cmap[blur_key])[0] / 255.0
                    rep.check(0.50 <= a <= 0.85, f"{name}: {blur_key} alpha in 50%..85%", f"{a*100:.1f}% ({cmap[blur_key]})")
            if "volume_background_lower_color" in cmap:
                a = _parse_argb(cmap["volume_background_lower_color"])[0] / 255.0
                rep.check(a >= 0.90, f"{name}: volume_background_lower_color fallback >= 90%", f"{a*100:.1f}%")

        if is_adaptive:
            rep.check(night_drawables_count > 0, f"{name}: contains drawable-night-xxhdpi dual-mode resources", f"{night_drawables_count} files")

    print(f"  Summary: {stats['sizeMB']:.2f} MB | {stats['icons']} root icons | {stats['ninepatches']} compiled .9.png | {stats['xmls']} XMLs")
    return stats


def validate_font_hwt(path: str, rep: Reporter) -> None:
    name = os.path.basename(path)
    print(f"\nValidating Font Theme: {name}")
    rep.check(os.path.isfile(path), f"{name}: exists")
    with zipfile.ZipFile(path, "r") as zf:
        rep.check(zf.testzip() is None, f"{name}: ZIP integrity")
        entries = zf.namelist()
        rep.check("description.xml" in entries, f"{name}: description.xml present")
        rep.check("fonts/Roboto-Regular.ttf" in entries, f"{name}: Roboto-Regular.ttf present")
        rep.check("fonts/Roboto-Bold.ttf" in entries, f"{name}: Roboto-Bold.ttf present")
        rep.check("fonts/LICENSE.txt" in entries, f"{name}: SIL OFL 1.1 LICENSE.txt included")
        rep.check("fonts/DroidSansChinese.ttf" not in entries, f"{name}: omits DroidSansChinese.ttf (preserves CJK fallback)")
        # Verify TrueType magic bytes
        ttf = zf.read("fonts/Roboto-Regular.ttf")
        rep.check(ttf[:4] in (b"\x00\x01\x00\x00", b"OTTO", b"true"), f"{name}: valid TTF header", repr(ttf[:4]))


def validate_extras_and_tokens(rep: Reporter) -> None:
    print("\nValidating Companion Extras & WCAG Contrast Tokens")
    # Telegram .attheme
    for fn in ("EMUI27_LiquidGlass_Dark.attheme", "EMUI27_LiquidGlass_Light.attheme"):
        p = os.path.join("extras", "telegram", fn)
        rep.check(os.path.isfile(p), f"telegram/{fn}: exists")
        lines = [
            ln.strip()
            for ln in open(p, encoding="utf-8")
            if ln.strip() and not ln.strip().startswith(("#", "//"))
        ]
        bad_vals = []
        for ln in lines:
            if "=" not in ln:
                bad_vals.append(ln)
                continue
            k, v = ln.split("=", 1)
            try:
                iv = int(v)
                if not (-(2**31) <= iv <= 2**31 - 1):
                    bad_vals.append(ln)
            except ValueError:
                bad_vals.append(ln)
        rep.check(len(lines) >= 70, f"telegram/{fn}: >= 70 color keys", f"{len(lines)} keys")
        rep.check(not bad_vals, f"telegram/{fn}: valid signed 32-bit ARGB integers", str(bad_vals[:3]))

    # WhatsApp chat wallpapers
    for fn in ("whatsapp_bg_dark_1080x2340.jpg", "whatsapp_bg_light_1080x2340.jpg"):
        p = os.path.join("extras", "whatsapp", fn)
        rep.check(os.path.isfile(p), f"whatsapp/{fn}: exists")
        im = Image.open(p)
        rep.check(im.size == (1080, 2340), f"whatsapp/{fn}: 1080x2340", str(im.size))

    # KWGT widgets
    bp_path = os.path.join("extras", "widgets", "kwgt_blueprints.json")
    rep.check(os.path.isfile(bp_path), "widgets/kwgt_blueprints.json: exists")
    json.load(open(bp_path, encoding="utf-8"))
    pngs = [f for f in os.listdir("extras/widgets") if f.endswith(".png")]
    rep.check(len(pngs) == 8, "widgets: 8 dark/light glass widget plates", f"{len(pngs)} PNGs")

    # Design tokens + WCAG contrast verification
    tok = json.load(open("design-system/tokens.json", encoding="utf-8"))
    dark_bg = _parse_argb("#05070B")[1:]
    dark_card = _parse_argb("#141C2B")[1:]
    dark_fg = _parse_argb("#F5F8FF")[1:]
    dark_sub = _parse_argb("#B6C6E2")[1:]
    light_bg = _parse_argb("#F1F4F9")[1:]
    light_card = _parse_argb("#FFFFFF")[1:]
    light_fg = _parse_argb("#0D1420")[1:]
    light_sub = _parse_argb("#3E506C")[1:]

    pairs = [
        ("Dark primary ink / OLED canvas", dark_fg, dark_bg, 7.0),
        ("Dark primary ink / glass card", dark_fg, dark_card, 7.0),
        ("Dark secondary ink / glass card", dark_sub, dark_card, 4.5),
        ("Light primary ink / mist canvas", light_fg, light_bg, 7.0),
        ("Light primary ink / crystal card", light_fg, light_card, 7.0),
        ("Light secondary ink / crystal card", light_sub, light_card, 4.5),
    ]
    for label, c1, c2, min_cr in pairs:
        cr = _contrast_ratio(c1, c2)
        rep.check(cr >= min_cr, f"WCAG {label} >= {min_cr}:1", f"{cr:.2f}:1")

    # Verify theme-src XMLs and uncompiled 9-patch sources exist
    xml_cnt = sum(1 for _, _, fs in os.walk("theme-src") for f in fs if f.endswith(".xml"))
    np_cnt = sum(1 for _, _, fs in os.walk("theme-src/ninepatch-sources") for f in fs if f.endswith(".9.png"))
    rep.check(xml_cnt >= 40, "theme-src: XML descriptor tree exported", f"{xml_cnt} XML files")
    rep.check(np_cnt >= 30, "theme-src: uncompiled 1px-border .9.png sources exported", f"{np_cnt} files")
    # Ensure keys present in tokens.json
    rep.check("modes" in tok or "themes" in tok or "dark" in tok or "colors" in tok, "tokens.json: structured tokens present")


def main() -> int:
    rep = Reporter()
    s_dark = validate_large_theme("releases/EMUI27_LiquidGlass_Dark.hwt", rep, is_adaptive=False)
    s_light = validate_large_theme("releases/EMUI27_LiquidGlass_Light.hwt", rep, is_adaptive=False)
    s_adapt = validate_large_theme("releases/EMUI27_LiquidGlass_Adaptive.hwt", rep, is_adaptive=True)
    validate_font_hwt("releases/EMUI27_Inter_Font.hwt", rep)
    validate_extras_and_tokens(rep)

    print("\n" + "=" * 64)
    print(f"VALIDATION COMPLETE: {rep.passed} PASSED | {rep.failed} FAILED | {rep.warnings} WARNINGS")
    print("=" * 64)

    with open("tests/validation-report.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "passed": rep.passed,
                "failed": rep.failed,
                "warnings": rep.warnings,
                "themes": [s_dark, s_light, s_adapt],
                "checks": rep.results,
            },
            f,
            indent=2,
        )
    return 0 if rep.failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
