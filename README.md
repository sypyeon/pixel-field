# pixel-field

픽셀 들판 위를 포켓몬 4마리가 걸어다니는 가벼운 배경화면이에요.
시계, 날씨, CPU/RAM 사용률을 픽셀 글꼴로 함께 보여줘요.

- **오늘의 포켓몬:** 1~3세대(386마리) 중 날짜마다 4마리를 골라요. 움직이는 스프라이트로 제자리에서 움직이고, 들판을 좌우로 걷고, 가끔 깡충 뛰어요.
- **시간대별 색:** 설정한 도시의 일출·일몰 시간에 맞춰 새벽 → 낮 → 노을 → 밤으로 바뀌어요.
- **위치:** 우분투에서는 기본으로 노트북 위치(설정 → 개인 정보 → 위치 서비스)를 써요. 도시를 직접 정할 수도 있어요.
- **날씨:** 비나 눈이 오면 화면이 회색빛으로 바뀌고 빗줄기나 눈송이가 깔려요.
- **가벼움:** 움직이는 건 작은 스프라이트 4개뿐이에요. 시계는 1분, 날씨는 30분마다 갱신해요. 우분투에서는 포켓몬을 1초에 10번만 그려요.

## 배경 사진은 직접 넣어야 해요

배경으로 쓴 픽셀 들판 사진은 다른 작가의 그림이라 이 저장소에 넣지 않았어요.

