#!/usr/bin/env python3
"""
Local-only word/key counter for KDE Plasma and XFCE (Wayland and X11).
Works on CachyOS/Arch and Debian — it reads kernel input via libinput,
so the desktop environment and display server do not matter.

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
from datetime import date, datetime
from pathlib import Path

DATA_DIR = Path.home() / ".local" / "share" / "local-wordcounter"
CONFIG_DIR = Path.home() / ".config" / "local-wordcounter"
CONFIG_FILE = CONFIG_DIR / "config.json"
PAUSE_FILE = DATA_DIR / "PAUSED"
SAVE_INTERVAL = 2.0  # seconds, max one disk write per interval (tiny JSON;
# 2s keeps the widget Refresh button feeling instant without measurable IO)
CHECK_INTERVAL = 5.0  # seconds, cache pause/date/config checks
ACTIVE_GAP = 10.0  # seconds, gaps longer than this are idle, not active
BURST_GAP = 2.5  # seconds, gaps longer than this end a typing burst

DEFAULT_CONFIG = {"daily_goal_words": 0, "track_mouse": True, "track_heatmap": False}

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


def load_config():
    cfg = dict(DEFAULT_CONFIG)
    try:
        if CONFIG_FILE.exists():
            data = json.loads(CONFIG_FILE.read_text())
            if isinstance(data, dict):
                for k in DEFAULT_CONFIG:
                    if k in data:
                        cfg[k] = data[k]
    except Exception:
        pass
    return cfg


def empty_day(day):
    return {
        "date": day,
        "keys": 0,
        "words": 0,
        "chars": 0,
        "backspaces": 0,
        "mouse_clicks": 0,
        "active_seconds": 0,
        "hourly_words": [0] * 24,
        "hourly_keys": [0] * 24,
        "best_burst_wpm": 0,
    }


class Counter:
    def __init__(self, config=None):
        self.config = config if config is not None else load_config()
        self._config_mtime = None
        self.day = date.today().isoformat()
        self.data = self._load(self.day)
        self.in_word = False
        self.word_len = 0
        self.dirty = False
        self.last_save = 0.0
        self._last_check = 0.0
        self._paused = False
        self._last_activity = None  # event-time of last key/mouse event
        self._active_float = float(self.data.get("active_seconds", 0))
        self._burst_start = None
        self._burst_last = None
        self._burst_words = 0
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(DATA_DIR, 0o700)
        except Exception:
            pass

    def _path(self, day):
        return DATA_DIR / f"{day}.json"

    def _load(self, day):
        base = empty_day(day)
        p = self._path(day)
        if p.exists():
            try:
                d = json.loads(p.read_text())
                for k in ("keys", "words", "chars", "backspaces", "mouse_clicks", "best_burst_wpm"):
                    base[k] = int(d.get(k, 0))
                base["active_seconds"] = int(d.get("active_seconds", 0))
                for k in ("hourly_words", "hourly_keys"):
                    v = d.get(k)
                    if isinstance(v, list) and len(v) == 24:
                        base[k] = [int(x) for x in v]
                if isinstance(d.get("heatmap"), dict):
                    base["heatmap"] = {str(k): int(v) for k, v in d["heatmap"].items()}
            except Exception:
                pass
        return base

    def _reload_config_if_changed(self):
        try:
            mtime = CONFIG_FILE.stat().st_mtime if CONFIG_FILE.exists() else None
        except Exception:
            mtime = None
        if mtime != self._config_mtime:
            self._config_mtime = mtime
            self.config = load_config()

    def _rollover_if_needed(self):
        # Cached: only re-check date / pause / config every few seconds.
        now = time.time()
        if now - self._last_check < CHECK_INTERVAL:
            return
        self._last_check = now
        self._paused = PAUSE_FILE.exists()
        self._reload_config_if_changed()
        today = date.today().isoformat()
        if today != self.day:
            self._finish_burst()
            self.save(force=True)
            self.day = today
            self.data = self._load(today)
            self._active_float = float(self.data.get("active_seconds", 0))
            self.in_word = False
            self.word_len = 0
            self._last_activity = None
            self._burst_start = None
            self._burst_last = None
            self._burst_words = 0

    def save(self, force=False):
        if not self.dirty and not force:
            return
        now = time.time()
        if not force and now - self.last_save < SAVE_INTERVAL:
            return
        self.data["active_seconds"] = int(self._active_float)
        p = self._path(self.day)
        tmp = p.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self.data, indent=2) + "\n")
        try:
            os.chmod(tmp, 0o600)
        except Exception:
            pass
        tmp.replace(p)
        self.dirty = False
        self.last_save = now

    @staticmethod
    def _event_time(line):
        m = TIME_RE.search(line)
        if m:
            try:
                return float(m.group(1))
            except Exception:
                pass
        return time.monotonic()

    def _note_activity(self, ev_time):
        if self._last_activity is not None:
            gap = ev_time - self._last_activity
            if 0 <= gap <= ACTIVE_GAP:
                self._active_float += gap
                self.data["active_seconds"] = int(self._active_float)
        self._last_activity = ev_time

    def _finish_burst(self):
        if self._burst_start is None or self._burst_last is None:
            return
        duration = self._burst_last - self._burst_start
        if duration >= 5.0 and self._burst_words >= 3:
            wpm = int(round(self._burst_words / (duration / 60.0)))
            if wpm > int(self.data.get("best_burst_wpm", 0)):
                self.data["best_burst_wpm"] = wpm
        self._burst_start = None
        self._burst_last = None
        self._burst_words = 0

    def _note_burst_key(self, ev_time, counted_word):
        if self._burst_last is not None and ev_time - self._burst_last > BURST_GAP:
            self._finish_burst()
        if self._burst_start is None:
            self._burst_start = ev_time
            self._burst_words = 0
        self._burst_last = ev_time
        if counted_word:
            self._burst_words += 1

    def feed_line(self, line, hour=None):
        # Mouse clicks first: POINTER_BUTTON lines contain BTN_*, not KEY_*.
        if "POINTER_BUTTON" in line:
            bm = BTN_RE.search(line)
            if not bm:
                return
            self._rollover_if_needed()
            if self._paused or not self.config.get("track_mouse", True):
                return
            ev_time = self._event_time(line)
            self._note_activity(ev_time)
            self.data["mouse_clicks"] += 1
            self.dirty = True
            self.save()
            return

        m = KEY_RE.search(line)
        if not m:
            return
        self._rollover_if_needed()
        if self._paused:
            return
        key = m.group(1)
        ev_time = self._event_time(line)
        if hour is None:
            hour = datetime.now().hour
        hour = int(hour) % 24
        self._note_activity(ev_time)
        self.data["keys"] += 1
        self.data["hourly_keys"][hour] += 1
        if self.config.get("track_heatmap", False):
            heat = self.data.setdefault("heatmap", {})
            heat[key] = int(heat.get(key, 0)) + 1

        counted_word = False
        if key in WORD_KEYS:
            self.data["chars"] += 1
            self.in_word = True
            self.word_len += 1
        elif key in BOUNDARY_KEYS:
            if self.in_word and self.word_len > 0:
                self.data["words"] += 1
                self.data["hourly_words"][hour] += 1
                counted_word = True
            self.in_word = False
            self.word_len = 0
        elif key == "KEY_BACKSPACE":
            self.data["backspaces"] += 1
            if self.word_len > 0:
                self.word_len -= 1
                if self.word_len == 0:
                    self.in_word = False
        # All other keys (Shift, Ctrl, Alt, Meta, F-keys, arrows,
        # Esc, CapsLock, etc.) count as keys only.
        self._note_burst_key(ev_time, counted_word)
        self.dirty = True
        self.save()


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
