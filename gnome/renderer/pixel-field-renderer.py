#!/usr/bin/env python3
"""Pixel Field 렌더러 (Ubuntu 26.04+ / GNOME Wayland용).

GNOME Shell 확장(pixel-field@sypyeon.github.io)이 이 프로그램을 실행해요.
- 127.0.0.1에 작은 웹 서버를 열어 web 폴더와 /sys(CPU·RAM 사용률)를 제공해요.
- 모니터마다 장식 없는 창을 하나씩 띄워요. 창 제목에 "@pixel-field@<모니터 번호>@" 표식을 넣으면
  확장이 그 창을 해당 모니터 크기로 맞추고 바탕화면 층에 깔아 줘요.
- 주 모니터에는 index.html(포켓몬·시계·날씨·CPU/RAM), 나머지에는 plain.html(사진+시간대 색).

사용법: pixel-field-renderer.py --primary 0 --monitors "0,0,1728,972;1728,0,1920,1080"
(확장 없이 직접 실행하면 일반 창으로 떠요. 모양 확인용.)

config.js의 monitor(포켓몬을 띄울 모니터 번호, -1 = 주 모니터)와
others(false = 나머지 모니터에는 아무것도 안 띄움) 값을 읽어요.
"""
import argparse
import json
import os
import re
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, 'web')
PORT = int(os.environ.get('PF_PORT', '47614'))  # 시험용으로 따로 띄울 때만 바꿔요
TITLE_MARK = '@pixel-field@'


# ---------- CPU / RAM ----------
_cpu_lock = threading.Lock()
_cpu_last = None


def cpu_percent():
    global _cpu_last
    with open('/proc/stat') as f:
        vals = [int(x) for x in f.readline().split()[1:9]]
    idle = vals[3] + vals[4]  # idle + iowait
    total = sum(vals)
    with _cpu_lock:
        last, _cpu_last = _cpu_last, (idle, total)
    if not last or total == last[1]:
        return None
    return round(100 * (1 - (idle - last[0]) / (total - last[1])))


def ram_percent():
    info = {}
    with open('/proc/meminfo') as f:
        for line in f:
            key, rest = line.split(':', 1)
            info[key] = int(rest.split()[0])
    total, avail = info.get('MemTotal'), info.get('MemAvailable')
    if not total or avail is None:
        return None
    return round(100 * (total - avail) / total)


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path.split('?')[0] == '/sys':
            try:
                body = json.dumps({'cpu': cpu_percent(), 'ram': ram_percent()}).encode()
            except OSError:
                body = b'{}'
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache')
        super().end_headers()

    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def start_server():
    try:
        httpd = Server(('127.0.0.1', PORT), partial(Handler, directory=WEB))
    except OSError:
        print('Pixel Field가 이미 실행 중이에요. (포트 %d 사용 중)' % PORT, file=sys.stderr)
        sys.exit(1)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()


# ---------- 설정 ----------
def read_layout_config():
    """config.js에서 monitor / others 값만 간단히 읽어요."""
    monitor, others = -1, True
    try:
        with open(os.path.join(WEB, 'config.js'), encoding='utf-8') as f:
            text = re.sub(r'//[^\n]*', '', f.read())
        m = re.search(r'\bmonitor\s*:\s*(-?\d+)', text)
        if m:
            monitor = int(m.group(1))
        m = re.search(r'\bothers\s*:\s*(true|false)', text)
        if m:
            others = m.group(1) == 'true'
    except OSError:
        pass
    return monitor, others


def parse_monitors(spec):
    mons = []
    for part in filter(None, (spec or '').split(';')):
        x, y, w, h = (int(v) for v in part.split(','))
        mons.append((x, y, w, h))
    return mons


# ---------- 창 ----------
BG = '#7ec8f5'  # 페이지가 뜨기 전 잠깐 보이는 하늘색


def load_toolkit():
    """GTK4 + WebKit 6.0을 먼저 쓰고, 없으면 GTK3 + WebKit2 4.1로 돌아가요.

    GTK4 쪽은 그린 화면을 그래픽 카드에서 바로 넘겨서 CPU를 훨씬 덜 써요.
    (GTK3 쪽은 매 프레임 화면 전체를 CPU로 복사해요.)
    PF_GTK=3 으로 GTK3을 강제로 쓸 수 있어요(비교 시험용).
    """
    import gi
    if os.environ.get('PF_GTK') != '3':
        try:
            gi.require_version('Gtk', '4.0')
            gi.require_version('Gdk', '4.0')
            gi.require_version('WebKit', '6.0')
            from gi.repository import Gdk, Gtk, WebKit
            return 4, Gdk, Gtk, WebKit
        except (ValueError, ImportError):
            pass
    gi.require_version('Gtk', '3.0')
    gi.require_version('Gdk', '3.0')
    gi.require_version('WebKit2', '4.1')
    from gi.repository import Gdk, Gtk, WebKit2
    return 3, Gdk, Gtk, WebKit2


def on_permission(_view, req, WebKit):
    # 페이지는 우리 로컬 파일뿐이에요. config.js에서 city: 'auto'일 때 쓰는 위치 요청만 허락하고 나머지는 거절해요.
    if isinstance(req, WebKit.GeolocationPermissionRequest):
        req.allow()
    else:
        req.deny()
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--primary', type=int, default=0)
    ap.add_argument('--monitors', default='')
    args = ap.parse_args()

    gtk_ver, Gdk, Gtk, WebKit = load_toolkit()
    from gi.repository import GLib

    mons = parse_monitors(args.monitors)
    standalone = not mons
    if standalone:
        # 확장 없이 직접 실행한 경우: 모양 확인용으로 작은 창 하나
        mons = [(0, 0, 1280, 720)]
        args.primary = 0

    want, others = read_layout_config()
    main_idx = want if 0 <= want < len(mons) else args.primary
    if not 0 <= main_idx < len(mons):
        main_idx = 0

    start_server()

    loop = GLib.MainLoop()
    bg = Gdk.RGBA()
    bg.parse(BG)

    def on_close(*_):
        if standalone:
            loop.quit()
            return False
        return True  # 바탕화면이 실수로 닫히지 않게

    windows = []
    for i, (x, y, w, h) in enumerate(mons):
        if i == main_idx:
            page = 'index.html'
        elif others:
            page = 'plain.html'
        else:
            continue
        win = Gtk.Window(title='%s%d@%s' % (TITLE_MARK, i, page.split('.')[0]))
        win.set_decorated(False)
        win.set_default_size(w, h)
        view = WebKit.WebView()
        view.set_background_color(bg)
        view.connect('permission-request', on_permission, WebKit)
        view.load_uri('http://127.0.0.1:%d/%s' % (PORT, page))
        if gtk_ver == 4:
            win.set_child(view)
            win.connect('close-request', on_close)
            win.present()
        else:
            win.set_skip_taskbar_hint(True)
            win.set_skip_pager_hint(True)
            win.set_accept_focus(False)
            win.add(view)
            win.connect('delete-event', on_close)
            win.show_all()
        windows.append(win)

    print('Pixel Field: GTK%d로 그려요.' % gtk_ver, file=sys.stderr)
    loop.run()


if __name__ == '__main__':
    main()
