#!/usr/bin/env python3
"""Pixel Field: web/index.html을 바탕화면 맨 아래 창으로 띄우는 작은 프로그램.

- 127.0.0.1에 작은 웹 서버를 열어 web 폴더와 /sys(CPU·RAM 사용률)를 제공해요.
- GTK 창을 '바탕화면' 종류로 만들어 다른 창들 아래에 깔아요. (Ubuntu on Xorg 세션 전용)
- 주 모니터에는 index.html(포켓몬·시계·날씨·CPU/RAM), 나머지 모니터에는 plain.html(사진+시간대 색)을 띄워요.
- 환경 변수 PF_MONITOR=번호 로 index.html을 띄울 모니터를 고를 수 있어요. 기본은 주 모니터.
- 환경 변수 PF_OTHERS=0 이면 나머지 모니터에는 아무것도 띄우지 않아요. (그냥 GNOME 배경 사진)
"""
import json
import os
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, 'web')
PORT = 47614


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


def start_server():
    try:
        httpd = ThreadingHTTPServer(('127.0.0.1', PORT), partial(Handler, directory=WEB))
    except OSError:
        print('Pixel Field가 이미 실행 중이에요. (포트 %d 사용 중)' % PORT, file=sys.stderr)
        sys.exit(1)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()


# ---------- 바탕화면 창 ----------
def main():
    if os.environ.get('XDG_SESSION_TYPE') == 'wayland':
        print('지금은 Wayland 세션이에요. 로그인 화면 오른쪽 아래 톱니바퀴에서 '
              '"Ubuntu on Xorg"를 고른 뒤 다시 로그인하세요.', file=sys.stderr)
        sys.exit(1)

    import gi
    gi.require_version('Gtk', '3.0')
    gi.require_version('Gdk', '3.0')
    gi.require_version('WebKit2', '4.1')
    from gi.repository import Gdk, Gtk, WebKit2

    start_server()

    display = Gdk.Display.get_default()
    windows = []

    def make_window(page, geo):
        win = Gtk.Window(title='Pixel Field')
        win.set_type_hint(Gdk.WindowTypeHint.DESKTOP)
        win.set_decorated(False)
        win.set_skip_taskbar_hint(True)
        win.set_skip_pager_hint(True)
        win.set_keep_below(True)
        win.set_accept_focus(False)
        win.stick()
        view = WebKit2.WebView()
        view.set_background_color(Gdk.RGBA(0.494, 0.784, 0.961, 1))
        # config.js에서 city: 'auto'일 때 쓰는 위치 요청만 허락하고 나머지는 거절해요.
        view.connect('permission-request', lambda _v, req: (
            req.allow() if isinstance(req, WebKit2.GeolocationPermissionRequest) else req.deny()) or True)
        view.load_uri('http://127.0.0.1:%d/%s' % (PORT, page))
        win.add(view)
        win.move(geo.x, geo.y)
        win.set_default_size(geo.width, geo.height)
        win.resize(geo.width, geo.height)
        win.show_all()
        return win

    def build(*_):
        # 모니터마다 창 하나: 주 모니터는 포켓몬·시계가 있는 index.html, 나머지는 사진+시간대 색만 있는 plain.html
        while windows:
            windows.pop().destroy()
        n = display.get_n_monitors()
        want = int(os.environ.get('PF_MONITOR', '-1'))
        main_mon = display.get_monitor(want) if 0 <= want < n else None
        main_mon = main_mon or display.get_primary_monitor() or display.get_monitor(0)
        others = os.environ.get('PF_OTHERS', '1') != '0'
        for i in range(n):
            mon = display.get_monitor(i)
            if mon == main_mon:
                windows.append(make_window('index.html', mon.get_geometry()))
            elif others:
                windows.append(make_window('plain.html', mon.get_geometry()))

    build()
    display.get_default_screen().connect('monitors-changed', build)
    Gtk.main()


if __name__ == '__main__':
    main()
