#!/usr/bin/env python3
"""
Local-only word/key counter for Linux (KDE Plasma, XFCE, GNOME,
Cinnamon, tiling WMs — Wayland and X11). Works on CachyOS/Arch and
Debian — it reads kernel input via libinput, so the desktop
environment and display server do not matter.

This file is the Linux front-end only: it parses
`libinput debug-events --show-keycodes` output and feeds classified
events to the shared counting core in counter_core.py (also used by
the Windows and macOS ports). All counting, config, pause, and
saving logic lives there.

Resource use (by design):
- Event-driven only: blocks waiting for key events, 0% CPU when idle.
- No polling, no timers except a throttled file save (every 2s max).
- Pause-file, date, and config checks are cached, not done on every keystroke.
- The systemd unit caps it at MemoryMax=32M and CPUQuota=5%.

Privacy by design:
- No network code at all. Nothing is uploaded, pulsed, or synced.
- No text is stored. The actual key sequence is never written to disk.
  Daily totals are saved: keys, words, chars, backspaces, mouse clicks,
  active typing seconds, hourly buckets, and best burst WPM.
- Optional per-key heatmap counts are OFF by default. Enable them only
  if you want InputScope/keyboardstats-style key-frequency stats; they
  store how often each physical key was pressed, never the sequence.
- Data stays in ~/.local/share/local-wordcounter/YYYY-MM-DD.json
  with 0600 permissions, readable only by you.

How it works:
- Runs `libinput debug-events --show-keycodes` (libinput is already
  installed on KDE/Wayland) and parses KEYBOARD_KEY / POINTER_BUTTON
  pressed lines. Example lines:
    event5  KEYBOARD_KEY    +1.817s  KEY_A (30) pressed
    event10 POINTER_BUTTON  +2.100s  BTN_LEFT (272) pressed, seat count: 1
- A "word" is counted when word characters (letters/digits) are
  followed by a boundary key (space, enter, tab, punctuation).
  Backspace reduces the current word length, so a fully deleted
  word is not counted. This is still an approximation, like other
  word counters: code, passwords, and shortcuts count differently
  from prose.
- Active time: gaps between events up to 10s count as active; longer
  gaps are idle. Burst WPM: continuous typing with gaps under 2.5s.
- Pause anytime:  touch ~/.local/share/local-wordcounter/PAUSED
  Resume:         rm ~/.local/share/local-wordcounter/PAUSED
  (the `wordcount pause` / `wordcount resume` commands do this)

Config (optional): ~/.config/local-wordcounter/config.json
  {"daily_goal_words": 3000, "track_mouse": true, "track_heatmap": false}

Usage:
  local-wordcounter.py            # run the counter (for systemd)
  local-wordcounter.py --selftest # read sample lines from stdin, print totals
  local-wordcounter.py --selftest --heatmap  # selftest with heatmap on

Requires: your user in the `input` group so libinput can read
/dev/input/event* without sudo:
  sudo usermod -aG input "$USER"   # then log out / log in
"""
import json
import os
import re
import signal
import subprocess
import sys
import time

# counter_core.py ships next to this file (src/ in the repo,
# ~/.local/bin/ when installed). Make sure it is importable even
# when this file is loaded via importlib from another directory.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from counter_core import (  # noqa: E402
    CHECK_INTERVAL,
    CONFIG_DIR,
    CONFIG_FILE,
    DATA_DIR,
    DEFAULT_CONFIG,
    PAUSE_FILE,
    SAVE_INTERVAL,
    Counter as _CoreCounter,
    empty_day,
    load_config,
)

KEY_RE = re.compile(r"\b(KEY_[A-Z0-9_]+)\s+\(\d+\)\s+pressed\b")
BTN_RE = re.compile(r"\b(BTN_[A-Z0-9_]+)\s+\(\d+\)\s+pressed\b")
TIME_RE = re.compile(r"\+(\d+\.\d+)s")

WORD_KEYS = {f"KEY_{c}" for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"}
WORD_KEYS.add("KEY_APOSTROPHE")  # don't -> one word

BOUNDARY_KEYS = {
    "KEY_SPACE", "KEY_ENTER", "KEY_KPENTER", "KEY_TAB",
    "KEY_DOT", "KEY_COMMA", "KEY_SEMICOLON", "KEY_SLASH",
    "KEY_BACKSLASH", "KEY_MINUS", "KEY_EQUAL",
    "KEY_LEFTBRACE", "KEY_RIGHTBRACE", "KEY_GRAVE", "KEY_102ND",
}


def classify_key(key):
    """Map a libinput KEY_* name to a counter_core category."""
    if key in WORD_KEYS:
        return "word"
    if key in BOUNDARY_KEYS:
        return "boundary"
    if key == "KEY_BACKSPACE":
        return "backspace"
    return "other"


class Counter(_CoreCounter):
    """Linux counter: shared core + libinput line parsing."""

    @staticmethod
    def _event_time(line):
        m = TIME_RE.search(line)
        if m:
            try:
                return float(m.group(1))
            except Exception:
                pass
        return time.monotonic()

    def feed_line(self, line, hour=None):
        # Mouse clicks first: POINTER_BUTTON lines contain BTN_*, not KEY_*.
        if "POINTER_BUTTON" in line:
            if BTN_RE.search(line):
                self.feed_click(ev_time=self._event_time(line))
            return

        m = KEY_RE.search(line)
        if not m:
            return
        key = m.group(1)
        self.feed_key(
            classify_key(key),
            key_name=key,
            ev_time=self._event_time(line),
            hour=hour,
        )


def selftest():
    cfg = dict(DEFAULT_CONFIG)
    if "--heatmap" in sys.argv:
        cfg["track_heatmap"] = True
    if "--no-mouse" in sys.argv:
        cfg["track_mouse"] = False
    c = Counter(config=cfg)
    # Start from zero for a deterministic test, in memory only.
    c.data = empty_day(c.day)
    c._active_float = 0.0
    c._last_activity = None
    if cfg.get("track_heatmap"):
        c.data["heatmap"] = {}
    for line in sys.stdin:
        c.feed_line(line)
    c._finish_burst()
    # A trailing word with no boundary yet is not counted until
    # a boundary arrives, matching the live behaviour.
    print(json.dumps(c.data, indent=2))


def main():
    if "--selftest" in sys.argv:
        selftest()
        return

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    counter = Counter()

    def handle_term(signum, frame):
        counter._finish_burst()
        counter.save(force=True)
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, handle_term)
    signal.signal(signal.SIGINT, handle_term)

    proc = subprocess.Popen(
        ["libinput", "debug-events", "--show-keycodes"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    assert proc.stdout is not None
    for line in proc.stdout:
        counter.feed_line(line)
    counter._finish_burst()
    counter.save(force=True)


if __name__ == "__main__":
    main()
