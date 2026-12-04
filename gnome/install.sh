#!/usr/bin/env bash
# Pixel Field 설치 (Ubuntu 26.04 이상, GNOME Wayland 세션)
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
WEB_SRC="$HERE/../ubuntu/web"   # 웹 파일은 우분투 24.04 버전과 같이 써요
DEST="$HOME/.local/share/pixel-field"
UUID="pixel-field@sypyeon.github.io"
EXT_DEST="$HOME/.local/share/gnome-shell/extensions/$UUID"
OLD_AUTOSTART="$HOME/.config/autostart/pixel-field.desktop"

echo "== 1/6 필요한 패키지 확인"
# sudo는 아래 패키지가 없을 때 apt로 설치하는 데만 써요. 나머지 단계는 전부 내 홈 폴더 안에서만 일어나요.
# 렌더러는 GTK4 + WebKit 6.0을 먼저 쓰고(CPU를 덜 써요), 없으면 GTK3 + WebKit2 4.1로 돌아가요.
has() { python3 -c "import gi; gi.require_version('Gtk', '$1'); gi.require_version('$2', '$3'); from gi.repository import Gtk, $2" 2>/dev/null; }
if has 4.0 WebKit 6.0; then
  echo "   필요한 패키지가 이미 있어요(GTK4). sudo 없이 진행해요."
elif has 3.0 WebKit2 4.1; then
  echo "   GTK3 방식으로 그려요. 'sudo apt install gir1.2-webkit-6.0' 을 설치하면 CPU를 더 적게 써요(선택)."
else
  MISSING=""
  for p in python3-gi gir1.2-gtk-4.0 gir1.2-webkit-6.0; do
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

echo "== 2/6 이전(24.04용) 설치 흔적 정리"
if [ -f "$OLD_AUTOSTART" ]; then
  rm -f "$OLD_AUTOSTART"
  echo "   예전 자동 실행 항목을 지웠어요. (이제는 확장 기능이 실행해요)"
fi
pkill -f "$DEST/pixel-field.py" 2>/dev/null || true
rm -f "$DEST/pixel-field.py"

echo "== 3/6 파일 복사: $DEST"
KEEP="$(mktemp -d)"
for f in config.js ditto.gif ditto.json; do
  if [ -f "$DEST/web/$f" ]; then cp "$DEST/web/$f" "$KEEP/"; fi
done
mkdir -p "$DEST"
cp "$HERE/renderer/pixel-field-renderer.py" "$DEST/"
chmod +x "$DEST/pixel-field-renderer.py"
rm -rf "$DEST/web"
cp -r "$WEB_SRC" "$DEST/web"
if [ -f "$KEEP/config.js" ]; then echo "   기존 config.js 설정은 그대로 유지했어요."; fi
cp "$KEEP/"* "$DEST/web/" 2>/dev/null || true
rm -rf "$KEEP"
# 인터넷이 안 될 때 대신 나오는 메타몽(132번) 그림과 이름을 내 컴퓨터에 받아 둬요. (저장소에는 넣지 않아요)
if [ ! -s "$DEST/web/ditto.gif" ] || [ ! -s "$DEST/web/ditto.json" ]; then
  SPR="https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/versions/generation-v/black-white/animated/132.gif"
  if curl -fsSL --max-time 20 "$SPR" -o "$DEST/web/ditto.gif.part" &&
     curl -fsSL --max-time 20 "https://pokeapi.co/api/v2/pokemon-species/132" |
       python3 -c "import json,sys; d=json.load(sys.stdin); n=[x['name'] for x in d['names'] if x['language']['name']=='ko']; json.dump({'name': (n or [d['name']])[0]}, open(sys.argv[1],'w'), ensure_ascii=False)" "$DEST/web/ditto.json"; then
    mv "$DEST/web/ditto.gif.part" "$DEST/web/ditto.gif"
    echo "   인터넷이 안 될 때 쓸 그림을 받아 뒀어요."
  else
    rm -f "$DEST/web/ditto.gif.part"
    echo "   (인터넷이 안 돼서 오프라인용 그림은 나중에 받을게요. 다음에 install.sh를 다시 실행하거나, 인터넷이 될 때 자동으로 저장돼요.)"
  fi
fi
if [ ! -f "$DEST/web/field-bg.jpg" ]; then
  echo "   ubuntu/web/field-bg.jpg 가 없어서 하늘색 배경으로 떠요. 사진을 넣고 install.sh를 다시 실행하면 돼요."
fi

echo "== 4/6 확장 기능 설치: $EXT_DEST"
mkdir -p "$EXT_DEST"
cp "$HERE/extension/$UUID/"* "$EXT_DEST/"
# 아직 GNOME이 모르는 새 확장은 gnome-extensions enable이 실패해서, 켜진 목록에 직접 넣어요.
python3 - "$UUID" <<'EOF'
import ast, subprocess, sys
uuid = sys.argv[1]
cur = subprocess.run(['gsettings', 'get', 'org.gnome.shell', 'enabled-extensions'],
                     capture_output=True, text=True, check=True).stdout.strip()
lst = ast.literal_eval(cur.removeprefix('@as ')) if cur else []
if uuid not in lst:
    lst.append(uuid)
    subprocess.run(['gsettings', 'set', 'org.gnome.shell', 'enabled-extensions', str(lst)], check=True)
EOF
gsettings set org.gnome.shell disable-user-extensions false

echo "== 5/6 GNOME 배경도 같은 사진으로 (개요 화면·나머지 모니터용)"
if [ -f "$DEST/web/field-bg.jpg" ]; then
  gsettings set org.gnome.desktop.background picture-uri "file://$DEST/web/field-bg.jpg"
  gsettings set org.gnome.desktop.background picture-uri-dark "file://$DEST/web/field-bg.jpg"
  gsettings set org.gnome.desktop.background picture-options 'zoom'
else
  echo "   사진이 없어서 건너뛰었어요."
fi

echo "== 6/6 바탕화면 아이콘 확인"
if command -v gnome-extensions >/dev/null && gnome-extensions list --enabled 2>/dev/null | grep -q '^ding@rastersoft.com$'; then
  read -rp "   바탕화면 아이콘 기능이 켜져 있어요. 배경화면과 겹칠 수 있어서 끄는 걸 추천해요. 끌까요? [Y/n] " ans
  if [ "${ans:-Y}" != "n" ] && [ "${ans:-Y}" != "N" ]; then
    gnome-extensions disable ding@rastersoft.com
    echo "   껐어요. (다시 켜기: gnome-extensions enable ding@rastersoft.com)"
  fi
fi

echo
if gnome-extensions info "$UUID" 2>/dev/null | grep -qE '(State|상태): ACTIVE$'; then
  # 확장이 이미 돌고 있으면 렌더러만 다시 띄우면 돼요(확장이 몇 초 뒤 자동으로 다시 실행).
  pkill -f "$DEST/pixel-field-renderer.py" 2>/dev/null || true
  echo "설치 끝! 배경화면을 새 파일로 다시 띄웠어요."
  echo "(extension.js를 바꿨다면 로그아웃 후 다시 로그인해야 적용돼요.)"
else
  echo "설치 끝! 로그아웃 후 다시 로그인하면 배경화면이 떠요."
  echo "(Wayland에서는 새 확장 기능을 불러오려면 다시 로그인해야 해요.)"
fi
echo "설정 파일: $DEST/web/config.js"
