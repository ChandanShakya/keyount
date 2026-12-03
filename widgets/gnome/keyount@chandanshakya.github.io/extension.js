// Keyount — GNOME Shell extension (45+).
// Panel label shows today's words; menu shows full stats and
// Pause/Resume. Polls `wordcount json` every 30s. No network.
import St from 'gi://St';
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

const HOME = GLib.get_home_dir();
const WORDCOUNT = `${HOME}/.local/bin/wordcount`;
const PAUSE_FILE = `${HOME}/.local/share/keyount/PAUSED`;

function isPaused() {
    return Gio.File.new_for_path(PAUSE_FILE).query_exists(null);
}

function runAsync(argv, callback) {
    try {
        const proc = Gio.Subprocess.new(argv, Gio.SubprocessFlags.STDOUT_PIPE);
        proc.communicate_utf8_async(null, null, (p, res) => {
            try {
                const [, stdout] = p.communicate_utf8_finish(res);
                callback(stdout ?? '');
            } catch (e) {
                callback('');
            }
        });
    } catch (e) {
        callback('');
    }
}

const Indicator = GObject.registerClass(
class Indicator extends PanelMenu.Button {
    _init() {
        super._init(0.0, 'Keyount', false);
        this._label = new St.Label({text: '⌨ 0', y_align: Clutter.ActorAlign.CENTER});
        this.add_child(this._label);

        this._statsItem = new PopupMenu.PopupMenuItem('Loading…', {reactive: false});
        this.menu.addMenuItem(this._statsItem);
        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());

        this._toggleItem = new PopupMenu.PopupMenuItem('Pause');
        this._toggleItem.connect('activate', () => {
            runAsync([WORDCOUNT, isPaused() ? 'resume' : 'pause'], () => this._refresh());
        });
        this.menu.addMenuItem(this._toggleItem);

        const refreshItem = new PopupMenu.PopupMenuItem('Refresh');
        refreshItem.connect('activate', () => this._refresh());
        this.menu.addMenuItem(refreshItem);

        const reportItem = new PopupMenu.PopupMenuItem('Open report');
        reportItem.connect('activate', () => {
            runAsync([WORDCOUNT, 'report'], () => {
                Gio.AppInfo.launch_default_for_uri(
                    'file://' + GLib.get_home_dir() + '/.local/share/keyount/report.html', null);
            });
        });
        this.menu.addMenuItem(reportItem);

        this._refresh();
        this._timer = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 30, () => {
            this._refresh();
            return GLib.SOURCE_CONTINUE;
        });
    }

    _refresh() {
        runAsync([WORDCOUNT, 'json'], stdout => {
            let d = {};
            try { d = JSON.parse(stdout || '{}'); } catch (e) { /* keep zeros */ }
            const paused = isPaused();
            this._label.text = `⌨ ${(d.words ?? 0).toLocaleString()}${paused ? ' ⏸' : ''}`;
            const activeMin = Math.round((d.active_seconds ?? 0) / 60);
            const wpm = d.active_seconds > 0 ? Math.round(d.words / (d.active_seconds / 60)) : 0;
            this._statsItem.label.text =
                `${d.words ?? 0} words • ${d.keys ?? 0} keys • ${d.chars ?? 0} chars\n` +
                `${d.backspaces ?? 0} backspaces • ${d.mouse_clicks ?? 0} clicks\n` +
                `Active ${activeMin} min • ${wpm} WPM • Best burst ${d.best_burst_wpm ?? 0} WPM` +
                (paused ? '\nPaused — not counting' : '');
            this._toggleItem.label.text = paused ? 'Resume' : 'Pause';
        });
    }

    destroy() {
        if (this._timer) {
            GLib.Source.remove(this._timer);
            this._timer = null;
        }
        super.destroy();
    }
});

export default class KeyountExtension extends Extension {
    enable() {
        this._indicator = new Indicator();
        Main.panel.addToStatusArea(this.uuid, this._indicator);
    }

    disable() {
        this._indicator?.destroy();
        this._indicator = null;
    }
}
