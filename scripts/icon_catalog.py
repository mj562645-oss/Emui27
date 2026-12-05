"""Bespoke Liquid Glass Icon System for Huawei P30 (EMUI 12.0).

Renders 110+ unique 192x192 PNG icons (2x supersampled at 384x384), covering:
- All EMUI 12.0 mandatory system apps (including new educenter, ar.measure, welinknow)
- Multi-activity system apps (DialtactsActivity Phone vs PeopleActivity Contacts)
- EMUI 12.0 folder backgrounds (small/large, light/dark, compiled .9.png, stack bg)
- Third-party fallback mask, Fresnel glass border overlay, and glass backing tile
- Dynamic icons (live Calendar card background + live analog Clock face & hands)
- 38 priority & popular third-party + Google Mobile Services apps (P30 Global)
"""

from __future__ import annotations

import math
import os
from typing import Callable, Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from glass_renderer import (
    _alpha_composite_float,
    _clamp01,
    _rgba_from_float,
    load_inter_font,
    render_glass_panel,
    render_glass_squircle,
    render_squircle_mask,
)
from ninepatch import save_compiled_ninepatch

RGB = Tuple[int, int, int]
S = 384  # 2x supersample canvas for razor-sharp 192x192 output
CX = CY = S // 2


def _new_mask() -> Tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("L", (S, S), 0)
    return im, ImageDraw.Draw(im)


def _new_rgba() -> Tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def _stylize_glyph(
    mask: Image.Image,
    c_top: RGB,
    c_bot: RGB,
    mode: str,
    glow_rgb: RGB | None = None,
    glow_strength: float = 0.42,
    bevel: float = 0.36,
) -> Image.Image:
    """Turn an anti-aliased L mask into a sculpted Liquid Glass suspended glyph."""
    a = np.asarray(mask, dtype=np.float32) / 255.0
    if a.max() <= 0.001:
        return Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # Heightfield blur for inner glass bevel specular
    hf = np.asarray(mask.filter(ImageFilter.GaussianBlur(radius=3.0)), dtype=np.float32) / 255.0
    gy, gx = np.gradient(hf)
    emag = np.sqrt(gx * gx + gy * gy)
    gn = np.maximum(emag, 1e-6)
    nx, ny = gx / gn, gy / gn
    spec_top = _clamp01(nx * 0.48 + ny * 0.88) * _clamp01(emag * 6.5) * a
    spec_bot = _clamp01(-nx * 0.45 - ny * 0.89) * _clamp01(emag * 5.0) * a

    # Vertical luminance gradient clipped to glyph bounds
    rows = np.where(a.max(axis=1) > 0.05)[0]
    y0, y1 = int(rows[0]), int(rows[-1]) + 1
    yy = np.arange(S, dtype=np.float32)[:, None]
    t = _clamp01((yy - y0) / max(1, y1 - y0))
    ct = np.array(c_top, dtype=np.float32) / 255.0
    cb = np.array(c_bot, dtype=np.float32) / 255.0
    fill = ct * (1.0 - t[..., None]) + cb * t[..., None]
    fill = np.broadcast_to(fill, (S, S, 3)).copy()

    # Subtle bright top bevel + internal bottom refraction bounce
    fill = _clamp01(fill + np.ones(3, dtype=np.float32) * (spec_top * bevel + spec_bot * bevel * 0.32)[..., None])

    out_rgb = np.zeros((S, S, 3), dtype=np.float32)
    out_a = np.zeros((S, S), dtype=np.float32)

    # Soft tinted subsurface glow (dark mode) or delicate cast shadow (light mode)
    if mode == "dark":
        gl = np.asarray(mask.filter(ImageFilter.GaussianBlur(radius=16.0)), dtype=np.float32) / 255.0
        gc = np.array(glow_rgb or c_top, dtype=np.float32) / 255.0
        out_rgb, out_a = _alpha_composite_float(
            out_rgb, out_a, np.broadcast_to(gc, (S, S, 3)), _clamp01(gl * glow_strength)
        )
        sh = np.roll(
            np.asarray(mask.filter(ImageFilter.GaussianBlur(radius=6.0)), dtype=np.float32) / 255.0,
            5,
            axis=0,
        )
        out_rgb, out_a = _alpha_composite_float(
            out_rgb, out_a, np.zeros((S, S, 3), dtype=np.float32), sh * 0.38
        )
    else:
        sh = np.roll(
            np.asarray(mask.filter(ImageFilter.GaussianBlur(radius=7.0)), dtype=np.float32) / 255.0,
            5,
            axis=0,
        )
        gc = np.array(glow_rgb or c_bot, dtype=np.float32) / 255.0
        sh_col = gc * 0.45 + np.array([0.05, 0.08, 0.14], dtype=np.float32) * 0.55
        out_rgb, out_a = _alpha_composite_float(
            out_rgb, out_a, np.broadcast_to(sh_col, (S, S, 3)), _clamp01(sh * 0.24)
        )

    out_rgb, out_a = _alpha_composite_float(out_rgb, out_a, fill, a)
    return _rgba_from_float(out_rgb, out_a)


def _layer_comp(base: Image.Image, *layers: Image.Image) -> Image.Image:
    cur = base.convert("RGBA")
    for ly in layers:
        if ly is not None:
            cur = Image.alpha_composite(cur, ly)
    return cur


def _poly_arc(cx: float, cy: float, r: float, a0: float, a1: float, steps: int = 24) -> List[Tuple[float, float]]:
    return [
        (cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
         cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / steps)))
        for i in range(steps + 1)
    ]


def _regular_poly(cx: float, cy: float, r: float, sides: int, rot_deg: float = -90) -> List[Tuple[float, float]]:
    return [
        (cx + r * math.cos(math.radians(rot_deg + 360.0 * i / sides)),
         cy + r * math.sin(math.radians(rot_deg + 360.0 * i / sides)))
        for i in range(sides)
    ]


def _star_poly(cx: float, cy: float, r_out: float, r_in: float, pts: int = 5, rot_deg: float = -90) -> List[Tuple[float, float]]:
    out = []
    for i in range(pts * 2):
        r = r_out if i % 2 == 0 else r_in
        ang = math.radians(rot_deg + 180.0 * i / pts)
        out.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return out


# ─── Bespoke Vector Glyph Drawers ─────────────────────────────────────────────

def _g_phone(mode: str, acc: RGB) -> Image.Image:
    m, d = _new_mask()
    # Sculpted curved iOS handset silhouette
    pts = [
        (132, 114), (160, 108), (182, 148), (166, 170),
        (178, 194), (196, 212), (218, 222), (238, 204),
        (276, 226), (268, 256), (242, 276), (200, 268),
        (156, 232), (124, 188), (112, 144),
    ]
    d.polygon(pts, fill=255)
    # Round corners softly via rounded joints
    for px, py, pr in [(146, 122, 18), (168, 144, 16), (254, 240, 18), (236, 222, 15)]:
        d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(radius=3.5)).point(lambda v: 255 if v > 120 else 0)
    m = m.filter(ImageFilter.GaussianBlur(radius=1.0))
    return _stylize_glyph(m, (116, 245, 160) if mode == "dark" else (30, 198, 92), (32, 206, 98) if mode == "dark" else (18, 148, 66), mode, acc)


def _g_contacts(mode: str, acc: RGB) -> Image.Image:
    m_card, dc = _new_mask()
    dc.rounded_rectangle((108, 98, 268, 286), radius=26, fill=255)
    c1 = _stylize_glyph(m_card, (140, 165, 205) if mode == "dark" else (92, 114, 148), (82, 104, 142) if mode == "dark" else (58, 76, 108), mode, acc, 0.25)
    # Color index tabs along right edge
    tabs = _new_rgba()[0]
    dt = ImageDraw.Draw(tabs)
    for i, col in enumerate([(62, 162, 255, 235), (62, 218, 132, 235), (255, 182, 68, 235)]):
        y = 122 + i * 50
        dt.rounded_rectangle((262, y, 284, y + 40), radius=8, fill=col)
    m_usr, du = _new_mask()
    du.ellipse((158, 134, 218, 194), fill=255)
    du.pieslice((132, 202, 244, 294), 180, 360, fill=255)
    du.rounded_rectangle((132, 244, 244, 258), radius=10, fill=255)
    u_col = ((242, 247, 255), (205, 222, 245)) if mode == "dark" else ((255, 255, 255), (225, 236, 252))
    c2 = _stylize_glyph(m_usr, u_col[0], u_col[1], mode, (200, 220, 255), 0.12, bevel=0.25)
    return _layer_comp(tabs, c1, c2)


def _g_messages(mode: str, acc: RGB) -> Image.Image:
    m, d = _new_mask()
    d.ellipse((98, 108, 286, 258), fill=255)
    d.polygon([(130, 232), (108, 276), (170, 248)], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(radius=2.5)).point(lambda v: 255 if v > 120 else 0).filter(ImageFilter.GaussianBlur(0.8))
    bub = _stylize_glyph(m, (112, 246, 158) if mode == "dark" else (32, 202, 95), (28, 198, 92) if mode == "dark" else (18, 152, 68), mode, acc)
    md, dd = _new_mask()
    for dx in (-38, 0, 38):
        dd.ellipse((CX + dx - 10, 174, CX + dx + 10, 194), fill=255)
    dots = _stylize_glyph(md, (255, 255, 255), (224, 248, 232), mode, (255, 255, 255), 0.08, 0.2)
    return _layer_comp(bub, dots)


def _g_camera(mode: str, acc: RGB) -> Image.Image:
    mb, db = _new_mask()
    db.rounded_rectangle((96, 128, 288, 266), radius=34, fill=255)
    db.rounded_rectangle((146, 104, 238, 146), radius=18, fill=255)
    body = _stylize_glyph(
        mb,
        (215, 224, 238) if mode == "dark" else (78, 88, 104),
        (132, 144, 162) if mode == "dark" else (42, 49, 62),
        mode,
        (180, 200, 235),
        0.22,
    )
    mr, dr = _new_mask()
    dr.ellipse((CX - 50, 198 - 50, CX + 50, 198 + 50), fill=255)
    dr.ellipse((CX - 34, 198 - 34, CX + 34, 198 + 34), fill=0)
    ring = _stylize_glyph(mr, (50, 62, 82), (22, 28, 38), mode, (80, 140, 220), 0.15)
    ml, dl = _new_mask()
    dl.ellipse((CX - 30, 198 - 30, CX + 30, 198 + 30), fill=255)
    lens = _stylize_glyph(ml, (92, 185, 255), (26, 62, 140), mode, (80, 180, 255), 0.4)
    gl, dg = _new_rgba()
    dg.ellipse((CX - 14, 182, CX - 2, 194), fill=(255, 255, 255, 220))
    dg.ellipse((248, 146, 262, 160), fill=(255, 192, 72, 240))
    return _layer_comp(body, ring, lens, gl)


