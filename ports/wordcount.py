#!/usr/bin/env python3
"""
Cross-platform viewer for Keyount (Windows + macOS ports).

Reads the same daily JSON files the counters write — no network,
local files only. Output formats mirror the Linux `wordcount` CLI
(src/wordcount) for the modes ports need:

  wordcount.py today | week | month | json | history-json |
               panel | report | pause | resume | toggle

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


REPORT_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Keyount report</title>
<style>
:root{--bg:#f6f7f9;--card:#ffffff;--text:#1c1e21;--muted:#6b7280;--accent:#4a90d9;--border:#e3e6ea;--track:#eef1f4}
@media (prefers-color-scheme:dark){:root{--bg:#14171a;--card:#1e2227;--text:#e8eaed;--muted:#9aa3ad;--accent:#6aa9e8;--border:#30363d;--track:#262b31}}
*{box-sizing:border-box}
body{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;margin:0;background:var(--bg);color:var(--text)}
.wrap{max-width:920px;margin:0 auto;padding:2rem 1rem 3rem}
h1{font-size:1.6rem;margin:0 0 .25rem}
.sub{color:var(--muted);margin:0 0 1.25rem;font-size:.9rem}
.ranges{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center;margin-bottom:1rem}
.ranges button{font:inherit;padding:.4rem .85rem;border:1px solid var(--border);border-radius:999px;background:var(--card);color:var(--text);cursor:pointer}
.ranges button.active{background:var(--accent);border-color:var(--accent);color:#fff}
.custom{display:none;gap:.5rem;align-items:center}
.custom.show{display:flex}
.custom input{font:inherit;padding:.35rem .5rem;border:1px solid var(--border);border-radius:.5rem;background:var(--card);color:var(--text)}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(118px,1fr));gap:.75rem;margin-bottom:1rem}
.card{background:var(--card);border:1px solid var(--border);border-radius:.75rem;padding:.8rem .9rem}
.card .num{font-size:1.3rem;font-weight:700}
.card .lab{color:var(--muted);font-size:.78rem;margin-top:.15rem}
.goalbar{height:.5rem;background:var(--track);border-radius:999px;overflow:hidden;margin:.35rem 0 1rem}
.goalbar>div{height:100%;background:var(--accent)}
.goaltxt{color:var(--muted);font-size:.9rem;margin:0}
.panel{background:var(--card);border:1px solid var(--border);border-radius:.75rem;padding:1rem;margin-bottom:1rem}
.panel h2{font-size:1rem;margin:0 0 .75rem}
.chart{display:flex;align-items:flex-end;gap:2px;height:170px;overflow-x:auto;padding-top:.25rem}
.col{flex:1 0 8px;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:100%}
.col .bar{width:100%;max-width:44px;background:var(--accent);border-radius:3px 3px 0 0;min-height:2px}
.col .v{font-size:.62rem;color:var(--muted);margin-bottom:.15rem}
.col .x{font-size:.62rem;color:var(--muted);margin-top:.3rem;white-space:nowrap}
table{border-collapse:collapse;width:100%;font-size:.9rem}
th,td{padding:.4rem .6rem;border-bottom:1px solid var(--border);text-align:right}
th:first-child,td:first-child{text-align:left}
th{color:var(--muted);font-weight:600}
.note{color:var(--muted);font-size:.9rem;margin:0}
.heatbar{display:inline-block;height:.8rem;background:var(--accent);border-radius:2px;vertical-align:middle;min-width:2px}
</style>
</head>
<body>
<div class="wrap">
<h1>Keyount — local report</h1>
<p class="sub">Generated <span id="gen"></span> · Generated locally. No data leaves this machine.</p>
<div class="ranges" id="ranges">
<button data-range="today">Today</button>
<button data-range="3">3 days</button>
<button data-range="7">7 days</button>
<button data-range="30">30 days</button>
<button data-range="all">All</button>
<button data-range="custom">Custom</button>
<span class="custom" id="customBox"><input type="date" id="fromDate"> → <input type="date" id="toDate"> <button id="applyCustom">Apply</button></span>
<button id="refreshBtn" title="Reload this report file (regenerate from the tray icon or desktop shortcut for fresh data)">⟳ Refresh</button>
</div>
<div class="cards" id="cards"></div>
<div id="goalBox"></div>
<div class="panel"><h2 id="chartTitle">Words per day</h2><div class="chart" id="chart"></div></div>
<div class="panel"><h2>Daily breakdown</h2><div id="tableBox"></div></div>
<div class="panel"><h2>Top keys (heatmap)</h2><div id="heatBox"></div></div>
</div>
<script>
const DATA = __DATA_JSON__;
const byDate = {};
DATA.days.forEach(function(d){ byDate[d.date] = d; });
const today = DATA.generated;
document.getElementById("gen").textContent = today;
function fmt(n){ return Number(n||0).toLocaleString("en-US"); }
function esc(s){ return String(s).replace(/[&<>"']/g, function(c){ return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]; }); }
function parseISO(s){ const p = s.split("-"); return Date.UTC(+p[0], +p[1]-1, +p[2]); }
function fmtISO(t){ const d = new Date(t); return d.getUTCFullYear() + "-" + String(d.getUTCMonth()+1).padStart(2,"0") + "-" + String(d.getUTCDate()).padStart(2,"0"); }
function addDays(s, n){ return fmtISO(parseISO(s) + n*86400000); }
function getDay(date){
  return byDate[date] || {date:date, words:0, keys:0, chars:0, backspaces:0, mouse_clicks:0, active_seconds:0, best_burst_wpm:0, hourly_words:[]};
}
function dayList(start, end){
  const out = []; let cur = start;
  while (cur <= end){ out.push(cur); cur = addDays(cur, 1); }
  return out;
}
function fmtActive(sec){
  const m = Math.floor(sec/60);
  if (m >= 60) return Math.floor(m/60) + "h " + String(m%60).padStart(2,"0") + "m";
  return m + "m";
}
function render(start, end){
  const dates = dayList(start, end);
  const days = dates.map(getDay);
  const t = {words:0, keys:0, chars:0, backspaces:0, mouse_clicks:0, active_seconds:0, best_burst_wpm:0};
  days.forEach(function(d){
    t.words += d.words||0; t.keys += d.keys||0; t.chars += d.chars||0;
    t.backspaces += d.backspaces||0; t.mouse_clicks += d.mouse_clicks||0;
    t.active_seconds += d.active_seconds||0;
    if ((d.best_burst_wpm||0) > t.best_burst_wpm) t.best_burst_wpm = d.best_burst_wpm;
  });
  const avgWpm = t.active_seconds > 0 ? Math.round(t.words / (t.active_seconds/60)) : 0;
  const cards = [
    [fmt(t.words), "Words"], [fmt(t.keys), "Keys"], [fmt(t.chars), "Chars"],
    [fmt(t.backspaces), "Backspaces"], [fmt(t.mouse_clicks), "Mouse clicks"],
    [fmtActive(t.active_seconds), "Active time"], [avgWpm + " WPM", "Avg speed"],
    [t.best_burst_wpm + " WPM", "Best burst"]
  ];
  document.getElementById("cards").innerHTML = cards.map(function(c){
    return '<div class="card"><div class="num">' + c[0] + '</div><div class="lab">' + c[1] + '</div></div>';
  }).join("");
  const goalBox = document.getElementById("goalBox");
  if (DATA.goal > 0){
    if (start === end){
      const pct = Math.min(100, Math.round(t.words * 100 / DATA.goal));
      goalBox.innerHTML = '<p class="goaltxt">Daily goal: ' + pct + '% of ' + fmt(DATA.goal) + ' words</p><div class="goalbar"><div style="width:' + pct + '%"></div></div>';
    } else {
      const met = days.filter(function(d){ return (d.words||0) >= DATA.goal; }).length;
      goalBox.innerHTML = '<p class="goaltxt">Daily goal (' + fmt(DATA.goal) + ' words) met on ' + met + ' of ' + days.length + ' days</p><div class="goalbar"><div style="width:' + Math.round(met*100/days.length) + '%"></div></div>';
    }
  } else {
    goalBox.innerHTML = "";
  }
  const single = (start === end);
  let vals, labels, title;
  if (single){
    const hw = (getDay(start).hourly_words || []).slice(0, 24);
    while (hw.length < 24) hw.push(0);
    vals = hw;
    labels = hw.map(function(_, i){ return String(i).padStart(2,"0"); });
    title = "Words per hour — " + start;
  } else {
    vals = days.map(function(d){ return d.words||0; });
    labels = dates.map(function(s){ return s.slice(5); });
    title = "Words per day";
  }
  document.getElementById("chartTitle").textContent = title;
  const mx = Math.max.apply(null, vals.concat([1]));
  const showVals = vals.length <= 31;
  const step = Math.max(1, Math.ceil(vals.length / 12));
  document.getElementById("chart").innerHTML = vals.map(function(v, i){
    const h = Math.max(1, Math.round(v * 100 / mx));
    const lab = (i % step === 0) ? labels[i] : "";
    return '<div class="col" title="' + esc(labels[i]) + ': ' + fmt(v) + ' words">' +
      (showVals ? '<div class="v">' + fmt(v) + '</div>' : '') +
      '<div class="bar" style="height:' + h + '%"></div>' +
      '<div class="x">' + esc(lab) + '</div></div>';
  }).join("");
  let rows = "";
  for (let i = days.length - 1; i >= 0; i--){
    const d = days[i];
    rows += "<tr><td>" + esc(d.date) + "</td><td>" + fmt(d.words) + "</td><td>" + fmt(d.keys) +
      "</td><td>" + fmt(d.chars) + "</td><td>" + fmt(d.backspaces) + "</td><td>" + fmt(d.mouse_clicks) +
      "</td><td>" + Math.floor((d.active_seconds||0)/60) + "</td><td>" + (d.best_burst_wpm||0) + "</td></tr>";
  }
  document.getElementById("tableBox").innerHTML =
    "<table><tr><th>Date</th><th>Words</th><th>Keys</th><th>Chars</th><th>Backspaces</th><th>Clicks</th><th>Active min</th><th>Best burst</th></tr>" + rows + "</table>";
  const heat = {};
  days.forEach(function(d){
    if (d.heatmap) Object.keys(d.heatmap).forEach(function(k){ heat[k] = (heat[k]||0) + d.heatmap[k]; });
  });
  const heatKeys = Object.keys(heat).sort(function(a, b){ return heat[b] - heat[a]; }).slice(0, 20);
  const heatBox = document.getElementById("heatBox");
  if (!heatKeys.length){
    heatBox.innerHTML = '<p class="note">Heatmap is off (opt-in in config). It stores per-key press counts only.</p>';
  } else {
    const hmx = heat[heatKeys[0]] || 1;
    heatBox.innerHTML = "<table><tr><th>Key</th><th>Presses</th><th></th></tr>" + heatKeys.map(function(k){
      return "<tr><td>" + esc(k) + "</td><td>" + fmt(heat[k]) + '</td><td style="text-align:left"><span class="heatbar" style="width:' + Math.max(2, Math.round(heat[k]*160/hmx)) + 'px"></span></td></tr>';
    }).join("") + "</table>";
  }
}
const buttons = document.querySelectorAll("#ranges button[data-range]");
const customBox = document.getElementById("customBox");
function setActive(btn){
  buttons.forEach(function(b){ b.classList.toggle("active", b === btn); });
}
function applyRange(name, btn){
  setActive(btn);
  customBox.classList.toggle("show", name === "custom");
  if (name === "today") render(today, today);
  else if (name === "all"){
    const first = DATA.days.length ? DATA.days[0].date : today;
    render(first, today);
  }
  else if (name === "custom"){
    document.getElementById("fromDate").value = addDays(today, -6);
    document.getElementById("toDate").value = today;
  }
  else render(addDays(today, -(parseInt(name, 10) - 1)), today);
}
buttons.forEach(function(b){
  b.addEventListener("click", function(){ applyRange(b.dataset.range, b); });
});
document.getElementById("refreshBtn").addEventListener("click", function(){ location.reload(); });
// Auto-refresh: the tray/menu-bar app regenerates this file every
// 30s, so reloading keeps an open report window current without
// reopening it. Paused while the custom-range box is open.
setInterval(function(){ if(!document.getElementById("customBox").classList.contains("show")) location.reload(); }, 30000);
document.getElementById("applyCustom").addEventListener("click", function(){
  let from = document.getElementById("fromDate").value || today;
  let to = document.getElementById("toDate").value || today;
  if (from > to){ const tmp = from; from = to; to = tmp; }
  render(from, to);
});
applyRange("7", document.querySelector('button[data-range="7"]'));
</script>
</body>
</html>
"""


