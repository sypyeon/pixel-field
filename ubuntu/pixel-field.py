#!/usr/bin/env python3
"""Pixel Field: web/index.html을 바탕화면 맨 아래 창으로 띄우는 작은 프로그램.

- 127.0.0.1에 작은 웹 서버를 열어 web 폴더와 /sys(CPU·RAM 사용률)를 제공해요.
- GTK 창을 '바탕화면' 종류로 만들어 다른 창들 아래에 깔아요. (Ubuntu on Xorg 세션 전용)
- 환경 변수 PF_MONITOR=번호 로 띄울 모니터를 고를 수 있어요. 기본은 주 모니터.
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
    view.load_uri('http://127.0.0.1:%d/index.html' % PORT)
    win.add(view)

    display = Gdk.Display.get_default()

    def place(*_):
        want = int(os.environ.get('PF_MONITOR', '-1'))
        mon = None
        if 0 <= want < display.get_n_monitors():
            mon = display.get_monitor(want)
        mon = mon or display.get_primary_monitor() or display.get_monitor(0)
        g = mon.get_geometry()
        win.move(g.x, g.y)
        win.resize(g.width, g.height)

    place()
    display.get_default_screen().connect('monitors-changed', place)
    win.connect('destroy', Gtk.main_quit)
    win.show_all()
    Gtk.main()


if __name__ == '__main__':
    main()
