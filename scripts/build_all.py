#!/usr/bin/env python3
"""Master build orchestrator for EMUI OS 27 — Liquid Glass Edition.

Generates:
  1. releases/EMUI27_LiquidGlass_Dark.hwt      (EMUI 12 Large Theme — Dark Liquid Glass)
  2. releases/EMUI27_LiquidGlass_Light.hwt     (EMUI 12 Large Theme — Light Liquid Glass)
  3. releases/EMUI27_LiquidGlass_Adaptive.hwt  (EMUI 12 Dual-Mode Adaptive Large Theme)
  4. releases/EMUI27_Inter_Font.hwt            (Standalone Inter v4.1 Font Module)
  5. releases/manifest-inventory.json          (Complete SHA-256 & resource inventory)
  6. theme-src/                                (Git-friendly XML & uncompiled .9.png sources for Theme Studio)
  7. extras/                                   (Telegram .attheme, WhatsApp wallpapers, KWGT widgets)
  8. docs/sheets/                              (Hero showcase, icon contact sheets, design sheet, safe-zone diagram)
  9. preview-app/media/                        (Exact generated assets powering the live interactive P30 showcase)
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, SCRIPT_DIR)
os.chdir(REPO_ROOT)

from PIL import Image

from extras_builder import (
    build_telegram_themes,
    build_whatsapp_wallpapers,
    build_widget_assets,
)
from glass_renderer import cover_resize, save_jpeg_under_limit
from hwt_packager import build_inter_font_hwt, pack_hwt_theme, sha256_file, write_description_xml
from icon_catalog import build_icon_pack
from lockscreen_builder import build_lockscreen
from preview_generator import build_documentation_sheets, build_theme_previews
from system_ui_builder import build_all_system_modules

STAGE_ROOT = "/tmp/emui27_build_stage"


def _prepare_wallpapers(wp_dir: str, mode: str, adaptive: bool = False) -> dict:
    """Emit EMUI 12 compliant wallpapers (strictly < 1 MB each!)."""
    os.makedirs(wp_dir, exist_ok=True)
    sizes: dict[str, dict] = {}

    def emit(src: str, dst_name: str, w: int, h: int) -> None:
        im = cover_resize(Image.open(src).convert("RGB"), w, h)
        p = os.path.join(wp_dir, dst_name)
        b = save_jpeg_under_limit(im, p, max_bytes=920_000, start_q=92)
        sizes[dst_name] = {"size": [w, h], "bytes": b}

    if adaptive:
        # Light home wallpapers + EMUI 12 dark home wallpapers (<wallpaper-dark>true</wallpaper-dark>)
        emit("assets/wallpapers_raw/light_home.png", "home_wallpaper_0.jpg", 2160, 2160)
        emit("assets/wallpapers_raw/light_alt.png", "home_wallpaper_1.jpg", 2160, 2160)
        emit("assets/wallpapers_raw/dark_home.png", "home_dark_wallpaper_0.jpg", 2160, 2160)
        emit("assets/wallpapers_raw/dark_alt.png", "home_dark_wallpaper_1.jpg", 2160, 2160)
        emit("assets/wallpapers_raw/light_lock.png", "unlock_wallpaper_0.jpg", 1080, 2160)
        emit("assets/wallpapers_raw/dark_lock.png", "unlock_wallpaper_1.jpg", 1080, 2160)
    elif mode == "dark":
        emit("assets/wallpapers_raw/dark_home.png", "home_wallpaper_0.jpg", 2160, 2160)
        emit("assets/wallpapers_raw/dark_alt.png", "home_wallpaper_1.jpg", 2160, 2160)
        emit("assets/wallpapers_raw/dark_home.png", "home_dark_wallpaper_0.jpg", 2160, 2160)
        emit("assets/wallpapers_raw/dark_lock.png", "unlock_wallpaper_0.jpg", 1080, 2160)
        emit("assets/wallpapers_raw/dark_alt.png", "unlock_wallpaper_1.jpg", 1080, 2160)
    else:
        emit("assets/wallpapers_raw/light_home.png", "home_wallpaper_0.jpg", 2160, 2160)
        emit("assets/wallpapers_raw/light_alt.png", "home_wallpaper_1.jpg", 2160, 2160)
        emit("assets/wallpapers_raw/light_lock.png", "unlock_wallpaper_0.jpg", 1080, 2160)
        emit("assets/wallpapers_raw/light_alt.png", "unlock_wallpaper_1.jpg", 1080, 2160)
    return sizes


def _export_theme_src_xmls(stage_dir: str, out_src_dir: str) -> None:
    """Copy human-readable XML descriptors & manifest files into git-tracked theme-src/."""
    if os.path.exists(out_src_dir):
        shutil.rmtree(out_src_dir)
    os.makedirs(out_src_dir, exist_ok=True)
    for root, dirs, files in os.walk(stage_dir):
        dirs.sort()
        files.sort()
        for fn in files:
            if fn.endswith(".xml"):
                src = os.path.join(root, fn)
                rel = os.path.relpath(src, stage_dir)
                # Avoid duplicating copied nested framework-res-hwext xmls across 16 sub-modules in theme-src
                parts = rel.replace("\\", "/").split("/")
                if len(parts) >= 4 and parts[0] == "modules" and parts[1] != "framework-res-hwext" and parts[2] == "framework-res-hwext":
                    continue
                dst = os.path.join(out_src_dir, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy(src, dst)


def _export_preview_media(dark_stage: str, light_stage: str, dark_ls: dict, light_ls: dict, icon_records: list) -> None:
    """Export lean web-ready exact assets into preview-app/media/ for instant browser showcase."""
    media = os.path.join("preview-app", "media")
    if os.path.exists(media):
        shutil.rmtree(media)
    os.makedirs(media, exist_ok=True)

    for mode, st in [("dark", dark_stage), ("light", light_stage)]:
        md = os.path.join(media, mode)
        os.makedirs(os.path.join(md, "icons"), exist_ok=True)
        os.makedirs(os.path.join(md, "time"), exist_ok=True)
        os.makedirs(os.path.join(md, "dialpad"), exist_ok=True)
        os.makedirs(os.path.join(md, "sysui"), exist_ok=True)

        # Wallpapers (compact high-clarity web JPEGs matching exact lock/home framing)
        for src, dst, w, h in [
            (os.path.join(st, "unlock", "lockscreen", "bg_lock.jpg"), os.path.join(md, "lock_0.jpg"), 720, 1560),
            (f"assets/wallpapers_raw/{mode}_alt.png", os.path.join(md, "lock_1.jpg"), 720, 1560),
            (f"assets/wallpapers_raw/{mode}_home.png", os.path.join(md, "home_0.jpg"), 960, 960),
            (f"assets/wallpapers_raw/{mode}_alt.png", os.path.join(md, "home_1.jpg"), 720, 1560),
        ]:
            save_jpeg_under_limit(cover_resize(Image.open(src).convert("RGB"), w, h), dst, max_bytes=220_000, start_q=88)

        # Depth crest, lock buttons, fingerprint halo, charging rings
        ls_src = os.path.join(st, "unlock", "lockscreen")
        for fn in [
            "depth_fg.png", "ic_lock.png",
            "btn_flashlight_off.png", "btn_flashlight_on.png",
            "btn_camera.png", "btn_camera_press.png",
            "fp_halo_outer.png", "fp_halo_inner.png",
            "charge_ring_super.png", "charge_ring_normal.png", "charge_glow.png",
        ]:
            shutil.copy(os.path.join(ls_src, fn), os.path.join(md, fn))

        # Sculpted Liquid Glass clock digits
        for fn in os.listdir(os.path.join(ls_src, "time")):
            shutil.copy(os.path.join(ls_src, "time", fn), os.path.join(md, "time", fn))

        # Bespoke 192x192 icons (unique apps only — save duplication of legacy aliases)
        seen_files = set()
        for rec in icon_records:
            if any(tag in rec["label"] for tag in ("(HW)", "(CN)", "(Pkg)", "(AOSP)", "(Legacy)")):
                continue
            fn = rec["file"]
            if fn not in seen_files:
                shutil.copy(os.path.join(st, "icons", fn), os.path.join(md, "icons", fn))
                seen_files.add(fn)
        for special in [
            "icon_mask.png", "icon_border.png", "icon_background_01.png",
            "portal_ring_inner_holo.png", "portal_ring_inner_holo_dark.png",
            "icon_stack_largefolder_background.png",
        ]:
            shutil.copy(os.path.join(st, "icons", special), os.path.join(md, "icons", special))

        # Dialpad keys (real 152x167 PNGs)
        dp_src = os.path.join(st, "modules", "com.android.contacts", "res", "drawable-xxhdpi")
        for fn in os.listdir(dp_src):
            if fn.startswith("dial_num_") or fn in ("xing.png", "xingpress.png", "jing.png", "jingpress.png"):
                shutil.copy(os.path.join(dp_src, fn), os.path.join(md, "dialpad", fn))

        # Slider thumbs & control panel shortcuts
        su_src = os.path.join(st, "modules", "com.android.systemui", "res", "drawable-xxhdpi")
        for fn in [
            "hwseekbar_slider_thumb_normal_emui.png",
            "hwseekbar_slider_thumb_pressed_emui.png",
            "ic_seekbar_thumb.png",
            "ic_flashlight_shortcut.png",
            "ic_onekey_widget_shortcut.png",
        ]:
            shutil.copy(os.path.join(su_src, fn), os.path.join(md, "sysui", fn))

    # Write showcase metadata JSON for preview-app
    unique_icons = [
        {"file": r["file"], "package": r["package"], "label": r["label"], "category": r["category"]}
        for r in icon_records
        if not any(tag in r["label"] for tag in ("(HW)", "(CN)", "(Pkg)", "(AOSP)", "(Legacy)"))
    ]
    with open(os.path.join(media, "showcase-meta.json"), "w", encoding="utf-8") as f:
        json.dump(
            {
                "lockscreen": {"dark": dark_ls, "light": light_ls},
                "icons": unique_icons,
                "totalPackagedIcons": len(icon_records),
            },
            f,
            indent=2,
        )


def main() -> None:
    t0 = time.time()
    if os.path.exists(STAGE_ROOT):
        shutil.rmtree(STAGE_ROOT)
    os.makedirs(STAGE_ROOT, exist_ok=True)
    os.makedirs("releases", exist_ok=True)

    print("1/6 Building Dark Liquid Glass edition...")
    dark_stage = os.path.join(STAGE_ROOT, "dark")
    dark_np_src = os.path.join("theme-src", "ninepatch-sources", "dark")
    dark_wp = _prepare_wallpapers(os.path.join(dark_stage, "wallpaper"), "dark")
    dark_ls = build_lockscreen(
        os.path.join(dark_stage, "unlock"),
        "assets/wallpapers_raw/dark_lock.png",
        mode="dark",
        theme_title="EMUI 27 Liquid Glass Dark",
    )
    dark_icons = build_icon_pack(os.path.join(dark_stage, "icons"), "dark", ninepatch_src_dir=dark_np_src)
    dark_mods = build_all_system_modules(os.path.join(dark_stage, "modules"), "dark", adaptive=False, np_src_dir=dark_np_src)
    write_description_xml(
        os.path.join(dark_stage, "description.xml"),
        title="EMUI 27 Liquid Glass Dark",
        title_cn="液态玻璃27深色版",
        briefinfo="Dark Liquid Glass edition for Huawei P30 (EMUI 12.0). Features OLED obsidian glass depth-effect lock screen, SuperCharge charging animation, sculpted continuous-squircle icons, frosted Control Panel & notification blur tokens, and compiled binary 9-patch system UI assets.",
        version="12.0.0",
        wallpaper_dark=True,
    )
    dark_previews = build_theme_previews(
        os.path.join(dark_stage, "preview"),
        os.path.join(dark_stage, "unlock"),
        dark_ls,
        os.path.join(dark_stage, "wallpaper", "home_wallpaper_0.jpg"),
        os.path.join(dark_stage, "icons"),
        os.path.join(dark_stage, "modules"),
        "dark",
    )

    print("2/6 Building Light Liquid Glass edition...")
    light_stage = os.path.join(STAGE_ROOT, "light")
    light_np_src = os.path.join("theme-src", "ninepatch-sources", "light")
    light_wp = _prepare_wallpapers(os.path.join(light_stage, "wallpaper"), "light")
    light_ls = build_lockscreen(
        os.path.join(light_stage, "unlock"),
        "assets/wallpapers_raw/light_lock.png",
        mode="light",
        theme_title="EMUI 27 Liquid Glass Light",
    )
    light_icons = build_icon_pack(os.path.join(light_stage, "icons"), "light", ninepatch_src_dir=light_np_src)
    light_mods = build_all_system_modules(os.path.join(light_stage, "modules"), "light", adaptive=False, np_src_dir=light_np_src)
    write_description_xml(
        os.path.join(light_stage, "description.xml"),
        title="EMUI 27 Liquid Glass Light",
        title_cn="液态玻璃27浅色版",
        briefinfo="Light Liquid Glass edition for Huawei P30 (EMUI 12.0). Features frosted glacial crystal depth-effect lock screen, SuperCharge charging animation, pearl-white continuous-squircle icons, luminous Control Panel & notification blur tokens, and compiled binary 9-patch system UI assets.",
        version="12.0.0",
        wallpaper_dark=False,
    )
    light_previews = build_theme_previews(
        os.path.join(light_stage, "preview"),
        os.path.join(light_stage, "unlock"),
        light_ls,
        os.path.join(light_stage, "wallpaper", "home_wallpaper_0.jpg"),
        os.path.join(light_stage, "icons"),
        os.path.join(light_stage, "modules"),
        "light",
    )

    print("3/6 Building EMUI 12 Adaptive Dual-Mode edition...")
    adapt_stage = os.path.join(STAGE_ROOT, "adaptive")
    adapt_wp = _prepare_wallpapers(os.path.join(adapt_stage, "wallpaper"), "light", adaptive=True)
    # Reuse Light lock screen by default + embed dark wallpaper switcher asset
    shutil.copytree(os.path.join(light_stage, "unlock"), os.path.join(adapt_stage, "unlock"))
    shutil.copytree(os.path.join(light_stage, "icons"), os.path.join(adapt_stage, "icons"))
    adapt_mods = build_all_system_modules(os.path.join(adapt_stage, "modules"), "light", adaptive=True)
    write_description_xml(
        os.path.join(adapt_stage, "description.xml"),
        title="EMUI 27 Liquid Glass Adaptive",
        title_cn="液态玻璃27自适应版",
        briefinfo="Dual-mode Light/Dark Adaptive Liquid Glass theme for Huawei P30 (EMUI 12.0). Pairs home_wallpaper & home_dark_wallpaper, light/dark EMUI 12 small & large folders, and drawable-xxhdpi + drawable-night-xxhdpi resources that respond to EMUI system Dark Mode.",
        version="12.0.0",
        wallpaper_dark=True,
    )
    shutil.copytree(os.path.join(light_stage, "preview"), os.path.join(adapt_stage, "preview"))

    print("4/6 Packing installable .hwt archives into releases/...")
    pkg_dark = pack_hwt_theme(dark_stage, dark_mods, "releases/EMUI27_LiquidGlass_Dark.hwt")
    pkg_light = pack_hwt_theme(light_stage, light_mods, "releases/EMUI27_LiquidGlass_Light.hwt")
    pkg_adapt = pack_hwt_theme(adapt_stage, adapt_mods, "releases/EMUI27_LiquidGlass_Adaptive.hwt")
    pkg_font = build_inter_font_hwt(os.path.join(STAGE_ROOT, "font"), "releases/EMUI27_Inter_Font.hwt")

    print("5/6 Building third-party companion extras & Theme Studio XML exports...")
    tg_files = build_telegram_themes("extras/telegram")
    wa_files = build_whatsapp_wallpapers("extras/whatsapp")
    wd_files = build_widget_assets("extras/widgets")

    _export_theme_src_xmls(dark_stage, "theme-src/dark")
    _export_theme_src_xmls(light_stage, "theme-src/light")
    _export_theme_src_xmls(adapt_stage, "theme-src/adaptive")

    print("6/6 Rendering documentation sheets & exporting preview-app assets...")
    build_documentation_sheets("docs/sheets", dark_stage, light_stage, dark_ls, dark_icons)
    _export_preview_media(dark_stage, light_stage, dark_ls, light_ls, dark_icons)

    # Emit machine-readable complete inventory JSON
    inventory = {
        "project": "EMUI OS 27 — Liquid Glass Edition",
        "version": "12.0.0",
        "targetDevice": "Huawei P30 (ELE-L29 / ELE-L09 / ELE-L04)",
        "targetOS": "EMUI 12.0",
        "generatedAt": "2026-12-04",
        "packages": [pkg_dark, pkg_light, pkg_adapt, pkg_font],
        "wallpapers": {"dark": dark_wp, "light": light_wp, "adaptive": adapt_wp},
        "lockscreen": {"dark": dark_ls, "light": light_ls},
        "iconsCount": len(dark_icons),
        "iconRecords": dark_icons,
        "systemModules": sorted(dark_mods),
        "previews": dark_previews,
        "extras": [
            {"path": p, "bytes": os.path.getsize(p), "sha256": sha256_file(p)}
            for p in (tg_files + wa_files + wd_files)
        ],
    }
    with open("releases/manifest-inventory.json", "w", encoding="utf-8") as f:
        json.dump(inventory, f, indent=2)

    shutil.rmtree(STAGE_ROOT, ignore_errors=True)
    dt = time.time() - t0
    print(f"\nDONE in {dt:.1f}s!")
    for p in (pkg_dark, pkg_light, pkg_adapt, pkg_font):
        print(f"  - {p['path']:45s} {p['sizeMB']:5.2f} MB  sha256:{p['sha256'][:12]}...")


if __name__ == "__main__":
    main()
