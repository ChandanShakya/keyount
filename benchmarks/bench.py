#!/usr/bin/env python3
"""
Benchmarks for Local Word Counter. No keyboard/libinput/desktop needed:
synthetic libinput lines are generated deterministically and fed to the
counter in-process, via --selftest, and (for idle CPU) via a fake
`libinput` shim on PATH.

Usage:
  python3 benchmarks/bench.py           # full run, markdown to stdout
  python3 benchmarks/bench.py --quick   # small run (CI smoke test)
  python3 benchmarks/bench.py --json    # machine-readable results

What is measured:
  1. Core throughput: Counter.feed_line() events/sec, heatmap off and on
  2. Core memory: peak RSS delta + tracemalloc peak while processing
  3. End-to-end --selftest: wall time for a large stdin stream
  4. Save latency: one forced daily-JSON write, with/without heatmap
  5. CLI widget modes: median ms per `wordcount today|panel|genmon|json`
     (these are polled every 30s by KDE/XFCE, so they must stay tiny)
  6. CLI heavy modes: median ms for week/month/info/export/report
     against 365 days of synthetic data (run on demand, never polled)
  7. Idle CPU: CPU time used by the live counter over 3s with no input
     (should be ~0; it blocks on the libinput pipe)
"""
import importlib.util
import json
import os
import platform
import random
import resource
import statistics
import subprocess
import sys
import tempfile
import time
import tracemalloc
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "src" / "local-wordcounter.py"
WORDCOUNT = ROOT / "src" / "wordcount"

QUICK = "--quick" in sys.argv
AS_JSON = "--json" in sys.argv
N_EVENTS = 10_000 if QUICK else 100_000
CLI_RUNS = 5 if QUICK else 50
HEAVY_RUNS = 2 if QUICK else 5


def gen_lines(n, seed=42):
    """Deterministic realistic mix: words, spaces, ~5% backspace,
    modifiers, ~10% mouse clicks. Timestamps increase monotonically."""
    rng = random.Random(seed)
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    lines = []
    t = 0.0
    while len(lines) < n:
        word_len = rng.randint(2, 8)
        for _ in range(word_len):
            if len(lines) >= n:
                break
            t += rng.uniform(0.05, 0.25)
            lines.append(f"event5  KEYBOARD_KEY  +{t:.3f}s  KEY_{rng.choice(letters)} (30) pressed")
            if rng.random() < 0.05 and len(lines) < n:
                t += 0.1
                lines.append(f"event5  KEYBOARD_KEY  +{t:.3f}s  KEY_BACKSPACE (14) pressed")
        if len(lines) >= n:
            break
        t += rng.uniform(0.05, 0.2)
        lines.append(f"event5  KEYBOARD_KEY  +{t:.3f}s  KEY_SPACE (57) pressed")
        if rng.random() < 0.10 and len(lines) < n:
            t += 0.2
            lines.append(f"event10  POINTER_BUTTON  +{t:.3f}s  BTN_LEFT (272) pressed, seat count: 1")
        if rng.random() < 0.03 and len(lines) < n:
            t += 0.1
            lines.append(f"event5  KEYBOARD_KEY  +{t:.3f}s  KEY_LEFTSHIFT (42) pressed")
    return lines[:n]


