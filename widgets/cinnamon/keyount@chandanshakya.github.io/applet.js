// Keyount — Cinnamon applet.
// Panel label shows today's words; menu shows full stats and
// Pause/Resume. Polls `wordcount json` every 30s. No network.
const Applet = imports.ui.applet;
const PopupMenu = imports.ui.popupMenu;
const Util = imports.misc.util;
const Mainloop = imports.mainloop;
const GLib = imports.gi.GLib;
const Gio = imports.gi.Gio;

const HOME = GLib.get_home_dir();
const WORDCOUNT = HOME + "/.local/bin/wordcount";
const PAUSE_FILE = HOME + "/.local/share/keyount/PAUSED";

function isPaused() {
    return Gio.File.new_for_path(PAUSE_FILE).query_exists(null);
}

class KeyountApplet extends Applet.TextApplet {
    constructor(metadata, orientation, panelHeight, instanceId) {
        super(orientation, panelHeight, instanceId);
        this.set_applet_label("⌨ 0");
        this.set_applet_tooltip("Keyount");

        this.menuManager = new PopupMenu.PopupMenuManager(this);
        this.menu = new Applet.AppletPopupMenu(this, orientation);
        this.menuManager.addMenu(this.menu);

        this.statsItem = new PopupMenu.PopupMenuItem("Loading…", { reactive: false });
        this.menu.addMenuItem(this.statsItem);
        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());

        this.toggleItem = new PopupMenu.PopupMenuItem("Pause");
        this.toggleItem.connect("activate", () => {
            Util.spawnCommandLine(WORDCOUNT + (isPaused() ? " resume" : " pause"));
            Mainloop.timeout_add(300, () => { this.refresh(); return false; });
        });
        this.menu.addMenuItem(this.toggleItem);

        const refreshItem = new PopupMenu.PopupMenuItem("Refresh");
        refreshItem.connect("activate", () => this.refresh());
        this.menu.addMenuItem(refreshItem);

        const reportItem = new PopupMenu.PopupMenuItem("Open report");
        reportItem.connect("activate", () => {
            Util.spawnCommandLine(WORDCOUNT + " report && xdg-open " +
                GLib.get_home_dir() + "/.local/share/keyount/report.html");
        });
        this.menu.addMenuItem(reportItem);

        this.refresh();
        this.timer = Mainloop.timeout_add_seconds(30, () => {
            this.refresh();
            return true; // keep repeating
        });
    }

    refresh() {
        Util.spawnCommandLineAsyncIO(WORDCOUNT + " json", (stdout) => {
            let d = {};
            try { d = JSON.parse(stdout || "{}"); } catch (e) { /* keep zeros */ }
            const paused = isPaused();
            this.set_applet_label("⌨ " + (d.words || 0).toLocaleString() + (paused ? " ⏸" : ""));
            const activeMin = Math.round((d.active_seconds || 0) / 60);
            const wpm = d.active_seconds > 0 ? Math.round(d.words / (d.active_seconds / 60)) : 0;
            this.statsItem.label.set_text(
                (d.words || 0) + " words • " + (d.keys || 0) + " keys • " + (d.chars || 0) + " chars\n" +
                (d.backspaces || 0) + " backspaces • " + (d.mouse_clicks || 0) + " clicks\n" +
                "Active " + activeMin + " min • " + wpm + " WPM • Best burst " + (d.best_burst_wpm || 0) + " WPM" +
                (paused ? "\nPaused — not counting" : ""));
            this.toggleItem.label.set_text(paused ? "Resume" : "Pause");
        });
    }

    on_applet_clicked() {
        this.menu.toggle();
    }

    on_applet_removed_from_panel() {
        if (this.timer) {
            Mainloop.source_remove(this.timer);
            this.timer = null;
        }
    }
}

function main(metadata, orientation, panelHeight, instanceId) {
    return new KeyountApplet(metadata, orientation, panelHeight, instanceId);
}
