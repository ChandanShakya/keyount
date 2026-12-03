#!/usr/bin/env python3
"""
Menu-bar companion for the macOS port.

Installed by default alongside the counter: as `keyount-menubar`
in the standalone-binary install, or as this script in the
Python fallback install (where it needs the third-party package
rumps — `pip install rumps`; the counter itself never needs it).
macos/install.sh loads it via its own LaunchAgent
(com.chandan.keyount.menubar).

Shows ⌨ + today's words in the menu bar; menu offers stats,
Pause/Resume, and Quit. It only reads the same local JSON files
the counter writes — no network, no key access.

Run it manually (from the install dir):
    python3 menubar.py
"""
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

try:
    import rumps
except ImportError:
    print("menubar.py needs the optional package rumps:\n"
          "  pip install rumps\n"
          "The counter itself (counter_mac.py) does not need it.",
          file=sys.stderr)
    raise SystemExit(1)

DATA_DIR = Path.home() / ".local" / "share" / "keyount"
PAUSE_FILE = DATA_DIR / "PAUSED"
# When frozen (PyInstaller onefile), __file__ points into a temp
# unpack dir — the real install dir is where the binary lives.
HERE = (Path(sys.executable).resolve().parent
        if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parent)
WORDCOUNT_BIN = HERE / "wordcount"
WORDCOUNT_PY = HERE / "wordcount.py"


CONFIG_PATH = Path.home() / ".config" / "keyount" / "config.json"


def heatmap_on():
    try:
        return bool(json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
                    .get("track_heatmap", False))
    except Exception:
        return False


def set_heatmap(on):
    cfg = {}
    try:
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception:
        pass
    cfg["track_heatmap"] = bool(on)
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


def today_data():
    p = DATA_DIR / f"{date.today().isoformat()}.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


class WordCounterApp(rumps.App):
    def __init__(self):
        super().__init__("⌨ 0", quit_button=None)
        self.stats_item = rumps.MenuItem("Loading…")
        self.toggle_item = rumps.MenuItem("Pause", callback=self.toggle)
        self.heatmap_item = rumps.MenuItem("Heatmap: Off", callback=self.toggle_heatmap)
        self.menu = [
            self.stats_item,
            None,
            self.toggle_item,
            self.heatmap_item,
            rumps.MenuItem("Refresh", callback=self.refresh),
            rumps.MenuItem("Open report", callback=self.open_report),
            rumps.MenuItem("Quit", callback=rumps.quit_application),
        ]
        self.refresh(None)
        rumps.Timer(self.refresh, 30).start()

    def refresh(self, _sender):
        # Keep report.html fresh for the auto-reloading report window.
        if WORDCOUNT_BIN.exists():
            cmd = [str(WORDCOUNT_BIN), "report"]
        else:
            cmd = [sys.executable, str(WORDCOUNT_PY), "report"]
        try:
            subprocess.run(cmd, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=30)
        except Exception:
            pass
        d = today_data()
        words = int(d.get("words", 0))
        paused = PAUSE_FILE.exists()
        self.title = f"⌨ {words:,}" + (" ⏸" if paused else "")
        active_min = int(d.get("active_seconds", 0)) // 60
        self.stats_item.title = (
            f"{words:,} words • {int(d.get('keys', 0)):,} keys • "
            f"{int(d.get('chars', 0)):,} chars • "
            f"{int(d.get('backspaces', 0)):,} backspaces • "
            f"{int(d.get('mouse_clicks', 0)):,} clicks • {active_min} min active • "
            f"best {int(d.get('best_burst_wpm', 0))} WPM"
        )
        self.toggle_item.title = "Resume" if paused else "Pause"
        self.heatmap_item.title = f"Heatmap: {'On' if heatmap_on() else 'Off'}"

    def toggle_heatmap(self, _sender):
        # Counter reloads config on change — takes effect live.
        set_heatmap(not heatmap_on())
        self.refresh(None)

    def toggle(self, _sender):
        # Binary install: sibling wordcount binary. Python
        # install: run wordcount.py with this interpreter.
        if WORDCOUNT_BIN.exists():
            cmd = [str(WORDCOUNT_BIN), "toggle"]
        else:
            cmd = [sys.executable, str(WORDCOUNT_PY), "toggle"]
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        rumps.Timer(lambda _: self.refresh(None), 0.3).start()

    def open_report(self, _sender):
        if WORDCOUNT_BIN.exists():
            cmd = [str(WORDCOUNT_BIN), "report"]
        else:
            cmd = [sys.executable, str(WORDCOUNT_PY), "report"]
        try:
            subprocess.run(cmd, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=30)
        except Exception:
            pass
        report = DATA_DIR / "report.html"
        if report.exists():
            subprocess.Popen(["open", str(report)])


if __name__ == "__main__":
    WordCounterApp().run()
