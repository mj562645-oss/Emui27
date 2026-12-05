"""EMUI 12.0 Dynamic Lock Screen Builder (HWThemeEngine).

Produces:
- unlock/theme.xml (official HWThemeEngine header with supportChargingAnim="true")
- unlock/lockscreen/manifest.xml (depth-effect clock, dynamic date, notification safe zone,
  floating flashlight & secure camera glass pills outside P30 optical fingerprint safe zones,
  decorative optical fingerprint halo, EMUI 11/12 New Charging Animation, low-power ambient sheen)
- Sculpted Liquid Glass clock digits (time/t_0..9.png, t_dot.png)
- Trimmed depth-effect foreground glass crest cutout (depth_fg.png)
- High-contrast floating Liquid Glass shortcut buttons & charging ring graphics
"""

from __future__ import annotations

import math
import os
from typing import Dict, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from glass_renderer import (
    _alpha_composite_float,
    _clamp01,
    _rgba_from_float,
    cover_resize,
    extract_depth_foreground,
    render_glass_circle,
    render_glass_clock_digit,
    render_glass_panel,
    save_jpeg_under_limit,
)


def _draw_lock_icon(mode: str, size: int = 56) -> Image.Image:
    ss = 2
    s = size * ss
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    col = (242, 247, 255, 222) if mode == "dark" else (24, 34, 52, 215)
    # Shackle
    d.arc((s * 0.28, s * 0.14, s * 0.72, s * 0.60), 180, 360, fill=col, width=int(s * 0.08))
    d.line((s * 0.28 + s * 0.04, s * 0.36, s * 0.28 + s * 0.04, s * 0.48), fill=col, width=int(s * 0.08))
    d.line((s * 0.72 - s * 0.04, s * 0.36, s * 0.72 - s * 0.04, s * 0.48), fill=col, width=int(s * 0.08))
    # Body
    d.rounded_rectangle((s * 0.20, s * 0.46, s * 0.80, s * 0.88), radius=int(s * 0.12), fill=col)
    return im.resize((size, size), Image.Resampling.LANCZOS)


def _draw_flashlight_button(mode: str, active: bool, size: int = 138) -> Image.Image:
    base = render_glass_circle(
        size=size,
        mode=mode,
        pressed=active,
        fill_alpha=0.58 if not active else 0.90,
        inset_ratio=0.07,
        ss=2,
    )
    ss = 2
    s = size * ss
    ov = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    cx, cy = s // 2, s // 2
    if mode == "dark":
        fg = (14, 20, 32, 242) if active else (244, 248, 255, 236)
    else:
        fg = (250, 252, 255, 245) if active else (20, 30, 48, 228)
    # Beam cone when active
    if active:
        beam_col = (255, 214, 92, 165) if mode == "dark" else (255, 224, 120, 200)
        d.polygon([(cx - 18, cy - 42), (cx + 18, cy - 42), (cx + 34, cy - 68), (cx - 34, cy - 68)], fill=beam_col)
    # Flashlight bezel head
    d.rounded_rectangle((cx - 22, cy - 44, cx + 22, cy - 22), radius=6, fill=fg)
    d.polygon([(cx - 21, cy - 24), (cx + 21, cy - 24), (cx + 12, cy - 8), (cx - 12, cy - 8)], fill=fg)
    # Handle
    d.rounded_rectangle((cx - 12, cy - 10, cx + 12, cy + 48), radius=9, fill=fg)
    # Switch dot cutout
    sw_c = (255, 255, 255, 215) if active else ((18, 25, 38, 215) if mode == "dark" else (238, 244, 252, 225))
    d.rounded_rectangle((cx - 4, cy + 2, cx + 4, cy + 16), radius=4, fill=sw_c)
    return Image.alpha_composite(base, ov.resize((size, size), Image.Resampling.LANCZOS))