def _g_gallery(mode: str, acc: RGB) -> Image.Image:
    # Apple Photos-inspired translucent overlapping glass prism flower (8 petals)
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    palette = [
        (255, 105, 97), (255, 166, 66), (255, 218, 72), (82, 218, 122),
        (72, 206, 232), (76, 142, 255), (156, 114, 255), (245, 106, 188),
    ]
    for i, col in enumerate(palette):
        ang = i * 45.0
        pm = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pm)
        pd.rounded_rectangle((CX - 22, CY - 92, CX + 22, CY - 16), radius=22, fill=(*col, 208 if mode == "dark" else 198))
        # Subtle specular top edge on petal
        pd.rounded_rectangle((CX - 16, CY - 86, CX + 16, CY - 62), radius=12, fill=(255, 255, 255, 68))
        rot = pm.rotate(-ang, center=(CX, CY), resample=Image.Resampling.BICUBIC)
        out = Image.alpha_composite(out, rot)
    # Soft white crystal iris center
    mc, dc = _new_mask()
    dc.ellipse((CX - 18, CY - 18, CX + 18, CY + 18), fill=255)
    ctr = _stylize_glyph(mc, (255, 255, 255), (218, 232, 252), mode, (255, 255, 255), 0.2, 0.3)
    return _layer_comp(out, ctr)


def _g_settings(mode: str, acc: RGB) -> Image.Image:
    # Precision machined glass gear
    m, d = _new_mask()
    teeth = 12
    pts = []
    for i in range(teeth * 4):
        idx = i % 4
        ang = math.radians(i * (360.0 / (teeth * 4)) - 90)
        r = 98 if idx in (1, 2) else 76
        pts.append((CX + r * math.cos(ang), CY + r * math.sin(ang)))
    d.polygon(pts, fill=255)
    d.ellipse((CX - 46, CY - 46, CX + 46, CY + 46), fill=0)
    m = m.filter(ImageFilter.GaussianBlur(1.5))
    gear = _stylize_glyph(
        m,
        (225, 234, 248) if mode == "dark" else (96, 110, 130),
        (132, 146, 168) if mode == "dark" else (52, 62, 78),
        mode,
        (165, 190, 230),
        0.25,
    )
    mi, di = _new_mask()
    di.ellipse((CX - 34, CY - 34, CX + 34, CY + 34), fill=255)
    di.ellipse((CX - 16, CY - 16, CX + 16, CY + 16), fill=0)
    inner = _stylize_glyph(mi, (108, 178, 255), (42, 118, 235), mode, (75, 160, 255), 0.35)
    return _layer_comp(gear, inner)


def _g_calendar_static(mode: str, acc: RGB) -> Image.Image:
    # EMUI 12 spec: static Calendar icon MUST NOT contain misleading digits!
    mb, db = _new_mask()
    db.rounded_rectangle((100, 112, 284, 282), radius=30, fill=255)
    card = _stylize_glyph(
        mb,
        (244, 248, 255) if mode == "dark" else (255, 255, 255),
        (196, 210, 232) if mode == "dark" else (218, 228, 244),
        mode,
        (200, 220, 255),
        0.18,
    )
    mh, dh = _new_mask()
    dh.rounded_rectangle((100, 112, 284, 168), radius=30, fill=255)
    dh.rectangle((100, 144, 284, 168), fill=255)
    hdr = _stylize_glyph(mh, (255, 102, 108), (225, 48, 62), mode, (255, 78, 86), 0.36)
    # Clean binding rings + minimalist dot grid (zero misleading numbers!)
    mr, dr = _new_mask()
    dr.rounded_rectangle((144, 92, 164, 134), radius=10, fill=255)
    dr.rounded_rectangle((220, 92, 240, 134), radius=10, fill=255)
    rings = _stylize_glyph(mr, (240, 246, 255), (150, 165, 190), mode, (200, 220, 255), 0.1)
    dots_im, dd = _new_rgba()
    for row in range(3):
        for col in range(4):
            x = 132 + col * 40
            y = 194 + row * 28
            c = (238, 64, 74, 235) if (row == 1 and col == 2) else (76, 92, 118, 175)
            dd.rounded_rectangle((x - 10, y - 8, x + 10, y + 8), radius=5, fill=c)
    return _layer_comp(card, hdr, rings, dots_im)


def _g_clock_static(mode: str, acc: RGB) -> Image.Image:
    # EMUI 12 spec: clean analog face without misleading digits
    mf, df = _new_mask()
    df.ellipse((96, 96, 288, 288), fill=255)
    df.ellipse((110, 110, 274, 274), fill=0)
    rim = _stylize_glyph(mf, (238, 244, 255) if mode == "dark" else (58, 70, 92), (146, 160, 184) if mode == "dark" else (28, 36, 52), mode, acc, 0.22)
    ov, do = _new_rgba()
    tick_c = (230, 238, 255, 200) if mode == "dark" else (32, 44, 64, 195)
    for i in range(12):
        ang = math.radians(i * 30 - 90)
        r0 = 64 if i % 3 == 0 else 70
        w = 6 if i % 3 == 0 else 3
        do.line(
            (CX + r0 * math.cos(ang), CY + r0 * math.sin(ang),
             CX + 78 * math.cos(ang), CY + 78 * math.sin(ang)),
            fill=tick_c, width=w,
        )
    # Minimalist 10:10 aesthetic hands
    h_col = (248, 252, 255, 250) if mode == "dark" else (22, 30, 46, 245)
    do.line((CX, CY, CX - 42, CY - 26), fill=h_col, width=10)
    do.line((CX, CY, CX + 52, CY - 34), fill=h_col, width=8)
    do.line((CX, CY + 18, CX, CY - 66), fill=(255, 148, 52, 250), width=4)
    do.ellipse((CX - 9, CY - 9, CX + 9, CY + 9), fill=(255, 148, 52, 255))
    return _layer_comp(rim, ov)


def _g_calculator(mode: str, acc: RGB) -> Image.Image:
    im, d = _new_rgba()
    # Clean 2x2 sculptural Liquid Glass math tiles (+, -, x, =)
    tiles = [
        (106, 106, 182, 182, (122, 138, 165, 215) if mode == "dark" else (216, 226, 240, 235), "+"),
        (202, 106, 278, 182, (122, 138, 165, 215) if mode == "dark" else (216, 226, 240, 235), "−"),
        (106, 202, 182, 278, (122, 138, 165, 215) if mode == "dark" else (216, 226, 240, 235), "×"),
        (202, 202, 278, 278, (255, 159, 46, 245), "="),
    ]
    f = load_inter_font("SemiBold", 54)
    for x0, y0, x1, y1, bg, sym in tiles:
        d.rounded_rectangle((x0, y0, x1, y1), radius=24, fill=bg)
        d.rounded_rectangle((x0 + 2, y0 + 2, x1 - 2, y1 - 2), radius=22, outline=(255, 255, 255, 95), width=2)
        tc = (255, 255, 255, 250) if (mode == "dark" or sym == "=") else (24, 34, 52, 235)
        bb = d.textbbox((0, 0), sym, font=f)
        tx = (x0 + x1 - (bb[2] - bb[0])) // 2 - bb[0]
        ty = (y0 + y1 - (bb[3] - bb[1])) // 2 - bb[1]
        d.text((tx, ty), sym, font=f, fill=tc)
    return im


def _g_files(mode: str, acc: RGB) -> Image.Image:
    mb, db = _new_mask()
    db.rounded_rectangle((94, 114, 186, 166), radius=18, fill=255)
    db.rounded_rectangle((94, 132, 290, 266), radius=28, fill=255)
    back = _stylize_glyph(mb, (56, 148, 248), (24, 96, 204), mode, acc, 0.35)
    mf, df = _new_mask()
    df.rounded_rectangle((94, 158, 290, 272), radius=28, fill=255)
    front = _stylize_glyph(mf, (124, 206, 255), (46, 146, 252), mode, acc, 0.35, bevel=0.45)
    return _layer_comp(back, front)


def _g_music(mode: str, acc: RGB) -> Image.Image:
    m, d = _new_mask()
    # Sculpted double eighth note
    d.polygon([(164, 126), (266, 102), (266, 136), (164, 160)], fill=255)
    d.rectangle((164, 134, 186, 244), fill=255)
    d.rectangle((244, 110, 266, 224), fill=255)
    d.ellipse((124, 218, 186, 270), fill=255)
    d.ellipse((204, 198, 266, 250), fill=255)
    return _stylize_glyph(m, (255, 114, 142), (235, 42, 92), mode, (255, 74, 112), 0.45)


def _g_video(mode: str, acc: RGB) -> Image.Image:
    mo, do = _new_mask()
    do.rounded_rectangle((96, 118, 288, 266), radius=34, fill=255)
    outer = _stylize_glyph(mo, (255, 124, 92), (218, 52, 98), mode, acc, 0.38)
    mp, dp = _new_mask()
    dp.polygon([(168, 152), (244, 192), (168, 232)], fill=255)
    mp = mp.filter(ImageFilter.GaussianBlur(2)).point(lambda v: 255 if v > 120 else 0).filter(ImageFilter.GaussianBlur(0.8))
    play = _stylize_glyph(mp, (255, 255, 255), (230, 238, 252), mode, (255, 255, 255), 0.14)
    return _layer_comp(outer, play)


def _g_browser(mode: str, acc: RGB) -> Image.Image:
    mr, dr = _new_mask()
    dr.ellipse((98, 98, 286, 286), fill=255)
    dial = _stylize_glyph(mr, (96, 198, 255), (18, 112, 248), mode, acc, 0.42)
    ov, do = _new_rgba()
    for i in range(16):
        ang = math.radians(i * 22.5)
        r0 = 70 if i % 2 == 0 else 76
        do.line((CX + r0 * math.cos(ang), CY + r0 * math.sin(ang),
                 CX + 84 * math.cos(ang), CY + 84 * math.sin(ang)), fill=(255, 255, 255, 170), width=3)
    # Safari-inspired floating diagonal compass needle
    do.polygon([(CX + 56, CY - 56), (CX + 14, CY + 14), (CX - 14, CY - 14)], fill=(255, 86, 82, 250))
    do.polygon([(CX - 56, CY + 56), (CX + 14, CY + 14), (CX - 14, CY - 14)], fill=(250, 252, 255, 250))
    do.ellipse((CX - 8, CY - 8, CX + 8, CY + 8), fill=(210, 224, 242, 255))
    return _layer_comp(dial, ov)


def _g_mail(mode: str, acc: RGB) -> Image.Image:
    mb, db = _new_mask()
    db.rounded_rectangle((96, 126, 288, 258), radius=26, fill=255)
    env = _stylize_glyph(mb, (108, 196, 255), (28, 122, 248), mode, acc, 0.42)
    ov, do = _new_rgba()
    do.line((110, 140, CX, 206, 274, 140), fill=(255, 255, 255, 235), width=10, joint="curve")
    do.line((112, 244, 162, 196), fill=(255, 255, 255, 120), width=6)
    do.line((272, 244, 222, 196), fill=(255, 255, 255, 120), width=6)
    return _layer_comp(env, ov)


def _g_notepad(mode: str, acc: RGB) -> Image.Image:
    mb, db = _new_mask()
    db.rounded_rectangle((106, 102, 278, 282), radius=28, fill=255)
    body = _stylize_glyph(mb, (250, 252, 255), (218, 226, 238), mode, (255, 210, 90), 0.22)
    mh, dh = _new_mask()
    dh.rounded_rectangle((106, 102, 278, 152), radius=28, fill=255)
    dh.rectangle((106, 130, 278, 152), fill=255)
    hdr = _stylize_glyph(mh, (255, 214, 72), (242, 168, 24), mode, (255, 196, 52), 0.35)
    ov, do = _new_rgba()
    for y in (182, 212, 242):
        do.rounded_rectangle((132, y, 252 if y != 242 else 214, y + 9), radius=4, fill=(112, 126, 148, 165))
    return _layer_comp(body, hdr, ov)