- 사용한 사진: [8-Bit Hoenn Horizon (Wallpaper Abyss)](https://wall.alphacoders.com/big.php?i=574726), 1920×1200
- 원작자는 표시돼 있지 않고, 사이트에는 "개인적 용도로만 무료"라고 적혀 있어요. 다른 용도로 쓰려면 원작자에게 따로 허락을 받아야 해요.

이 사진이나 마음에 드는 다른 사진(16:9 또는 16:10 권장)을 받아서 **`field-bg.jpg`** 라는 이름으로 아래 위치에 넣어 주세요.

- 윈도우: `windows/field/`, `windows/field-plain/`
- 우분투: `ubuntu/web/`

사진이 없으면 하늘색 단색 배경으로 떠요.

같은 폴더에 **`field-dawn.jpg`, `field-evening.jpg`, `field-night.jpg`** 를 넣으면 새벽·노을·밤에는 그 사진으로 천천히 바뀌어요. (같은 그림을 시간대 색으로 다시 칠한 사진을 넣으면 돼요.) 없으면 낮 사진 위에 색을 덮어서 보여 줘요. 이 사진들도 저장소에는 넣지 않아요.

## 윈도우 (Lively Wallpaper)

[Lively Wallpaper](https://www.rocksdanister.com/lively/)가 필요해요.

| 폴더 | 내용 |
|---|---|
| `windows/field` | 포켓몬, 시계, 날씨, CPU/RAM이 있는 주 배경화면 |
| `windows/field-plain` | 사진과 시간대별 색만 있는 보조 모니터용 배경화면 (CPU를 거의 안 써요) |

1. 각 폴더에 `field-bg.jpg`를 넣어요.
2. 폴더 안의 파일들을 zip으로 묶어요. 폴더째가 아니라, `index.html`이 zip 맨 위에 오게 묶어요.
3. Lively에서 **+ (배경화면 추가)** 를 눌러 zip을 고르고, 원하는 모니터에 적용해요.
4. 도시, 24시간제 같은 설정은 Lively에서 배경화면의 **사용자 지정** 메뉴로 바꿀 수 있어요.

CPU/RAM 표시는 Lively의 시스템 정보 기능을 써요. 이 기능 때문에 CPU를 2% 정도 써요.

## 우분투 26.04 이상 (GNOME 50, Wayland)

26.04부터는 Xorg 세션이 없어져서 작은 GNOME Shell 확장 기능으로 배경화면을 깔아요. `gnome` 폴더를 써요.

1. `ubuntu/web/`에 `field-bg.jpg`를 넣어요. (웹 파일은 24.04 버전과 같이 써요.)
2. `gnome` 폴더에서 실행해요.
   ```bash
   bash install.sh
   ```
3. 처음 설치했다면 로그아웃했다가 다시 로그인해요. Wayland에서는 새 확장 기능을 다시 로그인해야 불러와요.

`sudo`는 필요한 패키지가 하나도 없을 때 apt로 설치하는 데만 써요. 이미 있으면 묻지 않아요.

- GTK4 + WebKit 6.0이 있으면 그걸로 그려요. CPU를 가장 적게 써요.
- 없으면 GTK3 + WebKit2 4.1로 그려요. 이 경우 아래 패키지를 설치하면 CPU를 더 아낄 수 있어요(선택).
  ```bash
  sudo apt install gir1.2-webkit-6.0
  ```

나머지는 모두 홈 폴더 안(`~/.local/share/pixel-field`, `~/.local/share/gnome-shell/extensions`)에만 설치돼요.

바탕화면이 보일 때 CPU를 코어 하나 기준 8% 정도(16코어 노트북 전체로는 0.5% 정도) 써요. 창에 가려져 있을 때는 거의 안 써요.

주 모니터에는 포켓몬·시계·날씨·CPU/RAM이, 나머지 모니터에는 사진과 시간대별 색만 떠요. 개요 화면(Super 키)과 Dock도 평소처럼 보여요.

- 설정: `~/.local/share/pixel-field/web/config.js`
  - `city`: `'auto'`면 노트북 위치를 써요. 직접 정하려면 `'부산'`, `'Tokyo'`, `'37.56,126.97'`처럼 써요
  - `monitor`: 포켓몬을 띄울 모니터 번호(0부터). `-1`이면 주 모니터
  - `others`: `false`면 나머지 모니터에는 아무것도 안 띄워요(GNOME 기본 배경)
- 설정을 바꾼 뒤 다시 띄우기: `pkill -f pixel-field-renderer.py` (몇 초 뒤 자동으로 다시 떠요)
- 지우기: `bash gnome/uninstall.sh`

## 우분투 24.04 (GNOME, Xorg 세션)

26.04 이상에서는 위의 `gnome` 폴더를 쓰세요. 이 방법은 Xorg 세션이 있는 24.04에서만 돼요.


1. `ubuntu/web/`에 `field-bg.jpg`를 넣어요.
2. `ubuntu` 폴더에서 실행해요.
   ```bash
   bash install.sh
   ```
3. 로그아웃 → 로그인 화면에서 이름 클릭 → 오른쪽 아래 톱니바퀴 → **Ubuntu on Xorg** → 로그인.

`sudo`는 필요한 패키지(python3-gi, gir1.2-gtk-3.0, gir1.2-webkit2-4.1)가 없을 때 apt로 설치하는 데만 써요. 이미 있으면 묻지 않아요. 나머지는 모두 홈 폴더 안(`~/.local/share/pixel-field`, `~/.config/autostart`)에만 설치돼요.

이후에는 로그인할 때마다 자동으로 떠요. 기본 Wayland 세션에서는 바탕화면 뒤에 창을 깔 수 없어서 Xorg 세션이 필요해요.

주 모니터에는 포켓몬·시계·날씨·CPU/RAM이, 나머지 모니터에는 사진과 시간대별 색만 떠요.

- 설정: `~/.local/share/pixel-field/web/config.js` (`city`는 위와 같아요)
- 다시 실행: `pkill -f pixel-field.py; nohup python3 ~/.local/share/pixel-field/pixel-field.py >/dev/null 2>&1 &`
- 포켓몬을 다른 모니터에 띄우기: 실행할 때 앞에 `PF_MONITOR=1` (0부터 시작하는 모니터 번호)
- 나머지 모니터는 그냥 사진만 두기: 실행할 때 앞에 `PF_OTHERS=0`
- 지우기: `bash uninstall.sh`

## 사용한 것들

- 포켓몬 스프라이트와 이름: [PokeAPI](https://pokeapi.co/) ([sprites](https://github.com/PokeAPI/sprites)). 실행할 때 불러오고, 이 저장소에는 들어 있지 않아요.
- 날씨, 일출·일몰: [Open-Meteo](https://open-meteo.com/)
- 픽셀 글꼴: [Galmuri](https://github.com/quiple/galmuri) (SIL Open Font License)

## 알림

비공식 팬 프로젝트예요. 포켓몬과 관련된 이름, 이미지, 상표의 권리는 Nintendo, Creatures Inc., GAME FREAK inc.에 있어요.
이 저장소의 코드는 [MIT 라이선스](LICENSE)를 따라요.
