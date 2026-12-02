// Pixel Field: 렌더러(pixel-field-renderer.py)를 실행하고, 그 화면을 GNOME 배경으로 보여 줘요.
//
// Wayland에서는 일반 앱이 자기 창을 바탕화면 아래에 둘 수 없어요. 그래서 이렇게 해요.
//   1. 확장이 Meta.WaylandClient로 렌더러를 직접 실행해요. 그래서 어느 창이 렌더러 것인지 정확히 알 수 있어요.
//   2. 렌더러 창은 투명하게, 해당 모니터 전체 화면으로 만든 뒤 바로 최소화해요.
//      Alt+Tab·Dock·개요의 창 목록에서도 빼요.
//      (보이는 창으로 두면 Dock이나 전체 화면 판정이 그 창을 '화면을 덮은 창'으로 여겨요.)
//   3. GNOME이 배경을 그릴 때(바탕화면, 개요 화면의 작업 공간 배경) 그 위에 렌더러 창의
//      살아 있는 복제본(Clutter.Clone)을 얹어요. 최소화된 창도 복제본으로는 계속 그려져요.
// 창 제목의 "@pixel-field@<모니터 번호>@" 표식으로 어느 모니터용 창인지 알아봐요.
// 모니터 구성이 바뀌면 렌더러를 다시 실행하고, 렌더러가 죽으면 잠시 뒤 다시 띄워요.

import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';

import * as Background from 'resource:///org/gnome/shell/ui/background.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Extension, InjectionManager} from 'resource:///org/gnome/shell/extensions/extension.js';

const TITLE_MARK = '@pixel-field@';
const RESTART_DELAY_S = 3;
const MAX_QUICK_RESTARTS = 5;
const STABLE_RUN_US = 10 * GLib.USEC_PER_SEC; // 이보다 짧게 돌고 꺼지면 '바로 죽음'으로 셈

export default class PixelFieldExtension extends Extension {
    enable() {
        this._enabled = true;
        this._proc = null;
        this._client = null;
        this._wantRestart = false;
        this._quickRestarts = 0;
        this._restartTimer = 0;
        this._monitorTimer = 0;
        this._windows = new Map();   // MetaWindow -> [signal ids]
        this._sources = new Map();   // 모니터 번호 -> {win, actor} (렌더러 창과 그 MetaWindowActor)
        this._holders = new Set();   // 배경 위에 얹은 복제본들

        this._renderer = GLib.build_filenamev([
            GLib.get_user_data_dir(), 'pixel-field', 'pixel-field-renderer.py']);
        this._python = GLib.find_program_in_path('python3') ?? '/usr/bin/python3';

        this._injectBackgrounds();

        this._windowCreatedId = global.display.connect('window-created',
            (_d, win) => this._onWindowCreated(win));
        this._monitorsChangedId = Main.layoutManager.connect('monitors-changed',
            () => this._onMonitorsChanged());

        this._start();
    }

    disable() {
        this._enabled = false;
        if (this._restartTimer) {
            GLib.source_remove(this._restartTimer);
            this._restartTimer = 0;
        }
        if (this._monitorTimer) {
            GLib.source_remove(this._monitorTimer);
            this._monitorTimer = 0;
        }
        global.display.disconnect(this._windowCreatedId);
        Main.layoutManager.disconnect(this._monitorsChangedId);
        for (const [win, ids] of this._windows)
            ids.forEach(id => win.disconnect(id));
        this._windows.clear();
        this._sources.clear();

        this._injections.clear();
        this._injections = null;
        for (const holder of [...this._holders])
            holder.destroy();
        this._holders.clear();
        this._reloadBackgrounds();

        const proc = this._proc;
        this._proc = null;
        this._client = null;
        proc?.force_exit();
    }

    // ---------- GNOME 배경에 복제본 얹기 ----------
    _injectBackgrounds() {
        const ext = this;
        this._injections = new InjectionManager();
        this._injections.overrideMethod(Background.BackgroundManager.prototype,
            '_createBackgroundActor', original => function (...args) {
                const backgroundActor = original.apply(this, args);
                // 잠금 화면 배경은 GNOME 기본(흐린 사진) 그대로 둬요.
                const isLockScreen = this._container?.style_class?.includes('screen-shield-background');
                if (!isLockScreen)
                    ext._addHolder(backgroundActor);
                return backgroundActor;
            });
        this._reloadBackgrounds();
    }

