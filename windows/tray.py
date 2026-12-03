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


def today_words():
    p = DATA_DIR / f"{date.today().isoformat()}.json"
    try:
        return int(json.loads(p.read_text(encoding="utf-8")).get("words", 0))
    except Exception:
        return 0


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
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    def toggle(icon, item):
        run_wordcount("toggle")
        time.sleep(0.3)
        icon.update_menu()

    def open_report(icon, item):
        report = DATA_DIR / "report.html"
        # The Linux CLI generates report.html; on Windows generate a
        # minimal pointer instead of failing silently.
        if report.exists():
            subprocess.Popen(["cmd", "/c", "start", "", str(report)])
        else:
            run_wordcount("today")

    def quit_app(icon, item):
        icon.stop()

    def menu():
        paused = PAUSE_FILE.exists()
        return pystray.Menu(
            pystray.MenuItem(f"Today: {today_words():,} words", None, enabled=False),
            pystray.MenuItem("Resume" if paused else "Pause", toggle),
            pystray.MenuItem("Open report", open_report),
            pystray.MenuItem("Quit", quit_app),
        )

    icon = pystray.Icon("keyount", make_icon(),
                        "Keyount", menu=menu())

    def refresh_loop():
        while True:
            icon.title = f"Keyount — {today_words():,} words today"
            icon.menu = menu()
            time.sleep(30)

    threading.Thread(target=refresh_loop, daemon=True).start()
    icon.run()


if __name__ == "__main__":
    main()
