# Benchmarks

Keyount is designed to be unnoticeable: event-driven, no
polling in the core, one tiny disk write per 2s at most while typing, systemd-capped
at 32 MB RAM / 5% CPU. This file records measured numbers so those
claims are checkable, plus how to reproduce them on your own hardware.

## How to run

```bash
make bench            # full run (~30s), markdown table to stdout
make bench-quick      # small run (~5s), used as a CI smoke test
python3 benchmarks/bench.py --json   # machine-readable results
```

No keyboard, libinput, desktop, or systemd is needed: the suite
generates deterministic synthetic `libinput` lines (words, spaces,
~5% backspaces, modifiers, ~10% mouse clicks, monotonic timestamps)
and feeds them to the counter in-process, via `--selftest`, and —
for idle CPU — through a fake `libinput` shim on `PATH`.

## What is measured

1. **Core throughput** — `Counter.feed_line()` events/sec, heatmap off/on (timing pass without tracemalloc; separate pass for allocation peak)
2. **End-to-end** — `--selftest` subprocess wall time including Python startup
3. **Save latency** — one forced daily-JSON write, with/without a 100-key heatmap
4. **CLI widget modes** — median ms per `wordcount today|panel|genmon|json` (polled every 30s by KDE/XFCE)
5. **CLI heavy modes** — median ms for `week|month|info|export|report` against 365 days of synthetic data (on demand, never polled)
6. **Idle CPU** — CPU time of the live counter over a 3s window with no input, measured after startup settles (steady state)

## Recorded results — 2026-11-27

Environment: AMD EPYC 9D25 VM (4 vCPUs, 7.7 GiB RAM),
Linux 7.0.0-44-generic x86_64, Python 3.12.3, bash 5.2.
This is a fast server CPU — expect slower absolute numbers on a
laptop (the maintainer's machines are an i3-6006U and a ThinkPad
X220). The margins below are large enough that the conclusions
hold on much slower hardware; run `make bench` to get your numbers.

| Benchmark | Result |
| --- | --- |
| Core feed_line (heatmap off) | 100,000 events in 0.432s = **231,390 events/s** (4.3 µs/event), alloc peak 9 KB |
| Core feed_line (heatmap on) | 100,000 events in 0.444s = **225,164 events/s** (4.4 µs/event), alloc peak 10 KB |
| --selftest end-to-end (incl. Python startup) | 100,000 events in 0.489s = 204,677 events/s |
| Daily JSON save (no heatmap) | median 0.14 ms, file 537 bytes |
| Daily JSON save (heatmap, 100 keys) | median 0.21 ms, file 2,529 bytes |
| wordcount today (widget poll, 50 runs) | median 16.3 ms |
| wordcount panel (widget poll, 50 runs) | median 8.8 ms |
| wordcount genmon (widget poll, 50 runs) | median 15.5 ms |
| wordcount json (widget poll, 50 runs) | median 5.9 ms |
| wordcount week (365 days data) | median 48.0 ms |
| wordcount month (365 days data) | median 50.0 ms |
| wordcount info (365 days data) | median 90.6 ms |
| wordcount export csv (365 days data) | median 61.6 ms |
| wordcount report (365 days data) | median 51.1 ms |
| Idle CPU (live counter, 3s steady-state, no input) | **0.0s CPU (0.0%)**, RSS 13 MB |

## How to read these numbers

- **Typing headroom:** fast human typing is ~5–10 key events/sec.
  The core handles ~230,000/sec — roughly **20,000× headroom**.
  Even a CPU 20× slower than this VM stays far ahead of any typist.
- **Heatmap cost:** ~3% throughput (225k vs 231k events/s). Off by
  default for privacy, not performance.
- **Widget polls:** worst case 16 ms every 30s ≈ 0.05% duty cycle.
  Most of that is bash startup; the data read itself is one file.
  (An earlier grep-per-field implementation measured 47 ms for
  `today`; the current read-once + bash-regex version is ~3× faster.)
- **Heavy modes** (~50–90 ms) are dominated by Python interpreter
  startup (~40 ms) plus reading up to 365 small JSON files. They
  run only when you type the command.
- **Idle:** 0.0% CPU steady-state (the process blocks reading the
  libinput pipe), 13 MB RSS — inside the unit's `MemoryMax=32M`.
  One-time Python startup costs ~30 ms CPU at service start.
- **Saves:** 0.14 ms, at most once per 2s while typing. Negligible.

## Windows / macOS ports

The Windows and macOS ports share the exact counting core measured
above (`src/counter_core.py`), the same event-driven design (hook /
event-tap callbacks, no polling), and the same 2s save throttle —
so per-event cost is the same few-microseconds state machine plus
one OS callback. The standalone PyInstaller binaries run the same
code (plus a one-time ~1s unpack at process start). The numbers in
this file are Linux-measured; the ports have not been benchmarked
on Windows/macOS hardware yet. The tray/menu-bar companions
(installed by default on Windows/macOS) poll the day file every
30s and are not part of the counter's resource profile.

## Testing

Benchmarks complement the test suite (`make test`): 80 Python tests
(unit + edge cases + fake-libinput integration + static checks +
shared-core and Windows/macOS keymap tests) plus shell tests for
the CLI, all runnable without a keyboard, desktop, or systemd. CI
additionally runs `make lint`, a no-network-code privacy grep,
`systemd-analyze verify`, and `make bench-quick` as a performance
smoke test.
