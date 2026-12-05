"""Huawei EMUI 12.0 .hwt Theme Packager.

Follows Huawei's official EMUI 12.0 compression rule:
- Root plain files/folders (NOT individually zipped):
    description.xml
    preview/
    unlock/
    wallpaper/
    fonts/          (only in standalone font theme package)
- Nested extensionless DEFLATE ZIP archives inside the .hwt root:
    icons
    framework-res
    framework-res-hwext
    com.huawei.android.launcher
    com.android.systemui
    com.huawei.mediacontroller
    com.android.contacts
    com.android.mms
    com.android.phone
    com.huawei.phone.recorder
    com.android.server.telecom
    com.android.incallui
    com.android.settings
    com.android.gallery3d
    com.android.mediacenter
    com.android.calendar
    com.android.deskclock
    com.huawei.calculator
    com.huawei.hidisk
"""

from __future__ import annotations

import hashlib
import io
import os
import zipfile
from typing import Dict, List
from xml.sax.saxutils import escape as xml_escape

from PIL import Image, ImageDraw

from glass_renderer import load_inter_font, save_jpeg_under_limit

PLAIN_ROOT_DIRS = ("preview", "unlock", "wallpaper", "fonts")
JUNK_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini"}
FIXED_ZIP_TIME = (2026, 12, 4, 12, 0, 0)  # Reproducible deterministic archives


def _zip_dir_to_bytes(src_dir: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for root, dirs, files in os.walk(src_dir):
            dirs.sort()
            files.sort()
            for fn in files:
                if fn in JUNK_NAMES:
                    continue
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, src_dir).replace("\\", "/")
                zi = zipfile.ZipInfo(rel, date_time=FIXED_ZIP_TIME)
                zi.compress_type = zipfile.ZIP_DEFLATED
                with open(full, "rb") as f:
                    zf.writestr(zi, f.read())
    return buf.getvalue()


