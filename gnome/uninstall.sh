#!/usr/bin/env bash
# Pixel Field 제거 (Ubuntu 26.04 이상)
set -uo pipefail

DEST="$HOME/.local/share/pixel-field"
UUID="pixel-field@sypyeon.github.io"
EXT_DEST="$HOME/.local/share/gnome-shell/extensions/$UUID"

# 확장을 먼저 끄면 확장이 렌더러도 같이 끝내요.
gnome-extensions disable "$UUID" 2>/dev/null
python3 - "$UUID" <<'EOF'
import ast, subprocess, sys
uuid = sys.argv[1]
cur = subprocess.run(['gsettings', 'get', 'org.gnome.shell', 'enabled-extensions'],
                     capture_output=True, text=True).stdout.strip()
lst = ast.literal_eval(cur.removeprefix('@as ')) if cur else []
if uuid in lst:
    lst.remove(uuid)
    subprocess.run(['gsettings', 'set', 'org.gnome.shell', 'enabled-extensions', str(lst)])
EOF
pkill -f "$DEST/pixel-field-renderer.py" 2>/dev/null
rm -rf "$EXT_DEST" "$DEST"
rm -f "$HOME/.config/autostart/pixel-field.desktop"
gsettings reset org.gnome.desktop.background picture-uri
gsettings reset org.gnome.desktop.background picture-uri-dark
gsettings reset org.gnome.desktop.background picture-options

echo "지웠어요. 배경은 Ubuntu 기본값으로 돌아갔어요."
echo "바탕화면 아이콘을 다시 켜려면: gnome-extensions enable ding@rastersoft.com"