def load_counter_module(home):
    os.environ["HOME"] = str(home)
    spec = importlib.util.spec_from_file_location("local_wordcounter", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def bench_core(lines, heatmap):
    with tempfile.TemporaryDirectory() as td:
        mod = load_counter_module(Path(td))
        cfg = dict(mod.DEFAULT_CONFIG)
        cfg["track_heatmap"] = heatmap
        c = mod.Counter(config=cfg)
        c.data = mod.empty_day(c.day)
        if heatmap:
            c.data["heatmap"] = {}
        c._active_float = 0.0
        c._last_activity = None
        # Pass 1: pure throughput (tracemalloc would distort timing).
        start = time.perf_counter()
        for line in lines:
            c.feed_line(line)
        elapsed = time.perf_counter() - start
        # Pass 2 (fresh counter): allocation peak under tracemalloc.
        c2 = mod.Counter(config=cfg)
        c2.data = mod.empty_day(c2.day)
        if heatmap:
            c2.data["heatmap"] = {}
        c2._active_float = 0.0
        c2._last_activity = None
        rss_before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        tracemalloc.start()
        for line in lines:
            c2.feed_line(line)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        rss_after = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return {
            "events": len(lines),
            "seconds": round(elapsed, 3),
            "events_per_sec": int(len(lines) / elapsed) if elapsed else 0,
            "us_per_event": round(elapsed / len(lines) * 1e6, 1),
            "tracemalloc_peak_kb": round(peak / 1024),
            "rss_peak_delta_kb": max(0, rss_after - rss_before),
            "words": c.data["words"],
            "keys": c.data["keys"],
            "clicks": c.data["mouse_clicks"],
        }


def bench_selftest(lines):
    start = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--selftest"],
        input="\n".join(lines) + "\n", capture_output=True, text=True, timeout=120,
    )
    elapsed = time.perf_counter() - start
    assert proc.returncode == 0, proc.stderr
    return {"events": len(lines), "seconds": round(elapsed, 3),
            "events_per_sec": int(len(lines) / elapsed)}


def bench_save(heatmap):
    with tempfile.TemporaryDirectory() as td:
        mod = load_counter_module(Path(td))
        cfg = dict(mod.DEFAULT_CONFIG)
        cfg["track_heatmap"] = heatmap
        c = mod.Counter(config=cfg)
        if heatmap:
            c.data["heatmap"] = {f"KEY_{chr(65 + i % 26)}{i}": i * 7 for i in range(100)}
        c.dirty = True
        times = []
        for _ in range(20):
            c.dirty = True
            start = time.perf_counter()
            c.save(force=True)
            times.append(time.perf_counter() - start)
        size = (Path(td) / ".local/share/local-wordcounter" / f"{c.day}.json").stat().st_size
        return {"median_ms": round(statistics.median(times) * 1000, 2), "file_bytes": size}


def make_home_with_data(days=365):
    td = tempfile.TemporaryDirectory()
    home = Path(td.name)
    data_dir = home / ".local/share/local-wordcounter"
    data_dir.mkdir(parents=True)
    today = date.today()
    for i in range(days):
        day = (today - timedelta(days=i)).isoformat()
        d = {"date": day, "keys": 12000, "words": 2000, "chars": 9500,
             "backspaces": 300, "mouse_clicks": 800, "active_seconds": 5400,
             "hourly_words": [0] * 9 + [2000] + [0] * 14,
             "hourly_keys": [0] * 9 + [12000] + [0] * 14, "best_burst_wpm": 48}
        (data_dir / f"{day}.json").write_text(json.dumps(d))
    cfg_dir = home / ".config/local-wordcounter"
    cfg_dir.mkdir(parents=True)
    (cfg_dir / "config.json").write_text(json.dumps({"daily_goal_words": 3000}))
    return td, home


def bench_cli(home, args, runs):
    env = dict(os.environ, HOME=str(home))
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        proc = subprocess.run(["bash", str(WORDCOUNT), *args], capture_output=True, text=True, env=env, timeout=60)
        times.append(time.perf_counter() - start)
        assert proc.returncode == 0, (args, proc.stderr)
    return {"median_ms": round(statistics.median(times) * 1000, 1),
            "min_ms": round(min(times) * 1000, 1), "runs": runs}