def _g_weather(mode: str, acc: RGB) -> Image.Image:
    ms, ds = _new_mask()
    ds.ellipse((188, 108, 276, 196), fill=255)
    sun = _stylize_glyph(ms, (255, 230, 96), (255, 164, 34), mode, (255, 196, 54), 0.52)
    mc, dc = _new_mask()
    dc.ellipse((104, 178, 194, 260), fill=255)
    dc.ellipse((142, 146, 242, 242), fill=255)
    dc.ellipse((194, 178, 280, 260), fill=255)
    dc.rectangle((146, 206, 238, 260), fill=255)
    cloud = _stylize_glyph(mc, (255, 255, 255), (206, 224, 248), mode, (160, 210, 255), 0.30, bevel=0.45)
    return _layer_comp(sun, cloud)


def _g_recorder(mode: str, acc: RGB) -> Image.Image:
    im, d = _new_rgba()
    heights = [30, 62, 114, 156, 94, 170, 128, 72, 34]
    bar_w = 13
    gap = 9
    total = len(heights) * bar_w + (len(heights) - 1) * gap
    x0 = (S - total) // 2
    for i, h in enumerate(heights):
        x = x0 + i * (bar_w + gap)
        col = (255, 92, 98, 245) if i in (3, 5) else ((242, 247, 255, 225) if mode == "dark" else (48, 60, 82, 220))
        d.rounded_rectangle((x, CY - h // 2, x + bar_w, CY + h // 2), radius=bar_w // 2, fill=col)
    return im


def _g_compass(mode: str, acc: RGB) -> Image.Image:
    mr, dr = _new_mask()
    dr.ellipse((98, 98, 286, 286), fill=255)
    dr.ellipse((114, 114, 270, 270), fill=0)
    ring = _stylize_glyph(mr, (226, 236, 250) if mode == "dark" else (64, 76, 98), (128, 144, 168) if mode == "dark" else (30, 38, 54), mode, acc, 0.22)
    ov, do = _new_rgba()
    do.polygon([(CX, CY - 68), (CX + 20, CY), (CX - 20, CY)], fill=(255, 82, 82, 248))
    do.polygon([(CX, CY + 68), (CX + 20, CY), (CX - 20, CY)], fill=(232, 240, 255, 235) if mode == "dark" else (58, 70, 92, 235))
    do.ellipse((CX - 8, CY - 8, CX + 8, CY + 8), fill=(255, 255, 255, 255))
    return _layer_comp(ring, ov)


def _g_themes(mode: str, acc: RGB) -> Image.Image:
    # Layered translucent tinted glass swatches fanned out
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    for ang, c_top, c_bot in [
        (-24, (168, 122, 255), (108, 72, 232)),
        (0, (92, 186, 255), (32, 118, 248)),
        (24, (255, 124, 178), (228, 58, 132)),
    ]:
        m, d = _new_mask()
        d.rounded_rectangle((CX - 34, 104, CX + 34, 268), radius=22, fill=255)
        sw = _stylize_glyph(m, c_top, c_bot, mode, c_top, 0.25)
        out = Image.alpha_composite(out, sw.rotate(-ang, center=(CX, 244), resample=Image.Resampling.BICUBIC))
    ov, do = _new_rgba()
    do.ellipse((CX - 11, 234, CX + 11, 256), fill=(255, 255, 255, 240))
    return _layer_comp(out, ov)


def _g_bag(mode: str, acc: RGB, c1: RGB, c2: RGB, mark: str = "") -> Image.Image:
    mh, dh = _new_mask()
    dh.arc((144, 94, 240, 174), 180, 360, fill=255, width=16)
    handle = _stylize_glyph(mh, (240, 246, 255) if mode == "dark" else c1, (180, 195, 220) if mode == "dark" else c2, mode, c1, 0.15)
    mb, db = _new_mask()
    db.rounded_rectangle((106, 136, 278, 276), radius=30, fill=255)
    bag = _stylize_glyph(mb, c1, c2, mode, c1, 0.38)
    if mark:
        ov, do = _new_rgba()
        f = load_inter_font("Bold", 68)
        bb = do.textbbox((0, 0), mark, font=f)
        do.text(((S - (bb[2] - bb[0])) // 2 - bb[0], 208 - (bb[3] - bb[1]) // 2 - bb[1]), mark, font=f, fill=(255, 255, 255, 240))
        return _layer_comp(handle, bag, ov)
    ov, do = _new_rgba()
    do.arc((154, 162, 230, 212), 0, 180, fill=(255, 255, 255, 235), width=11)
    return _layer_comp(handle, bag, ov)


def _g_shield(mode: str, acc: RGB, check: bool = True, lock: bool = False) -> Image.Image:
    m, d = _new_mask()
    pts = [(CX, 96), (274, 128), (266, 212), (CX, 286), (118, 212), (110, 128)]
    d.polygon(pts, fill=255)
    m = m.filter(ImageFilter.GaussianBlur(4)).point(lambda v: 255 if v > 120 else 0).filter(ImageFilter.GaussianBlur(1.0))
    sh = _stylize_glyph(m, (84, 214, 255) if check else (112, 168, 255), (28, 128, 242), mode, acc, 0.42)
    ov, do = _new_rgba()
    if check:
        do.line((154, 192, 180, 218, 232, 160), fill=(255, 255, 255, 248), width=15, joint="curve")
    elif lock:
        do.arc((164, 146, 220, 198), 180, 360, fill=(255, 255, 255, 240), width=10)
        do.rounded_rectangle((156, 178, 228, 226), radius=12, fill=(255, 255, 255, 242))
    return _layer_comp(sh, ov)


def _g_heart(mode: str, acc: RGB) -> Image.Image:
    m, d = _new_mask()
    d.ellipse((106, 118, 198, 210), fill=255)
    d.ellipse((186, 118, 278, 210), fill=255)
    d.polygon([(115, 182), (CX, 278), (269, 182)], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(2.5)).point(lambda v: 255 if v > 120 else 0).filter(ImageFilter.GaussianBlur(0.8))
    return _stylize_glyph(m, (255, 108, 134), (235, 38, 78), mode, (255, 62, 98), 0.48)


def _g_wallet(mode: str, acc: RGB) -> Image.Image:
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    for i, (c1, c2) in enumerate([
        ((86, 184, 255), (36, 122, 242)),
        ((96, 228, 146), (38, 182, 92)),
        ((255, 192, 76), (238, 128, 36)),
    ]):
        mc, dc = _new_mask()
        y = 112 + i * 24
        dc.rounded_rectangle((108, y, 276, y + 72), radius=18, fill=255)
        out = Image.alpha_composite(out, _stylize_glyph(mc, c1, c2, mode, c1, 0.2))
    mf, df = _new_mask()
    df.rounded_rectangle((96, 170, 288, 274), radius=26, fill=255)
    front = _stylize_glyph(mf, (72, 84, 108) if mode == "dark" else (52, 62, 82), (34, 42, 58), mode, (120, 160, 220), 0.25)
    ov, do = _new_rgba()
    do.rounded_rectangle((164, 170, 220, 188), radius=9, fill=(225, 236, 252, 165))
    return _layer_comp(out, front, ov)


def _g_cloud(mode: str, acc: RGB) -> Image.Image:
    m, d = _new_mask()
    d.ellipse((98, 174, 190, 258), fill=255)
    d.ellipse((136, 130, 246, 236), fill=255)
    d.ellipse((196, 170, 286, 258), fill=255)
    d.rectangle((144, 200, 240, 258), fill=255)
    return _stylize_glyph(m, (132, 212, 255), (42, 138, 252), mode, acc, 0.44)


def _g_gamepad(mode: str, acc: RGB) -> Image.Image:
    m, d = _new_mask()
    d.rounded_rectangle((102, 138, 282, 232), radius=46, fill=255)
    d.ellipse((92, 152, 174, 258), fill=255)
    d.ellipse((210, 152, 292, 258), fill=255)
    pad = _stylize_glyph(m, (156, 128, 255), (86, 68, 232), mode, acc, 0.42)
    ov, do = _new_rgba()
    do.rounded_rectangle((124, 176, 168, 192), radius=6, fill=(255, 255, 255, 235))
    do.rounded_rectangle((138, 162, 154, 206), radius=6, fill=(255, 255, 255, 235))
    for dx, dy, c in [(238, 168, (112, 244, 172, 245)), (254, 184, (255, 118, 132, 245)), (222, 184, (112, 204, 255, 245)), (238, 200, (255, 214, 92, 245))]:
        do.ellipse((dx - 8, dy - 8, dx + 8, dy + 8), fill=c)
    return _layer_comp(pad, ov)


def _g_book(mode: str, acc: RGB) -> Image.Image:
    ml, dl = _new_mask()
    dl.rounded_rectangle((100, 116, 188, 266), radius=18, fill=255)
    left = _stylize_glyph(ml, (255, 188, 86), (240, 122, 34), mode, acc, 0.32)
    mr, dr = _new_mask()
    dr.rounded_rectangle((196, 116, 284, 266), radius=18, fill=255)
    right = _stylize_glyph(mr, (255, 206, 118), (245, 138, 48), mode, acc, 0.32)
    return _layer_comp(left, right)


def _g_home(mode: str, acc: RGB) -> Image.Image:
    m, d = _new_mask()
    d.polygon([(CX, 98), (284, 186), (258, 186), (258, 272), (126, 272), (126, 186), (100, 186)], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(2.5)).point(lambda v: 255 if v > 120 else 0).filter(ImageFilter.GaussianBlur(0.8))
    h = _stylize_glyph(m, (108, 218, 255), (36, 132, 248), mode, acc, 0.42)
    ov, do = _new_rgba()
    do.arc((154, 188, 230, 262), 210, 330, fill=(255, 255, 255, 230), width=10)
    do.arc((170, 206, 214, 250), 210, 330, fill=(255, 255, 255, 230), width=10)
    do.ellipse((CX - 8, 236, CX + 8, 252), fill=(255, 255, 255, 245))
    return _layer_comp(h, ov)


def _g_bulb(mode: str, acc: RGB) -> Image.Image:
    m, d = _new_mask()
    d.ellipse((124, 96, 260, 232), fill=255)
    d.rounded_rectangle((156, 206, 228, 252), radius=14, fill=255)
    bulb = _stylize_glyph(m, (255, 228, 92), (255, 162, 28), mode, acc, 0.50)
    mb, db = _new_mask()
    db.rounded_rectangle((164, 258, 220, 282), radius=10, fill=255)
    base = _stylize_glyph(mb, (205, 216, 232), (122, 136, 158), mode, (180, 200, 230), 0.12)
    return _layer_comp(bulb, base)


def _g_pin(mode: str, acc: RGB, c1: RGB = (92, 226, 152), c2: RGB = (28, 168, 118)) -> Image.Image:
    m, d = _new_mask()
    d.ellipse((118, 96, 266, 244), fill=255)
    d.polygon([(130, 206), (CX, 288), (254, 206)], fill=255)
    d.ellipse((158, 136, 226, 204), fill=0)
    pin = _stylize_glyph(m, c1, c2, mode, c1, 0.42)
    return pin


def _g_search(mode: str, acc: RGB, c1: RGB = (104, 198, 255), c2: RGB = (38, 122, 248)) -> Image.Image:
    m, d = _new_mask()
    d.ellipse((106, 106, 238, 238), fill=255)
    d.ellipse((130, 130, 214, 214), fill=0)
    d.line((218, 218, 274, 274), fill=255, width=26)
    d.ellipse((261, 261, 287, 287), fill=255)
    return _stylize_glyph(m, c1, c2, mode, c1, 0.40)


def _g_edu(mode: str, acc: RGB) -> Image.Image:
    # NEW EMUI 12.0 mandatory: com.huawei.educenter (graduation cap)
    m, d = _new_mask()
    d.polygon([(CX, 114), (290, 166), (CX, 218), (94, 166)], fill=255)
    d.pieslice((132, 178, 252, 266), 0, 180, fill=255)
    d.rectangle((132, 196, 252, 228), fill=255)
    cap = _stylize_glyph(m, (108, 182, 255), (42, 108, 238), mode, acc, 0.42)
    ov, do = _new_rgba()
    do.line((272, 172, 272, 238), fill=(255, 206, 82, 245), width=8)
    do.ellipse((262, 234, 282, 254), fill=(255, 196, 62, 250))
    return _layer_comp(cap, ov)


def _g_ar_measure(mode: str, acc: RGB) -> Image.Image:
    # NEW EMUI 12.0 mandatory: com.huawei.ar.measure (3D isometric glass cube + ruler ticks)
    ov, do = _new_rgba()
    # Isometric cube faces
    do.polygon([(CX, 102), (274, 148), (CX, 194), (110, 148)], fill=(142, 224, 255, 225))
    do.polygon([(110, 148), (CX, 194), (CX, 280), (110, 234)], fill=(54, 152, 248, 220))
    do.polygon([(274, 148), (CX, 194), (CX, 280), (274, 234)], fill=(32, 108, 216, 225))
    # Crisp luminous wireframe edges + measurement ticks
    edge_c = (255, 255, 255, 230)
    do.line([(CX, 102), (274, 148), (274, 234), (CX, 280), (110, 234), (110, 148), (CX, 102)], fill=edge_c, width=4)
    do.line([(110, 148), (CX, 194), (274, 148)], fill=edge_c, width=4)
    do.line([(CX, 194), (CX, 280)], fill=edge_c, width=4)
    # Corner reticle markers
    do.line([(96, 134), (96, 112), (118, 112)], fill=(255, 212, 78, 245), width=6)
    do.line([(288, 250), (288, 272), (266, 272)], fill=(255, 212, 78, 245), width=6)
    return ov


def _g_link_now(mode: str, acc: RGB) -> Image.Image:
    # NEW EMUI 12.0 mandatory: com.huawei.welinknow (interlocking glass link / video spark)
    m1, d1 = _new_mask()
    d1.rounded_rectangle((96, 144, 218, 238), radius=46, fill=255)
    d1.rounded_rectangle((122, 170, 192, 212), radius=20, fill=0)
    l1 = _stylize_glyph(m1, (92, 214, 255), (32, 132, 248), mode, acc, 0.36)
    m2, d2 = _new_mask()
    d2.rounded_rectangle((166, 144, 288, 238), radius=46, fill=255)
    d2.rounded_rectangle((192, 170, 262, 212), radius=20, fill=0)
    l2 = _stylize_glyph(m2, (112, 242, 196), (34, 186, 152), mode, (72, 224, 178), 0.36)
    return _layer_comp(l1, l2)


def _g_symbol_monogram(
    mode: str, acc: RGB, text: str, c1: RGB, c2: RGB, size: int = 128, weight: str = "Bold", circle_bg: bool = False
) -> Image.Image:
    if circle_bg:
        mb, db = _new_mask()
        db.ellipse((98, 98, 286, 286), fill=255)
        bg = _stylize_glyph(mb, c1, c2, mode, c1, 0.42)
        mt, dt = _new_mask()
        f = load_inter_font(weight, int(size * 0.78))
        bb = dt.textbbox((0, 0), text, font=f)
        dt.text(((S - (bb[2] - bb[0])) // 2 - bb[0], (S - (bb[3] - bb[1])) // 2 - bb[1]), text, font=f, fill=255)
        tx = _stylize_glyph(mt, (255, 255, 255), (232, 240, 252), mode, (255, 255, 255), 0.12, 0.25)
        return _layer_comp(bg, tx)
    m, d = _new_mask()
    f = load_inter_font(weight, size)
    bb = d.textbbox((0, 0), text, font=f)
    d.text(((S - (bb[2] - bb[0])) // 2 - bb[0], (S - (bb[3] - bb[1])) // 2 - bb[1]), text, font=f, fill=255)
    return _stylize_glyph(m, c1, c2, mode, c1, 0.44)


# ─── Priority & Popular Third-Party Glyphs ────────────────────────────────────

def _g_whatsapp(mode: str, acc: RGB) -> Image.Image:
    mb, db = _new_mask()
    db.ellipse((98, 98, 286, 286), fill=255)
    db.polygon([(118, 246), (98, 288), (154, 272)], fill=255)
    ring = _stylize_glyph(mb, (82, 238, 132), (24, 186, 86), mode, acc, 0.46)
    mp, dp = _new_mask()
    pts = [
        (148, 140), (168, 136), (182, 162), (171, 176),
        (182, 194), (196, 206), (210, 212), (224, 200),
        (248, 216), (242, 236), (222, 248), (192, 242),
        (160, 214), (140, 182), (134, 156),
    ]
    dp.polygon(pts, fill=255)
    mp = mp.filter(ImageFilter.GaussianBlur(2.2)).point(lambda v: 255 if v > 120 else 0).filter(ImageFilter.GaussianBlur(0.8))
    hand = _stylize_glyph(mp, (255, 255, 255), (228, 248, 234), mode, (255, 255, 255), 0.14)
    return _layer_comp(ring, hand)


def _g_telegram(mode: str, acc: RGB) -> Image.Image:
    mc, dc = _new_mask()
    dc.ellipse((98, 98, 286, 286), fill=255)
    bg = _stylize_glyph(mc, (76, 196, 255), (32, 136, 228), mode, acc, 0.45)
    mp, dp = _new_mask()
    dp.polygon([(248, 134), (126, 184), (164, 200), (228, 154), (180, 210), (222, 246)], fill=255)
    plane = _stylize_glyph(mp, (255, 255, 255), (220, 238, 255), mode, (255, 255, 255), 0.16)
    return _layer_comp(bg, plane)


def _g_spotify(mode: str, acc: RGB) -> Image.Image:
    mc, dc = _new_mask()
    dc.ellipse((98, 98, 286, 286), fill=255)
    bg = _stylize_glyph(mc, (54, 232, 118), (24, 182, 82), mode, acc, 0.46)
    ov, do = _new_rgba()
    for y_off, span, w in [(-24, 96, 16), (4, 80, 14), (30, 62, 12)]:
        do.arc((CX - span, CY + y_off - 32, CX + span, CY + y_off + 72), 214, 326, fill=(10, 20, 16, 235), width=w)
    return _layer_comp(bg, ov)


def _g_chrome(mode: str, acc: RGB) -> Image.Image:
    ov, do = _new_rgba()
    do.pieslice((100, 100, 284, 284), 210, 330, fill=(244, 78, 70, 240))
    do.pieslice((100, 100, 284, 284), 330, 90, fill=(255, 204, 52, 240))
    do.pieslice((100, 100, 284, 284), 90, 210, fill=(58, 196, 102, 240))
    do.ellipse((CX - 46, CY - 46, CX + 46, CY + 46), fill=(250, 252, 255, 250))
    do.ellipse((CX - 34, CY - 34, CX + 34, CY + 34), fill=(52, 146, 255, 252))
    return ov


def _g_youtube(mode: str, acc: RGB) -> Image.Image:
    mb, db = _new_mask()
    db.rounded_rectangle((90, 126, 294, 258), radius=42, fill=255)
    bg = _stylize_glyph(mb, (255, 68, 68), (218, 22, 32), mode, acc, 0.46)
    mp, dp = _new_mask()
    dp.polygon([(168, 156), (238, 192), (168, 228)], fill=255)
    play = _stylize_glyph(mp, (255, 255, 255), (235, 238, 248), mode, (255, 255, 255), 0.1)
    return _layer_comp(bg, play)


def _g_gmail(mode: str, acc: RGB) -> Image.Image:
    ov, do = _new_rgba()
    do.rounded_rectangle((96, 124, 288, 260), radius=24, fill=(250, 252, 255, 240))
    do.line([(114, 246), (114, 146), (CX, 206), (270, 146), (270, 246)], fill=(238, 68, 64, 248), width=22, joint="curve")
    do.line([(114, 246), (114, 168)], fill=(58, 138, 248, 248), width=22)
    do.line([(270, 246), (270, 168)], fill=(52, 192, 98, 248), width=22)
    return ov


def _g_instagram(mode: str, acc: RGB) -> Image.Image:
    mb, db = _new_mask()
    db.rounded_rectangle((100, 100, 284, 284), radius=52, fill=255)
    bg = _stylize_glyph(mb, (192, 72, 248), (255, 114, 84), mode, (242, 86, 162), 0.44)
    ov, do = _new_rgba()
    do.rounded_rectangle((128, 128, 256, 256), radius=34, outline=(255, 255, 255, 242), width=13)
    do.ellipse((CX - 34, CY - 34, CX + 34, CY + 34), outline=(255, 255, 255, 242), width=13)
    do.ellipse((226, 146, 244, 164), fill=(255, 255, 255, 245))
    return _layer_comp(bg, ov)


def _g_drive(mode: str, acc: RGB) -> Image.Image:
    ov, do = _new_rgba()
    do.polygon([(164, 114), (220, 114), (284, 224), (228, 224)], fill=(255, 204, 52, 240))
    do.polygon([(164, 114), (192, 164), (128, 272), (100, 224)], fill=(52, 196, 102, 240))
    do.polygon([(128, 272), (256, 272), (284, 224), (156, 224)], fill=(56, 142, 252, 240))
    return ov


def _g_play(mode: str, acc: RGB) -> Image.Image:
    ov, do = _new_rgba()
    do.polygon([(122, 104), (274, 192), (122, 280)], fill=(56, 192, 248, 238))
    do.polygon([(122, 104), (222, 162), (186, 192)], fill=(64, 222, 124, 238))
    do.polygon([(122, 280), (222, 222), (186, 192)], fill=(248, 78, 86, 238))
    do.polygon([(222, 162), (274, 192), (222, 222), (186, 192)], fill=(255, 206, 62, 244))
    return ov


def _g_ring_badge(mode: str, acc: RGB, c1: RGB, c2: RGB, kind: str) -> Image.Image:
    """Crisp minimalist geometric glass glyphs for secondary Huawei & utility apps."""
    m, d = _new_mask()
    if kind == "mirror":
        d.ellipse((114, 96, 270, 252), fill=255)
        d.rounded_rectangle((176, 240, 208, 286), radius=10, fill=255)
        base = _stylize_glyph(m, c1, c2, mode, c1, 0.34)
        ov, do = _new_rgba()
        do.ellipse((128, 110, 256, 238), fill=(198, 230, 255, 195))
        do.line((150, 196, 210, 136), fill=(255, 255, 255, 210), width=12)
        do.line((178, 206, 228, 156), fill=(255, 255, 255, 150), width=7)
        return _layer_comp(base, ov)
    if kind == "remote":
        d.rounded_rectangle((140, 96, 244, 286), radius=34, fill=255)
        r = _stylize_glyph(m, c1, c2, mode, c1, 0.34)
        ov, do = _new_rgba()
        do.ellipse((174, 122, 210, 158), fill=(255, 92, 92, 240))
        do.ellipse((160, 174, 224, 238), outline=(255, 255, 255, 215), width=8)
        do.ellipse((182, 196, 202, 216), fill=(255, 255, 255, 235))
        return _layer_comp(r, ov)
    if kind == "backup":
        d.arc((108, 108, 276, 276), 45, 325, fill=255, width=26)
        d.polygon([(246, 110), (288, 146), (234, 160)], fill=255)
        return _stylize_glyph(m, c1, c2, mode, c1, 0.38)
    if kind == "id":
        d.ellipse((146, 108, 238, 200), fill=255)
        d.pieslice((106, 206, 278, 326), 180, 360, fill=255)
        return _stylize_glyph(m, c1, c2, mode, c1, 0.38)
    if kind == "scanner":
        # Rounded QR / AI lens reticle
        for sx, sy, ax, ay in [
            (108, 108, 1, 1), (276, 108, -1, 1), (108, 276, 1, -1), (276, 276, -1, -1)
        ]:
            d.line([(sx, sy + ay * 46), (sx, sy), (sx + ax * 46, sy)], fill=255, width=18, joint="curve")
        d.rounded_rectangle((112, CY - 8, 272, CY + 8), radius=8, fill=255)
        return _stylize_glyph(m, c1, c2, mode, c1, 0.42)
    if kind == "screenrec":
        d.rounded_rectangle((98, 122, 286, 262), radius=34, fill=255)
        b = _stylize_glyph(m, c1, c2, mode, c1, 0.36)
        ov, do = _new_rgba()
        do.ellipse((CX - 38, CY - 38, CX + 38, CY + 38), outline=(255, 255, 255, 235), width=9)
        do.ellipse((CX - 22, CY - 22, CX + 22, CY + 22), fill=(255, 72, 82, 250))
        return _layer_comp(b, ov)
    if kind == "radio":
        d.rounded_rectangle((98, 140, 286, 268), radius=28, fill=255)
        d.line((130, 142, 246, 98), fill=255, width=12)
        b = _stylize_glyph(m, c1, c2, mode, c1, 0.36)
        ov, do = _new_rgba()
        do.ellipse((124, 174, 192, 242), fill=(255, 255, 255, 215))
        for y in (180, 202, 224):
            do.rounded_rectangle((212, y, 262, y + 10), radius=5, fill=(255, 255, 255, 200))
        return _layer_comp(b, ov)
    if kind == "balance":
        d.polygon([(124, 108), (260, 108), (CX + 16, CY), (260, 276), (124, 276), (CX - 16, CY)], fill=255)
        return _stylize_glyph(m, c1, c2, mode, c1, 0.40)
    if kind == "celia":
        # Luminous layered AI orb
        ov, do = _new_rgba()
        do.ellipse((100, 100, 284, 284), fill=(*c2, 210))
        do.ellipse((118, 114, 266, 262), fill=(*c1, 210))
        do.ellipse((142, 134, 244, 236), fill=(192, 236, 255, 195))
        do.ellipse((158, 148, 212, 202), fill=(255, 255, 255, 185))
        return ov
    if kind == "videocall":
        d.rounded_rectangle((94, 134, 232, 250), radius=28, fill=255)
        d.polygon([(224, 174), (290, 142), (290, 242), (224, 210)], fill=255)
        return _stylize_glyph(m, c1, c2, mode, c1, 0.42)
    if kind == "clone":
        d.rounded_rectangle((102, 106, 194, 252), radius=20, fill=255)
        d.rounded_rectangle((190, 132, 282, 278), radius=20, fill=255)
        return _stylize_glyph(m, c1, c2, mode, c1, 0.38)
    if kind == "sim":
        d.polygon([(126, 100), (224, 100), (262, 138), (262, 282), (126, 282)], fill=255)
        b = _stylize_glyph(m, c1, c2, mode, c1, 0.34)
        ov, do = _new_rgba()
        do.rounded_rectangle((150, 168, 236, 248), radius=12, outline=(255, 255, 255, 225), width=6)
        do.line((150, 208, 236, 208), fill=(255, 255, 255, 200), width=5)
        do.line((193, 168, 193, 248), fill=(255, 255, 255, 200), width=5)
        return _layer_comp(b, ov)
    if kind == "download":
        d.rounded_rectangle((176, 102, 208, 218), radius=12, fill=255)
        d.polygon([(132, 186), (CX, 252), (252, 186)], fill=255)
        d.rounded_rectangle((112, 256, 272, 278), radius=11, fill=255)
        return _stylize_glyph(m, c1, c2, mode, c1, 0.40)
    if kind == "bolt":
        d.polygon([(206, 94), (120, 204), (186, 204), (170, 290), (264, 174), (196, 174)], fill=255)
        return _stylize_glyph(m, c1, c2, mode, c1, 0.48)
    if kind == "globe":
        d.ellipse((100, 100, 284, 284), fill=255)
        b = _stylize_glyph(m, c1, c2, mode, c1, 0.38)
        ov, do = _new_rgba()
        do.ellipse((146, 104, 238, 280), outline=(255, 255, 255, 195), width=7)
        do.line((104, CY, 280, CY), fill=(255, 255, 255, 195), width=7)
        do.line((116, 146, 268, 146), fill=(255, 255, 255, 155), width=5)
        do.line((116, 238, 268, 238), fill=(255, 255, 255, 155), width=5)
        return _layer_comp(b, ov)
    if kind == "pen":
        d.polygon([(252, 100), (284, 132), (154, 262), (108, 276), (122, 230)], fill=255)
        return _stylize_glyph(m, c1, c2, mode, c1, 0.40)
    if kind == "thermo":
        d.rounded_rectangle((170, 96, 214, 230), radius=22, fill=255)
        d.ellipse((146, 202, 238, 288), fill=255)
        return _stylize_glyph(m, c1, c2, mode, c1, 0.42)
    if kind == "star":
        d.polygon(_star_poly(CX, CY, 94, 42, 5), fill=255)
        return _stylize_glyph(m, c1, c2, mode, c1, 0.44)
    if kind == "crown":
        d.polygon([(104, 246), (104, 144), (154, 190), (CX, 118), (230, 190), (280, 144), (280, 246)], fill=255)
        return _stylize_glyph(m, c1, c2, mode, c1, 0.44)
    if kind == "hex":
        d.polygon(_regular_poly(CX, CY, 92, 6, 0), fill=255)
        d.ellipse((CX - 34, CY - 34, CX + 34, CY + 34), fill=0)
        return _stylize_glyph(m, c1, c2, mode, c1, 0.40)
    if kind == "share":
        d.ellipse((214, 102, 272, 160), fill=255)
        d.ellipse((110, 162, 168, 220), fill=255)
        d.ellipse((214, 224, 272, 282), fill=255)
        d.line((152, 182, 232, 136), fill=255, width=16)
        d.line((152, 200, 232, 248), fill=255, width=16)
        return _stylize_glyph(m, c1, c2, mode, c1, 0.40)
    if kind == "print":
        d.rounded_rectangle((136, 104, 248, 164), radius=12, fill=255)
        d.rounded_rectangle((96, 152, 288, 236), radius=24, fill=255)
        b = _stylize_glyph(m, c1, c2, mode, c1, 0.34)
        ov, do = _new_rgba()
        do.rounded_rectangle((138, 206, 246, 276), radius=10, fill=(248, 252, 255, 242))
        do.rounded_rectangle((156, 226, 228, 235), radius=4, fill=(102, 118, 142, 190))
        do.rounded_rectangle((156, 246, 212, 255), radius=4, fill=(102, 118, 142, 190))
        return _layer_comp(b, ov)
    if kind == "cone":
        # VLC-style striped traffic cone
        d.polygon([(CX - 18, 104), (CX + 18, 104), (266, 258), (118, 258)], fill=255)
        d.rounded_rectangle((100, 246, 284, 276), radius=12, fill=255)
        b = _stylize_glyph(m, (255, 164, 52), (236, 98, 20), mode, c1, 0.42)
        ov, do = _new_rgba()
        do.polygon([(164, 148), (220, 148), (232, 178), (152, 178)], fill=(255, 255, 255, 235))
        do.polygon([(142, 204), (242, 204), (254, 232), (130, 232)], fill=(255, 255, 255, 235))
        return _layer_comp(b, ov)
    if kind == "leaf":
        d.pieslice((104, 104, 290, 290), 180, 270, fill=255)
        d.pieslice((94, 94, 280, 280), 0, 90, fill=255)
        d.polygon([(112, 268), (268, 112), (242, 242)], fill=255)
        return _stylize_glyph(m, c1, c2, mode, c1, 0.42)
    if kind == "wave_s":
        d.arc((116, 112, 244, 234), 140, 340, fill=255, width=28)
        d.arc((140, 150, 268, 272), 320, 160, fill=255, width=28)
        return _stylize_glyph(m, c1, c2, mode, c1, 0.44)
    if kind == "layers":
        d.polygon([(CX, 106), (278, 152), (CX, 198), (106, 152)], fill=255)
        l1 = _stylize_glyph(m, c1, c2, mode, c1, 0.35)
        ov, do = _new_rgba()
        do.line([(114, 194), (CX, 236), (270, 194)], fill=(*c1, 225), width=16, joint="curve")
        do.line([(114, 232), (CX, 274), (270, 232)], fill=(*c2, 215), width=16, joint="curve")
        return _layer_comp(l1, ov)
    if kind == "music_disc":
        d.ellipse((100, 100, 284, 284), fill=255)
        b = _stylize_glyph(m, c1, c2, mode, c1, 0.44)
        ov, do = _new_rgba()
        do.ellipse((CX - 54, CY - 54, CX + 54, CY + 54), outline=(255, 255, 255, 225), width=10)
        do.polygon([(176, 162), (226, 192), (176, 222)], fill=(255, 255, 255, 245))
        return _layer_comp(b, ov)
    if kind == "doc":
        d.rounded_rectangle((116, 98, 268, 286), radius=22, fill=255)
        b = _stylize_glyph(m, c1, c2, mode, c1, 0.38)
        ov, do = _new_rgba()
        for y, w in [(152, 92), (184, 92), (216, 92), (248, 58)]:
            do.rounded_rectangle((146, y, 146 + w, y + 12), radius=6, fill=(255, 255, 255, 235))
        return _layer_comp(b, ov)
    if kind == "chat_bubbles":
        d.ellipse((102, 108, 246, 228), fill=255)
        b1 = _stylize_glyph(m, c1, c2, mode, c1, 0.32)
        m2, d2 = _new_mask()
        d2.ellipse((142, 164, 282, 276), fill=255)
        b2 = _stylize_glyph(m2, (245, 250, 255), (195, 218, 248), mode, (200, 225, 255), 0.16)
        return _layer_comp(b1, b2)
    if kind == "key":
        d.ellipse((102, 144, 194, 236), fill=255)
        d.ellipse((128, 170, 168, 210), fill=0)
        d.rounded_rectangle((178, 176, 284, 204), radius=10, fill=255)
        d.rounded_rectangle((230, 198, 254, 234), radius=8, fill=255)
        d.rounded_rectangle((260, 198, 282, 224), radius=8, fill=255)
        return _stylize_glyph(m, c1, c2, mode, c1, 0.40)
    if kind == "chevron_up":
        d.polygon([(CX, 100), (268, 266), (222, 266), (CX, 178), (162, 266), (116, 266)], fill=255)
        return _stylize_glyph(m, c1, c2, mode, c1, 0.44)
    if kind == "radar":
        d.ellipse((102, 102, 282, 282), fill=255)
        d.ellipse((124, 124, 260, 260), fill=0)
        d.ellipse((148, 148, 236, 236), fill=255)
        d.ellipse((168, 168, 216, 216), fill=0)
        d.ellipse((CX - 14, CY - 14, CX + 14, CY + 14), fill=255)
        return _stylize_glyph(m, c1, c2, mode, c1, 0.42)
    if kind == "translate":
        d.rounded_rectangle((100, 110, 224, 226), radius=24, fill=255)
        b1 = _stylize_glyph(m, c1, c2, mode, c1, 0.34)
        m2, d2 = _new_mask()
        d2.rounded_rectangle((160, 160, 284, 274), radius=24, fill=255)
        b2 = _stylize_glyph(m2, (242, 247, 255), (192, 208, 232), mode, (200, 220, 255), 0.14)
        ov, do = _new_rgba()
        f = load_inter_font("Bold", 62)
        do.text((136, 128), "A", font=f, fill=(255, 255, 255, 245))
        do.text((196, 180), "Z", font=f, fill=(38, 96, 212, 235))
        return _layer_comp(b1, b2, ov)
    if kind == "x_mark":
        # Geometric double-struck X logo (avoids missing Unicode U+1D54F glyph in Inter)
        d.polygon([(112, 112), (162, 112), (272, 272), (222, 272)], fill=255)
        d.polygon([(130, 126), (150, 126), (254, 258), (234, 258)], fill=0)
        d.polygon([(246, 112), (270, 112), (138, 272), (114, 272)], fill=255)
        t_col = (248, 250, 255) if mode == "dark" else (34, 42, 58)
        b_col = (182, 198, 222) if mode == "dark" else (14, 18, 28)
        return _stylize_glyph(m, t_col, b_col, mode, t_col, 0.22)
    if kind == "hash_slack":
        ov, do = _new_rgba()
        do.rounded_rectangle((162, 102, 184, 182), radius=11, fill=(54, 197, 240, 245))
        do.rounded_rectangle((102, 162, 182, 184), radius=11, fill=(54, 197, 240, 245))
        do.rounded_rectangle((200, 102, 222, 182), radius=11, fill=(46, 182, 125, 245))
        do.rounded_rectangle((202, 162, 282, 184), radius=11, fill=(46, 182, 125, 245))
        do.rounded_rectangle((200, 202, 222, 282), radius=11, fill=(236, 178, 46, 245))
        do.rounded_rectangle((202, 200, 282, 222), radius=11, fill=(236, 178, 46, 245))
        do.rounded_rectangle((162, 202, 184, 282), radius=11, fill=(224, 30, 90, 245))
        do.rounded_rectangle((102, 200, 182, 222), radius=11, fill=(224, 30, 90, 245))
        return ov
    if kind == "discord":
        d.rounded_rectangle((104, 134, 280, 248), radius=48, fill=255)
        b = _stylize_glyph(m, (124, 138, 255), (84, 98, 242), mode, c1, 0.44)
        ov, do = _new_rgba()
        do.ellipse((142, 176, 172, 206), fill=(255, 255, 255, 248))
        do.ellipse((212, 176, 242, 206), fill=(255, 255, 255, 248))
        return _layer_comp(b, ov)
    if kind == "github":
        d.ellipse((100, 102, 284, 286), fill=255)
        b = _stylize_glyph(m, (226, 234, 248) if mode == "dark" else (52, 60, 74), (146, 158, 178) if mode == "dark" else (24, 28, 38), mode, (180, 196, 230), 0.25)
        ov, do = _new_rgba()
        c_in = (16, 22, 34, 245) if mode == "dark" else (248, 250, 255, 245)
        do.ellipse((136, 146, 248, 238), fill=c_in)
        do.polygon([(142, 162), (148, 126), (176, 148)], fill=c_in)
        do.polygon([(242, 162), (236, 126), (208, 148)], fill=c_in)
        do.rounded_rectangle((164, 224, 220, 284), radius=16, fill=c_in)
        return _layer_comp(b, ov)
    if kind == "reddit":
        d.ellipse((100, 100, 284, 284), fill=255)
        b = _stylize_glyph(m, (255, 108, 56), (236, 54, 18), mode, c1, 0.44)
        ov, do = _new_rgba()
        do.ellipse((134, 162, 250, 244), fill=(255, 255, 255, 248))
        do.ellipse((158, 188, 178, 208), fill=(255, 76, 32, 248))
        do.ellipse((206, 188, 226, 208), fill=(255, 76, 32, 248))
        do.line((CX, 162, 210, 128, 234, 134), fill=(255, 255, 255, 245), width=8)
        do.ellipse((228, 124, 248, 144), fill=(255, 255, 255, 248))
        return _layer_comp(b, ov)
    if kind == "tiktok":
        d.rounded_rectangle((184, 104, 212, 238), radius=12, fill=255)
        d.arc((122, 184, 212, 274), 0, 270, fill=255, width=28)
        d.arc((184, 96, 274, 176), 90, 180, fill=255, width=28)
        base_c = _stylize_glyph(m, (72, 244, 238), (38, 212, 226), mode, (72, 244, 238), 0.30)
        base_r = _stylize_glyph(m, (255, 62, 114), (228, 28, 86), mode, (255, 62, 114), 0.30)
        base_w = _stylize_glyph(m, (252, 254, 255) if mode == "dark" else (24, 28, 38), (226, 232, 244) if mode == "dark" else (12, 16, 24), mode, (255, 255, 255), 0.14)
        canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        canvas.alpha_composite(base_c, (-8, -6))
        canvas.alpha_composite(base_r, (8, 6))
        canvas.alpha_composite(base_w, (0, 0))
        return canvas
    if kind == "signal":
        d.ellipse((116, 116, 268, 268), fill=255)
        d.polygon([(128, 236), (112, 276), (162, 258)], fill=255)
        b = _stylize_glyph(m, (92, 168, 255), (42, 108, 242), mode, c1, 0.42)
        ov, do = _new_rgba()
        for i in range(12):
            a0 = i * 30 + 6
            do.arc((98, 98, 286, 286), a0, a0 + 18, fill=(140, 202, 255, 225), width=8)
        return _layer_comp(b, ov)
    if kind == "firefox":
        d.ellipse((104, 104, 280, 280), fill=255)
        globe = _stylize_glyph(m, (124, 108, 255), (68, 52, 212), mode, (118, 98, 255), 0.35)
        mf, df = _new_mask()
        df.arc((96, 96, 288, 288), 340, 235, fill=255, width=42)
        flame = _stylize_glyph(mf, (255, 198, 58), (255, 86, 48), mode, (255, 128, 48), 0.42)
        return _layer_comp(globe, flame)
    if kind == "owl":
        d.rounded_rectangle((108, 126, 276, 268), radius=64, fill=255)
        d.polygon([(112, 152), (126, 108), (168, 134)], fill=255)
        d.polygon([(272, 152), (258, 108), (216, 134)], fill=255)
        b = _stylize_glyph(m, (112, 238, 62), (68, 192, 22), mode, c1, 0.44)
        ov, do = _new_rgba()
        do.ellipse((128, 154, 186, 214), fill=(255, 255, 255, 248))
        do.ellipse((198, 154, 256, 214), fill=(255, 255, 255, 248))
        do.ellipse((148, 174, 172, 198), fill=(24, 32, 24, 248))
        do.ellipse((212, 174, 236, 198), fill=(24, 32, 24, 248))
        do.polygon([(CX - 14, 206), (CX + 14, 206), (CX, 234)], fill=(255, 188, 36, 250))
        return _layer_comp(b, ov)

    # Default diamond crystal emblem
    d.polygon([(CX, 98), (282, CY), (CX, 286), (102, CY)], fill=255)
    return _stylize_glyph(m, c1, c2, mode, c1, 0.40)


# ─── Master Icon Specification Catalog ────────────────────────────────────────
# (package_filename_no_ext, display_label, category, accent_rgb, drawer_fn)

def get_icon_catalog() -> List[Tuple[str, str, str, RGB, Callable[[str, RGB], Image.Image]]]:
    return [
        # ── Core Huawei EMUI 12 System Icons (including multi-activity classes) ──
        ("com.android.contacts.activities.DialtactsActivity", "Phone", "system", (44, 216, 108), _g_phone),
        ("com.android.contacts.activities.PeopleActivity", "Contacts", "system", (102, 152, 235), _g_contacts),
        ("com.android.contacts", "Contacts (Pkg)", "system", (102, 152, 235), _g_contacts),
        ("com.android.phone", "Dialer", "system", (44, 216, 108), _g_phone),
        ("com.android.mms", "Messages", "system", (46, 222, 114), _g_messages),
        ("com.huawei.camera", "Camera", "system", (142, 172, 218), _g_camera),
        ("com.android.gallery3d", "Gallery", "system", (248, 128, 156), _g_gallery),
        ("com.huawei.photos", "Photos (HW)", "system", (248, 128, 156), _g_gallery),
        ("com.android.settings", "Settings", "system", (132, 154, 190), _g_settings),
        ("com.android.calendar", "Calendar", "system", (245, 78, 86), _g_calendar_static),
        ("com.huawei.calendar", "Calendar (HW)", "system", (245, 78, 86), _g_calendar_static),
        ("com.android.deskclock", "Clock", "system", (255, 158, 56), _g_clock_static),
        ("com.huawei.deskclock", "Clock (HW)", "system", (255, 158, 56), _g_clock_static),
        ("com.huawei.calculator", "Calculator", "system", (255, 159, 46), _g_calculator),
        ("com.android.calculator2", "Calculator (AOSP)", "system", (255, 159, 46), _g_calculator),
        ("com.huawei.hidisk", "Files", "system", (58, 162, 255), _g_files),
        ("com.huawei.filemanager", "File Manager", "system", (58, 162, 255), _g_files),
        ("com.android.mediacenter", "Music", "system", (252, 72, 112), _g_music),
        ("com.huawei.music", "Music (HW)", "system", (252, 72, 112), _g_music),
        ("com.huawei.himovie.overseas", "Video", "system", (245, 88, 98), _g_video),
        ("com.huawei.himovie", "Video (CN)", "system", (245, 88, 98), _g_video),
        ("com.android.browser", "Browser", "system", (46, 158, 255), _g_browser),
        ("com.huawei.browser", "Huawei Browser", "system", (46, 158, 255), _g_browser),
        ("com.android.email", "Email", "system", (56, 154, 255), _g_mail),
        ("com.huawei.email", "Email (HW)", "system", (56, 154, 255), _g_mail),
        ("com.example.android.notepad", "Notepad", "system", (255, 198, 56), _g_notepad),
        ("com.huawei.notepad", "Notepad (HW)", "system", (255, 198, 56), _g_notepad),
        ("com.huawei.android.totemweather", "Weather", "system", (76, 186, 255), _g_weather),
        ("com.android.soundrecorder", "Recorder", "system", (255, 88, 96), _g_recorder),
        ("com.huawei.soundrecorder", "Recorder (HW)", "system", (255, 88, 96), _g_recorder),
        ("com.huawei.compass", "Compass", "system", (255, 92, 86), _g_compass),
        ("com.huawei.mirror", "Mirror", "system", (118, 206, 255), lambda m, a: _g_ring_badge(m, a, (206, 224, 248), (114, 146, 196), "mirror")),
        ("com.huawei.android.thememanager", "Themes", "system", (166, 124, 255), _g_themes),
        ("com.huawei.appmarket", "AppGallery", "system", (245, 68, 76), lambda m, a: _g_bag(m, a, (255, 96, 102), (218, 38, 52))),
        ("com.huawei.systemmanager", "Optimizer", "system", (52, 178, 255), lambda m, a: _g_shield(m, a, True)),
        ("com.huawei.health", "Health", "system", (255, 78, 108), _g_heart),
        ("com.huawei.wallet", "Wallet", "system", (84, 156, 242), _g_wallet),
        ("com.huawei.hicloud", "Cloud", "system", (64, 168, 255), _g_cloud),
        ("com.huawei.android.ds", "Cloud Drive", "system", (64, 168, 255), _g_cloud),
        ("com.huawei.gameassistant", "Game Suite", "system", (132, 102, 255), _g_gamepad),
        ("com.huawei.gamebox", "GameCenter", "system", (132, 102, 255), _g_gamepad),
        ("com.huawei.hwread.dz", "Books", "system", (255, 162, 54), _g_book),
        ("com.huawei.reader", "Huawei Books", "system", (255, 162, 54), _g_book),
        ("com.huawei.smarthome", "AI Life", "system", (56, 176, 255), _g_home),
        ("com.huawei.myhuawei", "My HUAWEI", "system", (245, 76, 92), lambda m, a: _g_symbol_monogram(m, a, "H", (255, 104, 114), (218, 42, 58), 118, circle_bg=True)),
        ("com.huawei.tips", "Tips", "system", (255, 198, 52), _g_bulb),
        ("com.huawei.membercenter", "Member Center", "system", (245, 186, 68), lambda m, a: _g_ring_badge(m, a, (255, 214, 96), (222, 146, 32), "crown")),
        ("com.huawei.android.remotecontroller", "Smart Remote", "system", (82, 178, 245), lambda m, a: _g_ring_badge(m, a, (112, 196, 255), (42, 118, 224), "remote")),
        ("com.huawei.KoBackup", "Backup", "system", (64, 212, 168), lambda m, a: _g_ring_badge(m, a, (96, 232, 192), (32, 168, 134), "backup")),
        ("com.huawei.hwid", "HUAWEI ID", "system", (84, 148, 255), lambda m, a: _g_ring_badge(m, a, (116, 184, 255), (42, 104, 238), "id")),
        ("com.huawei.scanner", "AI Lens", "system", (72, 198, 255), lambda m, a: _g_ring_badge(m, a, (112, 222, 255), (38, 132, 248), "scanner")),
        ("com.huawei.search", "Petal Search", "system", (248, 92, 118), lambda m, a: _g_search(m, a, (255, 128, 148), (222, 52, 88))),
        ("com.huawei.maps.app", "Petal Maps", "system", (62, 212, 142), _g_pin),
        ("com.huawei.screenrecorder", "Screen Recorder", "system", (255, 86, 98), lambda m, a: _g_ring_badge(m, a, (108, 124, 154), (58, 70, 96), "screenrec")),
        ("com.huawei.android.findmyphone", "Find Device", "system", (66, 214, 152), lambda m, a: _g_ring_badge(m, a, (96, 238, 178), (32, 176, 122), "radar")),
        ("com.huawei.android.FMRadio", "FM Radio", "system", (255, 136, 62), lambda m, a: _g_ring_badge(m, a, (255, 166, 86), (228, 94, 34), "radio")),
        ("com.huawei.parentcontrol", "Digital Balance", "system", (86, 196, 224), lambda m, a: _g_ring_badge(m, a, (112, 224, 242), (42, 146, 198), "balance")),
        ("com.huawei.vassistant", "Celia", "system", (96, 164, 255), lambda m, a: _g_ring_badge(m, a, (96, 196, 255), (124, 92, 255), "celia")),
        ("com.huawei.meetime", "MeeTime", "system", (56, 208, 158), lambda m, a: _g_ring_badge(m, a, (84, 234, 178), (28, 172, 124), "videocall")),
        ("com.huawei.hitouch", "HiTouch", "system", (142, 128, 255), lambda m, a: _g_ring_badge(m, a, (168, 148, 255), (96, 78, 235), "hex")),
        ("com.huawei.clone", "Phone Clone", "system", (58, 178, 255), lambda m, a: _g_ring_badge(m, a, (102, 206, 255), (36, 126, 245), "clone")),
        ("com.hicloud.android.clone", "Clone (Legacy)", "system", (58, 178, 255), lambda m, a: _g_ring_badge(m, a, (102, 206, 255), (36, 126, 245), "clone")),
        ("com.android.stk", "SIM Toolkit", "system", (118, 168, 212), lambda m, a: _g_ring_badge(m, a, (142, 192, 235), (68, 118, 176), "sim")),
        ("com.android.documentsui", "Downloads", "system", (72, 178, 255), lambda m, a: _g_ring_badge(m, a, (112, 208, 255), (38, 126, 248), "download")),
        ("com.huawei.fastapp", "Quick Apps", "system", (255, 176, 52), lambda m, a: _g_ring_badge(m, a, (255, 214, 78), (242, 134, 24), "bolt")),
        ("com.huawei.vmall", "HUAWEI Store", "system", (238, 62, 68), lambda m, a: _g_bag(m, a, (248, 84, 88), (196, 28, 42), "V")),
        ("com.huawei.skytone", "SkyTone", "system", (52, 188, 245), lambda m, a: _g_ring_badge(m, a, (96, 216, 255), (32, 134, 232), "globe")),
        ("com.huawei.stylus.mpenzone", "M-Pen Zone", "system", (142, 124, 255), lambda m, a: _g_ring_badge(m, a, (186, 164, 255), (102, 82, 238), "pen")),
        ("com.huawei.thermometer", "Thermometer", "system", (255, 112, 82), lambda m, a: _g_ring_badge(m, a, (255, 146, 104), (235, 62, 58), "thermo")),
        ("com.huawei.privatespace", "PrivateSpace", "system", (96, 142, 245), lambda m, a: _g_shield(m, a, False, True)),
        ("com.huawei.fans", "Community", "system", (255, 122, 92), lambda m, a: _g_ring_badge(m, a, (255, 152, 112), (235, 76, 72), "star")),
        ("com.huawei.livewallpaper", "Wallpapers", "system", (98, 188, 255), lambda m, a: _g_ring_badge(m, a, (124, 214, 255), (82, 112, 248), "layers")),
        ("com.huawei.motionservice", "Shortcuts", "system", (102, 212, 235), lambda m, a: _g_ring_badge(m, a, (118, 232, 248), (64, 132, 248), "layers")),
        ("com.huawei.securitymgr", "Password Vault", "system", (92, 168, 255), lambda m, a: _g_ring_badge(m, a, (132, 202, 255), (42, 116, 238), "key")),
        ("com.huawei.works", "WeLink", "system", (52, 148, 255), lambda m, a: _g_symbol_monogram(m, a, "W", (96, 188, 255), (32, 108, 242), 116, circle_bg=True)),
        ("com.huawei.translator", "Translator", "system", (62, 162, 255), lambda m, a: _g_ring_badge(m, a, (96, 188, 255), (36, 116, 242), "translate")),
        ("com.huawei.printservice", "Huawei Print", "system", (124, 158, 206), lambda m, a: _g_ring_badge(m, a, (168, 194, 228), (88, 116, 158), "print")),
        ("com.huawei.pcassistant", "Huawei Share", "system", (62, 196, 255), lambda m, a: _g_ring_badge(m, a, (102, 218, 255), (38, 132, 248), "share")),
        ("com.huawei.hifolder", "AppAdvisor", "system", (104, 196, 162), lambda m, a: _g_ring_badge(m, a, (128, 224, 186), (48, 162, 128), "chat_bubbles")),
        ("com.huawei.ohos.famanager", "Service Center", "system", (86, 166, 255), lambda m, a: _g_ring_badge(m, a, (116, 194, 255), (46, 116, 242), "hex")),
        # ── NEW EMUI 12.0 Mandatory Static Icons ──
        ("com.huawei.educenter", "EduCenter", "system_emui12", (66, 148, 255), _g_edu),
        ("com.huawei.ar.measure", "AR Measure", "system_emui12", (72, 192, 255), _g_ar_measure),
        ("com.huawei.welinknow", "Link Now", "system_emui12", (56, 204, 216), _g_link_now),

        # ── Priority Third-Party Applications (Section 7) ──
        ("com.whatsapp", "WhatsApp", "priority", (42, 214, 106), _g_whatsapp),
        ("org.telegram.messenger", "Telegram", "priority", (48, 172, 248), _g_telegram),
        ("com.spotify.music", "Spotify", "priority", (36, 218, 102), _g_spotify),
        ("com.android.chrome", "Chrome", "priority", (72, 156, 252), _g_chrome),
        ("com.google.android.youtube", "YouTube", "priority", (248, 48, 52), _g_youtube),

        # ── Google Mobile Services (Huawei P30 Global shipped with GMS) ──
        ("com.google.android.gm", "Gmail", "google", (242, 74, 68), _g_gmail),
        ("com.google.android.apps.maps", "Google Maps", "google", (64, 198, 122), lambda m, a: _g_pin(m, a, (92, 178, 255), (48, 196, 108))),
        ("com.google.android.apps.photos", "Google Photos", "google", (96, 168, 255), _g_gallery),
        ("com.google.android.apps.docs", "Google Drive", "google", (66, 166, 248), _g_drive),
        ("com.android.vending", "Play Store", "google", (58, 196, 242), _g_play),
        ("com.google.android.googlequicksearchbox", "Google", "google", (66, 148, 252), lambda m, a: _g_symbol_monogram(m, a, "G", (96, 172, 255), (52, 196, 118), 144)),
        ("com.google.android.keep", "Google Keep", "google", (255, 202, 52), _g_bulb),
        ("com.google.android.apps.tachyon", "Google Meet", "google", (52, 196, 128), lambda m, a: _g_ring_badge(m, a, (68, 218, 142), (42, 142, 248), "videocall")),
        ("com.google.android.apps.translate", "Translate", "google", (66, 146, 248), lambda m, a: _g_ring_badge(m, a, (88, 164, 255), (42, 108, 232), "translate")),
        ("com.google.android.apps.docs.editors.docs", "Google Docs", "google", (58, 142, 252), lambda m, a: _g_ring_badge(m, a, (96, 172, 255), (42, 112, 238), "doc")),
        ("com.google.android.apps.youtube.music", "YT Music", "google", (248, 54, 62), lambda m, a: _g_ring_badge(m, a, (255, 82, 86), (218, 24, 38), "music_disc")),
        ("com.google.android.calendar", "G Calendar", "google", (66, 148, 252), _g_calendar_static),

        # ── Popular Third-Party Applications ──
        ("com.instagram.android", "Instagram", "thirdparty", (238, 86, 162), _g_instagram),
        ("com.twitter.android", "X", "thirdparty", (162, 176, 198), lambda m, a: _g_ring_badge(m, a, (244, 248, 255), (178, 192, 214), "x_mark")),
        ("com.zhiliaoapp.musically", "TikTok", "thirdparty", (248, 72, 124), lambda m, a: _g_ring_badge(m, a, (72, 244, 238), (255, 62, 114), "tiktok")),
        ("com.discord", "Discord", "thirdparty", (104, 118, 252), lambda m, a: _g_ring_badge(m, a, (124, 138, 255), (84, 98, 242), "discord")),
        ("com.reddit.frontpage", "Reddit", "thirdparty", (255, 84, 34), lambda m, a: _g_ring_badge(m, a, (255, 108, 56), (236, 54, 18), "reddit")),
        ("com.netflix.mediaclient", "Netflix", "thirdparty", (236, 32, 42), lambda m, a: _g_symbol_monogram(m, a, "N", (255, 62, 70), (196, 16, 28), 152, "Bold")),
        ("notion.id", "Notion", "thirdparty", (164, 176, 198), lambda m, a: _g_symbol_monogram(m, a, "N", (246, 249, 255) if m == "dark" else (28, 34, 46), (194, 206, 224) if m == "dark" else (16, 20, 28), 132, "SemiBold")),
        ("com.github.android", "GitHub", "thirdparty", (152, 168, 198), lambda m, a: _g_ring_badge(m, a, (226, 234, 248), (146, 158, 178), "github")),
        ("com.Slack", "Slack", "thirdparty", (128, 176, 242), lambda m, a: _g_ring_badge(m, a, (54, 197, 240), (224, 30, 90), "hash_slack")),
        ("com.linkedin.android", "LinkedIn", "thirdparty", (28, 126, 214), lambda m, a: _g_symbol_monogram(m, a, "in", (68, 168, 252), (16, 102, 196), 124, "Bold", True)),
        ("com.ubercab", "Uber", "thirdparty", (142, 158, 182), lambda m, a: _g_symbol_monogram(m, a, "U", (248, 250, 255) if m == "dark" else (24, 30, 42), (188, 198, 214) if m == "dark" else (12, 14, 22), 132, "Medium")),
        ("us.zoom.videomeetings", "Zoom", "thirdparty", (46, 148, 255), lambda m, a: _g_ring_badge(m, a, (92, 184, 255), (32, 122, 248), "videocall")),
        ("org.thoughtcrime.securesms", "Signal", "thirdparty", (58, 134, 252), lambda m, a: _g_ring_badge(m, a, (92, 168, 255), (42, 108, 242), "signal")),
        ("org.videolan.vlc", "VLC", "thirdparty", (255, 134, 34), lambda m, a: _g_ring_badge(m, a, (255, 164, 52), (236, 98, 20), "cone")),
        ("com.niksoftware.snapseed", "Snapseed", "thirdparty", (78, 208, 102), lambda m, a: _g_ring_badge(m, a, (112, 236, 132), (42, 174, 72), "leaf")),
        ("com.shazam.android", "Shazam", "thirdparty", (42, 156, 255), lambda m, a: _g_ring_badge(m, a, (88, 196, 255), (24, 118, 248), "wave_s")),
        ("org.mozilla.firefox", "Firefox", "thirdparty", (255, 132, 56), lambda m, a: _g_ring_badge(m, a, (255, 198, 58), (255, 86, 48), "firefox")),
        ("com.brave.browser", "Brave", "thirdparty", (255, 102, 42), lambda m, a: _g_shield(m, (255, 112, 52), False, False)),
        ("com.microsoft.office.outlook", "Outlook", "thirdparty", (42, 142, 242), lambda m, a: _g_symbol_monogram(m, a, "O", (86, 182, 255), (22, 108, 218), 124, "Bold", True)),
        ("com.duolingo", "Duolingo", "thirdparty", (92, 224, 48), lambda m, a: _g_ring_badge(m, a, (112, 238, 62), (68, 192, 22), "owl")),
        ("com.strava", "Strava", "thirdparty", (252, 92, 34), lambda m, a: _g_ring_badge(m, a, (255, 128, 64), (236, 62, 18), "chevron_up")),
    ]


def build_icon_pack(out_dir: str, mode: str, ninepatch_src_dir: str | None = None) -> List[dict]:
    """Generate complete EMUI 12.0 'icons' directory for dark or light Liquid Glass mode."""
    os.makedirs(out_dir, exist_ok=True)
    catalog = get_icon_catalog()
    records: List[dict] = []

    # Distinct pixel signature counter? Ensure distinct apps don't get identical bytes (Huawei review rule).
    # For legitimate legacy/alias packages pointing to the same Huawei app, keep identical visual style.
    for pkg, label, cat, accent, drawer in catalog:
        plate = render_glass_squircle(mode=mode, accent_rgb=accent, size=S, ss=1, tint_strength=0.36)
        glyph = drawer(mode, accent)
        comp = Image.alpha_composite(plate, glyph)
        final = comp.resize((192, 192), Image.Resampling.LANCZOS)
        fpath = os.path.join(out_dir, f"{pkg}.png")
        final.save(fpath, format="PNG", optimize=True)
        records.append({
            "file": f"{pkg}.png",
            "package": pkg,
            "label": label,
            "category": cat,
            "size": [192, 192],
            "bytes": os.path.getsize(fpath),
        })

    # ── Mandatory EMUI 12 Third-Party Fallback Template Grounds ──
    mask = render_squircle_mask(192, body_ratio=0.895, black=True)
    mask.save(os.path.join(out_dir, "icon_mask.png"), optimize=True)
    mask.save(os.path.join(out_dir, "icon_shortcut_mask.png"), optimize=True)

    border = render_glass_squircle(mode=mode, accent_rgb=(140, 196, 255), size=192, ss=2, rim_only=True)
    border.save(os.path.join(out_dir, "icon_border.png"), optimize=True)

    bg01 = render_glass_squircle(mode=mode, accent_rgb=(96, 162, 245), size=192, ss=2, tint_strength=0.22)
    bg01.save(os.path.join(out_dir, "icon_background_01.png"), optimize=True)

    # ── Mandatory EMUI 12 Small & Large Folder Backgrounds (Light & Dark!) ──
    small_light = render_glass_squircle("light", (140, 188, 250), size=192, ss=2, tint_strength=0.14, fill_alpha=0.58)
    small_dark = render_glass_squircle("dark", (96, 160, 248), size=192, ss=2, tint_strength=0.18, fill_alpha=0.56)
    # In pure dark theme, primary small folder is dark; in light/adaptive, primary is light + _dark is dark
    (small_dark if mode == "dark" else small_light).save(
        os.path.join(out_dir, "portal_ring_inner_holo.png"), optimize=True
    )
    small_dark.save(os.path.join(out_dir, "portal_ring_inner_holo_dark.png"), optimize=True)

    # Large folders (NEW EMUI 12 spec: compiled .9.png, design accents strictly inside outer 24px rim!)
    lg_light = render_glass_panel(216, 216, radius=56, mode="light", accent_rgb=(156, 198, 252), fill_alpha=0.54, rim_strength=1.1, inset=2)
    lg_dark = render_glass_panel(216, 216, radius=56, mode="dark", accent_rgb=(92, 154, 245), fill_alpha=0.54, rim_strength=1.15, inset=2)
    src_lg_l = os.path.join(ninepatch_src_dir, "portal_ring_inner_holo_large.9.png") if ninepatch_src_dir else None
    src_lg_d = os.path.join(ninepatch_src_dir, "portal_ring_inner_holo_large_dark.9.png") if ninepatch_src_dir else None
    save_compiled_ninepatch(
        lg_dark if mode == "dark" else lg_light,
        os.path.join(out_dir, "portal_ring_inner_holo_large.9.png"),
        x_divs=[76, 140], y_divs=[76, 140], padding=(24, 24, 24, 24),
        source_out_path=src_lg_l,
    )
    save_compiled_ninepatch(
        lg_dark,
        os.path.join(out_dir, "portal_ring_inner_holo_large_dark.9.png"),
        x_divs=[76, 140], y_divs=[76, 140], padding=(24, 24, 24, 24),
        source_out_path=src_lg_d,
    )

    # NEW EMUI 12: opaque-backed stack tile for lower-right corner of large folders (prevents see-through!)
    stack_bg = render_glass_squircle(
        mode=mode,
        accent_rgb=(110, 165, 242),
        size=192,
        ss=2,
        tint_strength=0.12,
        fill_alpha=1.0,
        shadow_strength=0.35,
    )
    stack_bg.save(os.path.join(out_dir, "icon_stack_largefolder_background.png"), optimize=True)

    # ── Dynamic Icons (Optional EMUI 12 native live Calendar & Analog Clock) ──
    dyn_cal = os.path.join(out_dir, "dynamic_icons", "com.android.calendar")
    os.makedirs(dyn_cal, exist_ok=True)
    cal_plate = render_glass_squircle(mode=mode, accent_rgb=(245, 78, 86), size=S, ss=1, tint_strength=0.22)
    # Clean frosted top red banner leaving spacious center for live system day-number text
    mh, dh = _new_mask()
    dh.rounded_rectangle((28, 28, S - 28, 128), radius=54, fill=255)
    dh.rectangle((28, 82, S - 28, 128), fill=255)
    squircle_clip = render_squircle_mask(S, body_ratio=0.895, black=False).getchannel("A")
    mh = Image.fromarray(np.minimum(np.asarray(mh), np.asarray(squircle_clip)), mode="L")
    banner = _stylize_glyph(mh, (255, 96, 102), (222, 42, 58), mode, (255, 72, 82), 0.25)
    Image.alpha_composite(cal_plate, banner).resize((192, 192), Image.Resampling.LANCZOS).save(
        os.path.join(dyn_cal, "calendar_bg.png"), optimize=True
    )

    dyn_clk = os.path.join(out_dir, "dynamic_icons", "com.android.deskclock")
    os.makedirs(dyn_clk, exist_ok=True)
    clk_plate = render_glass_squircle(mode=mode, accent_rgb=(128, 178, 248), size=S, ss=1, tint_strength=0.22)
    dial_ov, dd = _new_rgba()
    tick_col = (232, 240, 255, 205) if mode == "dark" else (30, 42, 62, 200)
    for i in range(12):
        ang = math.radians(i * 30 - 90)
        r0 = 104 if i % 3 == 0 else 114
        dd.line(
            (CX + r0 * math.cos(ang), CY + r0 * math.sin(ang),
             CX + 128 * math.cos(ang), CY + 128 * math.sin(ang)),
            fill=tick_col, width=8 if i % 3 == 0 else 4,
        )
    Image.alpha_composite(clk_plate, dial_ov).resize((192, 192), Image.Resampling.LANCZOS).save(
        os.path.join(dyn_clk, "ic_deskclock_dial.png"), optimize=True
    )
    hand_col = (248, 252, 255, 250) if mode == "dark" else (22, 30, 46, 245)
    for fname, top_y, bot_y, hw, col in [
        ("ic_deskclock_hour.png", CY - 74, CY + 12, 12, hand_col),
        ("ic_deskclock_minute.png", CY - 108, CY + 14, 9, hand_col),
        ("ic_deskclock_second.png", CY - 118, CY + 24, 4, (255, 148, 48, 252)),
    ]:
        hm, hd = _new_rgba()
        hd.rounded_rectangle((CX - hw // 2, top_y, CX + hw // 2, bot_y), radius=max(2, hw // 2), fill=col)
        if "second" in fname:
            hd.ellipse((CX - 11, CY - 11, CX + 11, CY + 11), fill=(255, 148, 48, 255))
        hm.resize((192, 192), Image.Resampling.LANCZOS).save(os.path.join(dyn_clk, fname), optimize=True)

    return records