    _reloadBackgrounds() {
        // 이미 만들어진 배경(바탕화면·개요)을 다시 만들게 해서 복제본을 붙이거나 떼요.
        const laters = global.compositor.get_laters();
        laters.add(Meta.LaterType.BEFORE_REDRAW, () => {
            Main.layoutManager._updateBackgrounds()?.catch?.(() => {});
            try {
                Main.overview._overview._controls._workspacesDisplay._updateWorkspacesViews();
            } catch (_e) {}
            return GLib.SOURCE_REMOVE;
        });
    }

    _addHolder(backgroundActor) {
        const monitor = backgroundActor.monitor;
        const holder = new Clutter.Actor({
            layout_manager: new Clutter.BinLayout(),
            x_expand: true,
            y_expand: true,
        });
        holder._pfMonitor = monitor;
        holder._pfClone = null;
        backgroundActor.layout_manager = new Clutter.BinLayout();
        backgroundActor.add_child(holder);

        this._holders.add(holder);
        holder.connect('destroy', () => this._holders.delete(holder));
        this._setHolderSource(holder, this._sources.get(monitor)?.actor ?? null);
    }

    _setHolderSource(holder, source) {
        if (holder._pfClone?.source === source)
            return;
        holder._pfClone?.destroy();
        holder._pfClone = null;
        if (!source)
            return; // 렌더러가 아직 없으면 GNOME 기본 배경이 그대로 보여요.
        holder._pfClone = new Clutter.Clone({
            source,
            x_expand: true,
            y_expand: true,
        });
        holder.add_child(holder._pfClone);
    }

    _setSource(monitor, win, actor) {
        if (actor)
            this._sources.set(monitor, {win, actor});
        else
            this._sources.delete(monitor);
        for (const holder of this._holders) {
            if (holder._pfMonitor === monitor)
                this._setHolderSource(holder, actor);
        }
    }

    // ---------- 렌더러 실행·관리 ----------
    _start() {
        if (!GLib.file_test(this._renderer, GLib.FileTest.EXISTS)) {
            console.error(`[pixel-field] 렌더러가 없어요: ${this._renderer} (install.sh를 실행하세요)`);
            return;
        }
        const display = global.display;
        const monitors = [];
        for (let i = 0; i < display.get_n_monitors(); i++) {
            const r = display.get_monitor_geometry(i);
            monitors.push(`${r.x},${r.y},${r.width},${r.height}`);
        }
        const argv = [this._python, this._renderer,
            '--primary', String(display.get_primary_monitor()),
            '--monitors', monitors.join(';')];

        try {
            const launcher = new Gio.SubprocessLauncher({flags: Gio.SubprocessFlags.NONE});
            this._client = Meta.WaylandClient.new_subprocess(global.context, launcher, argv);
            this._proc = this._client.get_subprocess();
            launcher.close?.();
        } catch (e) {
            console.error(`[pixel-field] 렌더러 실행 실패: ${e.message}`);
            this._proc = this._client = null;
            return;
        }

        const proc = this._proc;
        const startedAt = GLib.get_monotonic_time();
        proc.wait_async(null, (_p, res) => {
            try {
                proc.wait_finish(res);
            } catch (_e) {}
            this._onExit(proc, GLib.get_monotonic_time() - startedAt);
        });
    }

