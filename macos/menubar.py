#!/usr/bin/env python3
"""
OPTIONAL menu-bar companion for the macOS port.

NOT installed by default and NOT part of the stdlib-only core:
requires the third-party package rumps (`pip install rumps`).
The counter itself (counter_mac.py) never needs it.

Shows ⌨ + today's words in the menu bar; menu offers stats,
Pause/Resume, and Quit. It only reads the same local JSON files
the counter writes — no network, no key access.

Run it manually (from the install dir):
    python3 menubar.py
It is intentionally not part of the LaunchAgent; add it to Login
Items yourself if you want it always.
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

DATA_DIR = Path.home() / ".local" / "share" / "local-wordcounter"
PAUSE_FILE = DATA_DIR / "PAUSED"
HERE = Path(__file__).resolve().parent
WORDCOUNT = HERE / "wordcount.py"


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
        self.menu = [
            self.stats_item,
            None,
            self.toggle_item,
            rumps.MenuItem("Refresh", callback=self.refresh),
            rumps.MenuItem("Quit", callback=rumps.quit_application),
        ]
        self.refresh(None)
        rumps.Timer(self.refresh, 30).start()

    def refresh(self, _sender):
        d = today_data()
        words = int(d.get("words", 0))
        paused = PAUSE_FILE.exists()
        self.title = f"⌨ {words:,}" + (" ⏸" if paused else "")
        active_min = int(d.get("active_seconds", 0)) // 60
        self.stats_item.title = (
            f"{words:,} words • {int(d.get('keys', 0)):,} keys • "
            f"{int(d.get('mouse_clicks', 0)):,} clicks • {active_min} min active"
        )
        self.toggle_item.title = "Resume" if paused else "Pause"

    def toggle(self, _sender):
        subprocess.Popen([sys.executable, str(WORDCOUNT), "toggle"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        rumps.Timer(lambda _: self.refresh(None), 0.3).start()


if __name__ == "__main__":
    WordCounterApp().run()
