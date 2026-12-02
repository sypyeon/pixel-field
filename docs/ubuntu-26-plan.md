# Ubuntu 26.04 (GNOME 50, Wayland 전용) 지원 작업 계획

이 문서는 다른 컴퓨터(윈도우)에서 진행한 작업을 Ubuntu 26.04 노트북에서 이어서 하기 위한 인수인계 문서예요.
노트북에서 Claude Code를 실행했다면 이 문서를 먼저 읽고 진행하면 돼요.

## 사용자에 대해

- **답변은 한국어로** 해 주세요. 영어 답변은 읽기 불편해해요.
- 설명은 쉬운 말로, 결과 위주로 해 주세요.
- `sudo`를 꺼려요. 꼭 필요할 때(apt 패키지 설치)만, 무엇을 왜 설치하는지 먼저 보여 주고 물어보세요.
- 이 저장소는 **공개(public)** 예요. 아래 "지켜야 할 것"을 꼭 지켜 주세요.

## 지금까지의 상황

- 윈도우에서는 Lively Wallpaper로 `windows/field`(포켓몬·시계·날씨·CPU/RAM)와 `windows/field-plain`(사진+시간대 색)을 잘 쓰고 있어요.
- `ubuntu/` 폴더는 **Ubuntu 24.04 + "Ubuntu on Xorg" 세션**용으로 만들었어요.
  - `pixel-field.py`: 127.0.0.1:47614에 작은 웹 서버(web 폴더 + `/sys`로 CPU·RAM %)를 열고, GTK3 + WebKit2GTK 4.1 창을 X11의 DESKTOP 타입 힌트로 바탕화면 맨 아래에 깔아요. 모니터마다 창 하나. 주 모니터는 `index.html`, 나머지는 `plain.html`.
  - `web/index.html`: 픽셀 들판 배경, 날짜별 포켓몬 4마리(PokeAPI, 1~3세대, Black/White 움직이는 GIF, 좌우로 걷기·깡충), 시계, 날씨(Open-Meteo), 일출·일몰 기준 낮/노을/밤 색, 비·눈 표시, CPU/RAM 막대(`/sys`를 2초마다 조회).
  - `web/plain.html`: 사진 + 시간대 색 + 비·눈만.
  - `web/config.js`: 도시, 단위, 갱신 주기, 움직임, 시간대 색, 24시간제.
- **문제:** 사용자의 노트북은 **Ubuntu 26.04.1 LTS** 였어요. 26.04에는 GNOME Xorg 세션이 없어서(GNOME 50, Wayland 전용) 위 방식이 동작하지 않아요. Wayland에서는 일반 앱이 자기 창을 바탕화면 층에 둘 수 없기 때문이에요.

## 목표 (사용자가 고른 A안)

**작은 GNOME Shell 확장 기능을 만들어서**, 우리 웹 페이지를 띄운 창을 GNOME이 직접 바탕화면 층(배경 레이어)에 깔게 해요.
Hanabi(영상 배경화면 확장)가 쓰는 것과 같은 원리예요.

완료 기준:
1. 로그인하면 주 모니터에 `index.html`, 나머지 모니터에 `plain.html`이 바탕화면으로 떠요. 아이콘·창 아래에 깔리고, 창처럼 Alt+Tab·작업 표시줄(Dock)·개요(Activities)에 나타나지 않아요.
2. 포켓몬이 걷고, 시계·날씨·시간대 색·CPU/RAM이 윈도우 버전과 똑같이 동작해요.
3. 모니터를 꽂거나 빼면 다시 맞춰져요.
4. 설치·제거 스크립트로 끝나고, 필요한 apt 패키지가 이미 있으면 sudo를 묻지 않아요.
5. 가벼워야 해요. 평소 CPU 사용률을 측정해서 사용자에게 알려 주세요(윈도우에서는 약 2~3%).

## 구현 방향 (제안, 실제 GNOME 50 API로 확인하면서 진행)

### 1) 렌더러: `gnome/renderer/pixel-field-renderer.py`
- 기존 `ubuntu/pixel-field.py`의 웹 서버·`/sys` 코드를 재사용해요.
- 화면은 **GTK4 + WebKitGTK 6.0**(`gi.require_version('Gtk','4.0')`, `gi.require_version('WebKit','6.0')`)으로 바꿔요. 26.04에 WebKit2 4.1이 남아 있는지 불확실해서 최신 쪽을 쓰는 게 안전해요. 먼저 `python3 -c "import gi; gi.require_version('WebKit','6.0')"` 로 있는지 확인하세요.
- 모니터마다 창을 하나씩 만들고, 확장 기능이 알아볼 수 있게 **제목에 표식**을 넣어요. 예: `@pixel-field@main`, `@pixel-field@plain-1`.
- Wayland에서 GTK4 창은 스스로 위치를 못 정해요. 위치·크기·층은 확장 기능이 맡아요. 창은 장식 없이(`set_decorated(False)`) 만들기만 하면 돼요.
- 어느 모니터에 어느 창을 둘지는 렌더러가 GDK 모니터 목록(커넥터 이름 등)을 보고 제목에 담아 넘기거나, 확장 기능이 모니터 순서대로 배정하는 방식 중 쉬운 쪽으로 정해요.

