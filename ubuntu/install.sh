#!/usr/bin/env bash
# Pixel Field 설치 (Ubuntu 24.04, GNOME "Ubuntu on Xorg" 세션)
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
DEST="$HOME/.local/share/pixel-field"
AUTOSTART="$HOME/.config/autostart/pixel-field.desktop"

echo "== 1/5 필요한 패키지 확인"
# sudo는 아래 패키지가 없을 때 apt로 설치하는 데만 써요. 나머지 단계는 전부 내 홈 폴더 안에서만 일어나요.
if python3 -c "import gi; gi.require_version('Gtk', '3.0'); gi.require_version('WebKit2', '4.1'); from gi.repository import Gtk, WebKit2" 2>/dev/null; then
  echo "   필요한 패키지가 이미 있어요. sudo 없이 진행해요."
else
  MISSING=""
  for p in python3-gi gir1.2-gtk-3.0 gir1.2-webkit2-4.1; do
    dpkg -s "$p" >/dev/null 2>&1 || MISSING="$MISSING $p"
  done
  echo "   없는 패키지:$MISSING"
  echo "   Ubuntu 공식 저장소의 패키지이고, 설치에만 관리자 권한(sudo)이 필요해요."
  read -rp "   지금 설치할까요? (n을 누르면 직접 설치한 뒤 다시 실행하면 돼요) [Y/n] " ans
  if [ "${ans:-Y}" = "n" ] || [ "${ans:-Y}" = "N" ]; then
    echo "   직접 설치: sudo apt install$MISSING"
    exit 1
  fi
  sudo apt-get update -qq
  sudo apt-get install -y $MISSING
fi

echo "== 2/5 파일 복사: $DEST"
KEEP=""
if [ -f "$DEST/web/config.js" ]; then
  KEEP="$(mktemp)"
  cp "$DEST/web/config.js" "$KEEP"
fi
mkdir -p "$DEST"
cp "$HERE/pixel-field.py" "$DEST/"
rm -rf "$DEST/web"
cp -r "$HERE/web" "$DEST/web"
if [ -n "$KEEP" ]; then
  cp "$KEEP" "$DEST/web/config.js"
  rm -f "$KEEP"
  echo "   기존 config.js 설정은 그대로 유지했어요."
fi
chmod +x "$DEST/pixel-field.py"

echo "== 3/5 로그인할 때 자동 실행 등록"
mkdir -p "$(dirname "$AUTOSTART")"
cat > "$AUTOSTART" <<EOF
[Desktop Entry]
Type=Application
Name=Pixel Field
Comment=픽셀 들판 배경화면
Exec=/usr/bin/python3 $DEST/pixel-field.py
X-GNOME-Autostart-enabled=true
X-GNOME-Autostart-Delay=5
EOF

echo "== 4/5 다른 모니터 배경을 같은 사진으로"
if [ -f "$DEST/web/field-bg.jpg" ]; then
  gsettings set org.gnome.desktop.background picture-uri "file://$DEST/web/field-bg.jpg"
  gsettings set org.gnome.desktop.background picture-uri-dark "file://$DEST/web/field-bg.jpg"
  gsettings set org.gnome.desktop.background picture-options 'zoom'
else
  echo "   web/field-bg.jpg 가 없어서 건너뛰었어요. 사진을 넣고 install.sh를 다시 실행하세요."
fi

echo "== 5/5 바탕화면 아이콘 확인"
if command -v gnome-extensions >/dev/null && gnome-extensions list --enabled 2>/dev/null | grep -q '^ding@rastersoft.com$'; then
  read -rp "   바탕화면 아이콘 기능이 켜져 있어요. 배경화면과 겹칠 수 있어서 끄는 걸 추천해요. 끌까요? [Y/n] " ans
  if [ "${ans:-Y}" != "n" ] && [ "${ans:-Y}" != "N" ]; then
    gnome-extensions disable ding@rastersoft.com
    echo "   껐어요. (다시 켜기: gnome-extensions enable ding@rastersoft.com)"
  fi
fi

echo
if [ "${XDG_SESSION_TYPE:-}" = "x11" ]; then
  pkill -f "$DEST/pixel-field.py" 2>/dev/null || true
  nohup /usr/bin/python3 "$DEST/pixel-field.py" >/dev/null 2>&1 &
  echo "설치 끝! 지금 바로 띄웠어요."
else
  echo "설치 끝! 단, 지금은 ${XDG_SESSION_TYPE:-알 수 없는} 세션이에요."
  echo "로그아웃 → 로그인 화면에서 이름을 누른 뒤 오른쪽 아래 톱니바퀴 → 'Ubuntu on Xorg' 선택 → 로그인하면 자동으로 떠요."
fi
echo "설정 파일: $DEST/web/config.js"