    _onExit(proc, ranFor) {
        if (proc !== this._proc)
            return; // 이미 정리했거나 교체된 프로세스
        this._proc = this._client = null;
        if (!this._enabled)
            return;

        if (this._wantRestart) {
            this._wantRestart = false;
            this._quickRestarts = 0;
            this._start();
            return;
        }

        // 예기치 않게 꺼짐(또는 사용자가 pkill로 다시 시작시킴) → 잠시 뒤 다시 띄우기
        if (ranFor > STABLE_RUN_US)
            this._quickRestarts = 0;
        if (this._quickRestarts >= MAX_QUICK_RESTARTS) {
            console.error('[pixel-field] 렌더러가 계속 꺼져서 다시 띄우지 않을게요. journalctl 로그를 확인하세요.');
            return;
        }
        this._quickRestarts++;
        this._restartTimer = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, RESTART_DELAY_S, () => {
            this._restartTimer = 0;
            this._start();
            return GLib.SOURCE_REMOVE;
        });
    }

    _restart() {
        if (this._proc) {
            // 이전 프로세스가 완전히 끝난 뒤(포트가 풀린 뒤)에 새로 띄워요.
            this._wantRestart = true;
            this._proc.force_exit();
        } else if (!this._restartTimer) {
            this._start();
        }
    }

    _onMonitorsChanged() {
        // 모니터를 꽂거나 뺄 때 신호가 여러 번 올 수 있어서 잠깐 모았다가 한 번만 다시 시작해요.
        if (this._monitorTimer)
            GLib.source_remove(this._monitorTimer);
        this._monitorTimer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 1000, () => {
            this._monitorTimer = 0;
            this._restart();
            return GLib.SOURCE_REMOVE;
        });
    }

    // ---------- 렌더러 창 숨기기 ----------
    _onWindowCreated(win) {
        if (!this._client)
            return;
        try {
            if (!this._client.owns_window(win))
                return;
        } catch (_e) {
            return;
        }

        // 창이 실제로 뜨기 전에 목록에서 먼저 빼 둬요(Dock에 잠깐 나타나지 않게).
        win.hide_from_window_list();
        const actor = win.get_compositor_private();
        if (actor)
            actor.opacity = 0;

        const ids = [
            win.connect('notify::title', () => this._track(win)),
            win.connect_after('shown', () => {
                this._track(win);
                this._hide(win);
            }),
            win.connect('notify::minimized', () => {
                if (!win.minimized)
                    this._hide(win);
            }),
            win.connect('unmanaged', () => this._forget(win)),
        ];
        this._windows.set(win, ids);
        this._track(win);
    }

    _hide(win) {
        // 창 자체는 투명하게 만들어요. 복제본은 원본 투명도와 상관없이 그려져요.
        const actor = win.get_compositor_private();
        if (actor)
            actor.opacity = 0;
        if (win.minimized)
            return;
        // 1) 해당 모니터에서 전체 화면으로: 상단 바를 피해 줄어들지 않고 모니터 크기와 정확히 같아져요.
        const idx = this._monitorIndex(win);
        if (idx >= 0 && win.get_monitor() !== idx)
            win.move_to_monitor(idx);
        if (!win.is_fullscreen())
            win.make_fullscreen();
        // 2) 최소화: 화면을 덮은 창으로 취급되지 않고(Dock·전체 화면 판정), 클릭도 가로채지 않아요.
        //    창 목록에서 뺀 창은 mutter가 최소화를 막아서, 잠깐 목록에 넣었다가 최소화 후 다시 빼요.
        win.show_in_window_list();
        win.minimize();
        win.hide_from_window_list();
    }

    _forget(win) {
        this._windows.get(win)?.forEach(id => win.disconnect(id));
        this._windows.delete(win);
        // 창이 사라질 때 그 actor는 이미 해제됐을 수 있어서, actor 말고 창으로 비교해요.
        for (const [monitor, entry] of [...this._sources]) {
            if (entry.win === win)
                this._setSource(monitor, null, null);
        }
    }

    _monitorIndex(win) {
        const title = win.get_title() ?? '';
        if (!title.startsWith(TITLE_MARK))
            return -1;
        const idx = parseInt(title.slice(TITLE_MARK.length), 10);
        return Number.isInteger(idx) && idx >= 0 && idx < global.display.get_n_monitors() ? idx : -1;
    }

    _track(win) {
        const idx = this._monitorIndex(win);
        if (idx < 0)
            return;
        const actor = win.get_compositor_private();
        if (actor) {
            actor.opacity = 0;
            this._setSource(idx, win, actor);
        }
    }
}