def _draw_camera_button(mode: str, pressed: bool, size: int = 138) -> Image.Image:
    base = render_glass_circle(
        size=size,
        mode=mode,
        pressed=pressed,
        fill_alpha=0.58 if not pressed else 0.88,
        inset_ratio=0.07,
        ss=2,
    )
    ss = 2
    s = size * ss
    ov = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    cx, cy = s // 2, s // 2
    if mode == "dark":
        fg = (14, 20, 32, 242) if pressed else (244, 248, 255, 236)
        cut = (232, 240, 252, 240) if pressed else (20, 28, 42, 225)
    else:
        fg = (250, 252, 255, 245) if pressed else (20, 30, 48, 228)
        cut = (20, 28, 42, 225) if pressed else (238, 244, 252, 235)
    d.rounded_rectangle((cx - 42, cy - 24, cx + 42, cy + 34), radius=14, fill=fg)
    d.polygon([(cx - 22, cy - 24), (cx - 13, cy - 38), (cx + 13, cy - 38), (cx + 22, cy - 24)], fill=fg)
    d.ellipse((cx - 19, cy - 13, cx + 19, cy + 25), fill=cut)
    d.ellipse((cx - 11, cy - 5, cx + 11, cy + 17), fill=fg)
    d.ellipse((cx + 23, cy - 16, cx + 31, cy - 8), fill=cut)
    return Image.alpha_composite(base, ov.resize((size, size), Image.Resampling.LANCZOS))


def _draw_fingerprint_halo(mode: str, size: int = 216, inner: bool = False) -> Image.Image:
    """Decorative non-interactive optical glass ring around P30 optical fingerprint sensor.

    Leaves center strictly transparent so Huawei P30's optical green sensor light is unimpeded.
    """
    coords = np.linspace(-1.0, 1.0, size, dtype=np.float32)
    yy, xx = np.meshgrid(coords, coords, indexing="ij")
    r = np.sqrt(xx * xx + yy * yy)
    ang = np.arctan2(yy, xx)
    spec = 0.55 + 0.45 * np.cos(ang + 2.2)

    if inner:
        ring = np.exp(-((r - 0.58) / 0.025) ** 2) * (0.42 if mode == "dark" else 0.34)
        glow = np.exp(-((r - 0.58) / 0.095) ** 2) * (0.14 if mode == "dark" else 0.09)
    else:
        ring = np.exp(-((r - 0.80) / 0.022) ** 2) * (0.50 if mode == "dark" else 0.38) * spec
        glow = np.exp(-((r - 0.80) / 0.11) ** 2) * (0.12 if mode == "dark" else 0.08)

    # Guarantee dead-clear center (r < 0.40) for optical illumination
    clear_center = np.clip((r - 0.40) / 0.10, 0.0, 1.0)
    alpha = _clamp01((ring + glow) * clear_center)
    if mode == "dark":
        col = np.stack([
            0.70 + 0.28 * spec,
            0.88 + 0.12 * spec,
            np.ones_like(spec),
        ], axis=-1)
    else:
        col = np.stack([
            0.18 + 0.20 * spec,
            0.34 + 0.22 * spec,
            0.56 + 0.22 * spec,
        ], axis=-1)
    return _rgba_from_float(_clamp01(col), alpha)


def _draw_charging_ring(size: int, color_a: Tuple[int, int, int], color_b: Tuple[int, int, int], glow_only: bool = False) -> Image.Image:
    coords = np.linspace(-1.0, 1.0, size, dtype=np.float32)
    yy, xx = np.meshgrid(coords, coords, indexing="ij")
    r = np.sqrt(xx * xx + yy * yy)
    ang = np.arctan2(yy, xx)
    t = 0.5 + 0.5 * np.sin(ang * 2.0 - 0.8)
    ca = np.array(color_a, dtype=np.float32) / 255.0
    cb = np.array(color_b, dtype=np.float32) / 255.0
    col = ca * (1.0 - t[..., None]) + cb * t[..., None]

    if glow_only:
        a = np.exp(-((r - 0.68) / 0.22) ** 2) * 0.48
        return _rgba_from_float(col, _clamp01(a))

    # Double concentric optical liquid-glass refraction arcs
    outer_ring = np.exp(-((r - 0.78) / 0.028) ** 2) * (0.68 + 0.32 * np.cos(ang + 1.4))
    inner_ring = np.exp(-((r - 0.70) / 0.016) ** 2) * (0.45 + 0.55 * np.cos(ang - 1.2))
    caustic = np.exp(-((r - 0.74) / 0.11) ** 2) * 0.30
    spec_arc = np.exp(-((r - 0.78) / 0.012) ** 2) * np.maximum(0.0, np.cos(ang + 2.1)) ** 3
    rgb = _clamp01(col + np.ones(3, dtype=np.float32) * (spec_arc * 0.65)[..., None])
    alpha = _clamp01(outer_ring + inner_ring * 0.75 + caustic)
    return _rgba_from_float(rgb, alpha)


