"""Legitimate, zero-root companion customization packs for third-party applications.

Generates:
1. Native Telegram Android themes (.attheme) — Dark & Light Liquid Glass
   (Telegram officially supports user-importable .attheme files with zero APK modification!)
2. Official-spec WhatsApp chat wallpapers (1080x2340) — Dark & Light Liquid Glass
   (Imported natively via WhatsApp Settings -> Chats -> Wallpaper)
3. Pre-rendered Liquid Glass home-screen widget cards + KWGT blueprint JSON
"""

from __future__ import annotations

import json
import os
from typing import Dict

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from glass_renderer import (
    cover_resize,
    load_inter_font,
    render_glass_panel,
    save_jpeg_under_limit,
)


def _argb_to_signed32(hex_argb: str) -> int:
    """Convert #AARRGGBB hex string to Telegram .attheme signed 32-bit integer."""
    v = int(hex_argb.lstrip("#"), 16)
    if v >= 0x80000000:
        v -= 0x100000000
    return v


def _write_attheme(path: str, title: str, palette: Dict[str, str]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    lines = [
        f"// {title}",
        "// EMUI OS 27 — Liquid Glass Edition for Huawei P30",
        "// Import directly in Telegram Android: tap file -> Apply Theme",
    ]
    for key, hx in palette.items():
        lines.append(f"{key}={_argb_to_signed32(hx)}")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def build_telegram_themes(out_dir: str) -> list[str]:
    dark_keys = {
        "windowBackgroundWhite": "#FF070A10",
        "windowBackgroundGray": "#FF05070B",
        "windowBackgroundGrayShadow": "#44000000",
        "windowBackgroundWhiteBlackText": "#FFF5F8FF",
        "windowBackgroundWhiteGrayText": "#9EC8D4E8",
        "windowBackgroundWhiteGrayText2": "#8AC0CEE6",
        "windowBackgroundWhiteGrayText3": "#78A4B6D2",
        "windowBackgroundWhiteGrayText4": "#80AEC0DC",
        "windowBackgroundWhiteBlueText": "#FF3B99FF",
        "windowBackgroundWhiteBlueText2": "#FF64D2FF",
        "windowBackgroundWhiteBlueText4": "#FF3B99FF",
        "windowBackgroundWhiteBlueHeader": "#FF64D2FF",
        "windowBackgroundWhiteValueText": "#FF64D2FF",
        "windowBackgroundWhiteLinkText": "#FF56B8FF",
        "windowBackgroundWhiteGreenText": "#FF34D068",
        "windowBackgroundWhiteGreenText2": "#FF34D068",
        "windowBackgroundWhiteRedText": "#FFFF4D57",
        "windowBackgroundWhiteRedText2": "#FFFF4D57",
        "windowBackgroundWhiteGrayIcon": "#A8C6D4EC",
        "windowBackgroundWhiteBlueIcon": "#FF3B99FF",
        "actionBarDefault": "#E00C121E",
        "actionBarDefaultIcon": "#FFF5F8FF",
        "actionBarDefaultTitle": "#FFF5F8FF",
        "actionBarDefaultSubtitle": "#A8C6D4EC",
        "actionBarDefaultSelector": "#283B99FF",
        "actionBarDefaultSearch": "#FFF5F8FF",
        "actionBarDefaultSearchPlaceholder": "#80B0C2DE",
        "actionBarActionModeDefault": "#FF111827",
        "actionBarActionModeDefaultIcon": "#FFF5F8FF",
        "actionBarActionModeDefaultTop": "#FF090D16",
        "actionBarTabActiveText": "#FF64D2FF",
        "actionBarTabUnactiveText": "#8EB4C6E2",
        "actionBarTabLine": "#FF3B99FF",
        "actionBarTabSelector": "#243B99FF",
        "chats_actionBackground": "#FF2E8BFF",
        "chats_actionPressedBackground": "#FF1E70DC",
        "chats_actionIcon": "#FFFFFFFF",
        "chats_name": "#FFF5F8FF",
        "chats_secretName": "#FF34D068",
        "chats_message": "#A8C4D2E8",
        "chats_message_threeLines": "#A8C4D2E8",
        "chats_date": "#809EB2CF",
        "chats_unreadCounter": "#FF3B99FF",
        "chats_unreadCounterMuted": "#FF2B364A",
        "chats_unreadCounterText": "#FFFFFFFF",
        "chats_pinnedOverlay": "#141D2D48",
        "chats_pinnedIcon": "#FF64D2FF",
        "chats_muteIcon": "#7898AAC6",
        "chats_sentCheck": "#FF64D2FF",
        "chats_sentClock": "#88A8BCD8",
        "chats_onlineCircle": "#FF34D068",
        "divider": "#1FE6EEFF",
        "listSelectorSDK21": "#223B99FF",
        "dialogBackground": "#F0111826",
        "dialogBackgroundGray": "#FF0B101A",
        "dialogTextBlack": "#FFF5F8FF",
        "dialogTextBlue": "#FF3B99FF",
        "dialogTextBlue2": "#FF64D2FF",
        "dialogTextGray": "#A0C0CEE6",
        "dialogTextGray2": "#88A6B8D4",
        "dialogTextHint": "#7898AAC6",
        "dialogIcon": "#B8CCE0FC",
        "dialogButton": "#FF3B99FF",
        "dialogButtonSelector": "#243B99FF",
        "dialogRoundCheckBox": "#FF3B99FF",
        "switchTrack": "#38D8E4FA",
        "switchTrackChecked": "#993B99FF",
        "switch2Track": "#38D8E4FA",
        "switch2TrackChecked": "#FF3B99FF",
        "checkbox": "#FF3B99FF",
        "checkboxCheck": "#FFFFFFFF",
        "chat_wallpaper": "#FF05080F",
        "chat_messagePanelBackground": "#E60D1422",
        "chat_messagePanelShadow": "#30FFFFFF",
        "chat_messagePanelText": "#FFF5F8FF",
        "chat_messagePanelHint": "#80A0B2CE",
        "chat_messagePanelIcons": "#B8CCE0FC",
        "chat_messagePanelSend": "#FF3B99FF",
        "chat_inBubble": "#E0161F30",
        "chat_inBubbleSelected": "#E822314A",
        "chat_inBubbleShadow": "#3A000000",
        "chat_outBubble": "#E81F6EE0",
        "chat_outBubbleGradient1": "#FF2E89FF",
        "chat_outBubbleGradient2": "#FF1E69D6",
        "chat_outBubbleGradient3": "#FF1A58B8",
        "chat_outBubbleSelected": "#F03692FF",
        "chat_outBubbleShadow": "#44000000",
        "chat_messageTextIn": "#FFF3F7FF",
        "chat_messageTextOut": "#FFFFFFFF",
        "chat_messageLinkIn": "#FF64D2FF",
        "chat_messageLinkOut": "#FFC8EAFF",
        "chat_inTimeText": "#90AFC2DE",
        "chat_outTimeText": "#B8DCEFFF",
        "chat_outSentCheck": "#FFD8F2FF",
        "chat_outSentCheckSelected": "#FFFFFFFF",
        "chat_inReplyLine": "#FF64D2FF",
        "chat_outReplyLine": "#CCFFFFFF",
        "chat_inReplyNameText": "#FF64D2FF",
        "chat_outReplyNameText": "#FFFFFFFF",
        "chat_serviceBackground": "#99121B2C",
        "chat_serviceBackgroundSelected": "#BB1D2A42",
        "chat_serviceText": "#E8EEF6FF",
        "chat_topPanelBackground": "#E00F1726",
        "chat_topPanelLine": "#FF3B99FF",
        "chat_topPanelTitle": "#FF64D2FF",
        "chat_topPanelMessage": "#C8D8ECFF",
        "chat_goDownButton": "#DB162033",
        "chat_goDownButtonIcon": "#FFF2F7FF",
        "chat_goDownButtonCounterBackground": "#FF3B99FF",
        "profile_actionBackground": "#FF2E8BFF",
        "profile_actionIcon": "#FFFFFFFF",
        "player_background": "#EB0E1524",
        "player_actionBar": "#E60E1524",
        "player_progress": "#FF3B99FF",
        "player_progressBackground": "#33FFFFFF",
        "key_chat_messagePanelVoiceBackground": "#FF3B99FF",
        "featuredStickers_addButton": "#FF3B99FF",
        "featuredStickers_addButtonPressed": "#FF2276E0",
        "fastScrollActive": "#FF3B99FF",
        "fastScrollInactive": "#48C4D4EE",
        "avatar_backgroundBlue": "#FF2E8BFF",
        "avatar_backgroundCyan": "#FF30B8E8",
        "avatar_backgroundGreen": "#FF2CC468",
        "avatar_backgroundViolet": "#FF7C6CFF",
    }

    light_keys = {
        "windowBackgroundWhite": "#FFFAFCFF",
        "windowBackgroundGray": "#FFF0F4FA",
        "windowBackgroundGrayShadow": "#180D1B2A",
        "windowBackgroundWhiteBlackText": "#FF0D1420",
        "windowBackgroundWhiteGrayText": "#A036475E",
        "windowBackgroundWhiteGrayText2": "#9442546C",
        "windowBackgroundWhiteGrayText3": "#8054667E",
        "windowBackgroundWhiteGrayText4": "#8A4A5C74",
        "windowBackgroundWhiteBlueText": "#FF007AFF",
        "windowBackgroundWhiteBlueText2": "#FF0A84FF",
        "windowBackgroundWhiteBlueText4": "#FF007AFF",
        "windowBackgroundWhiteBlueHeader": "#FF007AFF",
        "windowBackgroundWhiteValueText": "#FF007AFF",
        "windowBackgroundWhiteLinkText": "#FF006EE6",
        "windowBackgroundWhiteGreenText": "#FF24B453",
        "windowBackgroundWhiteGreenText2": "#FF24B453",
        "windowBackgroundWhiteRedText": "#FFE8353F",
        "windowBackgroundWhiteRedText2": "#FFE8353F",
        "windowBackgroundWhiteGrayIcon": "#99344660",
        "windowBackgroundWhiteBlueIcon": "#FF007AFF",
        "actionBarDefault": "#E6F4F8FE",
        "actionBarDefaultIcon": "#FF0D1420",
        "actionBarDefaultTitle": "#FF0D1420",
        "actionBarDefaultSubtitle": "#9936475E",
        "actionBarDefaultSelector": "#18007AFF",
        "actionBarDefaultSearch": "#FF0D1420",
        "actionBarDefaultSearchPlaceholder": "#804C5E78",
        "actionBarActionModeDefault": "#FFF2F6FC",
        "actionBarActionModeDefaultIcon": "#FF0D1420",
        "actionBarActionModeDefaultTop": "#FFE9EFF8",
        "actionBarTabActiveText": "#FF007AFF",
        "actionBarTabUnactiveText": "#8C3C4E68",
        "actionBarTabLine": "#FF007AFF",
        "actionBarTabSelector": "#18007AFF",
        "chats_actionBackground": "#FF007AFF",
        "chats_actionPressedBackground": "#FF0062CC",
        "chats_actionIcon": "#FFFFFFFF",
        "chats_name": "#FF0D1420",
        "chats_secretName": "#FF1EA64A",
        "chats_message": "#A836475E",
        "chats_message_threeLines": "#A836475E",
        "chats_date": "#80566882",
        "chats_unreadCounter": "#FF007AFF",
        "chats_unreadCounterMuted": "#FFC6D2E4",
        "chats_unreadCounterText": "#FFFFFFFF",
        "chats_pinnedOverlay": "#12007AFF",
        "chats_pinnedIcon": "#FF007AFF",
        "chats_muteIcon": "#7862748E",
        "chats_sentCheck": "#FF007AFF",
        "chats_sentClock": "#88546884",
        "chats_onlineCircle": "#FF24B453",
        "divider": "#180F1C2E",
        "listSelectorSDK21": "#14007AFF",
        "dialogBackground": "#F2FAFCFF",
        "dialogBackgroundGray": "#FFF0F4FA",
        "dialogTextBlack": "#FF0D1420",
        "dialogTextBlue": "#FF007AFF",
        "dialogTextBlue2": "#FF0A84FF",
        "dialogTextGray": "#9E36475E",
        "dialogTextGray2": "#8A4C5E78",
        "dialogTextHint": "#785C6E88",
        "dialogIcon": "#B0283850",
        "dialogButton": "#FF007AFF",
        "dialogButtonSelector": "#18007AFF",
        "dialogRoundCheckBox": "#FF007AFF",
        "switchTrack": "#280F1E36",
        "switchTrackChecked": "#80007AFF",
        "switch2Track": "#280F1E36",
        "switch2TrackChecked": "#FF007AFF",
        "checkbox": "#FF007AFF",
        "checkboxCheck": "#FFFFFFFF",
        "chat_wallpaper": "#FFEBF0F8",
        "chat_messagePanelBackground": "#EBF7FAFF",
        "chat_messagePanelShadow": "#1A0D1B2A",
        "chat_messagePanelText": "#FF0D1420",
        "chat_messagePanelHint": "#80546680",
        "chat_messagePanelIcons": "#B02C3D56",
        "chat_messagePanelSend": "#FF007AFF",
        "chat_inBubble": "#F0FFFFFF",
        "chat_inBubbleSelected": "#F5E4EEF9",
        "chat_inBubbleShadow": "#1E10203A",
        "chat_outBubble": "#F00A7BFF",
        "chat_outBubbleGradient1": "#FF2690FF",
        "chat_outBubbleGradient2": "#FF007AFF",
        "chat_outBubbleGradient3": "#FF0064DB",
        "chat_outBubbleSelected": "#F50062CC",
        "chat_outBubbleShadow": "#24004499",
        "chat_messageTextIn": "#FF0D1420",
        "chat_messageTextOut": "#FFFFFFFF",
        "chat_messageLinkIn": "#FF007AFF",
        "chat_messageLinkOut": "#FFD8EEFF",
        "chat_inTimeText": "#8C52647E",
        "chat_outTimeText": "#C8E6F5FF",
        "chat_outSentCheck": "#E6FFFFFF",
        "chat_outSentCheckSelected": "#FFFFFFFF",
        "chat_inReplyLine": "#FF007AFF",
        "chat_outReplyLine": "#D8FFFFFF",
        "chat_inReplyNameText": "#FF007AFF",
        "chat_outReplyNameText": "#FFFFFFFF",
        "chat_serviceBackground": "#B8EDF2FA",
        "chat_serviceBackgroundSelected": "#D4DCE6F5",
        "chat_serviceText": "#FF223047",
        "chat_topPanelBackground": "#EBF5F9FE",
        "chat_topPanelLine": "#FF007AFF",
        "chat_topPanelTitle": "#FF007AFF",
        "chat_topPanelMessage": "#FF2E3F58",
        "chat_goDownButton": "#EBFFFFFF",
        "chat_goDownButtonIcon": "#FF162234",
        "chat_goDownButtonCounterBackground": "#FF007AFF",
        "profile_actionBackground": "#FF007AFF",
        "profile_actionIcon": "#FFFFFFFF",
        "player_background": "#F0F6FAFF",
        "player_actionBar": "#EBF4F8FE",
        "player_progress": "#FF007AFF",
        "player_progressBackground": "#220D1B2A",
        "key_chat_messagePanelVoiceBackground": "#FF007AFF",
        "featuredStickers_addButton": "#FF007AFF",
        "featuredStickers_addButtonPressed": "#FF0062CC",
        "fastScrollActive": "#FF007AFF",
        "fastScrollInactive": "#44283850",
        "avatar_backgroundBlue": "#FF007AFF",
        "avatar_backgroundCyan": "#FF0099D6",
        "avatar_backgroundGreen": "#FF24B453",
        "avatar_backgroundViolet": "#FF6B5CE7",
    }

    p_dark = os.path.join(out_dir, "EMUI27_LiquidGlass_Dark.attheme")
    p_light = os.path.join(out_dir, "EMUI27_LiquidGlass_Light.attheme")
    _write_attheme(p_dark, "EMUI 27 Liquid Glass Dark", dark_keys)
    _write_attheme(p_light, "EMUI 27 Liquid Glass Light", light_keys)
    return [p_dark, p_light]


def build_whatsapp_wallpapers(out_dir: str) -> list[str]:
    """Soft, optically calm 1080x2340 Liquid Glass backgrounds for WhatsApp Settings -> Wallpaper."""
    os.makedirs(out_dir, exist_ok=True)
    dark_src = cover_resize(Image.open("assets/wallpapers_raw/dark_home.png"), 1080, 2340)
    dark_soft = dark_src.filter(ImageFilter.GaussianBlur(radius=18))
    dark_soft = ImageEnhance.Brightness(dark_soft).enhance(0.62)
    p_dark = os.path.join(out_dir, "whatsapp_bg_dark_1080x2340.jpg")
    save_jpeg_under_limit(dark_soft, p_dark, max_bytes=420_000, start_q=90)

    light_src = cover_resize(Image.open("assets/wallpapers_raw/light_home.png"), 1080, 2340)
    light_soft = light_src.filter(ImageFilter.GaussianBlur(radius=22))
    light_soft = ImageEnhance.Brightness(light_soft).enhance(1.02)
    light_soft = ImageEnhance.Contrast(light_soft).enhance(0.86)
    p_light = os.path.join(out_dir, "whatsapp_bg_light_1080x2340.jpg")
    save_jpeg_under_limit(light_soft, p_light, max_bytes=420_000, start_q=90)
    return [p_dark, p_light]


def build_widget_assets(out_dir: str) -> list[str]:
    """Build reusable transparent Liquid Glass widget backdrops + KWGT formulas blueprint."""
    os.makedirs(out_dir, exist_ok=True)
    files: list[str] = []
    for mode in ("dark", "light"):
        specs = [
            (f"widget_clock_{mode}.png", 480, 480, 82, (96, 174, 255)),
            (f"widget_weather_{mode}.png", 480, 480, 82, (76, 186, 255)),
            (f"widget_battery_{mode}.png", 480, 480, 82, (52, 214, 118)),
            (f"widget_music_{mode}.png", 960, 440, 82, (252, 72, 112)),
        ]
        for fn, w, h, r, acc in specs:
            im = render_glass_panel(w, h, r, mode, acc, fill_alpha=0.58 if mode == "dark" else 0.70, rim_strength=1.25, inset=4)
            p = os.path.join(out_dir, fn)
            im.save(p, optimize=True)
            files.append(p)

    blueprints = {
        "schema": "emui27-kwgt-blueprints-v1",
        "targetDevice": "Huawei P30 (1080x2340, 4x6 or 5x6 home grid)",
        "note": "Import the pre-rendered transparent glass PNG as an Image layer inside KWGT (Kustom Widget Maker) with zero live background blur loop for maximum battery life.",
        "widgets": [
            {
                "id": "lg_clock_2x2",
                "gridSize": "2x2",
                "backgroundDark": "widget_clock_dark.png",
                "backgroundLight": "widget_clock_light.png",
                "layers": [
                    {"type": "text", "label": "Day", "formula": "$df(EEEE)$", "font": "Inter-SemiBold", "size": 24, "uppercase": True},
                    {"type": "text", "label": "Time", "formula": "$df(HH:mm)$", "font": "Inter-Bold", "size": 92, "tabularNums": True},
                    {"type": "text", "label": "Date", "formula": "$df(MMM d, yyyy)$", "font": "Inter-Medium", "size": 22},
                ],
            },
            {
                "id": "lg_weather_2x2",
                "gridSize": "2x2",
                "backgroundDark": "widget_weather_dark.png",
                "backgroundLight": "widget_weather_light.png",
                "layers": [
                    {"type": "text", "label": "City", "formula": "$li(loc)$", "font": "Inter-SemiBold", "size": 22, "uppercase": True},
                    {"type": "text", "label": "Temp", "formula": "$wi(temp)°$", "font": "Inter-Light", "size": 108},
                    {"type": "text", "label": "Condition", "formula": "$wi(cond)$", "font": "Inter-SemiBold", "size": 26},
                    {"type": "text", "label": "HiLo", "formula": "H:$wf(max,0)°$  L:$wf(min,0)°$", "font": "Inter-Medium", "size": 22},
                ],
            },
            {
                "id": "lg_battery_2x2",
                "gridSize": "2x2",
                "backgroundDark": "widget_battery_dark.png",
                "backgroundLight": "widget_battery_light.png",
                "layers": [
                    {"type": "progress_arc", "formula": "$bi(level)$", "min": 0, "max": 100, "colorDark": "#FF34D068", "colorLight": "#FF24B453"},
                    {"type": "text", "label": "Percent", "formula": "$bi(level)%$", "font": "Inter-Bold", "size": 54},
                    {"type": "text", "label": "Status", "formula": "$if(bi(charging)=1, Charging, P30 OLED)$", "font": "Inter-Medium", "size": 22},
                ],
            },
            {
                "id": "lg_music_4x2",
                "gridSize": "4x2",
                "backgroundDark": "widget_music_dark.png",
                "backgroundLight": "widget_music_light.png",
                "layers": [
                    {"type": "bitmap", "label": "AlbumArt", "formula": "$mi(cover)$", "cornerRadius": 36},
                    {"type": "text", "label": "Title", "formula": "$mi(title)$", "font": "Inter-Bold", "size": 34},
                    {"type": "text", "label": "Artist", "formula": "$mi(artist)$", "font": "Inter-Regular", "size": 24},
                    {"type": "progress_bar", "formula": "$mi(percent)$", "color": "#FFFF5E84"},
                ],
            },
        ],
    }
    bp_path = os.path.join(out_dir, "kwgt_blueprints.json")
    with open(bp_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(blueprints, f, indent=2)
    files.append(bp_path)
    return files
