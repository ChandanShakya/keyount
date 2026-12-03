#!/usr/bin/env python3
"""
Platform-independent counting core for Keyount.

This module holds everything that does not depend on how key events
are captured: the word-boundary state machine, active-time and
burst-WPM estimation, hourly buckets, config loading, pause-file
checks, day rollover, and throttled saving of the daily JSON.

Platform front-ends translate their native events into three calls:

    counter.feed_key("word" | "boundary" | "backspace" | "other",
                     key_name="KEY_E", ev_time=..., hour=...)
    counter.feed_click(ev_time=...)
    counter.finish()          # on shutdown

Front-ends:
- Linux:   keyount.py (libinput debug-events)
- Windows: windows/counter_win.py (WH_KEYBOARD_LL / WH_MOUSE_LL)
- macOS:   macos/counter_mac.py (CGEventTap)

Privacy by design (same on every platform):
- No network code at all. Nothing is uploaded, pulsed, or synced.
- No text is stored. The actual key sequence is never written to
  disk; only daily totals are saved.
- Optional per-key heatmap counts are OFF by default and store how
  often each physical key was pressed, never the sequence.
- Data stays in ~/.local/share/keyount/YYYY-MM-DD.json
  with 0600 permissions where the OS supports POSIX modes.

Config (optional): ~/.config/keyount/config.json
  {"daily_goal_words": 3000, "track_mouse": true, "track_heatmap": false}

Pause anytime:  touch ~/.local/share/keyount/PAUSED
Resume:         rm ~/.local/share/keyount/PAUSED
(the `wordcount pause` / `wordcount resume` commands do this)

Standard library only. No third-party dependencies.
"""
import json
import os
import shutil
import time
from datetime import date, datetime
from pathlib import Path

DATA_DIR = Path.home() / ".local" / "share" / "keyount"
CONFIG_DIR = Path.home() / ".config" / "keyount"
CONFIG_FILE = CONFIG_DIR / "config.json"
PAUSE_FILE = DATA_DIR / "PAUSED"

# Pre-rebrand locations (project was "local-wordcounter" before the
# rename to Keyount). Used only by the one-time migration below.
LEGACY_DATA_DIR = Path.home() / ".local" / "share" / "local-wordcounter"
LEGACY_CONFIG_DIR = Path.home() / ".config" / "local-wordcounter"


def default_data_dir():
    # Resolved at call time (not import time) so tests/benchmarks can
    # point $HOME at a temp dir after this module was first imported.
    return Path.home() / ".local" / "share" / "keyount"


def default_config_file():
    return Path.home() / ".config" / "keyount" / "config.json"


def _legacy_data_dir():
    return Path.home() / ".local" / "share" / "local-wordcounter"


def _legacy_config_dir():
    return Path.home() / ".config" / "local-wordcounter"


def _migrate_dir(old, new):
    """Move a pre-rebrand directory to its new location, once.

    Only acts when the old dir exists and the new one is missing or
    an empty directory (installers may pre-create it). If the new
    dir already holds data, the old one is left untouched. Any
    failure is swallowed — migration must never crash counting.
    """
    try:
        if not old.is_dir():
            return
        if new.exists():
            if not new.is_dir() or any(new.iterdir()):
                return
            new.rmdir()
        new.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(old), str(new))
    except Exception:
        pass


def migrate_legacy_dirs():
    """One-time migration of pre-rebrand data/config dirs."""
    _migrate_dir(_legacy_data_dir(), default_data_dir())
    _migrate_dir(_legacy_config_dir(), default_config_file().parent)
SAVE_INTERVAL = 2.0  # seconds, max one disk write per interval (tiny JSON;
# 2s keeps widget Refresh buttons feeling instant without measurable IO)
CHECK_INTERVAL = 5.0  # seconds, cache pause/date/config checks
ACTIVE_GAP = 10.0  # seconds, gaps longer than this are idle, not active
BURST_GAP = 2.5  # seconds, gaps longer than this end a typing burst

DEFAULT_CONFIG = {"daily_goal_words": 0, "track_mouse": True, "track_heatmap": False}