def bench_idle_cpu(seconds=3):
    """Run the live counter against a fake libinput that emits nothing;
    measure child CPU time from /proc. Expect ~0 (blocks on pipe)."""
    with tempfile.TemporaryDirectory() as td:
        home = Path(td)
        bindir = home / "bin"
        bindir.mkdir()
        shim = bindir / "libinput"
        shim.write_text("#!/bin/sh\nsleep 30\n")
        shim.chmod(0o755)
        env = dict(os.environ, HOME=str(home), PATH=f"{bindir}:{os.environ['PATH']}")
        proc = subprocess.Popen([sys.executable, str(SCRIPT)], env=env,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            def cpu_ticks():
                stat = Path(f"/proc/{proc.pid}/stat").read_text().split()
                # fields 14,15 (1-indexed) = utime, stime in clock ticks
                return int(stat[13]) + int(stat[14])
            time.sleep(1.5)  # let interpreter startup finish; measure steady idle only
            ticks_before = cpu_ticks()
            time.sleep(seconds)
            cpu_sec = (cpu_ticks() - ticks_before) / os.sysconf("SC_CLK_TCK")
            rss_kb = 0
            for line in Path(f"/proc/{proc.pid}/status").read_text().splitlines():
                if line.startswith("VmRSS:"):
                    rss_kb = int(line.split()[1])
            return {"window_seconds": seconds, "cpu_seconds": round(cpu_sec, 3),
                    "cpu_percent": round(cpu_sec / seconds * 100, 2), "rss_kb": rss_kb}
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


def main():
    lines = gen_lines(N_EVENTS)
    results = {
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "cpu_count": os.cpu_count(),
        },
        "core_no_heatmap": bench_core(lines, heatmap=False),
        "core_heatmap": bench_core(lines, heatmap=True),
        "selftest_subprocess": bench_selftest(lines),
        "save_no_heatmap": bench_save(False),
        "save_heatmap_100_keys": bench_save(True),
    }
    td, home = make_home_with_data(365 if not QUICK else 30)
    try:
        results["cli_widget_modes"] = {
            m: bench_cli(home, [m], CLI_RUNS) for m in ("today", "panel", "genmon", "json")
        }
        results["cli_heavy_modes_365d"] = {
            "week": bench_cli(home, ["week"], HEAVY_RUNS),
            "month": bench_cli(home, ["month"], HEAVY_RUNS),
            "info": bench_cli(home, ["info"], HEAVY_RUNS),
            "export_csv": bench_cli(home, ["export", "csv"], HEAVY_RUNS),
            "report": bench_cli(home, ["report"], HEAVY_RUNS),
        }
    finally:
        td.cleanup()
    results["idle_cpu"] = bench_idle_cpu(2 if QUICK else 3)

    if AS_JSON:
        print(json.dumps(results, indent=2))
        return

    r = results
    print(f"Environment: Python {r['environment']['python']}, {r['environment']['platform']}, "
          f"{r['environment']['cpu_count']} CPUs")
    print()
    print("| Benchmark | Result |")
    print("| --- | --- |")
    for name, key in (("Core feed_line (heatmap off)", "core_no_heatmap"),
                      ("Core feed_line (heatmap on)", "core_heatmap")):
        b = r[key]
        print(f"| {name} | {b['events']:,} events in {b['seconds']}s = "
              f"**{b['events_per_sec']:,} events/s** ({b['us_per_event']} µs/event), "
              f"alloc peak {b['tracemalloc_peak_kb']} KB |")
    b = r["selftest_subprocess"]
    print(f"| --selftest end-to-end (incl. Python startup) | {b['events']:,} events in "
          f"{b['seconds']}s = {b['events_per_sec']:,} events/s |")
    for name, key in (("Daily JSON save (no heatmap)", "save_no_heatmap"),
                      ("Daily JSON save (heatmap, 100 keys)", "save_heatmap_100_keys")):
        b = r[key]
        print(f"| {name} | median {b['median_ms']} ms, file {b['file_bytes']} bytes |")
    for mode, b in r["cli_widget_modes"].items():
        print(f"| wordcount {mode} (widget poll, {b['runs']} runs) | median {b['median_ms']} ms |")
    for mode, b in r["cli_heavy_modes_365d"].items():
        print(f"| wordcount {mode} (365 days data) | median {b['median_ms']} ms |")
    b = r["idle_cpu"]
    print(f"| Idle CPU (live counter, {b['window_seconds']}s steady-state after startup, no input) | "
          f"{b['cpu_seconds']}s CPU ({b['cpu_percent']}%), RSS {b['rss_kb'] // 1024} MB |")
    print()
    print("Context: fast human typing is ~5-10 key events/sec. The counter "
          "processes orders of magnitude more than that, widget polls run "
          "every 30s, and saves happen at most once per 30s.")


if __name__ == "__main__":
    main()
