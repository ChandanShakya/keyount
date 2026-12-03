#!/usr/bin/env python3
"""
Cross-platform viewer for Keyount (Windows + macOS ports).

Reads the same daily JSON files the counters write — no network,
local files only. Output formats mirror the Linux `wordcount` CLI
(src/wordcount) for the modes ports need:

  wordcount.py today | week | month | json | history-json |
               panel | pause | resume | toggle

Paths follow the Linux layout under your home directory on every
platform (Path.home()-based):
  data:   ~/.local/share/keyount/YYYY-MM-DD.json
  config: ~/.config/keyount/config.json

Standard library only.
"""
import json
import sys
from datetime import date, timedelta
from pathlib import Path

DATA_DIR = Path.home() / ".local" / "share" / "keyount"
CONFIG_FILE = Path.home() / ".config" / "keyount" / "config.json"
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


def cmd_report():
    """Write report.html into DATA_DIR (same report as the Linux CLI)."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    today = date.today()
    days = [(today - timedelta(days=i)).isoformat() for i in range(13, -1, -1)]
    rows = [(day, load(day) or {}) for day in days]

    def bars(vals, labels):
        mx = max(vals + [1])
        out = []
        for v, lab in zip(vals, labels):
            pct = int(v * 100 / mx) if mx else 0
            out.append(f'<div class="row"><span class="lab">{lab}</span>'
                       f'<span class="bar" style="width:{pct}%"></span>'
                       f'<span class="val">{v}</span></div>')
        return "\n".join(out)

    today_d = rows[-1][1] if rows else {}
    hourly = today_d.get("hourly_words") or [0] * 24
    heat = today_d.get("heatmap") or {}
    heat_rows = "".join(
        f"<tr><td>{k}</td><td>{v}</td></tr>"
        for k, v in sorted(heat.items(), key=lambda x: -x[1])[:20])
    heat_section = (f"<h2>Top keys today (heatmap opt-in)</h2><table>{heat_rows}</table>"
                    if heat else "<p>Heatmap is off (opt-in in config).</p>")
    html = f"""<!doctype html><html><head><meta charset="utf-8"><title>Keyount report</title>
<style>body{{font-family:system-ui,sans-serif;margin:2rem;max-width:800px}} .row{{display:flex;align-items:center;gap:.5rem;margin:.2rem 0}} .lab{{width:7rem;font-size:.85rem}} .bar{{display:inline-block;height:1rem;background:#4a90d9;min-width:2px}} .val{{font-size:.85rem}} table{{border-collapse:collapse}} td{{padding:.2rem .6rem;border-bottom:1px solid #ddd}}</style></head>
<body><h1>Keyount — local report</h1>
<p>Generated locally. No data leaves this machine. Today: <b>{today_d.get('words', 0)} words</b>, {today_d.get('keys', 0)} keys, {today_d.get('mouse_clicks', 0)} clicks, {int(today_d.get('active_seconds', 0)) // 60} active minutes, best burst {today_d.get('best_burst_wpm', 0)} WPM.</p>
<h2>Words per day (last 14 days)</h2>{bars([d.get('words', 0) for _, d in rows], [day[5:] for day, _ in rows])}
<h2>Words per hour (today)</h2>{bars(hourly, [f"{h:02d}:00" for h in range(24)])}
{heat_section}
</body></html>"""
    out = DATA_DIR / "report.html"
    out.write_text(html, encoding="utf-8")
    print(out)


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
    elif mode == "report":
        cmd_report()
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
        print("Usage: wordcount.py [today|week|month|json|history-json|panel|report|pause|resume|toggle]",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
