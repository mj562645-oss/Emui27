"""EMUI 12.0 System UI, Control Panel, Notifications & System App Module Builder.

Generates exact Huawei EMUI 12.0 Large Theme nested-ZIP module directories:
Mandatory EMUI 12 Large Theme modules:
  1. framework-res
  2. framework-res-hwext (9 official sliced assets incl. compiled .9.png)
  3. com.huawei.android.launcher (10 official sliced assets + dock card)
  4. com.android.systemui (official Control Panel + Volume + Notification assets & blur IDs)
  5. com.huawei.mediacontroller (NEW mandatory EMUI 12 Audio Control Panel)
  6. com.android.contacts (31 official sliced assets: 24 dialpad keys + 7 card/scroll assets)
  7. com.android.mms (16 official compiled .9.png SMS/RCS/MMS/encrypted bubbles)
  8. com.android.phone
  9. com.huawei.phone.recorder
 10. com.android.server.telecom
 11. com.android.incallui
Additional EMUI 12 System App customization modules (Section 8):
 12. com.android.settings
 13. com.android.gallery3d
 14. com.android.mediacenter
 15. com.android.calendar
 16. com.android.deskclock
 17. com.huawei.calculator
 18. com.huawei.hidisk
"""

from __future__ import annotations

import os
import shutil
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw

from glass_renderer import (
    load_inter_font,
    render_glass_circle,
    render_glass_panel,
    render_glass_squircle,
)
from ninepatch import save_compiled_ninepatch

# Color palettes matching design-system/tokens.json (Android #AARRGGBB format)
PALETTES: Dict[str, Dict[str, str]] = {
    "dark": {
        "bg": "#FF05070B",
        "bg_elev": "#FF0E131D",
        "card": "#FF131926",
        "card_translucent": "#CC161E2E",
        "dialog_solid": "#FF121825",
        "dialog_blur": "#B3121A2A",       # 70% alpha (spec: 50%–80%)
        "qs_panel_blur": "#AD0E1523",     # 68% alpha (spec: 50%–80%)
        "qs_tile_off": "#30E2ECFF",
        "qs_tile_on": "#E63B99FF",
        "vol_blur": "#B3121A2A",          # 70% alpha (spec: 50%–80%)
        "vol_fallback": "#F2101622",      # 95% alpha (spec: >= 90%)
        "vol_track_bg": "#24FFFFFF",
        "notif_bg": "#C2151E2E",
        "notif_bg_solid": "#FF141B29",
        "fg": "#FFF5F8FF",
        "fg_secondary": "#B3C8D4E8",
        "fg_tertiary": "#7398A8C2",
        "fg_inverse": "#FFFFFFFF",
        "accent": "#FF3B99FF",
        "accent_press": "#FF2580E8",
        "accent_soft": "#383B99FF",
        "accent_cyan": "#FF64D2FF",
        "divider": "#1FE6EEFF",
        "control_normal": "#4DE6EEFF",
        "switch_track_off": "#33D8E4FA",
        "success": "#FF34D068",
        "warning": "#FFFFB340",
        "danger": "#FFFF4D57",
        "gm2_sheet": "#FF111722",
        "text_sent": "#FFFFFFFF",
        "text_recv": "#FFF2F6FF",
        "icon_primary": "#F0F4F8FF",
        "icon_secondary": "#9EC4D2E8",
        "cal_day": "#FFF5F8FF",
        "cal_week": "#FFFFFFFF",
        "launcher_label": "#F5FFFFFF",
        "launcher_shadow": "#99000000",
    },
    "light": {
        "bg": "#FFF1F4F9",
        "bg_elev": "#FFFFFFFF",
        "card": "#FFFFFFFF",
        "card_translucent": "#D9F9FBFF",
        "dialog_solid": "#FFFFFFFF",
        "dialog_blur": "#B8F7FAFF",       # 72% alpha (spec: 50%–80%)
        "qs_panel_blur": "#B5F4F8FE",     # 71% alpha (spec: 50%–80%)
        "qs_tile_off": "#1F0D1B2E",
        "qs_tile_on": "#EB007AFF",
        "vol_blur": "#B8F7FAFF",          # 72% alpha (spec: 50%–80%)
        "vol_fallback": "#F5F4F7FC",      # 96% alpha (spec: >= 90%)
        "vol_track_bg": "#190D1B2E",
        "notif_bg": "#C9F8FBFF",
        "notif_bg_solid": "#FAFFFFFF",
        "fg": "#FF0D1420",
        "fg_secondary": "#B32C394D",
        "fg_tertiary": "#7A526278",
        "fg_inverse": "#FFFFFFFF",
        "accent": "#FF007AFF",
        "accent_press": "#FF0062CC",
        "accent_soft": "#24007AFF",
        "accent_cyan": "#FF0A84FF",
        "divider": "#170F1C2E",
        "control_normal": "#4D1B2B44",
        "switch_track_off": "#240F1E36",
        "success": "#FF24B453",
        "warning": "#FFE59400",
        "danger": "#FFE8353F",
        "gm2_sheet": "#FFF5F8FC",
        "text_sent": "#FFFFFFFF",
        "text_recv": "#FF0D1420",
        "icon_primary": "#E60D1420",
        "icon_secondary": "#992C394D",
        "cal_day": "#FF0D1420",
        "cal_week": "#FFFFFFFF",
        "launcher_label": "#F50D1420",
        "launcher_shadow": "#4DFFFFFF",
    },
}