def _int(d, key):
    try:
        return int((d or {}).get(key, 0))
    except Exception:
        return 0


def build_report(base, cfg_path):
    """Render the interactive local HTML report from all daily JSONs."""
    base.mkdir(parents=True, exist_ok=True)
    days = []
    files = sorted(base.glob("????-??-??.json")) if base.exists() else []
    for p in files:
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        hourly = d.get("hourly_words") or []
        hourly = [int(x) if isinstance(x, (int, float)) else 0 for x in hourly][:24]
        hourly += [0] * (24 - len(hourly))
        entry = {
            "date": str(d.get("date") or p.stem),
            "words": _int(d, "words"), "keys": _int(d, "keys"),
            "chars": _int(d, "chars"), "backspaces": _int(d, "backspaces"),
            "mouse_clicks": _int(d, "mouse_clicks"),
            "active_seconds": _int(d, "active_seconds"),
            "best_burst_wpm": _int(d, "best_burst_wpm"),
            "hourly_words": hourly,
        }
        heat = d.get("heatmap")
        if isinstance(heat, dict) and heat:
            entry["heatmap"] = {str(k): _int(heat, k) for k in heat}
        days.append(entry)
    days.sort(key=lambda e: e["date"])
    goal = 0
    try:
        cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
        goal = int(cfg.get("daily_goal_words", 0))
    except Exception:
        goal = 0
    payload = {"generated": date.today().isoformat(), "goal": goal, "days": days}
    blob = json.dumps(payload, separators=(",", ":")).replace("</", "<\\/")
    return REPORT_TEMPLATE.replace("__DATA_JSON__", blob)


def cmd_report():
    """Write report.html into DATA_DIR (same report as the Linux CLI)."""
    out = DATA_DIR / "report.html"
    out.write_text(build_report(DATA_DIR, CONFIG_FILE), encoding="utf-8")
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