def write_description_xml(
    path: str,
    title: str,
    title_cn: str,
    briefinfo: str,
    version: str = "12.0.0",
    font: str = "Default",
    font_cn: str = "默认",
    wallpaper_dark: bool = False,
    author: str = "EMUI 27 Studio",
    designer: str = "EMUI 27 Studio",
) -> None:
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        "<HwTheme>",
        f"    <title>{xml_escape(title)}</title>",
        f"    <title-cn>{xml_escape(title_cn)}</title-cn>",
        f"    <author>{xml_escape(author)}</author>",
        f"    <designer>{xml_escape(designer)}</designer>",
        "    <screen>FHD</screen>",
        f"    <version>{xml_escape(version)}</version>",
        f"    <font>{xml_escape(font)}</font>",
        f"    <font-cn>{xml_escape(font_cn)}</font-cn>",
    ]
    if wallpaper_dark:
        lines.append("    <wallpaper-dark>true</wallpaper-dark>")
    lines.append(f"    <briefinfo>{xml_escape(briefinfo)}</briefinfo>")
    lines.append("</HwTheme>")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def pack_hwt_theme(stage_dir: str, module_names: List[str], out_hwt_path: str) -> Dict[str, object]:
    """Assemble a spec-compliant EMUI 12.0 .hwt file from stage_dir."""
    os.makedirs(os.path.dirname(out_hwt_path), exist_ok=True)
    entry_stats: List[dict] = []

    with zipfile.ZipFile(out_hwt_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as outer:
        # 1. description.xml (plain at root)
        desc = os.path.join(stage_dir, "description.xml")
        zi = zipfile.ZipInfo("description.xml", date_time=FIXED_ZIP_TIME)
        zi.compress_type = zipfile.ZIP_DEFLATED
        with open(desc, "rb") as f:
            raw = f.read()
        outer.writestr(zi, raw)
        entry_stats.append({"entry": "description.xml", "type": "file", "bytes": len(raw)})

        # 2. Plain root directories: preview/, unlock/, wallpaper/, fonts/
        for rdir in PLAIN_ROOT_DIRS:
            full_root = os.path.join(stage_dir, rdir)
            if not os.path.isdir(full_root):
                continue
            for cur, dirs, files in os.walk(full_root):
                dirs.sort()
                files.sort()
                for fn in files:
                    if fn in JUNK_NAMES:
                        continue
                    fp = os.path.join(cur, fn)
                    rel = os.path.relpath(fp, stage_dir).replace("\\", "/")
                    zi = zipfile.ZipInfo(rel, date_time=FIXED_ZIP_TIME)
                    # Store already-compressed JPEGs/PNGs with STORE or DEFLATE
                    is_jpg = rel.lower().endswith((".jpg", ".jpeg"))
                    zi.compress_type = zipfile.ZIP_STORED if is_jpg else zipfile.ZIP_DEFLATED
                    with open(fp, "rb") as f:
                        data = f.read()
                    outer.writestr(zi, data)
                    entry_stats.append({"entry": rel, "type": "file", "bytes": len(data)})

        # 3. Nested extensionless ZIP module archives: icons + system modules
        nested_list = []
        if os.path.isdir(os.path.join(stage_dir, "icons")):
            nested_list.append(("icons", os.path.join(stage_dir, "icons")))
        for m in sorted(module_names):
            mp = os.path.join(stage_dir, "modules", m)
            if os.path.isdir(mp):
                nested_list.append((m, mp))

        for name, mpath in nested_list:
            zbytes = _zip_dir_to_bytes(mpath)
            zi = zipfile.ZipInfo(name, date_time=FIXED_ZIP_TIME)
            # Store nested ZIPs without double-compressing (faster parse in HwThemeManager!)
            zi.compress_type = zipfile.ZIP_STORED
            outer.writestr(zi, zbytes)
            with zipfile.ZipFile(io.BytesIO(zbytes), "r") as check_z:
                inner_count = len(check_z.namelist())
            entry_stats.append({
                "entry": name,
                "type": "nested_zip",
                "bytes": len(zbytes),
                "innerFiles": inner_count,
            })

    total_bytes = os.path.getsize(out_hwt_path)
    return {
        "file": os.path.basename(out_hwt_path),
        "path": out_hwt_path,
        "bytes": total_bytes,
        "sizeMB": round(total_bytes / (1024 * 1024), 2),
        "sha256": sha256_file(out_hwt_path),
        "nestedModules": [e["entry"] for e in entry_stats if e["type"] == "nested_zip"],
        "rootEntries": len(entry_stats),
        "entries": entry_stats,
    }


def build_inter_font_hwt(stage_dir: str, out_hwt_path: str) -> Dict[str, object]:
    """Build standalone Huawei EMUI 12 compatible Inter v4.1 Font module (.hwt).

    Ships as a separate optional Text Style module so CJK/Arabic/Emoji system fallbacks
    stay untouched and main theme packages preserve <font>Default</font> spec compliance.
    """
    import shutil

    if os.path.exists(stage_dir):
        shutil.rmtree(stage_dir)
    fonts_dir = os.path.join(stage_dir, "fonts")
    prev_dir = os.path.join(stage_dir, "preview")
    os.makedirs(fonts_dir, exist_ok=True)
    os.makedirs(prev_dir, exist_ok=True)

    # Map Inter v4.1 static TTF weights to Android/EMUI Roboto & DroidSans fallback names
    mapping = {
        "DroidSansChinese.ttf": None,  # Intentionally omitted to preserve native CJK fallback!
        "Roboto-Thin.ttf": "Inter-Thin.ttf",
        "Roboto-ThinItalic.ttf": "Inter-ThinItalic.ttf",
        "Roboto-Light.ttf": "Inter-Light.ttf",
        "Roboto-LightItalic.ttf": "Inter-LightItalic.ttf",
        "Roboto-Regular.ttf": "Inter-Regular.ttf",
        "Roboto-Italic.ttf": "Inter-Italic.ttf",
        "Roboto-Medium.ttf": "Inter-Medium.ttf",
        "Roboto-MediumItalic.ttf": "Inter-MediumItalic.ttf",
        "Roboto-Bold.ttf": "Inter-Bold.ttf",
        "Roboto-BoldItalic.ttf": "Inter-BoldItalic.ttf",
        "DroidSans.ttf": "Inter-Regular.ttf",
        "DroidSans-Bold.ttf": "Inter-Bold.ttf",
    }
    for dst_name, src_name in mapping.items():
        if src_name is None:
            continue
        shutil.copy(os.path.join("assets/fonts", src_name), os.path.join(fonts_dir, dst_name))
    shutil.copy("assets/fonts/INTER_OFL_LICENSE.txt", os.path.join(fonts_dir, "LICENSE.txt"))

    write_description_xml(
        os.path.join(stage_dir, "description.xml"),
        title="EMUI 27 Inter Glass Font",
        title_cn="液态玻璃27字体",
        briefinfo="Standalone Inter v4.1 (SIL OFL 1.1) neo-grotesque typography module for Huawei P30 EMUI 12. Preserves native CJK, Arabic, and emoji system fallback.",
        version="12.0.0",
        font="Inter Glass",
        font_cn="Inter Glass",
        wallpaper_dark=False,
    )

    # Render crisp dark/light typography preview image
    pv = Image.new("RGB", (1080, 1920), (8, 12, 20))
    d = ImageDraw.Draw(pv)
    d.text((88, 140), "INTER v4.1", font=load_inter_font("SemiBold", 34), fill=(100, 210, 255))
    d.text((88, 204), "Liquid Glass", font=load_inter_font("Bold", 112), fill=(246, 250, 255))
    d.text((88, 332), "Typography", font=load_inter_font("Light", 112), fill=(196, 214, 240))
    d.text((88, 520), "09:41  ·  24°  ·  86%", font=load_inter_font("Bold", 78), fill=(246, 250, 255))
    samples = [
        ("Thin 100", "Thin", "Aa Bb Cc Dd Ee Ff 0123456789"),
        ("Light 300", "Light", "Optical clarity across every surface."),
        ("Regular 400", "Regular", "High-readability body copy for EMUI 12."),
        ("Medium 500", "Medium", "Balanced labels, dates, and status text."),
        ("SemiBold 600", "SemiBold", "Notification titles & section headers."),
        ("Bold 700", "Bold", "Oversized lock-screen display numbers."),
    ]
    y = 700
    for lbl, wt, txt in samples:
        d.text((88, y), lbl, font=load_inter_font("SemiBold", 26), fill=(100, 210, 255))
        d.text((88, y + 38), txt, font=load_inter_font(wt, 40), fill=(240, 245, 255))
        y += 148
    d.text((88, 1660), "2,937 glyphs · Latin / Cyrillic / Greek / Vietnamese", font=load_inter_font("Regular", 28), fill=(156, 178, 210))
    d.text((88, 1706), "Native CJK, Arabic & Emoji fallback preserved", font=load_inter_font("Regular", 28), fill=(156, 178, 210))
    d.text((88, 1752), "License: SIL Open Font License 1.1", font=load_inter_font("Medium", 26), fill=(116, 198, 255))
    save_jpeg_under_limit(pv, os.path.join(prev_dir, "cover.jpg"), max_bytes=320_000, start_q=90)
    save_jpeg_under_limit(pv.resize((1080, 1920)), os.path.join(prev_dir, "preview_fonts_0.jpg"), max_bytes=320_000, start_q=90)

    return pack_hwt_theme(stage_dir, [], out_hwt_path)