def _write_theme_xml(path: str, colors: Dict[str, str], comment: str = "") -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    lines = ['<?xml version="1.0" encoding="utf-8"?>']
    if comment:
        lines.append(f"<!-- {comment} -->")
    lines.append("<hwthemes>")
    for k, v in colors.items():
        lines.append(f'    <color name="{k}">{v}</color>')
    lines.append("</hwthemes>")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def _write_res_colors_xml(path: str, colors: Dict[str, str], comment: str = "") -> None:
    """Standard Android/EMUI <resources> color format used inside theme.xml."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    lines = ['<?xml version="1.0" encoding="utf-8"?>']
    if comment:
        lines.append(f"<!-- {comment} -->")
    lines.append("<resources>")
    for k, v in colors.items():
        lines.append(f'    <color name="{k}">{v}</color>')
    lines.append("</resources>")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def _render_slider_thumb(size: int, mode: str, state: str) -> Image.Image:
    """Render refractive circular glass thumb for brightness & volume sliders."""
    if state == "disabled":
        alpha = 0.36
        acc = (130, 145, 168)
        inset = 0.24
    elif state == "pressed":
        alpha = 0.96
        acc = (59, 153, 255) if mode == "dark" else (0, 122, 255)
        inset = 0.14
    else:
        alpha = 0.94
        acc = None
        inset = 0.20
    im = render_glass_circle(
        size=size,
        mode="light" if (state == "normal" and mode == "dark") else mode,
        accent_rgb=acc,
        pressed=False,
        fill_alpha=alpha,
        inset_ratio=inset,
        ss=2,
    )
    if state == "pressed":
        ov = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        c = size // 2
        r = int(size * 0.20)
        d.ellipse((c - r, c - r, c + r, c + r), fill=(255, 255, 255, 235))
        im = Image.alpha_composite(im, ov)
    return im


def _render_dialpad_key(
    digit: str, sub: str, mode: str, pressed: bool, w: int = 152, h: int = 167
) -> Image.Image:
    """Render an iOS-inspired floating circular Liquid Glass dialpad key (152x167 px)."""
    ss = 2
    cw, ch = w * ss, h * ss
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    circ_s = min(cw, ch) - 18
    pill = render_glass_circle(
        size=circ_s,
        mode=mode,
        pressed=pressed,
        fill_alpha=0.52 if not pressed else 0.88,
        inset_ratio=0.04,
        ss=1,
    )
    canvas.alpha_composite(pill, ((cw - circ_s) // 2, (ch - circ_s) // 2))

    d = ImageDraw.Draw(canvas)
    if mode == "dark":
        fg_main = (14, 20, 32, 248) if pressed else (245, 248, 255, 244)
        fg_sub = (36, 48, 68, 210) if pressed else (188, 206, 232, 185)
    else:
        fg_main = (252, 254, 255, 250) if pressed else (14, 22, 36, 242)
        fg_sub = (218, 230, 248, 215) if pressed else (64, 80, 108, 190)

    f_size = 112 if digit in "0123456789" else (118 if digit == "*" else 98)
    f_main = load_inter_font("Regular", f_size)
    bb = d.textbbox((0, 0), digit, font=f_main)
    tx = (cw - (bb[2] - bb[0])) // 2 - bb[0]
    y_center = (ch // 2 - 18) if sub else (ch // 2)
    ty = y_center - (bb[3] - bb[1]) // 2 - bb[1]
    d.text((tx, ty), digit, font=f_main, fill=fg_main)

    if sub:
        f_sub = load_inter_font("SemiBold", 24 if sub != "+" else 36)
        bbs = d.textbbox((0, 0), sub, font=f_sub)
        sx = (cw - (bbs[2] - bbs[0])) // 2 - bbs[0]
        sy = (ch // 2 + 56) - (bbs[3] - bbs[1]) // 2 - bbs[1]
        d.text((sx, sy), sub, font=f_sub, fill=fg_sub)

    return canvas.resize((w, h), Image.Resampling.LANCZOS)


def _render_widget_shortcut(mode: str, kind: str, size: int = 192) -> Image.Image:
    """Render official EMUI 12 Control Panel home-screen shortcut widget icons."""
    acc = (255, 198, 72) if kind == "flashlight" else (96, 174, 255)
    plate = render_glass_squircle(mode=mode, accent_rgb=acc, size=size, ss=2, tint_strength=0.34)
    ov = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    cx = cy = size
    fg = (248, 251, 255, 240) if mode == "dark" else (24, 34, 52, 232)
    if kind == "flashlight":
        d.polygon([(cx - 26, cy - 60), (cx + 26, cy - 60), (cx + 44, cy - 92), (cx - 44, cy - 92)], fill=(255, 212, 86, 175))
        d.rounded_rectangle((cx - 32, cy - 62, cx + 32, cy - 30), radius=9, fill=fg)
        d.polygon([(cx - 30, cy - 32), (cx + 30, cy - 32), (cx + 18, cy - 10), (cx - 18, cy - 10)], fill=fg)
        d.rounded_rectangle((cx - 18, cy - 12, cx + 18, cy + 72), radius=12, fill=fg)
    else:
        # One-key screen lock
        d.arc((cx - 42, cy - 82, cx + 42, cy + 2), 180, 360, fill=fg, width=18)
        d.rounded_rectangle((cx - 56, cy - 22, cx + 56, cy + 74), radius=24, fill=fg)
        hole = (18, 25, 38, 230) if mode == "dark" else (242, 246, 252, 240)
        d.ellipse((cx - 13, cy + 8, cx + 13, cy + 34), fill=hole)
        d.rounded_rectangle((cx - 6, cy + 26, cx + 6, cy + 50), radius=4, fill=hole)
    return Image.alpha_composite(plate, ov.resize((size, size), Image.Resampling.LANCZOS))


def _render_boost_widget_layers(drawable_dir: str, mode: str) -> None:
    """Render official EMUI 12 Home Screen Boost (Optimizer) dynamic widget slices (192x192)."""
    bg = render_glass_squircle(mode=mode, accent_rgb=(64, 186, 255), size=192, ss=2, tint_strength=0.28)
    bg.save(os.path.join(drawable_dir, "ic_widget_bg.png"), optimize=True)

    circ = Image.new("RGBA", (384, 384), (0, 0, 0, 0))
    dc = ImageDraw.Draw(circ)
    dc.ellipse((78, 78, 306, 306), outline=(255, 255, 255, 62 if mode == "dark" else 140), width=18)
    circ.resize((192, 192), Image.Resampling.LANCZOS).save(os.path.join(drawable_dir, "ic_widget_circle.png"), optimize=True)

    for suffix, col in [
        ("safe", (52, 214, 118, 245)),
        ("risk", (255, 186, 56, 245)),
        ("danger", (255, 82, 92, 245)),
    ]:
        gl = Image.new("RGBA", (384, 384), (0, 0, 0, 0))
        dg = ImageDraw.Draw(gl)
        dg.arc((78, 78, 306, 306), -90, 170 if suffix == "safe" else (210 if suffix == "risk" else 245), fill=col, width=18)
        gl.resize((192, 192), Image.Resampling.LANCZOS).save(
            os.path.join(drawable_dir, f"ic_widget_glowline_{suffix}.png"), optimize=True
        )

    prev = bg.copy()
    prev = Image.alpha_composite(prev, circ.resize((192, 192), Image.Resampling.LANCZOS))
    safe_im = Image.open(os.path.join(drawable_dir, "ic_widget_glowline_safe.png"))
    prev = Image.alpha_composite(prev, safe_im)
    prev.save(os.path.join(drawable_dir, "ic_widget_preview.png"), optimize=True)


def _populate_framework_hwext(
    hwext_dir: str,
    mode: str,
    include_night: bool = False,
    np_src_dir: str | None = None,
) -> None:
    """Populate EMUI 12 framework-res-hwext module (9 official sliced assets + blur color IDs)."""
    p = PALETTES[mode]
    colors = {
        "emui_accent": p["accent"],
        "emui_color_primary": p["accent"],
        "emui_primary": p["fg"],
        "emui_color_bg": p["bg"],
        "emui_color_subbg": p["bg_elev"],
        "emui_color_fg": p["fg"],
        "emui_color_fg_inverse": p["fg_inverse"],
        "emui_color_text_primary": p["fg"],
        "emui_color_text_secondary": p["fg_secondary"],
        "emui_color_text_tertiary": p["fg_tertiary"],
        "emui_primary_text_dark": p["fg"],
        "emui_secondary_text_dark": p["fg_secondary"],
        "emui_card_bg": p["card"],
        "emui_list_card_bg": p["card"],
        "emui_list_separator_color": p["divider"],
        "emui_dialog_bg": p["dialog_solid"],
        "emui_dialog_bg_blur": p["dialog_blur"],
        "emui_color_connected": p["success"],
        "emui_color_warning": p["warning"],
        "emui_color_alert": p["danger"],
        "emui_text_highlight": p["accent_soft"],
        "emui_control_normal": p["control_normal"],
        "emui_control_focused": p["accent"],
        "emui_switch_bg_off": p["switch_track_off"],
        "emui_switch_bg_on": p["accent"],
        "emui_toolbar_bg": p["card_translucent"],
        "emui_toolbar_bg_blur": p["dialog_blur"],
        "emui_appbar_bg": p["bg"],
        "emui_appbar_bg_blur": p["dialog_blur"],
        "emui_icon_primary": p["icon_primary"],
        "emui_icon_secondary": p["icon_secondary"],
        "emui_icon_tertiary": p["fg_tertiary"],
        "emui_button_default": p["accent_soft"],
        "emui_functional_blue": p["accent"],
        "emui_functional_green": p["success"],
        "emui_functional_red": p["danger"],
        "main_background_color": p["bg"],
        "accent_emui": p["accent"],
    }
    _write_res_colors_xml(
        os.path.join(hwext_dir, "theme.xml"),
        colors,
        f"EMUI OS 27 — framework-res-hwext ({mode} Liquid Glass)",
    )

    def _emit_drawables(ddir: str, m: str, save_src: bool) -> None:
        os.makedirs(ddir, exist_ok=True)
        src_p = (lambda name: os.path.join(np_src_dir, "framework-res-hwext", name)) if (save_src and np_src_dir) else (lambda _n: None)

        # 1. background_emui.9.png (compact stretchable canvas <= 1080x2160)
        bg_c = (5, 7, 11, 255) if m == "dark" else (241, 244, 249, 255)
        bg_im = Image.new("RGBA", (64, 64), bg_c)
        save_compiled_ninepatch(bg_im, os.path.join(ddir, "background_emui.9.png"), [16, 48], [16, 48], (0, 0, 0, 0), src_p("background_emui.9.png"))

        # 2. bg_edittext_item.9.png (frosted Liquid Glass input capsule)
        edit_im = render_glass_panel(160, 88, radius=32, mode=m, fill_alpha=0.80 if m == "dark" else 0.90, rim_strength=0.95, inset=2)
        save_compiled_ninepatch(edit_im, os.path.join(ddir, "bg_edittext_item.9.png"), [48, 112], [38, 50], (36, 36, 18, 18), src_p("bg_edittext_item.9.png"))

        # 3 & 4. Vertical & Horizontal scrollbars
        sb_col = (210, 224, 248, 115) if m == "dark" else (32, 46, 72, 92)
        sb_v = Image.new("RGBA", (14, 48), (0, 0, 0, 0))
        ImageDraw.Draw(sb_v).rounded_rectangle((3, 2, 11, 46), radius=4, fill=sb_col)
        save_compiled_ninepatch(sb_v, os.path.join(ddir, "bg_scrollbar.9.png"), [6, 8], [12, 36], (0, 0, 0, 0), src_p("bg_scrollbar.9.png"))

        sb_h = Image.new("RGBA", (48, 14), (0, 0, 0, 0))
        ImageDraw.Draw(sb_h).rounded_rectangle((2, 3, 46, 11), radius=4, fill=sb_col)
        save_compiled_ninepatch(sb_h, os.path.join(ddir, "bg_scrollbar_horizontal.9.png"), [12, 36], [6, 8], (0, 0, 0, 0), src_p("bg_scrollbar_horizontal.9.png"))

        # 5. spinner_menu.9.png (floating glass menu popover)
        spin_im = render_glass_panel(180, 140, radius=44, mode=m, fill_alpha=0.90 if m == "dark" else 0.94, rim_strength=1.15, inset=3)
        save_compiled_ninepatch(spin_im, os.path.join(ddir, "spinner_menu.9.png"), [60, 120], [56, 84], (24, 24, 20, 20), src_p("spinner_menu.9.png"))

        # 6. spinner_menu_background.9.png (NEW EMUI 12 — matches bg_edittext_item.9.png per spec!)
        save_compiled_ninepatch(edit_im, os.path.join(ddir, "spinner_menu_background.9.png"), [48, 112], [38, 50], (36, 36, 18, 18), src_p("spinner_menu_background.9.png"))

        # 7, 8, 9. Slider thumbs (120x120 official EMUI 12 dimensions)
        for st, fn in [
            ("disabled", "scrubber_control_disabled_emui.png"),
            ("normal", "scrubber_control_normal_emui.png"),
            ("pressed", "scrubber_control_pressed_emui.png"),
        ]:
            _render_slider_thumb(120, m, st).save(os.path.join(ddir, fn), optimize=True)

    _emit_drawables(os.path.join(hwext_dir, "res", "drawable-xxhdpi"), mode, True)
    if include_night:
        _emit_drawables(os.path.join(hwext_dir, "res", "drawable-night-xxhdpi"), "dark", False)
        pd = PALETTES["dark"]
        _write_res_colors_xml(
            os.path.join(hwext_dir, "night", "theme.xml"),
            {
                "emui_accent": pd["accent"],
                "emui_color_bg": pd["bg"],
                "emui_color_fg": pd["fg"],
                "emui_card_bg": pd["card"],
                "emui_dialog_bg": pd["dialog_solid"],
                "emui_dialog_bg_blur": pd["dialog_blur"],
                "emui_color_text_primary": pd["fg"],
                "emui_color_text_secondary": pd["fg_secondary"],
            },
            "EMUI OS 27 — framework-res-hwext night overlay",
        )


def build_all_system_modules(
    modules_root: str,
    mode: str,
    adaptive: bool = False,
    np_src_dir: str | None = None,
) -> List[str]:
    """Build all EMUI 12 Large Theme modules & system app overlays under modules_root."""
    os.makedirs(modules_root, exist_ok=True)
    p = PALETTES[mode]
    built_modules: List[str] = []

    def _copy_hwext_into(target_mod: str) -> None:
        dst = os.path.join(modules_root, target_mod, "framework-res-hwext")
        if os.path.exists(dst):
            shutil.rmtree(dst)
        shutil.copytree(os.path.join(modules_root, "framework-res-hwext"), dst)

    # ── 1. framework-res ──
    fres = os.path.join(modules_root, "framework-res")
    _write_res_colors_xml(
        os.path.join(fres, "theme.xml"),
        {
            "notification_primary_text_color_light": p["fg"],
            "notification_secondary_text_color_light": p["fg_secondary"],
            "notification_default_color": p["accent"],
            "notification_material_background_color": p["notif_bg_solid"],
            "GM2_grey_800": p["gm2_sheet"],
            "background_material_dark": PALETTES["dark"]["bg"],
            "background_material_light": PALETTES["light"]["bg"],
            "accent_device_default_light": PALETTES["light"]["accent"],
            "accent_device_default_dark": PALETTES["dark"]["accent"],
            "primary_text_default_material_light": PALETTES["light"]["fg"],
            "primary_text_default_material_dark": PALETTES["dark"]["fg"],
        },
        f"EMUI OS 27 — framework-res ({mode})",
    )
    built_modules.append("framework-res")

    # ── 2. framework-res-hwext ──
    hwext = os.path.join(modules_root, "framework-res-hwext")
    _populate_framework_hwext(hwext, mode, include_night=adaptive, np_src_dir=np_src_dir)
    built_modules.append("framework-res-hwext")

    # ── 3. com.huawei.android.launcher (Home Screen) ──
    lch = os.path.join(modules_root, "com.huawei.android.launcher")
    ld = os.path.join(lch, "res", "drawable-xxhdpi")
    os.makedirs(ld, exist_ok=True)
    _copy_hwext_into("com.huawei.android.launcher")
    # folder_add_icon.png (168x168)
    add_plate = render_glass_squircle(mode=mode, accent_rgb=(118, 174, 245), size=168, ss=2, tint_strength=0.16, fill_alpha=0.66)
    ad = ImageDraw.Draw(add_plate)
    plus_c = (242, 248, 255, 225) if mode == "dark" else (30, 44, 68, 210)
    ad.rounded_rectangle((79, 50, 89, 118), radius=5, fill=plus_c)
    ad.rounded_rectangle((50, 79, 118, 89), radius=5, fill=plus_c)
    add_plate.save(os.path.join(ld, "folder_add_icon.png"), optimize=True)
    # Boost dynamic widget (6 official PNGs, 192x192)
    _render_boost_widget_layers(ld, mode)
    # Action button & badge compiled .9.pngs (3 official)
    src_lch = (lambda n: os.path.join(np_src_dir, "launcher", n)) if np_src_dir else (lambda _n: None)
    save_compiled_ninepatch(
        render_glass_panel(164, 92, 42, mode, (255, 77, 87), 0.84, 1.0, 2, 0.55),
        os.path.join(ld, "ic_edit_delete.9.png"), [52, 112], [40, 52], (28, 28, 16, 16), src_lch("ic_edit_delete.9.png"),
    )
    save_compiled_ninepatch(
        render_glass_panel(164, 92, 42, mode, (59, 153, 255), 0.84, 1.0, 2, 0.50),
        os.path.join(ld, "ic_edit_share.9.png"), [52, 112], [40, 52], (28, 28, 16, 16), src_lch("ic_edit_share.9.png"),
    )
    save_compiled_ninepatch(
        render_glass_panel(76, 76, 36, mode, (59, 153, 255), 0.94, 0.9, 1, 0.82),
        os.path.join(ld, "ic_mark.9.png"), [34, 42], [34, 42], (14, 14, 10, 10), src_lch("ic_mark.9.png"),
    )
    # Floating Liquid Glass translucent dock capsule (where firmware reads dock drawable)
    save_compiled_ninepatch(
        render_glass_panel(260, 180, 72, mode, (120, 178, 250), 0.50 if mode == "dark" else 0.58, 1.2, 4),
        os.path.join(ld, "dock_background.9.png"), [86, 174], [76, 104], (28, 28, 18, 18), src_lch("dock_background.9.png"),
    )
    _write_res_colors_xml(
        os.path.join(lch, "theme.xml"),
        {
            "workspace_icon_text_color": p["launcher_label"],
            "workspace_icon_text_shadow_color": p["launcher_shadow"],
            "folder_title_text_color": p["fg"],
            "calendar_icon_date_color": p["cal_day"],
            "calendar_icon_week_color": p["cal_week"],
            "unread_badge_bg_color": p["danger"],
            "unread_badge_text_color": "#FFFFFFFF",
            "dock_bg_color": "#7A121926" if mode == "dark" else "#8CF7FAFF",
            "folder_open_bg_color": p["dialog_blur"],
            "emui_accent": p["accent"],
        },
        f"EMUI OS 27 — com.huawei.android.launcher ({mode})",
    )
    built_modules.append("com.huawei.android.launcher")

    # ── 4. com.android.systemui (Control Panel, Status Bar, Notifications, Volume) ──
    sysui = os.path.join(modules_root, "com.android.systemui")
    sd = os.path.join(sysui, "res", "drawable-xxhdpi")
    os.makedirs(sd, exist_ok=True)
    _copy_hwext_into("com.android.systemui")
    # Official EMUI 12 Control Panel widget icons (4 PNGs, 192x192)
    lk_ic = _render_widget_shortcut(mode, "lock", 192)
    lk_ic.save(os.path.join(sd, "ic_onekey_widget_preview.png"), optimize=True)
    lk_ic.save(os.path.join(sd, "ic_onekey_widget_shortcut.png"), optimize=True)
    fl_ic = _render_widget_shortcut(mode, "flashlight", 192)
    fl_ic.save(os.path.join(sd, "ic_flashlight_preview.png"), optimize=True)
    fl_ic.save(os.path.join(sd, "ic_flashlight_shortcut.png"), optimize=True)
    # Official EMUI 12 slider thumbs (ic_seekbar_thumb 96x96 + 3x hwseekbar 120x120)
    _render_slider_thumb(96, mode, "normal").save(os.path.join(sd, "ic_seekbar_thumb.png"), optimize=True)
    _render_slider_thumb(120, mode, "disabled").save(os.path.join(sd, "hwseekbar_slider_thumb_disable_emui.png"), optimize=True)
    _render_slider_thumb(120, mode, "normal").save(os.path.join(sd, "hwseekbar_slider_thumb_normal_emui.png"), optimize=True)
    _render_slider_thumb(120, mode, "pressed").save(os.path.join(sd, "hwseekbar_slider_thumb_pressed_emui.png"), optimize=True)

    # Frosted-glass notification card & Control Center tile compiled .9.pngs
    src_su = (lambda n: os.path.join(np_src_dir, "systemui", n)) if np_src_dir else (lambda _n: None)
    save_compiled_ninepatch(
        render_glass_panel(220, 152, 62, mode, (124, 178, 250), 0.72 if mode == "dark" else 0.80, 1.15, 2),
        os.path.join(sd, "notification_material_bg.9.png"), [72, 148], [66, 86], (36, 36, 26, 26), src_su("notification_material_bg.9.png"),
    )
    save_compiled_ninepatch(
        render_glass_panel(200, 140, 56, mode, (112, 170, 248), 0.66 if mode == "dark" else 0.74, 1.1, 2),
        os.path.join(sd, "qs_tile_glass_bg.9.png"), [66, 134], [60, 80], (24, 24, 20, 20), src_su("qs_tile_glass_bg.9.png"),
    )
    if adaptive:
        sd_n = os.path.join(sysui, "res", "drawable-night-xxhdpi")
        os.makedirs(sd_n, exist_ok=True)
        _render_slider_thumb(96, "dark", "normal").save(os.path.join(sd_n, "ic_seekbar_thumb.png"), optimize=True)
        _render_slider_thumb(120, "dark", "normal").save(os.path.join(sd_n, "hwseekbar_slider_thumb_normal_emui.png"), optimize=True)
        save_compiled_ninepatch(
            render_glass_panel(220, 152, 62, "dark", (124, 178, 250), 0.72, 1.15, 2),
            os.path.join(sd_n, "notification_material_bg.9.png"), [72, 148], [66, 86], (36, 36, 26, 26),
        )

    sysui_colors = {
        # Official EMUI 11/12 blur & fallback IDs (exact transparency constraints enforced)
        "qs_customize_background_color1": p["qs_panel_blur"],
        "volume_background_color": p["vol_blur"],
        "volume_background_lower_color": p["vol_fallback"],
        "volume_progress_back_color": p["vol_track_bg"],
        "volume_image_color": p["accent"],
        "qs_tile_background_on": p["qs_tile_on"],
        "qs_tile_background_off": p["qs_tile_off"],
        "qs_tile_icon_on": "#FFFFFFFF",
        "qs_tile_icon_off": p["icon_primary"],
        "qs_tile_tint_active": p["accent"],
        "qs_tile_tint_inactive": p["icon_secondary"],
        "qs_tile_tint_unavailable": p["fg_tertiary"],
        "qs_tile_label": p["fg"],
        "qs_tile_sub_label": p["fg_secondary"],
        "control_panel_card_bg": p["card_translucent"],
        "brightness_slider_progress": p["accent"],
        "brightness_slider_bg": p["vol_track_bg"],
        "notification_shade_background_color": p["qs_panel_blur"],
        "notification_card_background_color": p["notif_bg"],
        "notification_material_background_color": p["notif_bg_solid"],
        "notification_title_text_color": p["fg"],
        "notification_text_color": p["fg_secondary"],
        "notification_sub_text_color": p["fg_tertiary"],
        "notification_divider_color": p["divider"],
        "emui_accent": p["accent"],
        "emui_color_bg": p["bg"],
        "emui_color_fg": p["fg"],
    }
    _write_res_colors_xml(
        os.path.join(sysui, "theme.xml"),
        sysui_colors,
        f"EMUI OS 27 — com.android.systemui Control Panel & Notifications ({mode})",
    )
    built_modules.append("com.android.systemui")

    # ── 5. com.huawei.mediacontroller (NEW mandatory EMUI 12 Audio Control Panel) ──
    # Per official EMUI 12 spec: consistent with com.android.systemui
    mc = os.path.join(modules_root, "com.huawei.mediacontroller")
    shutil.copytree(sysui, mc)
    built_modules.append("com.huawei.mediacontroller")

    # ── 6. com.android.contacts (31 official EMUI 12 sliced assets!) ──
    ct = os.path.join(modules_root, "com.android.contacts")
    cd = os.path.join(ct, "res", "drawable-xxhdpi")
    os.makedirs(cd, exist_ok=True)
    _copy_hwext_into("com.android.contacts")

    t9_map = [
        ("1", "", "dial_num_1_blk"),
        ("2", "ABC", "dial_num_2_blk"),
        ("3", "DEF", "dial_num_3_blk"),
        ("4", "GHI", "dial_num_4_blk"),
        ("5", "JKL", "dial_num_5_blk"),
        ("6", "MNO", "dial_num_6_blk"),
        ("7", "PQRS", "dial_num_7_blk"),
        ("8", "TUV", "dial_num_8_blk"),
        ("9", "WXYZ", "dial_num_9_blk"),
        ("0", "+", "dial_num_0_blk"),
    ]
    for dig, sub, stem in t9_map:
        _render_dialpad_key(dig, sub, mode, False, 152, 167).save(os.path.join(cd, f"{stem}.png"), optimize=True)
        # Note official EMUI 12 typo-free naming: dial_num_3_blkpress vs dial_num_3_blk_press -> doc says dial_num_3_blk_press.png
        _render_dialpad_key(dig, sub, mode, True, 152, 167).save(os.path.join(cd, f"{stem}_press.png"), optimize=True)
    _render_dialpad_key("*", "", mode, False, 152, 167).save(os.path.join(cd, "xing.png"), optimize=True)
    _render_dialpad_key("*", "", mode, True, 152, 167).save(os.path.join(cd, "xingpress.png"), optimize=True)
    _render_dialpad_key("#", "", mode, False, 152, 167).save(os.path.join(cd, "jing.png"), optimize=True)
    _render_dialpad_key("#", "", mode, True, 152, 167).save(os.path.join(cd, "jingpress.png"), optimize=True)

    # Index bars & contact cards (7 remaining official sliced assets)
    src_ct = (lambda n: os.path.join(np_src_dir, "contacts", n)) if np_src_dir else (lambda _n: None)
    idx_pill = render_glass_circle(180, mode, (59, 153, 255) if mode == "dark" else (0, 122, 255), False, 0.88, 0.08, ss=2)
    idx_pill.save(os.path.join(cd, "fastscroll_label_phonebook_emui_null_icon.png"), optimize=True)
    idx_cn = Image.new("RGBA", (180, 210), (0, 0, 0, 0))
    idx_cn.alpha_composite(idx_pill, (0, 15))
    idx_cn.save(os.path.join(cd, "fastscroll_label_phonebook_emui_icon.png"), optimize=True)

    save_compiled_ninepatch(
        render_glass_panel(120, 120, 36, mode, fill_alpha=0.88, rim_strength=1.0, inset=2),
        os.path.join(cd, "fastscroll_familyname_normal.9.png"), [44, 76], [44, 76], (18, 18, 14, 14), src_ct("fastscroll_familyname_normal.9.png"),
    )
    save_compiled_ninepatch(
        render_glass_panel(220, 160, 54, mode, (96, 162, 248), 0.86 if mode == "dark" else 0.94, 1.1, 2),
        os.path.join(cd, "profile_simple_card_background.9.png"), [68, 152], [62, 98], (32, 32, 24, 24), src_ct("profile_simple_card_background.9.png"),
    )
    save_compiled_ninepatch(
        render_glass_panel(200, 140, 44, mode, fill_alpha=0.90, rim_strength=1.1, inset=2),
        os.path.join(cd, "company_pop_background.9.png"), [62, 138], [56, 84], (24, 24, 20, 20), src_ct("company_pop_background.9.png"),
    )
    # Compact stretchable dialpad & header compiled .9.pngs (100% opaque header per EMUI 12 spec!)
    dp_bg = render_glass_panel(180, 180, 54, mode, (64, 124, 224), 0.96 if mode == "dark" else 0.97, 0.75, 0)
    save_compiled_ninepatch(
        dp_bg, os.path.join(cd, "dialpad_background_drawable.9.png"), [64, 116], [70, 110], (0, 0, 0, 0), src_ct("dialpad_background_drawable.9.png"),
    )
    hdr_col = (5, 7, 11, 255) if mode == "dark" else (241, 244, 249, 255)
    save_compiled_ninepatch(
        Image.new("RGBA", (64, 64), hdr_col),
        os.path.join(cd, "header_background4.9.png"), [16, 48], [16, 48], (0, 0, 0, 0), src_ct("header_background4.9.png"),
    )
    _write_res_colors_xml(
        os.path.join(ct, "theme.xml"),
        {
            "hwfab_bg": p["accent"],
            "hwfab_bg_pressed": p["accent_press"],
            "emui_fab_icon_start": "#FFFFFFFF",
            "emui_fab_icon_end": "#FFE6F2FF",
            "dialpad_digits_text_color": p["fg"],
            "dialpad_secondary_text_color": p["fg_secondary"],
            "dial_call_button_bg": p["success"],
            "contacts_list_bg": p["bg"],
            "contacts_card_bg": p["card"],
            "contacts_primary_text": p["fg"],
            "contacts_secondary_text": p["fg_secondary"],
            "emui_accent": p["accent"],
        },
        f"EMUI OS 27 — com.android.contacts ({mode})",
    )
    built_modules.append("com.android.contacts")

    # ── 7. com.android.mms (16 official EMUI 12 compiled .9.png bubbles, 172x102!) ──
    mms = os.path.join(modules_root, "com.android.mms")
    md = os.path.join(mms, "res", "drawable-xxhdpi")
    os.makedirs(md, exist_ok=True)
    _copy_hwext_into("com.android.mms")
    src_m = (lambda n: os.path.join(np_src_dir, "mms", n)) if np_src_dir else (lambda _n: None)

    sent_acc = (36, 126, 242) if mode == "dark" else (10, 123, 255)
    enc_acc = (36, 178, 122) if mode == "dark" else (24, 158, 98)
    recv_acc = (44, 58, 86) if mode == "dark" else (218, 228, 242)

    b_send = render_glass_panel(172, 102, 42, mode, sent_acc, 0.94, 1.0, 2, 0.88, bottom_tail="right")
    b_send_lp = render_glass_panel(172, 102, 42, mode, sent_acc, 0.56, 0.9, 2, 0.85, bottom_tail="right")  # translucent per spec!
    b_recv = render_glass_panel(172, 102, 42, mode, recv_acc, 0.88 if mode == "dark" else 0.92, 0.95, 2, 0.35, bottom_tail="left")
    b_recv_lp = render_glass_panel(172, 102, 42, mode, recv_acc, 0.52, 0.85, 2, 0.40, bottom_tail="left")  # translucent per spec!
    b_card = render_glass_panel(172, 102, 38, mode, (112, 168, 248), 0.84 if mode == "dark" else 0.94, 1.05, 2, 0.14)
    b_card_lp = render_glass_panel(172, 102, 38, mode, (112, 168, 248), 0.48, 0.9, 2, 0.28)
    b_enc = render_glass_panel(172, 102, 42, mode, enc_acc, 0.94, 1.0, 2, 0.86, bottom_tail="right")

    mms_bubbles: List[Tuple[str, Image.Image]] = [
        ("v_bg_3.9.png", b_card),
        ("v_bg_4.9.png", b_card),
        ("message_attachment_preview_bg.9.png", b_card),
        ("message_location_pop_send_bg.9.png", b_send),
        ("message_pop_favorite_bg.9.png", b_recv),
        ("message_pop_incoming_bg.9.png", b_recv),
        ("message_pop_rcs_favorite_bg.9.png", b_recv),
        ("message_pop_rcs_image_bg_long_press.9.png", b_card_lp),
        ("message_pop_rcs_receive_bg_long_press.9.png", b_recv_lp),
        ("message_pop_rcs_send_bg.9.png", b_send),
        ("message_pop_rcs_send_bg_long_press.9.png", b_send_lp),
        ("message_pop_send_bg.9.png", b_send),
        ("message_slide_pop_incoming_bg.9.png", b_card),
        ("message_slide_pop_send_bg.9.png", b_card),
        ("encrypted_message_pop_send_bg.9.png", b_enc),
        ("a2p_card_pop_bg_long_press.9.png", b_card_lp),
    ]
    for fn, img in mms_bubbles:
        save_compiled_ninepatch(img, os.path.join(md, fn), [56, 116], [42, 60], (30, 30, 20, 20), src_m(fn))

    _write_res_colors_xml(
        os.path.join(mms, "theme.xml"),
        {
            "message_send_text_color": p["text_sent"],
            "message_receive_text_color": p["text_recv"],
            "message_list_bg_color": p["bg"],
            "message_item_subject_color": p["fg_secondary"],
            "message_date_text_color": p["fg_tertiary"],
            "message_composer_bg_color": p["card_translucent"],
            "emui_accent": p["accent"],
        },
        f"EMUI OS 27 — com.android.mms ({mode})",
    )
    built_modules.append("com.android.mms")

    # ── 8, 9, 10. Official Phone sub-modules (only framework-res-hwext per EMUI 12 spec) ──
    for submod in ("com.android.phone", "com.huawei.phone.recorder", "com.android.server.telecom"):
        os.makedirs(os.path.join(modules_root, submod), exist_ok=True)
        _copy_hwext_into(submod)
        built_modules.append(submod)

    # ── 11. com.android.incallui (Calling module) ──
    inc = os.path.join(modules_root, "com.android.incallui")
    os.makedirs(inc, exist_ok=True)
    _copy_hwext_into("com.android.incallui")
    _write_res_colors_xml(
        os.path.join(inc, "theme.xml"),
        {
            "decline_normal_color": "#FFFF3B45",
            "answer_nornal_color": "#FF30CF64",  # Exact Huawei EMUI 11/12 official resource key spelling
            "answer_normal_color": "#FF30CF64",  # Safe alias
            "btn_redial_color_press": "#40FFFFFF",
            "emui_color_fg_inverse": "#FFFFFFFF",
            "incall_button_glass_bg": "#33FFFFFF",
        },
        f"EMUI OS 27 — com.android.incallui ({mode})",
    )
    built_modules.append("com.android.incallui")

    # ── 12–18. Supported Additional EMUI 12 System App Theme Overlays (Section 8) ──
    extra_sys_apps = [
        ("com.android.settings", {"settings_background": p["bg"], "settings_card_background": p["card"], "settings_title_color": p["fg"], "settings_summary_color": p["fg_secondary"], "emui_accent": p["accent"]}),
        ("com.android.gallery3d", {"gallery_background": p["bg"], "gallery_toolbar_bg": p["dialog_blur"], "gallery_text_primary": p["fg"], "emui_accent": p["accent"]}),
        ("com.android.mediacenter", {"music_background": p["bg"], "music_card_bg": p["card_translucent"], "music_accent": "#FFFF4D73", "emui_accent": p["accent"]}),
        ("com.android.calendar", {"calendar_bg_color": p["bg"], "calendar_card_bg": p["card"], "calendar_today_color": "#FFFF4D57", "emui_accent": p["accent"]}),
        ("com.android.deskclock", {"clock_bg_color": p["bg"], "clock_card_bg": p["card"], "clock_accent_color": "#FFFF9F2E", "emui_accent": p["accent"]}),
        ("com.huawei.calculator", {"calc_bg_color": p["bg"], "calc_display_text": p["fg"], "calc_btn_num_bg": p["card"], "calc_btn_op_bg": "#FFFF9F2E", "emui_accent": p["accent"]}),
        ("com.huawei.hidisk", {"hidisk_bg_color": p["bg"], "hidisk_card_bg": p["card"], "hidisk_storage_bar": p["accent"], "emui_accent": p["accent"]}),
    ]
    for pkg, cols in extra_sys_apps:
        mdir = os.path.join(modules_root, pkg)
        os.makedirs(mdir, exist_ok=True)
        _copy_hwext_into(pkg)
        _write_res_colors_xml(
            os.path.join(mdir, "theme.xml"),
            cols,
            f"EMUI OS 27 — {pkg} ({mode})",
        )
        built_modules.append(pkg)

    return built_modules
