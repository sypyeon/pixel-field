#!/usr/bin/env bash
# Pixel Field 제거
set -uo pipefail

DEST="$HOME/.local/share/pixel-field"

pkill -f "$DEST/pixel-field.py" 2>/dev/null
rm -f "$HOME/.config/autostart/pixel-field.desktop"
rm -rf "$DEST"
gsettings reset org.gnome.desktop.background picture-uri
gsettings reset org.gnome.desktop.background picture-uri-dark
gsettings reset org.gnome.desktop.background picture-options

echo "지웠어요. 배경은 Ubuntu 기본값으로 돌아갔어요."
echo "바탕화면 아이콘을 다시 켜려면: gnome-extensions enable ding@rastersoft.com"
