#!/usr/bin/env bash
# Safe, non-root ADB installer for EMUI OS 27 — Liquid Glass Edition (Huawei P30 / EMUI 12)
# Usage: ./scripts/install_adb.sh [dark|light|adaptive|all] [--with-font] [--with-extras]

set -euo pipefail

VARIANT="${1:-all}"
WITH_FONT=false
WITH_EXTRAS=false

for arg in "$@"; do
  case "$arg" in
    --with-font)   WITH_FONT=true ;;
    --with-extras) WITH_EXTRAS=true ;;
  esac
done

THEMES_DIR="/sdcard/Huawei/Themes"
EXTRAS_DIR="/sdcard/Download/EMUI27_LiquidGlass"

if ! command -v adb >/dev/null 2>&1; then
  echo "Error: 'adb' is not installed or not in PATH."
  echo "Alternatively, copy releases/*.hwt via USB MTP to Internal storage/Huawei/Themes/."
  exit 1
fi

echo "Checking connected Huawei device..."
adb get-state >/dev/null
MODEL=$(adb shell getprop ro.product.model | tr -d '\r')
EMUI=$(adb shell getprop ro.build.version.emui | tr -d '\r')
echo "Detected device: ${MODEL} (${EMUI})"

adb shell mkdir -p "${THEMES_DIR}"

push_theme() {
  local file="$1"
  if [[ ! -f "$file" ]]; then
    echo "Missing file: $file (run .venv/bin/python scripts/build_all.py first)"
    exit 1
  fi
  echo "Pushing $(basename "$file") -> ${THEMES_DIR}/"
  adb push "$file" "${THEMES_DIR}/"
}

case "$VARIANT" in
  dark)     push_theme "releases/EMUI27_LiquidGlass_Dark.hwt" ;;
  light)    push_theme "releases/EMUI27_LiquidGlass_Light.hwt" ;;
  adaptive) push_theme "releases/EMUI27_LiquidGlass_Adaptive.hwt" ;;
  all)
    push_theme "releases/EMUI27_LiquidGlass_Dark.hwt"
    push_theme "releases/EMUI27_LiquidGlass_Light.hwt"
    push_theme "releases/EMUI27_LiquidGlass_Adaptive.hwt"
    ;;
  *)
    echo "Usage: $0 [dark|light|adaptive|all] [--with-font] [--with-extras]"
    exit 1
    ;;
esac

if [[ "$WITH_FONT" == true ]]; then
  push_theme "releases/EMUI27_Inter_Font.hwt"
fi

if [[ "$WITH_EXTRAS" == true ]]; then
  echo "Pushing Telegram .attheme & WhatsApp wallpapers -> ${EXTRAS_DIR}/"
  adb shell mkdir -p "${EXTRAS_DIR}/telegram" "${EXTRAS_DIR}/whatsapp" "${EXTRAS_DIR}/widgets"
  adb push extras/telegram/. "${EXTRAS_DIR}/telegram/"
  adb push extras/whatsapp/. "${EXTRAS_DIR}/whatsapp/"
  adb push extras/widgets/. "${EXTRAS_DIR}/widgets/"
fi

echo "Refreshing Huawei Themes Manager cache (non-destructive force-stop)..."
adb shell am force-stop com.huawei.android.thememanager || true

echo ""
echo "Installation complete!"
echo "On your Huawei P30:"
echo "  1. Open Huawei Themes app"
echo "  2. Tap Me -> Themes (or Me -> Customise to mix Lock screen / Icons / Wallpaper)"
echo "  3. Select 'EMUI 27 Liquid Glass' and tap Apply"
echo "  (Note: If applying Dark theme, also enable Settings -> Display & brightness -> Dark mode)"