def _draw_ambient_sheen(mode: str, w: int = 540, h: int = 1170) -> Image.Image:
    """Half-res subtle diagonal optical refraction sweep (upscaled smoothly by GPU for low RAM)."""
    xs = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    diag = np.exp(-(((ys * 0.78 - xs * 0.55) - 0.06) / 0.16) ** 2)
    fade = np.exp(-((xs - 0.52) / 0.55) ** 2) * (1.0 - np.clip((ys - 0.62) / 0.35, 0.0, 1.0))
    if mode == "dark":
        col = np.array([0.46, 0.74, 1.0], dtype=np.float32)
        a = diag * fade * 0.14
    else:
        col = np.array([1.0, 1.0, 1.0], dtype=np.float32)
        a = diag * fade * 0.28
    return _rgba_from_float(np.broadcast_to(col, (h, w, 3)), _clamp01(a))


def _find_crest_top_y(depth_rgba: Image.Image) -> int:
    alpha = np.asarray(depth_rgba.getchannel("A"), dtype=np.uint8)
    rows = np.where(alpha.max(axis=1) > 48)[0]
    return int(rows[0]) if len(rows) else 820


def build_lockscreen(
    unlock_dir: str,
    wallpaper_raw_path: str,
    mode: str,
    theme_title: str,
) -> Dict[str, object]:
    """Build EMUI 12 dynamic lock screen module under unlock_dir."""
    ls_dir = os.path.join(unlock_dir, "lockscreen")
    time_dir = os.path.join(ls_dir, "time")
    os.makedirs(time_dir, exist_ok=True)

    # Native Huawei P30 resolution (1080x2340, 19.5:9) with gentle vertical composition alignment
    raw = Image.open(wallpaper_raw_path).convert("RGB")
    # Scale slightly (1.06x) and shift UP gently so sculpted glass crest intersects bottom of clock
    if mode == "dark":
        zoom_w, zoom_h = 1140, 2470
        scaled = cover_resize(raw, zoom_w, zoom_h)
        # Crop shifted down inside scaled image -> brings wave crest slightly higher (y ~ 725 px)
        bg = scaled.crop((30, 130, 30 + 1080, 130 + 2340))
    else:
        zoom_w, zoom_h = 1120, 2428
        scaled = cover_resize(raw, zoom_w, zoom_h)
        bg = scaled.crop((20, 44, 20 + 1080, 44 + 2340))

    bg_path = os.path.join(ls_dir, "bg_lock.jpg")
    bg_bytes = save_jpeg_under_limit(bg, bg_path, max_bytes=820_000, start_q=92)

    # Extract depth-effect glass foreground crest & auto-place clock so crest overlaps bottom ~18%
    full_depth = extract_depth_foreground(bg, mode=mode, overlap_top_y=420, overlap_bot_y=1140)
    crest_y = _find_crest_top_y(full_depth)

    # Place oversized 320px clock so its visual digit bottom (~clock_y + 132) sits ~68px below crest_y
    # Clamp strictly below EMUI 12 Status Bar Safe Zone 3 (y=140) + Lock/Date header (~170px)
    clock_center_y = max(475, min(695, crest_y - 62))
    date_y = clock_center_y - 186
    lock_y = date_y - 76

    # Trim depth_fg.png vertically & horizontally to ONLY the clock-overlap crest band (low RAM!)
    crop_top = max(0, crest_y - 16)
    crop_bot = min(2340, clock_center_y + 185)
    depth_band = full_depth.crop((0, crop_top, 1080, crop_bot))
    bbox = depth_band.getbbox()
    if bbox:
        dx0, dy0, dx1, dy1 = bbox
        depth_trimmed = depth_band.crop(bbox)
        depth_x, depth_y = dx0, crop_top + dy0
        depth_w, depth_h = dx1 - dx0, dy1 - dy0
    else:
        depth_trimmed = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
        depth_x, depth_y, depth_w, depth_h = 0, crop_top, 8, 8
    depth_trimmed.save(os.path.join(ls_dir, "depth_fg.png"), optimize=True)

    # Sculpted Liquid Glass oversized clock digits (Inter-Bold, 274pt -> ~320px canvas)
    font_bold = "assets/fonts/Inter-Bold.ttf"
    digit_widths: Dict[str, int] = {}
    for ch in "0123456789":
        gim = render_glass_clock_digit(ch, font_bold, font_size=274, canvas_h=320, mode=mode)
        gim.save(os.path.join(time_dir, f"t_{ch}.png"), optimize=True)
        digit_widths[ch] = gim.size[0]
    colon = render_glass_clock_digit(":", font_bold, font_size=256, canvas_h=320, mode=mode)
    colon.save(os.path.join(time_dir, "t_dot.png"), optimize=True)
    digit_widths[":"] = colon.size[0]

    # Supporting lock-screen graphics
    _draw_lock_icon(mode, 52).save(os.path.join(ls_dir, "ic_lock.png"), optimize=True)
    _draw_flashlight_button(mode, False, 138).save(os.path.join(ls_dir, "btn_flashlight_off.png"), optimize=True)
    _draw_flashlight_button(mode, True, 138).save(os.path.join(ls_dir, "btn_flashlight_on.png"), optimize=True)
    _draw_camera_button(mode, False, 138).save(os.path.join(ls_dir, "btn_camera.png"), optimize=True)
    _draw_camera_button(mode, True, 138).save(os.path.join(ls_dir, "btn_camera_press.png"), optimize=True)

    _draw_fingerprint_halo(mode, 212, inner=False).save(os.path.join(ls_dir, "fp_halo_outer.png"), optimize=True)
    _draw_fingerprint_halo(mode, 212, inner=True).save(os.path.join(ls_dir, "fp_halo_inner.png"), optimize=True)

    _draw_charging_ring(460, (92, 206, 255), (56, 128, 255)).save(os.path.join(ls_dir, "charge_ring_normal.png"), optimize=True)
    _draw_charging_ring(460, (78, 245, 162), (48, 208, 232)).save(os.path.join(ls_dir, "charge_ring_super.png"), optimize=True)
    _draw_charging_ring(480, (76, 224, 255), (68, 242, 168), glow_only=True).save(os.path.join(ls_dir, "charge_glow.png"), optimize=True)
    charge_pill = render_glass_panel(440, 82, radius=41, mode=mode, accent_rgb=(64, 178, 255), fill_alpha=0.68, rim_strength=1.15)
    charge_pill.save(os.path.join(ls_dir, "charge_pill_bg.png"), optimize=True)

    # Minimal floating iOS-style refractive home indicator pill
    hbar = render_glass_panel(372, 14, radius=7, mode="light" if mode == "dark" else "dark", fill_alpha=0.72, rim_strength=0.6)
    hbar.save(os.path.join(ls_dir, "home_bar.png"), optimize=True)

    # Soft optical light-sweep texture (half-res)
    _draw_ambient_sheen(mode, 540, 1170).save(os.path.join(ls_dir, "ambient_sheen.png"), optimize=True)

    # Soft-light screen-torch illumination fallback (16x16 tiny stretched RGBA — zero memory overhead)
    torch_im = Image.new("RGBA", (16, 16), (255, 252, 244, 246))
    torch_im.save(os.path.join(ls_dir, "screen_torch_overlay.png"), optimize=True)

    # Subtle status bar & charging scrim
    scrim = Image.new("RGBA", (8, 8), (0, 2, 8, 178))
    scrim.save(os.path.join(ls_dir, "charge_scrim.png"), optimize=True)

    # ── Official EMUI 12 unlock/theme.xml ──
    theme_xml = f'''<?xml version="1.0" encoding="utf-8"?>
<HWTheme>
    <item style="slide" />
    <item package="com.huawei.ucdlockscreen" />
    <item dynamicPath="lockscreen" />
    <item minversion="2.0.24" />
    <item title="{theme_title}" />
    <item title-cn="液态玻璃27" />
    <item maxHeight="2340" />
    <item baseVersion="6.0" />
    <item asyncLoad="true" />
    <item engineType="HWThemeEngine" />
    <item supportChargingAnim="true" />
</HWTheme>
'''
    with open(os.path.join(unlock_dir, "theme.xml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(theme_xml)

    # ── Official EMUI 12 unlock/lockscreen/manifest.xml ──
    date_color = "#EBF2F7FF" if mode == "dark" else "#DC182233"
    sub_color = "#B8C8D8F0" if mode == "dark" else "#AD2D3B52"
    charge_accent = "#FF64D2FF" if mode == "dark" else "#FF007AFF"
    super_accent = "#FF34D068" if mode == "dark" else "#FF1FA84C"
    ls_id = "2026120401" if mode == "dark" else "2026120402"

    manifest_xml = f'''<?xml version="1.0" encoding="utf-8"?>
<!--
  EMUI OS 27 — Liquid Glass Edition ({mode.title()} Mode)
  Target: Huawei P30 (ELE-L29/L09/L04, 1080x2340 19.5:9 OLED, optical in-display fingerprint)
  Engine: HWThemeEngine (EMUI 12.0, supportChargingAnim=true, frameRate=30)

  EMUI 12 Safe Zone Verification (1080x2340):
    - Safe Zone 3 (Status Bar + Dewdrop): y = 0..140   -> Lock/Date starts at y = {lock_y}
    - Safe Zone 1 (High FP):              x = 420..660, y = 1386..1804 -> No interactive hotspots
    - Safe Zone 2 (P30 Optical FP):       x = 420..660, y = 1896..2316 -> Clear center halo only, zero hotspots
    - Safe Zone 4 (Notifications):        y = 840..1760 -> Native EMUI 12 frosted notification cards
    - Left Shortcut (Flashlight soft-light): center (136, #screen_height-256), r=69 -> x=67..205 (215px clear of FP!)
    - Right Shortcut (Secure Camera):        center (944, #screen_height-256), r=69 -> x=875..1013 (215px clear of FP!)
-->
<Lockscreen version="1" frameRate="30" vibrate="false" displayDesktop="true" screenWidth="1080" id="{ls_id}" chargeAnimTime="7">
    <!-- Enable native EMUI 12 lock-screen notification cards inside Safe Zone 4 -->
    <Var name="notification" expression="1" />
    <!-- Mutable soft-light screen-torch toggle (NOTE: EMUI 12 HWThemeEngine blocks direct LED torch intent) -->
    <Var name="torch_on" expression="0" />
    <!-- Depth effect toggle (1 = active, 0 = flat clock) -->
    <Var name="depth_enabled" expression="1" />

    <!-- Layer 1: Native 1080x2340 Liquid Glass Wallpaper -->
    <Image x="0" y="0" w="#screen_width" h="#screen_height" src="bg_lock.jpg" scaleType="center_crop" isBackground="true" />

    <!-- Layer 2: Subtle Low-Power Ambient Refraction Sheen -->
    <Image x="0" y="0" w="#screen_width" h="#screen_height" src="ambient_sheen.png" scaleType="fit_xy" alpha="90">
        <AlphaAnimation repeat="0" delay="400">
            <Alpha a="40" time="0" />
            <Alpha a="185" time="3600" />
            <Alpha a="40" time="7200" />
        </AlphaAnimation>
    </Image>

    <!-- Layer 3: Lock Icon, Dynamic Date & Oversized Liquid Glass Clock -->
    <Group x="0" y="#unlocker.move_y * 0.28" alpha="max(0, 255 - abs(#unlocker.move_y) * 0.65)">
        <Image x="#screen_width / 2" y="{lock_y}" align="center" alignV="center" src="ic_lock.png" />

        <DateTime x="#screen_width / 2" y="{date_y}" align="center" alignV="center"
                  color="{date_color}" size="48" format="EEEE, MMMM d" />

        <!-- Sculpted Liquid Glass Clock Digits (behind depth_fg.png crest) -->
        <Time x="#screen_width / 2" y="{clock_center_y}" align="center" alignV="center"
              src="time/t.png" space="-6" />
    </Group>

    <!-- Layer 4: Foreground Depth-Effect Glass Crest (overlaps lower ~18% of clock) -->
    <Image x="{depth_x}" y="{depth_y} + #unlocker.move_y * 0.14" w="{depth_w}" h="{depth_h}"
           src="depth_fg.png" visibility="eq(#depth_enabled, 1) * eq(#charge_anim, 0)" />

    <!-- Layer 5: Persistent Subtle Charging Status Pill (while locked & plugged in) -->
    <Group x="#screen_width / 2" y="{clock_center_y + 218}" visibility="eq(#charge_anim, 0)">
        <Group category="Charging">
            <Image x="0" y="0" align="center" alignV="center" src="charge_pill_bg.png" />
            <Text x="0" y="0" align="center" alignV="center" color="{charge_accent}" size="34"
                  format="Charging · %d%%" paras="#battery_level" />
        </Group>
        <Group category="BatteryFull">
            <Image x="0" y="0" align="center" alignV="center" src="charge_pill_bg.png" />
            <Text x="0" y="0" align="center" alignV="center" color="{super_accent}" size="34"
                  text="Charged · 100%" />
        </Group>
        <Group category="BatteryLow">
            <Image x="0" y="0" align="center" alignV="center" src="charge_pill_bg.png" />
            <Text x="0" y="0" align="center" alignV="center" color="#FFFFB340" size="34"
                  format="Low Battery · %d%%" paras="#battery_level" />
        </Group>
    </Group>

    <!-- Layer 6: Decorative Non-Interactive Optical Fingerprint Halo (Huawei P30 Safe Zone 2) -->
    <!-- Center strictly transparent; zero tap/slide hotspots inside x=420..660 -->
    <Group x="#screen_width / 2" y="#screen_height - 234"
           visibility="eq(#charge_anim, 0) * eq(#torch_on, 0)"
           alpha="max(0, 210 - abs(#unlocker.move_y) * 0.9)">
        <Image x="0" y="0" align="center" alignV="center" src="fp_halo_outer.png">
            <AlphaAnimation repeat="0">
                <Alpha a="140" time="0" />
                <Alpha a="235" time="2200" />
                <Alpha a="140" time="4400" />
            </AlphaAnimation>
        </Image>
        <Image x="0" y="0" align="center" alignV="center" src="fp_halo_inner.png" alpha="165" />
    </Group>

    <!-- Layer 7: Minimalist Floating Home Indicator Pill & Subtle Unlock Prompt -->
    <Group visibility="eq(#charge_anim, 0) * eq(#torch_on, 0)"
           alpha="max(0, 220 - abs(#unlocker.move_y) * 0.85)">
        <Text x="#screen_width / 2" y="#screen_height - 88" align="center" alignV="center"
              color="{sub_color}" size="28" text="Swipe up to unlock" />
        <Image x="#screen_width / 2" y="#screen_height - 40" align="center" alignV="center" src="home_bar.png" />
    </Group>

    <!-- Layer 8: Full-Screen Vertical Slide Unlocker (must precede shortcut buttons or yield cleanly) -->
    <Unlocker name="unlocker" bounceInitSpeed="2000" bounceAcceleration="3000">
        <StartPoint x="220" y="180" w="640" h="#screen_height - 540" />
        <EndPoint x="220" y="-280" w="640" h="240">
            <Path x="0" y="0" w="#screen_width" h="#screen_height">
                <Position x="0" y="0" />
                <Position x="0" y="-260" />
            </Path>
        </EndPoint>
    </Unlocker>

    <!-- Layer 9: Soft-Light Screen-Torch Fallback Overlay (toggled by left flashlight glass pill) -->
    <Group visibility="eq(#torch_on, 1)">
        <Image x="0" y="0" w="#screen_width" h="#screen_height" src="screen_torch_overlay.png" scaleType="fit_xy" />
        <Text x="#screen_width / 2" y="#screen_height - 390" align="center" alignV="center"
              color="#CC1A2434" size="32" text="Soft-Light Screen Torch · Tap button to turn off" />
    </Group>

    <!-- Layer 10: Floating Liquid Glass Shortcuts (strictly outside FP Safe Zones 1 & 2) -->
    <!-- Left: Flashlight Soft-Light Toggle (x=67..205) -->
    <Button name="btn_flashlight" x="67" y="#screen_height - 325" w="138" h="138"
            visibility="eq(#charge_anim, 0)">
        <Normal>
            <Image x="67" y="#screen_height - 325" src="btn_flashlight_off.png" visibility="eq(#torch_on, 0)" />
            <Image x="67" y="#screen_height - 325" src="btn_flashlight_on.png" visibility="eq(#torch_on, 1)" />
        </Normal>
        <Pressed>
            <Image x="67" y="#screen_height - 325" src="btn_flashlight_on.png" />
        </Pressed>
        <Triggers>
            <Trigger action="up">
                <VariableCommand name="torch_on" expression="1 - #torch_on" />
            </Trigger>
        </Triggers>
    </Button>

    <!-- Right: Secure Camera Shortcut (x=875..1013; NO unlock command per Huawei EMUI 12 security spec) -->
    <Button name="btn_camera" x="875" y="#screen_height - 325" w="138" h="138"
            visibility="eq(#charge_anim, 0) * eq(#torch_on, 0)">
        <Normal>
            <Image x="875" y="#screen_height - 325" src="btn_camera.png" />
        </Normal>
        <Pressed>
            <Image x="875" y="#screen_height - 325" src="btn_camera_press.png" />
        </Pressed>
        <Triggers>
            <Trigger action="up">
                <IntentCommand action="android.media.action.STILL_IMAGE_CAMERA_SECURE" />
            </Trigger>
        </Triggers>
    </Button>

    <!-- Layer 11: EMUI 11/12 Native New Charging Animation (parsed last for top layer, <= 9s) -->
    <Group visibility="eq(#charge_anim, 1)">
        <Image x="0" y="0" w="#screen_width" h="#screen_height" src="charge_scrim.png" scaleType="fit_xy" />

        <!-- Pulsing Optical Caustic Glow -->
        <Image x="#screen_width / 2" y="#screen_height / 2 - 40" align="center" alignV="center" src="charge_glow.png">
            <AlphaAnimation repeat="0">
                <Alpha a="90" time="0" />
                <Alpha a="235" time="1400" />
                <Alpha a="90" time="2800" />
            </AlphaAnimation>
        </Image>

        <!-- Low/Standard Charging Ring (battery <= 20% or standard wired/wireless) -->
        <Image x="#screen_width / 2" y="#screen_height / 2 - 40" align="center" alignV="center"
               pivotX="230" pivotY="230" src="charge_ring_normal.png"
               visibility="eq(#charge_type_value, 2) + le(#battery_level, 20)">
            <RotationAnimation repeat="0">
                <Rotation angle="0" time="0" />
                <Rotation angle="360" time="4200" />
            </RotationAnimation>
        </Image>

        <!-- Wired Fast / SuperCharge Liquid Glass Ring (battery > 20%) -->
        <Image x="#screen_width / 2" y="#screen_height / 2 - 40" align="center" alignV="center"
               pivotX="230" pivotY="230" src="charge_ring_super.png"
               visibility="eq(#charge_type_value, 1) * gt(#battery_level, 20)">
            <RotationAnimation repeat="0">
                <Rotation angle="0" time="0" />
                <Rotation angle="360" time="3200" />
            </RotationAnimation>
        </Image>

        <!-- Numeric Battery Level & Charge Info -->
        <Text x="#screen_width / 2" y="#screen_height / 2 - 58" align="center" alignV="center"
              color="#FFF5F8FF" size="108" format="%d%%" paras="#battery_level" />
        <Text x="#screen_width / 2" y="#screen_height / 2 + 26" align="center" alignV="center"
              color="#CC8CE8FF" size="34" text="#charge_info" />
        <Text x="#screen_width / 2" y="#screen_height / 2 + 262" align="center" alignV="center"
              color="#B8D4E6FF" size="30" text="Wireless Charging" visibility="eq(#charge_type_value, 2)" />
        <Text x="#screen_width / 2" y="#screen_height / 2 + 262" align="center" alignV="center"
              color="#B89FF2C8" size="30" text="HUAWEI SuperCharge · Max 22.5W" visibility="eq(#charge_type_value, 1)" />

        <!-- Dismiss charging animation on tap per EMUI 12 interaction rule -->
        <Button x="0" y="0" w="#screen_width" h="#screen_height">
            <Triggers>
                <Trigger action="up" />
            </Triggers>
        </Button>
    </Group>
</Lockscreen>
'''
    with open(os.path.join(ls_dir, "manifest.xml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(manifest_xml)

    return {
        "mode": mode,
        "bgBytes": bg_bytes,
        "crestTopY": crest_y,
        "lockIconY": lock_y,
        "dateY": date_y,
        "clockCenterY": clock_center_y,
        "depthRect": [depth_x, depth_y, depth_w, depth_h],
        "digitWidths": digit_widths,
        "flashlightButtonRect": [67, 2340 - 325, 138, 138],
        "cameraButtonRect": [875, 2340 - 325, 138, 138],
        "fingerprintHaloCenter": [540, 2340 - 234],
    }