# Key categories understood by Counter.feed_key():
#   "word"      letters/digits (and apostrophe) — part of a word
#   "boundary"  space/enter/tab/punctuation — ends a word
#   "backspace" deletes one character of the current word
#   "other"     modifiers, F-keys, arrows, etc. — counted as keys only
KEY_CATEGORIES = ("word", "boundary", "backspace", "other")


def load_config(config_file=None):
    cfg = dict(DEFAULT_CONFIG)
    path = Path(config_file) if config_file is not None else default_config_file()
    try:
        if path.exists():
            data = json.loads(path.read_text())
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
    """Daily totals state machine. Feed it classified key/click events.

    Paths default to the module-level DATA_DIR / CONFIG_FILE (based on
    Path.home(), so the same layout works on Linux, macOS, and
    Windows). Tests and ports may pass data_dir / config_file to
    override them.
    """

    def __init__(self, config=None, data_dir=None, config_file=None):
        if data_dir is None and config_file is None:
            # Default paths: pick up any pre-rebrand data/config dirs.
            migrate_legacy_dirs()
        self._data_dir = Path(data_dir) if data_dir is not None else default_data_dir()
        self._config_file = Path(config_file) if config_file is not None else default_config_file()
        self._pause_file = self._data_dir / "PAUSED"
        self.config = config if config is not None else load_config(self._config_file)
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
        self._data_dir.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(self._data_dir, 0o700)
        except Exception:
            pass

    @property
    def paused(self):
        return self._paused

    def _path(self, day):
        return self._data_dir / f"{day}.json"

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
            mtime = self._config_file.stat().st_mtime if self._config_file.exists() else None
        except Exception:
            mtime = None
        if mtime != self._config_mtime:
            self._config_mtime = mtime
            self.config = load_config(self._config_file)

    def _rollover_if_needed(self):
        # Cached: only re-check date / pause / config every few seconds.
        now = time.time()
        if now - self._last_check < CHECK_INTERVAL:
            return
        self._last_check = now
        self._paused = self._pause_file.exists()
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

    def finish(self):
        """Flush burst stats and save. Call on shutdown."""
        self._finish_burst()
        self.save(force=True)

    def feed_click(self, ev_time=None):
        """Record one mouse-button press (counts only, no position)."""
        self._rollover_if_needed()
        if self._paused or not self.config.get("track_mouse", True):
            return
        if ev_time is None:
            ev_time = time.monotonic()
        self._note_activity(ev_time)
        self.data["mouse_clicks"] += 1
        self.dirty = True
        self.save()

    def feed_key(self, category, key_name=None, ev_time=None, hour=None):
        """Record one key press.

        category is one of KEY_CATEGORIES. key_name is only used for
        the optional heatmap counts (e.g. "KEY_E"); pass None to skip.
        ev_time is a monotonic timestamp; hour (0-23) defaults to now.
        """
        self._rollover_if_needed()
        if self._paused:
            return
        if ev_time is None:
            ev_time = time.monotonic()
        if hour is None:
            hour = datetime.now().hour
        hour = int(hour) % 24
        self._note_activity(ev_time)
        self.data["keys"] += 1
        self.data["hourly_keys"][hour] += 1
        if key_name is not None and self.config.get("track_heatmap", False):
            heat = self.data.setdefault("heatmap", {})
            heat[key_name] = int(heat.get(key_name, 0)) + 1

        counted_word = False
        if category == "word":
            self.data["chars"] += 1
            self.in_word = True
            self.word_len += 1
        elif category == "boundary":
            if self.in_word and self.word_len > 0:
                self.data["words"] += 1
                self.data["hourly_words"][hour] += 1
                counted_word = True
            self.in_word = False
            self.word_len = 0
        elif category == "backspace":
            self.data["backspaces"] += 1
            if self.word_len > 0:
                self.word_len -= 1
                if self.word_len == 0:
                    self.in_word = False
        # "other" keys (Shift, Ctrl, Alt, Meta, F-keys, arrows, Esc,
        # CapsLock, etc.) count as keys only.
        self._note_burst_key(ev_time, counted_word)
        self.dirty = True
        self.save()
