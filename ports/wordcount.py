#!/usr/bin/env python3
"""
Cross-platform viewer for Local Word Counter (Windows + macOS ports).

Reads the same daily JSON files the counters write — no network,
local files only. Output formats mirror the Linux `wordcount` CLI
(src/wordcount) for the modes ports need:

  wordcount.py today | week | month | json | history-json |
               panel | pause | resume | toggle

Paths follow the Linux layout under your home directory on every
platform (Path.home()-based):
  data:   ~/.local/share/local-wordcounter/YYYY-MM-DD.json
  config: ~/.config/local-wordcounter/config.json

Standard library only.
"""
import json
import sys
from datetime import date, timedelta
from pathlib import Path

DATA_DIR = Path.home() / ".local" / "share" / "local-wordcounter"
CONFIG_FILE = Path.home() / ".config" / "local-wordcounter" / "config.json"
PAUSE_FILE = DATA_DIR / "PAUSED"


def load(day):
    p = DATA_DIR / f"{day}.json"
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return None
    return None


def field(d, key):
    try:
        return int((d or {}).get(key, 0))
    except Exception:
        return 0


def goal_words():
    try:
        cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        return int(cfg.get("daily_goal_words", 0))
    except Exception:
        return 0


def wpm(d):
    active = field(d, "active_seconds")
    if active > 0:
        return int(round(field(d, "words") / (active / 60.0)))
    return 0


def row(d, day):
    if d:
        print(f"{day}  words={field(d, 'words'):>6}  keys={field(d, 'keys'):>6}  "
              f"chars={field(d, 'chars'):>6}  backspaces={field(d, 'backspaces')}  "
              f"clicks={field(d, 'mouse_clicks')}  active={field(d, 'active_seconds') // 60}m")
    else:
        print(f"{day}  words=     0  keys=     0  chars=     0  backspaces=0  clicks=0  active=0m")


def totals(days):
    t = {"words": 0, "keys": 0, "chars": 0, "backspaces": 0,
         "mouse_clicks": 0, "active_seconds": 0}
    active_days = 0
    for day in days:
        d = load(day)
        if d:
            if field(d, "words") or field(d, "keys"):
                active_days += 1
            for k in t:
                t[k] += field(d, k)
    return t, active_days


def cmd_today():
    today = date.today().isoformat()
    d = load(today)
    w = field(d, "words")
    g = goal_words()
    extra = f"  goal={g} ({w * 100 // g}%)" if g > 0 else ""
    print(f"{today}  words={w}  keys={field(d, 'keys')}  chars={field(d, 'chars')}  "
          f"backspaces={field(d, 'backspaces')}  clicks={field(d, 'mouse_clicks')}  "
          f"active={field(d, 'active_seconds') // 60}m  wpm={wpm(d)}  "
          f"best_burst_wpm={field(d, 'best_burst_wpm')}{extra}")
    if PAUSE_FILE.exists():
        print("PAUSED")


def cmd_json():
    today = date.today().isoformat()
    p = DATA_DIR / f"{today}.json"
    if p.exists():
        print(p.read_text(encoding="utf-8"), end="")
    else:
        print(json.dumps({
            "date": today, "keys": 0, "words": 0, "chars": 0, "backspaces": 0,
            "mouse_clicks": 0, "active_seconds": 0,
            "hourly_words": [0] * 24, "hourly_keys": [0] * 24,
            "best_burst_wpm": 0,
        }))


def cmd_history_json():
    today = date.today()
    out = []
    for i in range(30, -1, -1):
        day = (today - timedelta(days=i)).isoformat()
        d = load(day) or {}
        out.append({"date": day, "words": field(d, "words"), "keys": field(d, "keys")})
    print(json.dumps(out))


def cmd_panel():
    d = load(date.today().isoformat())
    w = field(d, "words")
    g = goal_words()
    pct = f" ({w * 100 // g}%)" if g > 0 else ""
    print(f"⌨ {w:,} words{pct}")
    if PAUSE_FILE.exists():
        print("(paused)")


def main(argv):
    # Windows consoles may default to a legacy codepage; the panel
    # output contains ⌨. Never crash on encoding.
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    mode = argv[1] if len(argv) > 1 else "today"
    today = date.today()

    if mode == "today":
        cmd_today()
    elif mode == "json":
        cmd_json()
    elif mode == "history-json":
        cmd_history_json()
    elif mode == "panel":
        cmd_panel()
    elif mode in ("week", "7"):
        for i in range(6, -1, -1):
            day = (today - timedelta(days=i)).isoformat()
            row(load(day), day)
    elif mode == "month":
        days = [(today - timedelta(days=i)).isoformat() for i in range(29, -1, -1)]
        for day in days:
            row(load(day), day)
        t, ad = totals(days)
        print(f"TOTAL last 30 days: words={t['words']} keys={t['keys']} chars={t['chars']} "
              f"backspaces={t['backspaces']} clicks={t['mouse_clicks']} "
              f"active={t['active_seconds'] // 60}m  active_days={ad}  "
              f"avg_words_per_active_day={t['words'] // ad if ad else 0}")
    elif mode == "pause":
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        PAUSE_FILE.touch()
        print("Paused. Counting stopped.")
    elif mode == "resume":
        PAUSE_FILE.unlink(missing_ok=True)
        print("Resumed.")
    elif mode == "toggle":
        if PAUSE_FILE.exists():
            PAUSE_FILE.unlink(missing_ok=True)
            print("Resumed.")
        else:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            PAUSE_FILE.touch()
            print("Paused. Counting stopped.")
    else:
        print("Usage: wordcount.py [today|week|month|json|history-json|panel|pause|resume|toggle]",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
