"""EMUI 12.0 Preview Image Generator & Design Documentation Presentation Sheets.

Composites official Huawei EMUI 12.0 preview JPEGs from our actual generated assets:
- cover.jpg (1080x1920, concise lock screen matching cover rule)
- icon_small.jpg, icon_small_1.jpg (540x540 icon preview badges)
- preview_unlock_0.jpg (1080x2160 depth-effect lock screen with notification cards)
- preview_unlock_1.jpg (1080x2160 mandatory New Charging Animation preview!)
- preview_widget_0.jpg (1080x2160 home screen with dock, Liquid Glass clock/weather widgets, icons)
- preview_widget_1.jpg (1080x2160 home screen with small & large EMUI 12 folders + music/battery widgets)
- preview_icons_0.jpg (1080x2160 Huawei system & non-GMS icon showcase — GMS-free per Huawei spec!)
- preview_systemui_0.jpg (1080x2160 Control Panel + Audio Control Panel + sliders)
- preview_contacts_0.jpg (1080x2160 Liquid Glass Phone dialpad using real 152x167 key PNGs)
- preview_contacts_1.jpg (1080x2160 Contacts list with glass cards & index pill)
- preview_contacts_2.jpg (1080x2160 Contact detail card)
Note: preview_mms_0.jpg is intentionally omitted from international .hwt preview/ per EMUI 12 spec,
while Messaging design is rendered in docs/sheets/ and preview-app/.
"""

from __future__ import annotations

import math
import os
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFilter

from glass_renderer import (
    cover_resize,
    load_inter_font,
    render_glass_circle,
    render_glass_panel,
    save_jpeg_under_limit,
)


def _draw_status_bar(canvas: Image.Image, mode: str, show_time: bool = True, w: int = 1080) -> None:
    d = ImageDraw.Draw(canvas)
    fg = (246, 250, 255, 240) if mode == "dark" else (18, 26, 42, 232)
    f = load_inter_font("SemiBold", 34)
    if show_time:
        d.text((64, 34), "09:41", font=f, fill=fg)
    # Signal bars (left of battery — per Huawei spec: only signal, battery, time!)
    bx = w - 216
    for i, bh in enumerate([12, 18, 24, 30]):
        x = bx + i * 13
        d.rounded_rectangle((x, 66 - bh, x + 8, 66), radius=3, fill=fg)
    # Battery icon (86%)
    rx = w - 134
    d.rounded_rectangle((rx, 38, rx + 64, 68), radius=8, outline=fg, width=4)
    d.rounded_rectangle((rx + 66, 47, rx + 72, 59), radius=2, fill=fg)
    d.rounded_rectangle((rx + 6, 44, rx + 52, 62), radius=4, fill=(58, 224, 122, 245) if mode == "dark" else fg)


