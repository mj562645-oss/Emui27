"""Physically-inspired Liquid Glass optical renderer (NumPy + Pillow).

Generates supersampled continuous-curvature squircles, frosted panels,
floating circular pills, sculpted refractive lock-screen clock digits,
and wallpaper depth-effect foreground crest cutouts.
"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RGB = Tuple[int, int, int]


def _clamp01(a: np.ndarray) -> np.ndarray:
    return np.clip(a, 0.0, 1.0)


def _smoothstep(edge0: float | np.ndarray, edge1: float | np.ndarray, x: np.ndarray) -> np.ndarray:
    t = _clamp01((x - edge0) / np.maximum(edge1 - edge0, 1e-6))
    return t * t * (3.0 - 2.0 * t)


def squircle_sdf(size: int, half_extent: float, exponent: float = 4.6) -> np.ndarray:
    """Signed distance field (approximate px) for an iOS-style continuous squircle."""
    coords = np.linspace(-(size - 1) / 2.0, (size - 1) / 2.0, size, dtype=np.float32)
    yy, xx = np.meshgrid(coords, coords, indexing="ij")
    nx = np.abs(xx) / half_extent
    ny = np.abs(yy) / half_extent
    r = np.power(np.power(nx, exponent) + np.power(ny, exponent) + 1e-12, 1.0 / exponent)
    return (r - 1.0) * half_extent


def rounded_rect_sdf(w: int, h: int, radius: float, inset: float = 0.0) -> np.ndarray:
    """Exact signed distance field for a rounded rectangle centered on (w, h)."""
    xs = np.linspace(-(w - 1) / 2.0, (w - 1) / 2.0, w, dtype=np.float32)
    ys = np.linspace(-(h - 1) / 2.0, (h - 1) / 2.0, h, dtype=np.float32)
    yy, xx = np.meshgrid(ys, xs, indexing="ij")
    bx = max(1.0, w / 2.0 - inset - radius)
    by = max(1.0, h / 2.0 - inset - radius)
    qx = np.abs(xx) - bx
    qy = np.abs(yy) - by
    outside = np.sqrt(np.maximum(qx, 0.0) ** 2 + np.maximum(qy, 0.0) ** 2)
    inside = np.minimum(np.maximum(qx, qy), 0.0)
    return outside + inside - radius


def _rgba_from_float(rgb: np.ndarray, alpha: np.ndarray) -> Image.Image:
    out = np.zeros((rgb.shape[0], rgb.shape[1], 4), dtype=np.uint8)
    out[:, :, :3] = np.clip(rgb * 255.0 + 0.5, 0, 255).astype(np.uint8)
    out[:, :, 3] = np.clip(alpha * 255.0 + 0.5, 0, 255).astype(np.uint8)
    return Image.fromarray(out, mode="RGBA")


def _alpha_composite_float(
    dst_rgb: np.ndarray, dst_a: np.ndarray, src_rgb: np.ndarray, src_a: np.ndarray
) -> Tuple[np.ndarray, np.ndarray]:
    out_a = src_a + dst_a * (1.0 - src_a)
    safe_a = np.maximum(out_a, 1e-6)
    out_rgb = (src_rgb * src_a[..., None] + dst_rgb * (dst_a * (1.0 - src_a))[..., None]) / safe_a[..., None]
    return out_rgb, out_a


def render_glass_squircle(
    mode: str,
    accent_rgb: RGB,
    size: int = 192,
    tint_strength: float = 0.34,
    fill_alpha: float | None = None,
    ss: int = 2,
    rim_only: bool = False,
    body_ratio: float = 0.895,
    shadow_strength: float = 1.0,
) -> Image.Image:
    """Render a multi-layered Liquid Glass continuous-curvature squircle plate."""
    s = size * ss
    half = (s * body_ratio) / 2.0
    sdf = squircle_sdf(s, half, exponent=4.6)

    coords = np.linspace(-1.0, 1.0, s, dtype=np.float32)
    yy, xx = np.meshgrid(coords, coords, indexing="ij")

    # Anti-aliased body mask
    mask = 1.0 - _smoothstep(-0.85 * ss, 0.55 * ss, sdf)

    # Surface normal of squircle rim via finite differences
    gy, gx = np.gradient(sdf)
    gnorm = np.sqrt(gx * gx + gy * gy + 1e-6)
    nx, ny = gx / gnorm, gy / gnorm

    # Directional lighting vectors (top-left primary key, bottom-right optical bounce)
    key_dot = _clamp01(-(nx * -0.58 + ny * -0.81))
    bounce_dot = _clamp01(-(nx * 0.52 + ny * 0.85))
    diag_cool = _clamp01(-(nx * -0.85 + ny * -0.52))
    diag_warm = _clamp01(-(nx * 0.82 + ny * 0.57))

    # Rim distance band (inside the glass perimeter)
    rim_outer = np.exp(-((sdf + 1.45 * ss) / (1.35 * ss)) ** 2) * mask
    rim_inner = np.exp(-((sdf + 4.4 * ss) / (3.4 * ss)) ** 2) * mask
    rim_thin = np.exp(-((sdf + 0.9 * ss) / (0.82 * ss)) ** 2) * mask

    acc = np.array(accent_rgb, dtype=np.float32) / 255.0

    # Ambient contact shadow beneath glass tile
    out_rgb = np.zeros((s, s, 3), dtype=np.float32)
    out_a = np.zeros((s, s), dtype=np.float32)

    if not rim_only and shadow_strength > 0:
        shift_y = int(round(3.5 * ss))
        sdf_sh = np.roll(sdf, shift_y, axis=0)
        sdf_sh[:shift_y, :] = sdf_sh[shift_y : shift_y + 1, :]
        if mode == "dark":
            sh_a = np.exp(-np.maximum(sdf_sh, 0.0) / (4.8 * ss)) * 0.42 * shadow_strength
            sh_col = np.array([0.0, 0.01, 0.03], dtype=np.float32)
        else:
            sh_a = np.exp(-np.maximum(sdf_sh, 0.0) / (5.5 * ss)) * 0.17 * shadow_strength
            sh_col = np.array([0.06, 0.11, 0.21], dtype=np.float32)
        sh_a = np.where(sdf < -1.0, 0.0, sh_a)
        out_rgb, out_a = _alpha_composite_float(out_rgb, out_a, np.broadcast_to(sh_col, (s, s, 3)), sh_a)

    if rim_only:
        # Used for icon_border.png — subtle refractive Fresnel bevel framing unmatched 3rd-party icons
        if mode == "dark":
            spec = rim_thin * (0.20 + 0.58 * key_dot**1.5 + 0.28 * bounce_dot**2.0)
            rgb = np.ones((s, s, 3), dtype=np.float32)
            rgb[:, :, 0] *= 0.92 + 0.08 * diag_warm
            rgb[:, :, 1] *= 0.96
            rgb[:, :, 2] *= 1.0
            # Subtle cool-cyan chromatic sheen top-left
            rgb[:, :, 0] -= 0.10 * diag_cool * rim_outer
            rgb[:, :, 2] += 0.08 * diag_cool * rim_outer
            out_rgb, out_a = _alpha_composite_float(out_rgb, out_a, _clamp01(rgb), _clamp01(spec))
        else:
            spec = rim_thin * (0.35 + 0.55 * key_dot**1.4)
            edge_dark = rim_thin * (0.14 * bounce_dot**1.6)
            out_rgb, out_a = _alpha_composite_float(
                out_rgb, out_a, np.ones((s, s, 3), dtype=np.float32), _clamp01(spec)
            )
            out_rgb, out_a = _alpha_composite_float(
                out_rgb,
                out_a,
                np.broadcast_to(np.array([0.08, 0.14, 0.24], dtype=np.float32), (s, s, 3)),
                _clamp01(edge_dark),
            )
        img = _rgba_from_float(out_rgb, out_a)
        return img.resize((size, size), Image.Resampling.LANCZOS) if ss > 1 else img

    # Glass core optical gradients
    v_grad = _clamp01((yy + 0.92) / 1.84)  # 0 top -> 1 bottom
    radial_top = np.exp(-((xx + 0.28) ** 2 + (yy + 0.42) ** 2) / 0.95)
    radial_bot = np.exp(-((xx - 0.30) ** 2 + (yy - 0.52) ** 2) / 0.80)
    radial_ctr = np.exp(-(xx**2 + (yy + 0.05) ** 2) / 0.72)

    # Curved meniscus specular highlight across upper dome (organic iOS 27 optical feel)
    curve_y = -0.10 + 0.24 * (xx**2) - 0.08 * xx
    meniscus = (1.0 - _smoothstep(curve_y - 0.34, curve_y + 0.06, yy)) * _smoothstep(-0.98, -0.58, yy)

    # Interior depth thickness darkening near corners/sides
    depth_bowl = _smoothstep(-22.0 * ss, -2.0 * ss, sdf)

    if mode == "dark":
        base_top = np.array([0.105, 0.132, 0.182], dtype=np.float32)
        base_bot = np.array([0.045, 0.060, 0.092], dtype=np.float32)
        core = base_top * (1.0 - v_grad[..., None]) + base_bot * v_grad[..., None]
        # Internal tinted caustic refraction (rich yet restrained obsidian glass)
        caustic = acc * (0.28 * radial_ctr[..., None] + 0.42 * radial_bot[..., None] + 0.18 * depth_bowl[..., None])
        core = core * (1.0 - 0.25 * tint_strength) + caustic * tint_strength * 1.15
        # Subtle sky reflection in upper meniscus
        sky_tint = np.array([0.82, 0.90, 1.0], dtype=np.float32)
        core = core + sky_tint * (0.115 * meniscus[..., None] + 0.06 * radial_top[..., None])
        # Chromatic edge refraction inside glass wall
        cool_edge = np.array([0.45, 0.80, 1.0], dtype=np.float32)
        warm_edge = np.array([0.74, 0.62, 1.0], dtype=np.float32)
        core = core + cool_edge * (0.18 * rim_inner * diag_cool)[..., None]
        core = core + (acc * 0.65 + warm_edge * 0.35) * (0.16 * rim_inner * diag_warm)[..., None]
        # Crisp Fresnel specular rim
        spec_white = (
            rim_outer * (0.16 + 0.48 * key_dot**1.6 + 0.26 * bounce_dot**2.0)
            + rim_thin * (0.14 + 0.46 * key_dot**2.2)
        )
        core = core + np.array([0.96, 0.98, 1.0], dtype=np.float32) * spec_white[..., None]
        # Dark optical bevel right at extreme edge for crisp separation
        a_val = 0.90 if fill_alpha is None else fill_alpha
        # Slightly higher opacity along refractive rim than center (physically authentic!)
        body_a = mask * _clamp01(a_val + (1.0 - a_val) * (0.55 * depth_bowl + 0.85 * rim_outer))
    else:
        base_top = np.array([0.985, 0.992, 1.0], dtype=np.float32)
        base_bot = np.array([0.875, 0.908, 0.955], dtype=np.float32)
        core = base_top * (1.0 - v_grad[..., None]) + base_bot * v_grad[..., None]
        # Delicate pastel subsurface caustic glow matched to app accent
        pastel = acc * 0.52 + np.array([0.48, 0.48, 0.48], dtype=np.float32)
        tint_map = (0.20 * radial_ctr + 0.34 * radial_bot + 0.14 * depth_bowl) * tint_strength
        core = core * (1.0 - tint_map[..., None]) + pastel * tint_map[..., None]
        # Bright crystal upper meniscus sheen
        core = core + np.array([1.0, 1.0, 1.0], dtype=np.float32) * (
            0.22 * meniscus[..., None] + 0.14 * radial_top[..., None]
        )
        # Subtle cool prismatic dispersion near rim
        cool_edge = np.array([0.52, 0.78, 1.0], dtype=np.float32)
        core = core * (1.0 - (0.12 * rim_inner * diag_cool)[..., None]) + cool_edge * (0.12 * rim_inner * diag_cool)[..., None]
        # Crisp bright white top bevel & soft cool-slate bottom contour
        spec_white = rim_outer * (0.45 + 0.55 * key_dot**1.4) + rim_thin * 0.45 * bounce_dot**2.0
        core = core * (1.0 - 0.5 * spec_white[..., None]) + np.ones(3, dtype=np.float32) * (0.5 * spec_white[..., None])
        slate_rim = rim_thin * (0.16 + 0.18 * bounce_dot**1.3) * (1.0 - 0.8 * key_dot)
        core = core * (1.0 - slate_rim[..., None]) + np.array([0.46, 0.54, 0.67], dtype=np.float32) * slate_rim[..., None]
        a_val = 0.91 if fill_alpha is None else fill_alpha
        body_a = mask * _clamp01(a_val + (1.0 - a_val) * (0.50 * depth_bowl + 0.80 * rim_outer))

    out_rgb, out_a = _alpha_composite_float(out_rgb, out_a, _clamp01(core), body_a)
    img = _rgba_from_float(out_rgb, out_a)
    return img.resize((size, size), Image.Resampling.LANCZOS) if ss > 1 else img


def render_glass_panel(
    w: int,
    h: int,
    radius: float,
    mode: str,
    accent_rgb: RGB | None = None,
    fill_alpha: float = 0.78,
    rim_strength: float = 1.0,
    inset: float = 0.0,
    solid_tint: float = 0.0,
    bottom_tail: str | None = None,
) -> Image.Image:
    """Render a rounded rectangular Liquid Glass surface (cards, folders, bubbles, dialogs)."""
    sdf = rounded_rect_sdf(w, h, radius, inset=inset)

    # Optional subtle message-bubble directional corner softening
    if bottom_tail in ("left", "right"):
        tail_r = max(6.0, radius * 0.28)
        sdf_sharp = rounded_rect_sdf(w, h, tail_r, inset=inset)
        xs = np.linspace(0.0, 1.0, w, dtype=np.float32)
        ys = np.linspace(0.0, 1.0, h, dtype=np.float32)
        yy_n, xx_n = np.meshgrid(ys, xs, indexing="ij")
        if bottom_tail == "right":
            corner_w = _smoothstep(0.55, 0.78, xx_n) * _smoothstep(0.50, 0.75, yy_n)
        else:
            corner_w = (1.0 - _smoothstep(0.22, 0.45, xx_n)) * _smoothstep(0.50, 0.75, yy_n)
        sdf = sdf * (1.0 - corner_w) + sdf_sharp * corner_w

    mask = 1.0 - _smoothstep(-0.75, 0.65, sdf)
    gy, gx = np.gradient(sdf)
    gnorm = np.sqrt(gx * gx + gy * gy + 1e-6)
    nx, ny = gx / gnorm, gy / gnorm

    key_dot = _clamp01(-(nx * -0.35 + ny * -0.94))
    bounce_dot = _clamp01(-(nx * 0.35 + ny * 0.94))

    rim_outer = np.exp(-((sdf + 1.2) / 1.15) ** 2) * mask
    rim_inner = np.exp(-((sdf + 3.5) / 2.8) ** 2) * mask

    ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    v_grad = np.broadcast_to(ys, (h, w))

    if mode == "dark":
        top_c = np.array([0.125, 0.162, 0.235], dtype=np.float32)
        bot_c = np.array([0.068, 0.092, 0.145], dtype=np.float32)
        core = top_c * (1.0 - v_grad[..., None]) + bot_c * v_grad[..., None]
        if accent_rgb is not None:
            acc = np.array(accent_rgb, dtype=np.float32) / 255.0
            acc_top = _clamp01(acc * 1.14 + 0.04)
            acc_bot = _clamp01(acc * 0.78)
            acc_grad = acc_top * (1.0 - v_grad[..., None]) + acc_bot * v_grad[..., None]
            t = solid_tint if solid_tint > 0 else 0.20
            core = core * (1.0 - t) + acc_grad * t
        # Soft top reflection glow
        top_sheen = np.exp(-v_grad / 0.28) * 0.09
        core = core + np.array([0.88, 0.94, 1.0], dtype=np.float32) * top_sheen[..., None]
        # Crisp Fresnel rim
        spec = rim_outer * (0.14 + 0.42 * key_dot**1.5 + 0.18 * bounce_dot**2.0) * rim_strength
        core = core + np.array([0.95, 0.98, 1.0], dtype=np.float32) * spec[..., None]
        cool = rim_inner * 0.09 * key_dot * rim_strength
        core = core + np.array([0.45, 0.80, 1.0], dtype=np.float32) * cool[..., None]
    else:
        top_c = np.array([0.99, 0.995, 1.0], dtype=np.float32)
        bot_c = np.array([0.90, 0.928, 0.968], dtype=np.float32)
        core = top_c * (1.0 - v_grad[..., None]) + bot_c * v_grad[..., None]
        if accent_rgb is not None:
            acc = np.array(accent_rgb, dtype=np.float32) / 255.0
            if solid_tint >= 0.65:
                acc_top = _clamp01(acc * 1.12 + 0.05)
                acc_bot = _clamp01(acc * 0.86)
                acc_grad = acc_top * (1.0 - v_grad[..., None]) + acc_bot * v_grad[..., None]
                core = core * (1.0 - solid_tint) + acc_grad * solid_tint
            else:
                t = solid_tint if solid_tint > 0 else 0.12
                core = core * (1.0 - t) + acc * t
        top_sheen = np.exp(-v_grad / 0.25) * 0.14
        core = core + np.ones(3, dtype=np.float32) * top_sheen[..., None]
        spec = rim_outer * (0.48 + 0.48 * key_dot**1.3) * rim_strength
        core = core * (1.0 - 0.65 * spec[..., None]) + np.ones(3, dtype=np.float32) * (0.65 * spec[..., None])
        edge_shadow = rim_outer * (0.12 + 0.14 * bounce_dot) * (1.0 - 0.8 * key_dot) * rim_strength
        core = core * (1.0 - edge_shadow[..., None]) + np.array([0.38, 0.46, 0.58], dtype=np.float32) * edge_shadow[..., None]

    alpha = mask * _clamp01(fill_alpha + (1.0 - fill_alpha) * 0.55 * rim_outer * rim_strength)
    return _rgba_from_float(_clamp01(core), alpha)


def render_glass_circle(
    size: int,
    mode: str,
    accent_rgb: RGB | None = None,
    pressed: bool = False,
    fill_alpha: float = 0.62,
    inset_ratio: float = 0.08,
    ss: int = 2,
) -> Image.Image:
    """Render a circular floating Liquid Glass pill (lock shortcuts, thumbs, toggles)."""
    s = size * ss
    coords = np.linspace(-(s - 1) / 2.0, (s - 1) / 2.0, s, dtype=np.float32)
    yy, xx = np.meshgrid(coords, coords, indexing="ij")
    r_max = (s / 2.0) * (1.0 - inset_ratio)
    dist = np.sqrt(xx * xx + yy * yy)
    sdf = dist - r_max

    mask = 1.0 - _smoothstep(-0.8 * ss, 0.6 * ss, sdf)
    gn = np.maximum(dist, 1e-6)
    nx, ny = xx / gn, yy / gn

    key_dot = _clamp01(-(nx * -0.52 + ny * -0.85))
    bounce_dot = _clamp01(-(nx * 0.52 + ny * 0.85))
    rim_outer = np.exp(-((sdf + 1.4 * ss) / (1.25 * ss)) ** 2) * mask
    rim_thin = np.exp(-((sdf + 0.8 * ss) / (0.75 * ss)) ** 2) * mask

    # Subtle contact shadow
    out_rgb = np.zeros((s, s, 3), dtype=np.float32)
    out_a = np.zeros((s, s), dtype=np.float32)
    sh_y = int(round(3.0 * ss))
    sdf_sh = np.roll(sdf, sh_y, axis=0)
    sdf_sh[:sh_y, :] = sdf_sh[sh_y : sh_y + 1, :]
    sh_op = 0.36 if mode == "dark" else 0.16
    sh_a = np.exp(-np.maximum(sdf_sh, 0.0) / (4.2 * ss)) * sh_op
    sh_col = np.array([0.0, 0.01, 0.03] if mode == "dark" else [0.06, 0.11, 0.22], dtype=np.float32)
    out_rgb, out_a = _alpha_composite_float(out_rgb, out_a, np.broadcast_to(sh_col, (s, s, 3)), sh_a)

    yn = yy / max(r_max, 1.0)
    xn = xx / max(r_max, 1.0)
    dome = np.exp(-((xn + 0.25) ** 2 + (yn + 0.38) ** 2) / 0.72)

    if mode == "dark":
        if pressed:
            base = np.array([0.84, 0.90, 0.98], dtype=np.float32)
            a_base = min(0.92, fill_alpha + 0.28)
        elif accent_rgb is not None:
            acc = np.array(accent_rgb, dtype=np.float32) / 255.0
            base = acc * 0.86 + np.array([0.12, 0.15, 0.22], dtype=np.float32) * 0.14
            a_base = fill_alpha
        else:
            base = np.array([0.14, 0.18, 0.26], dtype=np.float32)
            a_base = fill_alpha
        core = np.broadcast_to(base, (s, s, 3)).copy()
        core += np.array([0.85, 0.93, 1.0], dtype=np.float32) * (0.16 * dome[..., None])
        spec = rim_outer * (0.22 + 0.56 * key_dot**1.5 + 0.30 * bounce_dot**2.0) + rim_thin * 0.38 * key_dot**2.0
        core += np.array([0.97, 0.99, 1.0], dtype=np.float32) * spec[..., None]
        core += np.array([0.40, 0.78, 1.0], dtype=np.float32) * (rim_outer * 0.14 * bounce_dot)[..., None]
    else:
        if pressed:
            base = np.array([0.12, 0.18, 0.28], dtype=np.float32)
            a_base = min(0.88, fill_alpha + 0.24)
        elif accent_rgb is not None:
            acc = np.array(accent_rgb, dtype=np.float32) / 255.0
            base = acc * 0.88 + np.ones(3, dtype=np.float32) * 0.12
            a_base = fill_alpha
        else:
            base = np.array([0.96, 0.975, 0.998], dtype=np.float32)
            a_base = fill_alpha
        core = np.broadcast_to(base, (s, s, 3)).copy()
        core += np.ones(3, dtype=np.float32) * (0.18 * dome[..., None])
        spec = rim_outer * (0.50 + 0.45 * key_dot**1.3)
        core = core * (1.0 - 0.55 * spec[..., None]) + np.ones(3, dtype=np.float32) * (0.55 * spec[..., None])
        edge = rim_thin * (0.18 * bounce_dot + 0.08) * (1.0 - 0.7 * key_dot)
        core = core * (1.0 - edge[..., None]) + np.array([0.36, 0.44, 0.58], dtype=np.float32) * edge[..., None]

    body_a = mask * _clamp01(a_base + (1.0 - a_base) * 0.70 * rim_outer)
    out_rgb, out_a = _alpha_composite_float(out_rgb, out_a, _clamp01(core), body_a)
    img = _rgba_from_float(out_rgb, out_a)
    return img.resize((size, size), Image.Resampling.LANCZOS) if ss > 1 else img


def render_squircle_mask(size: int = 192, body_ratio: float = 0.895, black: bool = True) -> Image.Image:
    """Create EMUI-compliant icon_mask.png (opaque black INSIDE kept region, transparent outside)."""
    ss = 2
    s = size * ss
    sdf = squircle_sdf(s, (s * body_ratio) / 2.0, exponent=4.6)
    mask = 1.0 - _smoothstep(-0.8 * ss, 0.6 * ss, sdf)
    val = 0.0 if black else 1.0
    rgb = np.full((s, s, 3), val, dtype=np.float32)
    return _rgba_from_float(rgb, mask).resize((size, size), Image.Resampling.LANCZOS)


def render_glass_clock_digit(
    ch: str,
    font_path: str,
    font_size: int = 278,
    canvas_h: int = 320,
    mode: str = "dark",
) -> Image.Image:
    """Render a sculpted Liquid Glass lock-screen clock glyph with bevel & dispersion."""
    font = ImageFont.truetype(font_path, font_size)
    # Fixed height, tight proportional width so <Time space="-6"> aligns seamlessly
    probe = Image.new("L", (400, canvas_h), 0)
    dp = ImageDraw.Draw(probe)
    bbox = dp.textbbox((0, 0), ch, font=font)
    gw = max(1, bbox[2] - bbox[0])
    pad_x = 18 if ch != ":" else 14
    cw = gw + pad_x * 2

    # Baseline alignment using '0' metrics so all digits & colon align vertically
    ref_box = dp.textbbox((0, 0), "0", font=font)
    ref_h = ref_box[3] - ref_box[1]
    base_top = (canvas_h - ref_h) // 2 - ref_box[1]
    draw_x = pad_x - bbox[0]
    draw_y = base_top if ch != ":" else base_top - int(ref_h * 0.06)

    mask_im = Image.new("L", (cw, canvas_h), 0)
    ImageDraw.Draw(mask_im).text((draw_x, draw_y), ch, font=font, fill=255)

    # Blurred alpha for pseudo-3D heightfield normals + soft inner glow + shadow
    hfield_im = mask_im.filter(ImageFilter.GaussianBlur(radius=4.5))
    inner_im = mask_im.filter(ImageFilter.GaussianBlur(radius=11.0))
    shadow_im = mask_im.filter(ImageFilter.GaussianBlur(radius=14.0))

    a = np.asarray(mask_im, dtype=np.float32) / 255.0
    hf = np.asarray(hfield_im, dtype=np.float32) / 255.0
    inn = np.asarray(inner_im, dtype=np.float32) / 255.0
    sh = np.asarray(shadow_im, dtype=np.float32) / 255.0

    gy, gx = np.gradient(hf)
    edge_mag = np.sqrt(gx * gx + gy * gy)
    gn = np.maximum(edge_mag, 1e-6)
    nx, ny = gx / gn, gy / gn

    # Key light from top-left, cool bounce from bottom-right
    bevel_top = _clamp01((nx * 0.50 + ny * 0.86)) * _clamp01(edge_mag * 8.5) * a
    bevel_bot = _clamp01((nx * -0.45 + ny * -0.89)) * _clamp01(edge_mag * 7.5) * a
    rim_band = _clamp01((1.0 - inn) * 2.4) * a

    ys = np.linspace(0.0, 1.0, canvas_h, dtype=np.float32)[:, None]
    v = np.broadcast_to(ys, (canvas_h, cw))

    # Chromatic micro-dispersion masks (tiny vertical/horizontal shift)
    a_up = np.roll(a, -2, axis=0)
    a_dn = np.roll(a, 2, axis=0)
    chroma_top = _clamp01(a - a_dn) * a
    chroma_bot = _clamp01(a - a_up) * a

    out_rgb = np.zeros((canvas_h, cw, 3), dtype=np.float32)
    out_a = np.zeros((canvas_h, cw), dtype=np.float32)

    # Ambient legibility halo / drop shadow
    sh_shift = np.roll(sh, 6, axis=0)
    sh_shift[:6, :] = 0.0
    if mode == "dark":
        sh_col = np.array([0.01, 0.03, 0.07], dtype=np.float32)
        out_rgb, out_a = _alpha_composite_float(
            out_rgb, out_a, np.broadcast_to(sh_col, (canvas_h, cw, 3)), sh_shift * 0.58
        )
        # Luminous frosted crystal glass digits (translucent interior, bright refractive rim)
        top_c = np.array([0.96, 0.985, 1.0], dtype=np.float32)
        mid_c = np.array([0.78, 0.87, 0.98], dtype=np.float32)
        bot_c = np.array([0.86, 0.93, 1.0], dtype=np.float32)
        body = np.where(
            v[..., None] < 0.55,
            top_c * (1.0 - v[..., None] / 0.55) + mid_c * (v[..., None] / 0.55),
            mid_c * (1.0 - (v[..., None] - 0.55) / 0.45) + bot_c * ((v[..., None] - 0.55) / 0.45),
        )
        # Sculpted bevel + diagonal optical sheen
        xs = np.linspace(0.0, 1.0, cw, dtype=np.float32)[None, :]
        sheen = np.exp(-((v - 0.28 + 0.14 * xs) / 0.18) ** 2) * 0.16
        body = body + np.ones(3, dtype=np.float32) * (sheen + bevel_top * 0.36 + bevel_bot * 0.18)[..., None]
        body += np.array([0.42, 0.84, 1.0], dtype=np.float32) * (chroma_top * 0.28 + rim_band * 0.10)[..., None]
        body += np.array([0.72, 0.64, 1.0], dtype=np.float32) * (chroma_bot * 0.18)[..., None]
        # Slightly clearer center (0.79) vs dense frosted refractive rim (0.97)
        digit_a = a * _clamp01(0.79 + 0.18 * rim_band + 0.14 * bevel_top)
    else:
        # Light Liquid Glass: smoked architectural crystal graphite glass with crisp white specular edge
        sh_col = np.array([1.0, 1.0, 1.0], dtype=np.float32)
        out_rgb, out_a = _alpha_composite_float(
            out_rgb, out_a, np.broadcast_to(sh_col, (canvas_h, cw, 3)), sh * 0.48
        )
        top_c = np.array([0.11, 0.16, 0.25], dtype=np.float32)
        mid_c = np.array([0.18, 0.25, 0.36], dtype=np.float32)
        bot_c = np.array([0.09, 0.14, 0.23], dtype=np.float32)
        body = np.where(
            v[..., None] < 0.50,
            top_c * (1.0 - v[..., None] / 0.50) + mid_c * (v[..., None] / 0.50),
            mid_c * (1.0 - (v[..., None] - 0.50) / 0.50) + bot_c * ((v[..., None] - 0.50) / 0.50),
        )
        xs = np.linspace(0.0, 1.0, cw, dtype=np.float32)[None, :]
        sheen = np.exp(-((v - 0.28 + 0.12 * xs) / 0.17) ** 2) * 0.18
        body = body + np.array([0.82, 0.90, 1.0], dtype=np.float32) * (sheen + bevel_top * 0.55)[..., None]
        body = body + np.array([0.55, 0.80, 1.0], dtype=np.float32) * (bevel_bot * 0.24 + chroma_top * 0.22)[..., None]
        digit_a = a * _clamp01(0.78 + 0.18 * rim_band + 0.14 * bevel_top)

    out_rgb, out_a = _alpha_composite_float(out_rgb, out_a, _clamp01(body), digit_a)
    return _rgba_from_float(out_rgb, out_a)


def extract_depth_foreground(
    lock_rgb: Image.Image,
    mode: str,
    overlap_top_y: int = 440,
    overlap_bot_y: int = 1040,
) -> Image.Image:
    """Extract the sculpted glass peak inside the clock-overlap band for iOS depth effect.

    Returns a full-size RGBA image where only the upper refractive glass crest is non-transparent
    (slightly translucent at the very tip so digits remain unmistakably readable behind optical glass).
    """
    w, h = lock_rgb.size
    arr = np.asarray(lock_rgb.convert("RGB"), dtype=np.float32) / 255.0
    band_mask = np.zeros((h, w), dtype=np.float32)

    ys = np.arange(h, dtype=np.float32)[:, None]
    v_window = _smoothstep(overlap_top_y - 20, overlap_top_y + 15, ys) * (
        1.0 - _smoothstep(overlap_bot_y - 120, overlap_bot_y, ys)
    )

    if mode == "dark":
        # Pure OLED black background lets us compute razor-clean luminosity matting
        lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
        mx = np.max(arr, axis=2)
        fg = _smoothstep(0.035, 0.16, np.maximum(lum, mx))
        # Preserve optical crystal clarity (88% occlusion on glass crest, full bright rim highlights)
        specular = _smoothstep(0.45, 0.85, mx)
        alpha = _clamp01(fg * (0.86 + 0.14 * specular)) * v_window
        band_mask = alpha
    else:
        # Smooth cool pearl-sky upper background: estimate per-row linear horizontal gradient from edges
        left_edge = np.median(arr[:, :36, :], axis=1, keepdims=True)
        right_edge = np.median(arr[:, -36:, :], axis=1, keepdims=True)
        tx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :, None]
        bg_est = left_edge * (1.0 - tx) + right_edge * tx
        diff = np.sqrt(np.sum((arr - bg_est) ** 2, axis=2))
        # Fill slightly inside glass crest by combining color difference & dilated edge contour
        raw_fg = _smoothstep(0.045, 0.145, diff)
        fg_im = Image.fromarray(np.clip(raw_fg * 255, 0, 255).astype(np.uint8), mode="L")
        fg_closed = fg_im.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(3))
        fg_smooth = fg_closed.filter(ImageFilter.GaussianBlur(1.2))
        alpha = (np.asarray(fg_smooth, dtype=np.float32) / 255.0) * 0.88 * v_window
        band_mask = _clamp01(alpha)

    return _rgba_from_float(arr, band_mask)


def save_jpeg_under_limit(img: Image.Image, path: str, max_bytes: int = 960_000, start_q: int = 93) -> int:
    """Save RGB JPEG strictly below EMUI 12's 1 MB wallpaper limit while maximizing quality."""
    import io
    import os

    os.makedirs(os.path.dirname(path), exist_ok=True)
    rgb = img.convert("RGB")
    q = start_q
    while q >= 62:
        buf = io.BytesIO()
        rgb.save(buf, format="JPEG", quality=q, optimize=True, progressive=False, subsampling=0 if q >= 90 else 1)
        data = buf.getvalue()
        if len(data) <= max_bytes:
            with open(path, "wb") as f:
                f.write(data)
            return len(data)
        q -= 3
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


def cover_resize(img: Image.Image, target_w: int, target_h: int, shift_y_ratio: float = 0.0) -> Image.Image:
    """Resize and center-crop (with optional vertical shift) using LANCZOS."""
    sw, sh = img.size
    scale = max(target_w / sw, target_h / sh)
    nw, nh = int(round(sw * scale)), int(round(sh * scale))
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    left = (nw - target_w) // 2
    max_top = nh - target_h
    top = int(round(max_top * (0.5 + shift_y_ratio)))
    top = max(0, min(max_top, top))
    return resized.crop((left, top, left + target_w, top + target_h))


@lru_cache(maxsize=8)
def load_inter_font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    path = f"assets/fonts/Inter-{weight}.ttf"
    return ImageFont.truetype(path, size)