### 2) 확장 기능: `gnome/extension/pixel-field@sypyeon.github.io/`
- `metadata.json`(`shell-version: ["50"]`), `extension.js`(ESM 형식, `Extension` 클래스의 `enable()`/`disable()`).
- `enable()`에서:
  - 렌더러를 `Gio.Subprocess`로 실행해요(자동 실행 .desktop 파일 대신 확장이 직접 관리). `disable()`에서 종료.
  - 새 창이 생길 때(`global.display`의 `window-created`) 제목이 `@pixel-field@`로 시작하면 우리 창으로 보고:
    - 해당 모니터의 위치·크기로 옮기고(`move_resize_frame`),
    - 창의 액터를 배경 레이어로 옮기거나, 배경 레이어에 그 창의 `Clutter.Clone`을 두고 원래 창은 숨겨요(Hanabi 방식).
    - Alt+Tab, Dock, 개요의 창 목록에서 빠지게 해요.
- 참고: [Hanabi 소스](https://github.com/jeffshee/gnome-ext-hanabi)에 같은 문제를 푼 코드가 있어요. **Hanabi는 GPL-3이라 코드를 그대로 복사하지 말고**, 방식만 참고해서 직접 작성하세요(이 저장소는 MIT).
- GNOME Shell 내부 API(`Main.layoutManager` 등)는 버전마다 바뀌어요. GNOME 50 소스·문서로 확인하면서 진행하세요.

### 3) 설치·제거: `gnome/install.sh`, `gnome/uninstall.sh`
- 필요한 패키지(예: `python3-gi`, `gir1.2-gtk-4.0`, `gir1.2-webkit-6.0`)가 있는지 먼저 파이썬 import로 확인 → 없을 때만 목록을 보여 주고 물어본 뒤 `sudo apt install`.
- 렌더러·웹 파일 → `~/.local/share/pixel-field/`
- 확장 기능 → `~/.local/share/gnome-shell/extensions/pixel-field@sypyeon.github.io/`
- `gnome-extensions enable pixel-field@sypyeon.github.io`
- Wayland에서는 새 확장을 불러오려면 **로그아웃 후 다시 로그인**이 필요해요. 스크립트 끝에서 안내하세요.
- 바탕화면 아이콘 확장(`ding@rastersoft.com`)이 켜져 있으면 겹칠 수 있으니 끌지 물어보세요(기존 `ubuntu/install.sh` 참고).
- `field-bg.jpg`가 없으면 하늘색 배경으로 뜨게 두고, 안내만 하세요.

### 4) 확인·디버깅
- 확장 로그: `journalctl -f -o cat /usr/bin/gnome-shell`
- 렌더러 단독 실행: `python3 ~/.local/share/pixel-field/pixel-field-renderer.py` (창이 일반 창으로 떠야 정상)
- 로그아웃 없이 시험하려면 GNOME 버전에 따라 `dbus-run-session gnome-shell --devkit` 또는 `--nested --wayland` 로 중첩 세션을 띄울 수 있어요. 안 되면 로그아웃/로그인으로 확인하세요.
- CPU 측정: `top` 또는 `ps -o %cpu` 로 렌더러·WebKit 프로세스와 gnome-shell을 몇 초간 확인.

### 5) 마무리
- 기존 `ubuntu/` 폴더는 **24.04(Xorg) 전용**으로 남기고 README에 그렇게 표시해요.
- README의 우분투 부분에 26.04 이상은 `gnome/` 폴더를 쓰라고 안내를 추가해요.
- 사용자에게 한국어로 결과와 측정값을 알려 주고, 커밋·푸시는 사용자가 원할 때 하세요.

## 지켜야 할 것

- **`field-bg.jpg`(배경 사진)는 절대 커밋하지 마세요.** 원작자 미상, "개인 용도로만 무료" 조건이라 공개 저장소에 올리면 안 돼요. `.gitignore`에 이미 들어 있어요. 출처 링크는 README에 있어요.
- 포켓몬 이미지·이름을 저장소에 넣지 마세요. 실행할 때 PokeAPI에서 불러오는 방식을 유지해요.
- 커밋 작성자 이메일은 GitHub noreply 주소를 쓰세요: `168608287+sypyeon@users.noreply.github.com` (사용자 이름 `sypyeon`).
- 코드에 개인 경로·토큰·이메일을 넣지 마세요.
- 셸 스크립트·파이썬 파일은 LF 줄바꿈이어야 해요(`.gitattributes`로 설정돼 있어요).
