#!/usr/bin/env python3
"""
System-tray companion for the Windows port.

Installed by default alongside the counter: as `keyount-tray.exe`
in the standalone-binary install, or as this script in the
Python fallback install (where it needs the third-party packages
pystray and Pillow — `pip install pystray Pillow`; the counter
itself never needs them). install.ps1 registers it as its own
logon task (`Keyount Tray`).

Shows today's word count in the tray tooltip; menu offers
Pause/Resume, Open report, and Quit. It only reads the same local
JSON files the counter writes — no network, no key access.

Run it manually (from the install dir):
    pythonw tray.py
"""
import json
import subprocess
import sys
import threading
import time
from datetime import date
from pathlib import Path

try:
    import pystray
    from PIL import Image, ImageDraw
except ImportError:
    print("tray.py needs the optional packages pystray and Pillow:\n"
          "  pip install pystray Pillow\n"
          "The counter itself (counter_win.py) does not need them.",
          file=sys.stderr)
    raise SystemExit(1)

DATA_DIR = Path.home() / ".local" / "share" / "keyount"
PAUSE_FILE = DATA_DIR / "PAUSED"
# When frozen (PyInstaller onefile), __file__ points into a temp
# unpack dir — the real install dir is where the .exe lives.
HERE = (Path(sys.executable).resolve().parent
        if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parent)
WORDCOUNT_EXE = HERE / "wordcount.exe"
WORDCOUNT_PY = HERE / "wordcount.py"


CONFIG_PATH = Path.home() / ".config" / "keyount" / "config.json"
# Hide the console window when spawning wordcount.exe (a console
# app) from this windowless tray process — without it, a cmd
# window flashes open and closes on every call.
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def today_data():
    p = DATA_DIR / f"{date.today().isoformat()}.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def today_words():
    return int(today_data().get("words", 0))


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


def daily_goal():
    try:
        return int(json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
                   .get("daily_goal_words", 0))
    except Exception:
        return 0


def fmt_active(seconds):
    m = int(seconds) // 60
    return f"{m // 60}h {m % 60:02d}m" if m >= 60 else f"{m}m"


def make_icon():
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([4, 14, 60, 50], radius=8, fill=(74, 144, 217, 255))
    for r in range(3):
        for c in range(5):
            x, y = 10 + c * 10, 20 + r * 9
            d.rectangle([x, y, x + 6, y + 5], fill=(255, 255, 255, 255))
    d.rectangle([18, 44, 46, 48], fill=(255, 255, 255, 255))
    return img


def run_wordcount(*args):
    # Binary install: sibling wordcount.exe. Python install:
    # run wordcount.py with this interpreter.
    if WORDCOUNT_EXE.exists():
        cmd = [str(WORDCOUNT_EXE), *args]
    else:
        cmd = [sys.executable, str(WORDCOUNT_PY), *args]
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=NO_WINDOW)


def main():
    def toggle(icon, item):
        run_wordcount("toggle")
        time.sleep(0.3)
        icon.update_menu()

    def open_report(icon, item):
        # Generate report.html via the CLI (hidden, no console
        # flash), then open it in the default browser.
        if WORDCOUNT_EXE.exists():
            cmd = [str(WORDCOUNT_EXE), "report"]
        else:
            cmd = [sys.executable, str(WORDCOUNT_PY), "report"]
        try:
            subprocess.run(cmd, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL,
                           creationflags=NO_WINDOW, timeout=30)
        except Exception:
            pass
        report = DATA_DIR / "report.html"
        if report.exists():
            open_in_app_window(report)

    def open_in_app_window(report):
        """Open the report in its own app-style window (Edge/Chrome
        --app mode: no tabs, no address bar). Falls back to the
        default browser."""
        import os
        import shutil
        url = report.as_uri()
        for exe in ("msedge", "chrome"):
            path = shutil.which(exe)
            if not path:
                for cand in (
                    rf"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                    rf"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                    rf"C:\Program Files\Google\Chrome\Application\chrome.exe",
                    rf"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                ):
                    if os.path.exists(cand):
                        path = cand
                        break
            if path:
                subprocess.Popen(
                    [path, f"--app={url}", "--window-size=1100,820"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    creationflags=NO_WINDOW)
                return
        os.startfile(str(report))  # noqa: S606 - local file, user clicked

    def toggle_heatmap(icon, item):
        # The counter reloads config when it changes, so this
        # takes effect immediately — no restart needed.
        set_heatmap(not heatmap_on())
        icon.menu = menu()
        icon.update_menu()

    def refresh_now(icon, item):
        icon.title = f"Keyount — {today_words():,} words today"
        icon.menu = menu()
        icon.update_menu()

    def quit_app(icon, item):
        icon.stop()

    def menu():
        paused = PAUSE_FILE.exists()
        d = today_data()
        words = int(d.get("words", 0))
        goal = daily_goal()
        words_line = f"Words: {words:,}" + (f" / {goal:,} goal" if goal else "")
        return pystray.Menu(
            pystray.MenuItem(words_line, None, enabled=False),
            pystray.MenuItem(
                f"Keys: {int(d.get('keys', 0)):,}  •  Chars: {int(d.get('chars', 0)):,}",
                None, enabled=False),
            pystray.MenuItem(
                f"Backspaces: {int(d.get('backspaces', 0)):,}  •  "
                f"Clicks: {int(d.get('mouse_clicks', 0)):,}",
                None, enabled=False),
            pystray.MenuItem(
                f"Active: {fmt_active(d.get('active_seconds', 0))}  •  "
                f"Best burst: {int(d.get('best_burst_wpm', 0))} WPM",
                None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Resume" if paused else "Pause", toggle),
            pystray.MenuItem(f"Heatmap: {'On' if heatmap_on() else 'Off'}",
                             toggle_heatmap),
            pystray.MenuItem("Refresh", refresh_now),
            # default=True: left-click on the tray icon opens the
            # report directly instead of doing nothing.
            pystray.MenuItem("Open report", open_report, default=True),
            pystray.MenuItem("Quit", quit_app),
        )

    icon = pystray.Icon("keyount", make_icon(),
                        "Keyount", menu=menu())

    def regenerate_report():
        # Keep report.html fresh so an open report window (which
        # auto-reloads every 30s) shows current data without the
        # user reopening it.
        if WORDCOUNT_EXE.exists():
            cmd = [str(WORDCOUNT_EXE), "report"]
        else:
            cmd = [sys.executable, str(WORDCOUNT_PY), "report"]
        try:
            subprocess.run(cmd, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL,
                           creationflags=NO_WINDOW, timeout=30)
        except Exception:
            pass

    def refresh_loop():
        while True:
            icon.title = f"Keyount — {today_words():,} words today"
            icon.menu = menu()
            regenerate_report()
            time.sleep(30)

    threading.Thread(target=refresh_loop, daemon=True).start()
    icon.run()


if __name__ == "__main__":
    main()