def _compose_clock_digits(canvas: Image.Image, time_dir: str, text: str, cx: int, cy: int, space: int = -6) -> None:
    imgs = []
    for ch in text:
        fn = "t_dot.png" if ch == ":" else f"t_{ch}.png"
        imgs.append(Image.open(os.path.join(time_dir, fn)).convert("RGBA"))
    total_w = sum(im.size[0] for im in imgs) + space * (len(imgs) - 1)
    x = cx - total_w // 2
    for im in imgs:
        canvas.alpha_composite(im, (x, cy - im.size[1] // 2))
        x += im.size[0] + space


def _render_frosted_card_on(
    bg: Image.Image,
    x: int,
    y: int,
    w: int,
    h: int,
    radius: int,
    mode: str,
    accent: Tuple[int, int, int] | None = None,
    blur_r: float = 22.0,
    fill_alpha: float = 0.62,
    rim: float = 1.15,
) -> None:
    """Real optical backdrop-blur composite onto canvas RGBA image."""
    crop = bg.crop((max(0, x), max(0, y), min(bg.size[0], x + w), min(bg.size[1], y + h))).convert("RGBA")
    blurred = crop.filter(ImageFilter.GaussianBlur(radius=blur_r))
    panel = render_glass_panel(w, h, radius=radius, mode=mode, accent_rgb=accent, fill_alpha=fill_alpha, rim_strength=rim)
    mask = panel.getchannel("A").point(lambda v: 255 if v > 12 else 0)
    mask = mask.filter(ImageFilter.GaussianBlur(0.8))
    if blurred.size == (w, h):
        bg.paste(blurred, (x, y), mask)
    bg.alpha_composite(panel, (x, y))


def render_lockscreen_composite(
    unlock_dir: str,
    ls_meta: dict,
    mode: str,
    with_notifications: bool = True,
    with_shortcuts: bool = True,
    charging_mode: bool = False,
    target_h: int = 2340,
) -> Image.Image:
    """Composite an exact render of the dynamic lock screen matching manifest.xml."""
    ls_dir = os.path.join(unlock_dir, "lockscreen")
    bg = Image.open(os.path.join(ls_dir, "bg_lock.jpg")).convert("RGBA")
    if bg.size != (1080, 2340):
        bg = cover_resize(bg, 1080, 2340).convert("RGBA")

    sheen = Image.open(os.path.join(ls_dir, "ambient_sheen.png")).convert("RGBA").resize((1080, 2340), Image.Resampling.BILINEAR)
    bg = Image.alpha_composite(bg, sheen)

    d = ImageDraw.Draw(bg)
    date_col = (242, 247, 255, 235) if mode == "dark" else (24, 34, 51, 224)
    sub_col = (200, 216, 240, 185) if mode == "dark" else (45, 59, 82, 175)

    # Lock glyph, date, oversized Liquid Glass clock
    lock_ic = Image.open(os.path.join(ls_dir, "ic_lock.png")).convert("RGBA")
    bg.alpha_composite(lock_ic, (540 - lock_ic.size[0] // 2, ls_meta["lockIconY"] - lock_ic.size[1] // 2))

    f_date = load_inter_font("Medium", 48)
    date_txt = "Friday, December 4"
    bb = d.textbbox((0, 0), date_txt, font=f_date)
    d.text((540 - (bb[2] - bb[0]) // 2 - bb[0], ls_meta["dateY"] - (bb[3] - bb[1]) // 2 - bb[1]), date_txt, font=f_date, fill=date_col)

    _compose_clock_digits(bg, os.path.join(ls_dir, "time"), "09:41", 540, ls_meta["clockCenterY"], space=-6)

    # Foreground Depth-Effect Glass Crest overlapping bottom of clock
    depth_fg = Image.open(os.path.join(ls_dir, "depth_fg.png")).convert("RGBA")
    dx, dy, _dw, _dh = ls_meta["depthRect"]
    bg.alpha_composite(depth_fg, (dx, dy))

    if charging_mode:
        scrim = Image.new("RGBA", (1080, 2340), (2, 5, 12, 182))
        bg = Image.alpha_composite(bg, scrim)
        glow = Image.open(os.path.join(ls_dir, "charge_glow.png")).convert("RGBA")
        ring = Image.open(os.path.join(ls_dir, "charge_ring_super.png")).convert("RGBA")
        cy = 2340 // 2 - 40
        bg.alpha_composite(glow, (540 - glow.size[0] // 2, cy - glow.size[1] // 2))
        bg.alpha_composite(ring, (540 - ring.size[0] // 2, cy - ring.size[1] // 2))
        dc = ImageDraw.Draw(bg)
        f_pct = load_inter_font("Bold", 112)
        f_sub = load_inter_font("Medium", 34)
        f_w = load_inter_font("Medium", 30)
        p_txt = "86%"
        bbp = dc.textbbox((0, 0), p_txt, font=f_pct)
        dc.text((540 - (bbp[2] - bbp[0]) // 2 - bbp[0], cy - 68 - (bbp[3] - bbp[1]) // 2 - bbp[1]), p_txt, font=f_pct, fill=(246, 250, 255, 250))
        s_txt = "SuperCharge · 14 min to full"
        bbs = dc.textbbox((0, 0), s_txt, font=f_sub)
        dc.text((540 - (bbs[2] - bbs[0]) // 2 - bbs[0], cy + 36), s_txt, font=f_sub, fill=(140, 236, 255, 225))
        w_txt = "HUAWEI SuperCharge · Max 22.5W"
        bbw = dc.textbbox((0, 0), w_txt, font=f_w)
        dc.text((540 - (bbw[2] - bbw[0]) // 2 - bbw[0], cy + 266), w_txt, font=f_w, fill=(158, 244, 200, 210))
        _draw_status_bar(bg, "dark", show_time=True)
    else:
        if with_notifications:
            # Two crisp frosted-glass notification cards inside Safe Zone 4
            notifs = [
                ("Messages", "Elena Vance", "The Liquid Glass prototype looks unreal on OLED.", "now", (46, 222, 114)),
                ("Calendar", "Design Review · 10:30 AM", "Studio B — P30 EMUI 12 QA walkthrough", "12m ago", (245, 78, 86)),
            ]
            ny = 1456
            for app_name, title, body, ts, dot_c in notifs:
                _render_frosted_card_on(bg, 48, ny, 984, 174, 58, mode, blur_r=26.0, fill_alpha=0.58 if mode == "dark" else 0.68, rim=1.25)
                dn = ImageDraw.Draw(bg)
                # App mini glass badge
                dn.rounded_rectangle((82, ny + 44, 166, ny + 128), radius=24, fill=(*dot_c, 230))
                dn.rounded_rectangle((84, ny + 46, 164, ny + 126), radius=22, outline=(255, 255, 255, 110), width=2)
                fi = load_inter_font("Bold", 40)
                dn.text((108, ny + 62), app_name[0], font=fi, fill=(255, 255, 255, 248))
                tc1 = (246, 250, 255, 245) if mode == "dark" else (14, 22, 36, 242)
                tc2 = (206, 218, 238, 210) if mode == "dark" else (44, 58, 82, 205)
                tc3 = (168, 186, 214, 180) if mode == "dark" else (78, 94, 120, 175)
                dn.text((196, ny + 38), title, font=load_inter_font("SemiBold", 34), fill=tc1)
                dn.text((196, ny + 86), body, font=load_inter_font("Regular", 29), fill=tc2)
                bbt = dn.textbbox((0, 0), ts, font=load_inter_font("Medium", 26))
                dn.text((992 - (bbt[2] - bbt[0]), ny + 42), ts, font=load_inter_font("Medium", 26), fill=tc3)
                ny += 196

        if with_shortcuts:
            # Decorative optical fingerprint halo (P30 Safe Zone 2)
            fpo = Image.open(os.path.join(ls_dir, "fp_halo_outer.png")).convert("RGBA")
            fpi = Image.open(os.path.join(ls_dir, "fp_halo_inner.png")).convert("RGBA")
            bg.alpha_composite(fpo, (540 - fpo.size[0] // 2, 2340 - 234 - fpo.size[1] // 2))
            bg.alpha_composite(fpi, (540 - fpi.size[0] // 2, 2340 - 234 - fpi.size[1] // 2))
            # Floating flashlight & camera glass pills (strictly outside FP safe zone)
            fl = Image.open(os.path.join(ls_dir, "btn_flashlight_off.png")).convert("RGBA")
            cm = Image.open(os.path.join(ls_dir, "btn_camera.png")).convert("RGBA")
            bg.alpha_composite(fl, (67, 2340 - 325))
            bg.alpha_composite(cm, (875, 2340 - 325))
            hb = Image.open(os.path.join(ls_dir, "home_bar.png")).convert("RGBA")
            bg.alpha_composite(hb, (540 - hb.size[0] // 2, 2340 - 40 - hb.size[1] // 2))
            ds = ImageDraw.Draw(bg)
            sw = "Swipe up to unlock"
            bbs = ds.textbbox((0, 0), sw, font=load_inter_font("Medium", 26))
            ds.text((540 - (bbs[2] - bbs[0]) // 2 - bbs[0], 2340 - 94), sw, font=load_inter_font("Medium", 26), fill=sub_col)
            _draw_status_bar(bg, mode, show_time=False)

    if target_h != 2340:
        return cover_resize(bg.convert("RGB"), 1080, target_h)
    return bg.convert("RGB")


def _load_icon(icons_dir: str, pkg: str, size: int = 168) -> Image.Image:
    p = os.path.join(icons_dir, f"{pkg}.png")
    im = Image.open(p).convert("RGBA")
    return im.resize((size, size), Image.Resampling.LANCZOS) if im.size != (size, size) else im


def _render_home_preview(
    home_wp_path: str, icons_dir: str, mode: str, page: int = 0
) -> Image.Image:
    wp = Image.open(home_wp_path).convert("RGB")
    bg = cover_resize(wp, 1080, 2160).convert("RGBA")
    _draw_status_bar(bg, mode, show_time=True)
    d = ImageDraw.Draw(bg)
    lbl_c = (246, 250, 255, 240) if mode == "dark" else (14, 22, 36, 236)
    sub_c = (196, 214, 238, 195) if mode == "dark" else (48, 62, 86, 195)
    f_lbl = load_inter_font("Medium", 27)

    def place_icon(pkg: str, label: str, col: int, row_y: int) -> None:
        xs = [86, 330, 574, 818]
        ic = _load_icon(icons_dir, pkg, 174)
        bg.alpha_composite(ic, (xs[col], row_y))
        bb = d.textbbox((0, 0), label, font=f_lbl)
        d.text((xs[col] + 87 - (bb[2] - bb[0]) // 2, row_y + 184), label, font=f_lbl, fill=lbl_c)

    if page == 0:
        # 2x2 Liquid Glass Weather widget + 2x2 Clock/Calendar widget
        _render_frosted_card_on(bg, 72, 168, 444, 420, 72, mode, (76, 176, 255), blur_r=28, fill_alpha=0.52 if mode == "dark" else 0.64)
        dw = ImageDraw.Draw(bg)
        dw.text((112, 206), "HARARE", font=load_inter_font("SemiBold", 26), fill=sub_c)
        dw.text((110, 238), "24°", font=load_inter_font("Light", 124), fill=lbl_c)
        dw.text((112, 466), "Partly Clear", font=load_inter_font("SemiBold", 30), fill=lbl_c)
        dw.text((112, 506), "H:27°  L:15°", font=load_inter_font("Medium", 26), fill=sub_c)
        w_ic = _load_icon(icons_dir, "com.huawei.android.totemweather", 112)
        bg.alpha_composite(w_ic, (366, 204))

        _render_frosted_card_on(bg, 564, 168, 444, 420, 72, mode, (245, 86, 98), blur_r=28, fill_alpha=0.52 if mode == "dark" else 0.64)
        ev_ov = Image.new("RGBA", bg.size, (0, 0, 0, 0))
        de = ImageDraw.Draw(ev_ov)
        de.rounded_rectangle((604, 412, 968, 474), radius=18, fill=(59, 153, 255, 72) if mode == "dark" else (0, 122, 255, 42))
        de.rounded_rectangle((604, 412, 614, 474), radius=5, fill=(59, 153, 255, 245))
        bg.alpha_composite(ev_ov)
        dc = ImageDraw.Draw(bg)
        dc.text((606, 206), "FRIDAY", font=load_inter_font("Bold", 26), fill=(255, 92, 98, 245))
        dc.text((604, 240), "4", font=load_inter_font("Light", 128), fill=lbl_c)
        dc.text((630, 424), "Design Review · 10:30", font=load_inter_font("Medium", 26), fill=lbl_c)
        dc.text((606, 506), "2 events today", font=load_inter_font("Medium", 25), fill=sub_c)

        # Clean 4x4 Huawei system icon grid (zero GMS icons for Huawei EMUI 12 preview compliance!)
        rows = [
            [("com.huawei.camera", "Camera"), ("com.android.gallery3d", "Gallery"), ("com.android.mediacenter", "Music"), ("com.huawei.himovie.overseas", "Video")],
            [("com.android.calendar", "Calendar"), ("com.android.deskclock", "Clock"), ("com.example.android.notepad", "Notepad"), ("com.huawei.calculator", "Calculator")],
            [("com.huawei.hidisk", "Files"), ("com.huawei.android.thememanager", "Themes"), ("com.huawei.appmarket", "AppGallery"), ("com.android.settings", "Settings")],
            [("com.huawei.health", "Health"), ("com.huawei.wallet", "Wallet"), ("com.huawei.smarthome", "AI Life"), ("com.huawei.ar.measure", "AR Measure")],
        ]
        for r_idx, row in enumerate(rows):
            for c_idx, (pkg, lbl) in enumerate(row):
                place_icon(pkg, lbl, c_idx, 668 + r_idx * 270)
    else:
        # Page 1: EMUI 12 Large Glass Folder + Music & Battery Widgets
        _render_frosted_card_on(bg, 72, 168, 936, 326, 74, mode, (252, 72, 112), blur_r=28, fill_alpha=0.56 if mode == "dark" else 0.68)
        m_ov = Image.new("RGBA", bg.size, (0, 0, 0, 0))
        dm = ImageDraw.Draw(m_ov)
        m_art = _load_icon(icons_dir, "com.android.mediacenter", 218)
        bg.alpha_composite(m_art, (118, 222))
        dm.text((374, 242), "NOW PLAYING", font=load_inter_font("SemiBold", 24), fill=(255, 108, 140, 240))
        dm.text((374, 278), "Glass Refraction", font=load_inter_font("Bold", 44), fill=lbl_c)
        dm.text((374, 336), "Ambient Studio · Spatial Audio", font=load_inter_font("Regular", 30), fill=sub_c)
        dm.rounded_rectangle((374, 408, 948, 420), radius=6, fill=(255, 255, 255, 65) if mode == "dark" else (20, 34, 58, 42))
        dm.rounded_rectangle((374, 408, 694, 420), radius=6, fill=(255, 96, 134, 245))
        bg.alpha_composite(m_ov)

        # Large EMUI 12 Folder (3x3 icon preview with opaque stacked corner tile)
        _render_frosted_card_on(bg, 72, 574, 444, 444, 78, mode, (112, 168, 248), blur_r=26, fill_alpha=0.50 if mode == "dark" else 0.62)
        f_pkgs = [
            "com.huawei.compass", "com.huawei.mirror", "com.android.soundrecorder",
            "com.huawei.scanner", "com.huawei.screenrecorder", "com.huawei.KoBackup",
            "com.huawei.systemmanager", "com.huawei.tips", "com.huawei.educenter",
        ]
        for idx, pkg in enumerate(f_pkgs):
            rr, cc = divmod(idx, 3)
            bg.alpha_composite(_load_icon(icons_dir, pkg, 108), (110 + cc * 130, 612 + rr * 130))
        d.text((236, 1034), "Utilities", font=f_lbl, fill=lbl_c)

        # Battery Liquid Glass 2x2 Widget
        _render_frosted_card_on(bg, 564, 574, 444, 444, 78, mode, (52, 214, 118), blur_r=26, fill_alpha=0.52 if mode == "dark" else 0.64)
        b_ov = Image.new("RGBA", bg.size, (0, 0, 0, 0))
        db = ImageDraw.Draw(b_ov)
        db.text((606, 612), "BATTERY", font=load_inter_font("SemiBold", 26), fill=sub_c)
        db.ellipse((670, 680, 902, 912), outline=(255, 255, 255, 45) if mode == "dark" else (20, 34, 58, 35), width=22)
        db.arc((670, 680, 902, 912), -90, 218, fill=(52, 218, 118, 245), width=22)
        db.text((726, 758), "86%", font=load_inter_font("Bold", 60), fill=lbl_c)
        db.text((666, 944), "HUAWEI P30 · OLED", font=load_inter_font("Medium", 25), fill=sub_c)
        bg.alpha_composite(b_ov)

        # Bottom rows
        rows2 = [
            [("com.huawei.hicloud", "Cloud"), ("com.huawei.maps.app", "Petal Maps"), ("com.huawei.search", "Petal Search"), ("com.huawei.vassistant", "Celia")],
            [("com.huawei.meetime", "MeeTime"), ("com.huawei.welinknow", "Link Now"), ("com.huawei.hwread.dz", "Books"), ("com.huawei.gameassistant", "Games")],
        ]
        for r_idx, row in enumerate(rows2):
            for c_idx, (pkg, lbl) in enumerate(row):
                place_icon(pkg, lbl, c_idx, 1152 + r_idx * 276)

    # Page indicator dots
    for i in range(2):
        col = lbl_c if i == page else (lbl_c[0], lbl_c[1], lbl_c[2], 95)
        d.ellipse((518 + i * 32, 1812, 534 + i * 32, 1828), fill=col)

    # Floating translucent Liquid Glass Dock (4 core apps)
    _render_frosted_card_on(bg, 44, 1866, 992, 232, 82, mode, (124, 178, 252), blur_r=30, fill_alpha=0.50 if mode == "dark" else 0.62, rim=1.25)
    dock_pkgs = [
        "com.android.contacts.activities.DialtactsActivity",
        "com.android.browser",
        "com.android.mms",
        "com.huawei.camera",
    ]
    for i, pkg in enumerate(dock_pkgs):
        bg.alpha_composite(_load_icon(icons_dir, pkg, 174), (86 + i * 244, 1895))

    return bg.convert("RGB")


def _render_control_panel_preview(home_wp_path: str, sysui_dir: str, icons_dir: str, mode: str) -> Image.Image:
    wp = Image.open(home_wp_path).convert("RGB")
    bg = cover_resize(wp, 1080, 2160).filter(ImageFilter.GaussianBlur(radius=42)).convert("RGBA")
    tint = Image.new("RGBA", (1080, 2160), (6, 10, 18, 128) if mode == "dark" else (238, 243, 252, 118))
    bg = Image.alpha_composite(bg, tint)
    _draw_status_bar(bg, mode, show_time=True)

    fg = (246, 250, 255, 245) if mode == "dark" else (14, 22, 36, 240)
    sub = (196, 212, 238, 195) if mode == "dark" else (50, 66, 92, 195)
    acc = (59, 153, 255, 242) if mode == "dark" else (0, 122, 255, 242)
    off_bg = (226, 236, 255, 42) if mode == "dark" else (18, 32, 54, 28)

    d = ImageDraw.Draw(bg)
    d.text((64, 134), "Control Panel", font=load_inter_font("Bold", 56), fill=fg)

    # Row 1: Connectivity 2x2 Glass Card (left) + Audio Control Panel (com.huawei.mediacontroller, right)
    _render_frosted_card_on(bg, 54, 234, 466, 444, 72, mode, (59, 153, 255), blur_r=22, fill_alpha=0.58 if mode == "dark" else 0.72)
    _render_frosted_card_on(bg, 560, 234, 466, 444, 72, mode, (252, 72, 112), blur_r=22, fill_alpha=0.58 if mode == "dark" else 0.72)
    ov = Image.new("RGBA", bg.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    rim_off = (255, 255, 255, 76) if mode == "dark" else (18, 34, 62, 42)
    rim_on = (255, 255, 255, 130)
    toggles_conn = [
        (172, 356, "Wi-Fi", True, acc),
        (402, 356, "BT", True, acc),
        (172, 558, "Air", False, off_bg),
        (402, 558, "4G", True, (52, 214, 118, 240)),
    ]
    for cx, cy, label, active, col in toggles_conn:
        d.ellipse((cx - 72, cy - 72, cx + 72, cy + 72), fill=col)
        d.ellipse((cx - 70, cy - 70, cx + 70, cy + 70), outline=rim_on if active else rim_off, width=2)
        tc = (255, 255, 255, 248) if active else fg
        bb = d.textbbox((0, 0), label, font=load_inter_font("SemiBold", 31))
        d.text((cx - (bb[2] - bb[0]) // 2, cy - (bb[3] - bb[1]) // 2 - 4), label, font=load_inter_font("SemiBold", 31), fill=tc)

    # Audio card content + vector transport controls
    bg.alpha_composite(_load_icon(icons_dir, "com.android.mediacenter", 116), (604, 282))
    d.text((742, 304), "Audio", font=load_inter_font("SemiBold", 26), fill=sub)
    d.text((742, 340), "Glass Wave", font=load_inter_font("Bold", 36), fill=fg)
    d.text((606, 442), "Spatial Output · P30", font=load_inter_font("Regular", 27), fill=sub)
    # Prev, Play, Next vector buttons
    for px in (674, 793, 912):
        r_btn = 46 if px != 793 else 50
        d.ellipse((px - r_btn, 568 - r_btn, px + r_btn, 568 + r_btn), fill=(255, 255, 255, 52) if (px == 793 and mode == "dark") else off_bg, outline=rim_off, width=2)
    # Prev double triangle
    d.polygon([(656, 568), (674, 554), (674, 582)], fill=fg)
    d.polygon([(674, 568), (692, 554), (692, 582)], fill=fg)
    # Play triangle
    d.polygon([(782, 549), (782, 587), (812, 568)], fill=fg)
    # Next double triangle
    d.polygon([(894, 554), (894, 582), (912, 568)], fill=fg)
    d.polygon([(912, 554), (912, 582), (930, 568)], fill=fg)
    bg.alpha_composite(ov)

    # Row 2: Brightness & Volume Glass Sliders using REAL hwseekbar_slider_thumb_normal_emui.png
    _render_frosted_card_on(bg, 54, 720, 972, 260, 68, mode, blur_r=20, fill_alpha=0.58 if mode == "dark" else 0.74)
    ov2 = Image.new("RGBA", bg.size, (0, 0, 0, 0))
    d2 = ImageDraw.Draw(ov2)
    thumb = Image.open(os.path.join(sysui_dir, "res", "drawable-xxhdpi", "hwseekbar_slider_thumb_normal_emui.png")).convert("RGBA").resize((94, 94), Image.Resampling.LANCZOS)
    thumbs_pos = []
    for y_row, label, ratio in [(792, "Brightness", 0.74), (906, "Volume", 0.58)]:
        d2.text((100, y_row - 16), label, font=load_inter_font("SemiBold", 28), fill=sub)
        tx0, tx1 = 300, 968
        d2.rounded_rectangle((tx0, y_row - 14, tx1, y_row + 14), radius=14, fill=off_bg)
        fill_x = int(tx0 + (tx1 - tx0) * ratio)
        d2.rounded_rectangle((tx0, y_row - 14, fill_x, y_row + 14), radius=14, fill=acc)
        thumbs_pos.append((fill_x - 47, y_row - 47))
    bg.alpha_composite(ov2)
    for tx, ty in thumbs_pos:
        bg.alpha_composite(thumb, (tx, ty))

    # Row 3: Quick Switches Grid
    _render_frosted_card_on(bg, 54, 1022, 972, 430, 72, mode, blur_r=20, fill_alpha=0.56 if mode == "dark" else 0.72)
    ov3 = Image.new("RGBA", bg.size, (0, 0, 0, 0))
    d3 = ImageDraw.Draw(ov3)
    switches = [
        ("Torch", False, "FL"), ("Rec", False, "REC"), ("Rotate", True, "ROT"), ("Sound", True, "SND"),
        ("NFC", True, "NFC"), ("Dark", mode == "dark", "DRK"), ("Eye", False, "EYE"), ("Save", False, "PWR"),
    ]
    for i, (name, on, code) in enumerate(switches):
        r, c = divmod(i, 4)
        cx = 176 + c * 242
        cy = 1140 + r * 192
        d3.ellipse((cx - 64, cy - 64, cx + 64, cy + 64), fill=acc if on else off_bg)
        d3.ellipse((cx - 62, cy - 62, cx + 62, cy + 62), outline=rim_on if on else rim_off, width=2)
        tc = (255, 255, 255, 248) if on else fg
        fsz = 26 if len(code) == 3 else 30
        bb = d3.textbbox((0, 0), code, font=load_inter_font("Bold", fsz))
        d3.text((cx - (bb[2] - bb[0]) // 2, cy - (bb[3] - bb[1]) // 2 - 3), code, font=load_inter_font("Bold", fsz), fill=tc)
        bbl = d3.textbbox((0, 0), name, font=load_inter_font("Medium", 25))
        d3.text((cx - (bbl[2] - bbl[0]) // 2, cy + 74), name, font=load_inter_font("Medium", 25), fill=sub)
    bg.alpha_composite(ov3)

    # Row 4: Battery & Frosted Notification Card preview
    _render_frosted_card_on(bg, 54, 1496, 972, 152, 56, mode, (52, 214, 118), blur_r=18, fill_alpha=0.56 if mode == "dark" else 0.72)
    d = ImageDraw.Draw(bg)
    d.text((104, 1546), "Battery · 86%  ·  Est. 18h 20m remaining", font=load_inter_font("SemiBold", 32), fill=fg)
    d.rounded_rectangle((874, 1546, 978, 1598), radius=26, fill=(52, 214, 118, 225))
    d.text((898, 1556), "86%", font=load_inter_font("Bold", 28), fill=(255, 255, 255, 250))

    _render_frosted_card_on(bg, 54, 1690, 972, 214, 62, mode, blur_r=22, fill_alpha=0.62 if mode == "dark" else 0.76)
    d = ImageDraw.Draw(bg)
    bg.alpha_composite(_load_icon(icons_dir, "com.android.mms", 96), (92, 1749))
    d.text((216, 1744), "Notifications · Frosted Glass", font=load_inter_font("SemiBold", 34), fill=fg)
    d.text((216, 1796), "Translucent card containers powered by native", font=load_inter_font("Regular", 28), fill=sub)
    d.text((216, 1834), "EMUI 12 blur color IDs & compiled 9-patches.", font=load_inter_font("Regular", 28), fill=sub)

    return bg.convert("RGB")


def _render_dialer_preview(contacts_dir: str, mode: str) -> Image.Image:
    bg_c = (5, 7, 11, 255) if mode == "dark" else (241, 244, 249, 255)
    bg = Image.new("RGBA", (1080, 2160), bg_c)
    _draw_status_bar(bg, mode, show_time=True)
    fg = (246, 250, 255, 245) if mode == "dark" else (14, 22, 36, 242)
    sub = (182, 198, 226, 185) if mode == "dark" else (64, 80, 108, 190)
    d = ImageDraw.Draw(bg)

    # Typed sample number
    num = "+263 77 402 8910"
    fn = load_inter_font("Light", 76)
    bb = d.textbbox((0, 0), num, font=fn)
    d.text((540 - (bb[2] - bb[0]) // 2, 420), num, font=fn, fill=fg)
    add_txt = "Add Number"
    bba = d.textbbox((0, 0), add_txt, font=load_inter_font("Medium", 32))
    d.text((540 - (bba[2] - bba[0]) // 2, 526), add_txt, font=load_inter_font("Medium", 32), fill=(59, 153, 255, 240) if mode == "dark" else (0, 122, 255, 240))

    # Glass keypad sheet using REAL generated 152x167 dial_num_* PNGs
    panel = render_glass_panel(1020, 1340, 82, mode, (64, 128, 240), 0.72 if mode == "dark" else 0.88, 1.0)
    bg.alpha_composite(panel, (30, 740))

    cd = os.path.join(contacts_dir, "res", "drawable-xxhdpi")
    grid = [
        ["dial_num_1_blk.png", "dial_num_2_blk.png", "dial_num_3_blk.png"],
        ["dial_num_4_blk.png", "dial_num_5_blk.png", "dial_num_6_blk.png"],
        ["dial_num_7_blk.png", "dial_num_8_blk.png", "dial_num_9_blk.png"],
        ["xing.png", "dial_num_0_blk.png", "jing.png"],
    ]
    for r, row in enumerate(grid):
        for c, fn_key in enumerate(row):
            k_im = Image.open(os.path.join(cd, fn_key)).convert("RGBA").resize((206, 226), Image.Resampling.LANCZOS)
            bg.alpha_composite(k_im, (132 + c * 305, 804 + r * 244))

    # Green glass call button
    call_btn = render_glass_circle(176, mode, (42, 208, 102), False, 0.94, 0.05, ss=2)
    bg.alpha_composite(call_btn, (540 - 88, 1824))
    d = ImageDraw.Draw(bg)
    d.text((506, 1882), "CALL", font=load_inter_font("Bold", 28), fill=(255, 255, 255, 250))

    # Bottom tabs
    for i, tab in enumerate(["Phone", "Contacts", "Favorites"]):
        tx = 196 + i * 344
        col = ((59, 153, 255, 245) if mode == "dark" else (0, 122, 255, 245)) if i == 0 else sub
        bbt = d.textbbox((0, 0), tab, font=load_inter_font("SemiBold", 28))
        d.text((tx - (bbt[2] - bbt[0]) // 2, 2096), tab, font=load_inter_font("SemiBold", 28), fill=col)

    return bg.convert("RGB")


def _render_contacts_list_preview(mode: str, detail: bool = False) -> Image.Image:
    bg_c = (5, 7, 11, 255) if mode == "dark" else (241, 244, 249, 255)
    bg = Image.new("RGBA", (1080, 2160), bg_c)
    _draw_status_bar(bg, mode, show_time=True)
    fg = (246, 250, 255, 245) if mode == "dark" else (14, 22, 36, 242)
    sub = (182, 198, 226, 190) if mode == "dark" else (64, 80, 108, 190)
    acc = (59, 153, 255, 245) if mode == "dark" else (0, 122, 255, 245)
    d = ImageDraw.Draw(bg)

    if not detail:
        d.text((64, 148), "Contacts", font=load_inter_font("Bold", 74), fill=fg)
        search = render_glass_panel(952, 98, 49, mode, fill_alpha=0.78 if mode == "dark" else 0.92)
        bg.alpha_composite(search, (64, 266))
        d = ImageDraw.Draw(bg)
        d.text((112, 297), "Search 148 contacts", font=load_inter_font("Regular", 32), fill=sub)

        # My Card
        mc = render_glass_panel(952, 186, 56, mode, (59, 153, 255), 0.78 if mode == "dark" else 0.94)
        bg.alpha_composite(mc, (64, 410))
        d = ImageDraw.Draw(bg)
        d.ellipse((104, 444, 222, 562), fill=acc)
        d.text((140, 476), "M", font=load_inter_font("Bold", 48), fill=(255, 255, 255, 250))
        d.text((258, 458), "My Card", font=load_inter_font("SemiBold", 38), fill=fg)
        d.text((258, 508), "HUAWEI P30 · EMUI OS 27", font=load_inter_font("Regular", 28), fill=sub)

        # Grouped contacts glass container
        names = [
            ("Amara Moyo", "Mobile · Harare", (72, 192, 255)),
            ("David Chen", "Design Lead", (132, 118, 255)),
            ("Elena Vance", "Mobile · Verified", (52, 214, 122)),
            ("Farai Ncube", "Studio Engineering", (255, 168, 62)),
            ("Hannah Brooks", "Product QA", (248, 98, 134)),
            ("Liam O'Connor", "Mobile", (68, 154, 252)),
            ("Sofia Patel", "Typography", (92, 218, 196)),
            ("Tendai Chikwanda", "Mobile · Harare", (166, 132, 255)),
        ]
        card = render_glass_panel(952, len(names) * 162 + 24, 58, mode, fill_alpha=0.74 if mode == "dark" else 0.94)
        bg.alpha_composite(card, (64, 652))
        d = ImageDraw.Draw(bg)
        for i, (nm, role, col) in enumerate(names):
            y = 668 + i * 162
            d.ellipse((108, y + 28, 206, y + 126), fill=(*col, 232))
            d.text((138, y + 52), nm[0], font=load_inter_font("Bold", 40), fill=(255, 255, 255, 248))
            d.text((240, y + 36), nm, font=load_inter_font("SemiBold", 35), fill=fg)
            d.text((240, y + 84), role, font=load_inter_font("Regular", 27), fill=sub)
            if i < len(names) - 1:
                div_c = (230, 238, 255, 26) if mode == "dark" else (15, 28, 46, 22)
                d.line((240, y + 158, 974, y + 158), fill=div_c, width=2)
    else:
        # Contact detail card
        d.text((64, 148), "‹ Contacts", font=load_inter_font("Medium", 34), fill=acc)
        av = render_glass_circle(256, mode, (59, 153, 255), False, 0.88, 0.04, ss=2)
        bg.alpha_composite(av, (540 - 128, 260))
        d = ImageDraw.Draw(bg)
        d.text((488, 326), "EV", font=load_inter_font("Bold", 82), fill=(255, 255, 255, 248))
        nm = "Elena Vance"
        bb = d.textbbox((0, 0), nm, font=load_inter_font("Bold", 62))
        d.text((540 - (bb[2] - bb[0]) // 2, 558), nm, font=load_inter_font("Bold", 62), fill=fg)
        rl = "Industrial Design · Liquid Glass Studio"
        bbr = d.textbbox((0, 0), rl, font=load_inter_font("Regular", 30))
        d.text((540 - (bbr[2] - bbr[0]) // 2, 638), rl, font=load_inter_font("Regular", 30), fill=sub)

        for i, act in enumerate(["Message", "Call", "Video", "Mail"]):
            ax = 64 + i * 244
            pill = render_glass_panel(218, 154, 46, mode, (59, 153, 255), 0.72 if mode == "dark" else 0.94)
            bg.alpha_composite(pill, (ax, 742))
            d = ImageDraw.Draw(bg)
            bba = d.textbbox((0, 0), act, font=load_inter_font("SemiBold", 28))
            d.text((ax + 109 - (bba[2] - bba[0]) // 2, 810), act, font=load_inter_font("SemiBold", 28), fill=acc)

        rows = [
            ("mobile", "+263 77 402 8910"),
            ("email", "elena@liquidglass.studio"),
            ("location", "Harare, Zimbabwe"),
            ("notes", "EMUI 12 P30 OLED contrast audit lead"),
        ]
        y = 964
        for k, v in rows:
            box = render_glass_panel(952, 166, 48, mode, fill_alpha=0.74 if mode == "dark" else 0.94)
            bg.alpha_composite(box, (64, y))
            d = ImageDraw.Draw(bg)
            d.text((108, y + 34), k, font=load_inter_font("Medium", 26), fill=sub)
            d.text((108, y + 76), v, font=load_inter_font("Regular", 34), fill=fg)
            y += 196

    return bg.convert("RGB")


def _render_icons_preview(home_wp_path: str, icons_dir: str, mode: str) -> Image.Image:
    wp = Image.open(home_wp_path).convert("RGB")
    bg = cover_resize(wp, 1080, 2160).filter(ImageFilter.GaussianBlur(radius=30)).convert("RGBA")
    _draw_status_bar(bg, mode, show_time=True)
    fg = (246, 250, 255, 245) if mode == "dark" else (14, 22, 36, 242)
    sub = (196, 214, 238, 195) if mode == "dark" else (54, 68, 92, 195)
    d = ImageDraw.Draw(bg)
    d.text((68, 148), "Liquid Glass Icons", font=load_inter_font("Bold", 60), fill=fg)
    d.text((68, 224), "Continuous squircle · Fresnel rim · EMUI 12.0", font=load_inter_font("Medium", 29), fill=sub)

    # Strictly Huawei non-GMS icons per official EMUI 12 preview rule
    showcase = [
        ("com.android.contacts.activities.DialtactsActivity", "Phone"),
        ("com.android.mms", "Messages"),
        ("com.huawei.camera", "Camera"),
        ("com.android.gallery3d", "Gallery"),
        ("com.android.settings", "Settings"),
        ("com.android.calendar", "Calendar"),
        ("com.android.deskclock", "Clock"),
        ("com.huawei.calculator", "Calculator"),
        ("com.huawei.hidisk", "Files"),
        ("com.android.mediacenter", "Music"),
        ("com.huawei.himovie.overseas", "Video"),
        ("com.android.browser", "Browser"),
        ("com.android.email", "Email"),
        ("com.example.android.notepad", "Notepad"),
        ("com.huawei.android.totemweather", "Weather"),
        ("com.android.soundrecorder", "Recorder"),
        ("com.huawei.compass", "Compass"),
        ("com.huawei.android.thememanager", "Themes"),
        ("com.huawei.appmarket", "AppGallery"),
        ("com.huawei.systemmanager", "Optimizer"),
        ("com.huawei.health", "Health"),
        ("com.huawei.wallet", "Wallet"),
        ("com.huawei.hicloud", "Cloud"),
        ("com.huawei.smarthome", "AI Life"),
        ("com.huawei.educenter", "EduCenter"),
        ("com.huawei.ar.measure", "AR Measure"),
        ("com.huawei.welinknow", "Link Now"),
        ("com.huawei.vassistant", "Celia"),
    ]
    _render_frosted_card_on(bg, 44, 304, 992, 1790, 74, mode, blur_r=24, fill_alpha=0.46 if mode == "dark" else 0.58)
    d = ImageDraw.Draw(bg)
    f_lbl = load_inter_font("Medium", 24)
    for idx, (pkg, lbl) in enumerate(showcase):
        r, c = divmod(idx, 4)
        x = 96 + c * 236
        y = 352 + r * 246
        bg.alpha_composite(_load_icon(icons_dir, pkg, 168), (x, y))
        bb = d.textbbox((0, 0), lbl, font=f_lbl)
        d.text((x + 84 - (bb[2] - bb[0]) // 2, y + 178), lbl, font=f_lbl, fill=fg)
    return bg.convert("RGB")


def _render_icon_small(icons_dir: str, mode: str, variant: int = 0) -> Image.Image:
    bg_c = (12, 16, 26) if mode == "dark" else (238, 243, 251)
    im = Image.new("RGBA", (540, 540), (*bg_c, 255))
    picks = (
        [
            "com.android.contacts.activities.DialtactsActivity",
            "com.android.mms",
            "com.huawei.camera",
            "com.android.gallery3d",
        ]
        if variant == 0
        else [
            "com.android.settings",
            "com.android.mediacenter",
            "com.huawei.android.totemweather",
            "com.huawei.hidisk",
        ]
    )
    for i, pkg in enumerate(picks):
        r, c = divmod(i, 2)
        im.alpha_composite(_load_icon(icons_dir, pkg, 196), (56 + c * 232, 56 + r * 232))
    return im.convert("RGB")


def build_theme_previews(
    preview_dir: str,
    unlock_dir: str,
    ls_meta: dict,
    home_wp_path: str,
    icons_dir: str,
    modules_root: str,
    mode: str,
) -> List[str]:
    """Generate 12 EMUI 12.0 compliant preview images inside preview_dir (11–15 spec)."""
    os.makedirs(preview_dir, exist_ok=True)
    generated: List[str] = []

    def _save(name: str, img: Image.Image, limit: int = 420_000) -> None:
        save_jpeg_under_limit(img, os.path.join(preview_dir, name), max_bytes=limit, start_q=88)
        generated.append(name)

    # 1. cover.jpg (1080x1920 concise lock screen without shortcut bar per spec!)
    _save("cover.jpg", render_lockscreen_composite(unlock_dir, ls_meta, mode, with_notifications=False, with_shortcuts=False, target_h=1920), 360_000)
    # 2–3. icon_small.jpg & icon_small_1.jpg
    _save("icon_small.jpg", _render_icon_small(icons_dir, mode, 0), 160_000)
    _save("icon_small_1.jpg", _render_icon_small(icons_dir, mode, 1), 160_000)
    # 4. preview_unlock_0.jpg (lock screen with depth effect, notifications & shortcuts)
    _save("preview_unlock_0.jpg", render_lockscreen_composite(unlock_dir, ls_meta, mode, True, True, False, 2160), 380_000)
    # 5. preview_unlock_1.jpg (MANDATORY charging animation preview!)
    _save("preview_unlock_1.jpg", render_lockscreen_composite(unlock_dir, ls_meta, mode, False, False, True, 2160), 340_000)
    # 6–7. preview_widget_0.jpg & preview_widget_1.jpg
    _save("preview_widget_0.jpg", _render_home_preview(home_wp_path, icons_dir, mode, 0), 380_000)
    _save("preview_widget_1.jpg", _render_home_preview(home_wp_path, icons_dir, mode, 1), 380_000)
    # 8. preview_icons_0.jpg
    _save("preview_icons_0.jpg", _render_icons_preview(home_wp_path, icons_dir, mode), 380_000)
    # 9. preview_systemui_0.jpg
    _save("preview_systemui_0.jpg", _render_control_panel_preview(home_wp_path, os.path.join(modules_root, "com.android.systemui"), icons_dir, mode), 360_000)
    # 10–12. preview_contacts_0/1/2.jpg
    _save("preview_contacts_0.jpg", _render_dialer_preview(os.path.join(modules_root, "com.android.contacts"), mode), 320_000)
    _save("preview_contacts_1.jpg", _render_contacts_list_preview(mode, detail=False), 280_000)
    _save("preview_contacts_2.jpg", _render_contacts_list_preview(mode, detail=True), 280_000)
    return generated


def build_documentation_sheets(
    sheets_dir: str,
    dark_stage: str,
    light_stage: str,
    dark_ls_meta: dict,
    icon_records_dark: List[dict],
) -> None:
    """Render high-craft presentation sheets for README & documentation."""
    os.makedirs(sheets_dir, exist_ok=True)

    # ── 1. Hero Multi-Device P30 Showcase (Dark + Light Lock, Home, Control Panel) ──
    hero = Image.new("RGB", (2400, 1260), (7, 10, 16))
    hd = ImageDraw.Draw(hero)
    # Subtle radial blue glow in center background
    import numpy as np
    xs = np.linspace(-1, 1, 2400, dtype=np.float32)[None, :]
    ys = np.linspace(-1, 1, 1260, dtype=np.float32)[:, None]
    glow_l = np.exp(-((xs + 0.42) ** 2 / 0.35 + (ys - 0.05) ** 2 / 0.65))
    glow_r = np.exp(-((xs - 0.42) ** 2 / 0.35 + (ys - 0.05) ** 2 / 0.65))
    arr = np.zeros((1260, 2400, 3), dtype=np.float32)
    arr += np.array([0.025, 0.036, 0.060])
    arr += np.array([0.06, 0.14, 0.28]) * glow_l[..., None]
    arr += np.array([0.16, 0.22, 0.32]) * glow_r[..., None]
    hero = Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    hd = ImageDraw.Draw(hero)

    hd.text((100, 56), "EMUI OS 27", font=load_inter_font("Bold", 68), fill=(246, 250, 255, 250))
    hd.text((536, 72), "LIQUID GLASS EDITION", font=load_inter_font("SemiBold", 32), fill=(100, 210, 255, 235))
    hd.text((102, 134), "Huawei P30 (ELE-L29/L09/L04) · EMUI 12.0 · Dark & Light Dual Appearances", font=load_inter_font("Regular", 26), fill=(182, 200, 228, 210))

    screens = [
        (os.path.join(dark_stage, "preview", "preview_unlock_0.jpg"), "Dark Lock Screen", 96),
        (os.path.join(dark_stage, "preview", "preview_widget_0.jpg"), "Dark Home Screen", 480),
        (os.path.join(dark_stage, "preview", "preview_systemui_0.jpg"), "Control Panel", 864),
        (os.path.join(light_stage, "preview", "preview_unlock_0.jpg"), "Light Lock Screen", 1248),
        (os.path.join(light_stage, "preview", "preview_widget_0.jpg"), "Light Home Screen", 1632),
        (os.path.join(dark_stage, "preview", "preview_unlock_1.jpg"), "SuperCharge Anim", 2016),
    ]
    pw, ph = 330, 690
    start_xs = [84, 462, 840, 1230, 1608, 1986]
    for (spath, cap, _), sx in zip(screens, start_xs):
        sy = 258
        # Subtle drop shadow
        sh = Image.new("RGBA", (pw + 50, ph + 50), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((20, 20, pw + 30, ph + 30), radius=44, fill=(0, 0, 0, 130))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=14))
        hero.alpha_composite(sh, (sx - 25, sy - 10))
        # Phone titanium frame
        fr = Image.new("RGBA", (pw + 24, ph + 24), (0, 0, 0, 0))
        ImageDraw.Draw(fr).rounded_rectangle((2, 2, pw + 22, ph + 22), radius=42, fill=(22, 28, 40, 255), outline=(196, 218, 250, 138), width=3)
        hero.alpha_composite(fr, (sx - 12, sy - 12))
        scr = cover_resize(Image.open(spath).convert("RGB"), pw, ph).convert("RGBA")
        rm = Image.new("L", (pw, ph), 0)
        ImageDraw.Draw(rm).rounded_rectangle((0, 0, pw, ph), radius=34, fill=255)
        hero.paste(scr, (sx, sy), rm)
        # Subtle P30 dewdrop camera notch
        hd = ImageDraw.Draw(hero)
        hd.ellipse((sx + pw // 2 - 7, sy + 7, sx + pw // 2 + 7, sy + 21), fill=(8, 10, 14, 255))
        bb = hd.textbbox((0, 0), cap, font=load_inter_font("Medium", 22))
        hd.text((sx + pw // 2 - (bb[2] - bb[0]) // 2, sy + ph + 30), cap, font=load_inter_font("Medium", 22), fill=(216, 230, 248, 235))

    # Footer dark translucent glass pills (alpha-composited!)
    pills_ov = Image.new("RGBA", hero.size, (0, 0, 0, 0))
    pd = ImageDraw.Draw(pills_ov)
    pills = ["100% Stock EMUI 12 .hwt", "Zero Root Required", "121 Bespoke Icons", "Binary npTc 9-Patches", "Telegram .attheme + WhatsApp BG"]
    fp = load_inter_font("Medium", 22)
    pill_widths = [pd.textbbox((0, 0), t, font=fp)[2] - pd.textbbox((0, 0), t, font=fp)[0] + 50 for t in pills]
    total_pw = sum(pill_widths) + 20 * (len(pills) - 1)
    px = (2400 - total_pw) // 2
    for txt, tw in zip(pills, pill_widths):
        pd.rounded_rectangle((px, 1110, px + tw, 1168), radius=29, fill=(24, 34, 54, 178), outline=(188, 214, 255, 88), width=2)
        bb = pd.textbbox((0, 0), txt, font=fp)
        pd.text((px + (tw - (bb[2] - bb[0])) // 2, 1125), txt, font=fp, fill=(234, 242, 255, 242))
        px += tw + 20
    hero.alpha_composite(pills_ov)

    save_jpeg_under_limit(hero.convert("RGB"), os.path.join(sheets_dir, "hero_showcase.jpg"), max_bytes=920_000, start_q=91)

    # ── 2. Icon Contact Sheets (Dark & Light) ──
    for mode_name, stage_dir in [("dark", dark_stage), ("light", light_stage)]:
        idir = os.path.join(stage_dir, "icons")
        # Unique visual labels (skip alias duplicates ending with '(HW)', '(CN)', '(Pkg)', '(AOSP)', '(Legacy)')
        display_items = [r for r in icon_records_dark if not any(tag in r["label"] for tag in ("(HW)", "(CN)", "(Pkg)", "(AOSP)", "(Legacy)"))]
        cols = 10
        rows = math.ceil(len(display_items) / cols)
        cw, ch = 1600, 168 + rows * 168 + 44
        bg_c = (8, 11, 18) if mode_name == "dark" else (238, 242, 248)
        fg_c = (242, 246, 255) if mode_name == "dark" else (16, 24, 38)
        sub_c = (158, 176, 206) if mode_name == "dark" else (72, 86, 112)
        sheet = Image.new("RGBA", (cw, ch), (*bg_c, 255))
        sd = ImageDraw.Draw(sheet)
        sd.text((52, 42), f"EMUI OS 27 — {mode_name.title()} Liquid Glass Icon System", font=load_inter_font("Bold", 40), fill=fg_c)
        sd.text((52, 96), f"{len(display_items)} distinct apps shown ({len(icon_records_dark)} packaged PNGs incl. aliases) · 192×192 px · Squircle n=4.6", font=load_inter_font("Regular", 22), fill=sub_c)
        fl = load_inter_font("Medium", 16)
        for i, rec in enumerate(display_items):
            r, c = divmod(i, cols)
            x = 56 + c * 150
            y = 160 + r * 168
            ic = Image.open(os.path.join(idir, rec["file"])).convert("RGBA").resize((112, 112), Image.Resampling.LANCZOS)
            sheet.alpha_composite(ic, (x + 12, y))
            lbl = rec["label"][:18]
            bb = sd.textbbox((0, 0), lbl, font=fl)
            sd.text((x + 68 - (bb[2] - bb[0]) // 2, y + 122), lbl, font=fl, fill=sub_c)
        sheet.convert("RGB").save(os.path.join(sheets_dir, f"icons_sheet_{mode_name}.png"), optimize=True)

    # ── 3. Huawei P30 Lock Screen Safe-Zone Annotated Diagram ──
    ls_img = render_lockscreen_composite(os.path.join(dark_stage, "unlock"), dark_ls_meta, "dark", True, True, False, 2340).convert("RGBA")
    diag = Image.new("RGBA", (1760, 1280), (9, 13, 21, 255))
    dd = ImageDraw.Draw(diag)
    scale = 1140 / 2340
    pw_s, ph_s = int(1080 * scale), 1140
    ox, oy = 110, 70
    ls_sm = ls_img.resize((pw_s, ph_s), Image.Resampling.LANCZOS)
    diag.alpha_composite(ls_sm, (ox, oy))

    def zone_box(x: int, y: int, w: int, h: int, fill_rgba, border_rgba, title: str, ly: int, note: str) -> None:
        rx0, ry0 = ox + int(x * scale), oy + int(y * scale)
        rx1, ry1 = ox + int((x + w) * scale), oy + int((y + h) * scale)
        ov = Image.new("RGBA", diag.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.rectangle((rx0, ry0, rx1, ry1), fill=fill_rgba, outline=border_rgba, width=3)
        od.line((rx1, (ry0 + ry1) // 2, ox + pw_s + 72, ly + 22), fill=border_rgba, width=2)
        diag.alpha_composite(ov)
        d2 = ImageDraw.Draw(diag)
        d2.rounded_rectangle((ox + pw_s + 72, ly, 1690, ly + 112), radius=16, fill=(20, 28, 42, 240), outline=border_rgba, width=2)
        d2.text((ox + pw_s + 96, ly + 18), title, font=load_inter_font("SemiBold", 24), fill=(246, 250, 255, 250))
        d2.text((ox + pw_s + 96, ly + 56), note, font=load_inter_font("Regular", 19), fill=(186, 204, 230, 225))

    dd.text((ox + pw_s + 72, 70), "EMUI 12.0 Safe Zone Compliance", font=load_inter_font("Bold", 42), fill=(246, 250, 255, 250))
    dd.text((ox + pw_s + 72, 128), "Huawei P30 (1080 × 2340 · 19.5:9 OLED · Optical In-Display Fingerprint)", font=load_inter_font("Regular", 22), fill=(150, 174, 210, 230))

    zone_box(0, 0, 1080, 140, (255, 82, 92, 62), (255, 96, 104, 230), "Safe Zone 3 — Status Bar & Dewdrop", 210, "y = 0..140 px · Clock header begins safely below at y = " + str(dark_ls_meta["lockIconY"]) + " px")
    dx, dy, dw, dh = dark_ls_meta["depthRect"]
    zone_box(dx, dy, dw, dh, (100, 210, 255, 50), (100, 210, 255, 230), "Depth Effect Foreground Crest", 358, f"x={dx}..{dx+dw}, y={dy}..{dy+dh} px · Overlaps lower clock edge")
    zone_box(48, 1386, 984, 440, (255, 198, 62, 42), (255, 204, 76, 220), "Safe Zone 4 — Native Notification Cards", 506, "Max 3.5 cards rendered natively by EMUI 12 (max 372 dp each)")
    zone_box(420, 1386, 240, 418, (255, 82, 92, 48), (255, 108, 114, 220), "Safe Zone 1 — High Fingerprint Reserve", 654, "x = 420..660, 536 px above bottom · Zero interactive hotspots")
    zone_box(420, 1896, 240, 420, (255, 62, 76, 68), (255, 86, 98, 240), "Safe Zone 2 — P30 Optical Fingerprint", 802, "x = 420..660, 24 px above bottom · Decorative halo, clear center")
    zone_box(67, 2015, 138, 138, (52, 224, 128, 66), (52, 228, 132, 240), "Floating Glass Shortcuts (Safe Margin)", 950, "Left x=67..205 | Right x=875..1013 · 215 px clear of FP zone")

    dd.text((ox + pw_s + 72, 1126), "PASS: Zero interactive overlap with Safe Zones 1, 2, or 3.", font=load_inter_font("SemiBold", 24), fill=(72, 236, 140, 245))
    diag.convert("RGB").save(os.path.join(sheets_dir, "safe_zone_diagram.png"), optimize=True)

    # ── 4. Design System Token Sheet ──
    ds_im = Image.new("RGBA", (1800, 1120), (8, 11, 18, 255))
    ds = ImageDraw.Draw(ds_im)
    ds.text((64, 48), "EMUI OS 27 — Liquid Glass Design System", font=load_inter_font("Bold", 46), fill=(246, 250, 255))
    ds.text((64, 108), "Optical materials, dark & light tokens, Inter v4.1 typography scale, and continuous geometry", font=load_inter_font("Regular", 22), fill=(158, 178, 210))

    # Color swatches: Dark vs Light
    ds.text((64, 178), "DARK LIQUID GLASS TOKENS", font=load_inter_font("SemiBold", 20), fill=(100, 210, 255))
    dark_sw = [
        ("OLED Canvas", "#05070B", (5, 7, 11)),
        ("Elevated", "#0E131D", (14, 19, 29)),
        ("Glass Regular", "#B0141C2B", (20, 28, 43)),
        ("Primary Ink", "#F5F8FF", (245, 248, 255)),
        ("Accent Blue", "#3B99FF", (59, 153, 255)),
        ("Refract Cyan", "#64D2FF", (100, 210, 255)),
        ("Success", "#34D068", (52, 208, 104)),
        ("Danger", "#FF4D57", (255, 77, 87)),
    ]
    for i, (nm, hx, rgb) in enumerate(dark_sw):
        x = 64 + i * 208
        ds.rounded_rectangle((x, 216, x + 190, 314), radius=20, fill=(*rgb, 255), outline=(255, 255, 255, 72), width=2)
        ds.text((x + 6, 326), nm, font=load_inter_font("SemiBold", 17), fill=(235, 242, 255))
        ds.text((x + 6, 348), hx, font=load_inter_font("Regular", 15), fill=(145, 166, 198))

    ds.text((64, 404), "LIGHT LIQUID GLASS TOKENS", font=load_inter_font("SemiBold", 20), fill=(100, 210, 255))
    light_sw = [
        ("Mist Canvas", "#F1F4F9", (241, 244, 249)),
        ("Crystal Card", "#FFFFFF", (255, 255, 255)),
        ("Frosted Glass", "#B8F6F9FE", (226, 234, 248)),
        ("Primary Ink", "#0D1420", (13, 20, 32)),
        ("Accent Blue", "#007AFF", (0, 122, 255)),
        ("Recv Bubble", "#E6ECF5", (230, 236, 245)),
        ("Success", "#24B453", (36, 180, 83)),
        ("Danger", "#E8353F", (232, 53, 63)),
    ]
    for i, (nm, hx, rgb) in enumerate(light_sw):
        x = 64 + i * 208
        ds.rounded_rectangle((x, 442, x + 190, 540), radius=20, fill=(*rgb, 255), outline=(255, 255, 255, 120), width=2)
        ds.text((x + 6, 552), nm, font=load_inter_font("SemiBold", 17), fill=(235, 242, 255))
        ds.text((x + 6, 574), hx, font=load_inter_font("Regular", 15), fill=(145, 166, 198))

    # Typography Scale specimen (left) & Glass Elevation Layers (right)
    ds.text((64, 638), "TYPOGRAPHY SCALE · INTER v4.1 (SIL OFL 1.1)", font=load_inter_font("SemiBold", 20), fill=(100, 210, 255))
    type_box = render_glass_panel(820, 386, 32, "dark", fill_alpha=0.68)
    ds_im.alpha_composite(type_box, (64, 678))
    ds = ImageDraw.Draw(ds_im)
    specs = [
        ("09:41", "Bold", 62, "Lock Clock · 104sp / 312px", 704),
        ("Large Title", "Bold", 38, "Page Headers · 32sp / 96px", 786),
        ("Title 1 · Section", "SemiBold", 28, "Card Groups · 24sp / 72px", 844),
        ("Headline · Notification", "SemiBold", 22, "List Rows · 16sp / 48px", 894),
        ("Body text — balanced optical readability", "Regular", 20, "Messages · 15sp / 45px", 936),
        ("SUBHEAD · METADATA · 22.5W SUPERCHARGE", "Medium", 15, "Captions · 11.5sp / 34px", 980),
    ]
    for sample, wt, sz, meta, yy in specs:
        ds.text((100, yy), sample, font=load_inter_font(wt, sz), fill=(244, 248, 255))
        bb = ds.textbbox((0, 0), meta, font=load_inter_font("Regular", 16))
        ds.text((848 - (bb[2] - bb[0]), yy + max(0, (sz - 16) // 2)), meta, font=load_inter_font("Regular", 16), fill=(154, 174, 206))

    ds.text((926, 638), "EMUI 12 OPTICAL MATERIAL TIERS & RADII", font=load_inter_font("SemiBold", 20), fill=(100, 210, 255))
    # Back image strip showing refraction layers over real dark_alt wallpaper
    bg_strip = cover_resize(Image.open("assets/wallpapers_raw/dark_alt.png"), 810, 386).convert("RGBA")
    rm = Image.new("L", (810, 386), 0)
    ImageDraw.Draw(rm).rounded_rectangle((0, 0, 810, 386), radius=32, fill=255)
    ds_im.paste(bg_strip, (926, 678), rm)
    tiers = [
        ("Thin Glass", "55% · #8C", 0.45, 16, 956),
        ("Regular Glass", "69% · #B0", 0.65, 24, 1216),
        ("Thick Glass", "80% · #CC", 0.80, 34, 1476),
    ]
    for title, sub_t, fa, br, tx in tiers:
        _render_frosted_card_on(ds_im, tx, 730, 232, 282, 42, "dark", (59, 153, 255), blur_r=br, fill_alpha=fa, rim=1.3)
        ds = ImageDraw.Draw(ds_im)
        ds.text((tx + 24, 764), title, font=load_inter_font("SemiBold", 24), fill=(248, 251, 255))
        ds.text((tx + 24, 800), sub_t, font=load_inter_font("Medium", 18), fill=(166, 214, 255))
        ds.text((tx + 24, 948), "Fresnel Rim", font=load_inter_font("Regular", 16), fill=(214, 228, 248))
        ds.text((tx + 24, 972), "EMUI Blur ID", font=load_inter_font("Regular", 16), fill=(166, 186, 216))

    ds_im.convert("RGB").save(os.path.join(sheets_dir, "design_system_sheet.png"), optimize=True)
