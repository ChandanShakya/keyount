# Keyount

![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)
![Platform: Linux | Windows | macOS](https://img.shields.io/badge/platform-Linux%20%7C%20Windows%20%7C%20macOS-lightgrey.svg)
![KDE Plasma 6](https://img.shields.io/badge/KDE-Plasma%206-1d99f3.svg)
![XFCE](https://img.shields.io/badge/XFCE-genmon-2284f2.svg)
![Local only](https://img.shields.io/badge/privacy-local--only-green.svg)

Keyount counts how many **words and keys you type per day** —
locally, privately, and without sending anything to the web.
A local-only word/key counter: no account, no network, no text stored.

Works on **Linux** (KDE Plasma/Wayland, XFCE/X11, GNOME, Cinnamon,
tiling WMs — Arch-based distros like CachyOS and Debian), **Windows**,
and **macOS**, all sharing the same counting core and data format.

```text
$ wordcount today
2026-11-27  words=2104  keys=12345  chars=9800  backspaces=300  clicks=812  active=94m  wpm=22  best_burst_wpm=48  goal=3000 (70%)

Panel:  ⌨ 2,104 (70%)
```

## Install

One command per platform — no clone needed. Safe to re-run.

### Linux (all desktops)

```bash
curl -fsSL https://raw.githubusercontent.com/ChandanShakya/keyount/main/install.sh | bash
```

This installs the counter + CLI to `~/.local/bin/`, enables the
systemd user service, and sets up the widget for your desktop
(auto-detected). If you still need the `input` group, the installer
says so and applies a no-re-login workaround (see
[Troubleshooting](#troubleshooting)):

```bash
sudo usermod -aG input "$USER"   # then log out / in
```

Prerequisites: `libinput-tools` (Arch/CachyOS:
`sudo pacman -S libinput-tools`; Debian: `sudo apt install libinput-tools`),
Python 3, systemd.

What the one command sets up per desktop:

| Desktop | Widget set up | Extra manual step |
| --- | --- | --- |
| KDE Plasma 6 | Native plasmoid registered | Right-click panel/desktop → **Add Widgets** → **Keyount** |
| XFCE | Prints genmon instructions | Install `xfce4-genmon-plugin`, add **Generic Monitor** once (command `$HOME/.local/bin/wordcount genmon`, period 30s) |
| GNOME | Shell extension copied + enabled | On Wayland, log out/in if it doesn't appear ([widgets/gnome/](widgets/gnome/)) |
| Cinnamon | Applet copied | Enable **Keyount** under panel → **Applets** ([widgets/cinnamon/](widgets/cinnamon/)) |
| Sway / Hyprland / i3 / bspwm | Prints bar pointers | Merge the snippet for your bar: [Waybar](widgets/waybar/), [Polybar](widgets/polybar/), [i3blocks](widgets/i3blocks/) |
| MATE / LXQt | Prints command-widget steps | [widgets/mate-lxqt/](widgets/mate-lxqt/) |
| Conky / any panel | — | Run `wordcount panel` every 30s ([widgets/conky/](widgets/conky/)) |

Tested on: CachyOS (KDE Plasma 6, Wayland) and Debian (XFCE, X11).

### Windows

In PowerShell — **no Python needed** (standalone binaries):

```powershell
irm https://raw.githubusercontent.com/ChandanShakya/keyount/main/windows/install.ps1 | iex
```

Downloads `keyount-windows-x64.zip` from the latest GitHub
release (`keyount.exe` + `keyount-tray.exe` + `wordcount.exe`),
installs to `%LOCALAPPDATA%\keyount`, registers two logon
scheduled tasks (counter + tray, run as you, no admin), and
starts both. If the download fails, it falls back to installing
the Python files (needs Python 3.10+ from
[python.org](https://www.python.org), with "Add python.exe to
PATH"). Details: [windows/README.md](windows/README.md).

### macOS

```bash
curl -fsSL https://raw.githubusercontent.com/ChandanShakya/keyount/main/macos/install.sh | bash
```

Downloads `keyount-macos-arm64.zip` from the latest GitHub
release (standalone `keyount` + `keyount-menubar` + `wordcount`
binaries — no Python needed), installs to `~/.local/bin`, and
loads two LaunchAgents (counter + menu bar). If the download
fails, it falls back to the Python files (needs Python 3.10+).
One manual step afterwards: grant **Input Monitoring**
permission (System Settings → Privacy & Security → Input
Monitoring) — the installer prints the exact steps. Details:
[macos/README.md](macos/README.md).

> The Windows/macOS ports are new: the shared counting core and
> key-classification tables are covered by the test suite, but the
> platform hook layers (Windows hooks / macOS event tap) still
> need real-device testing. The Linux version remains the
> battle-tested one.

### Uninstall

```bash
# Linux
curl -fsSL https://raw.githubusercontent.com/ChandanShakya/keyount/main/uninstall.sh | bash
# macOS
curl -fsSL https://raw.githubusercontent.com/ChandanShakya/keyount/main/macos/uninstall.sh | bash
```

```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/ChandanShakya/keyount/main/windows/uninstall.ps1 | iex
```

Your daily totals are kept unless you pass `--purge` (Linux/macOS:
`... | bash -s -- --purge`; Windows: run from a clone with `-Purge`).

### From source (clone)

```bash
git clone https://github.com/ChandanShakya/keyount.git
cd keyount
bash install.sh            # Linux
bash macos/install.sh      # macOS
```

```powershell
powershell -ExecutionPolicy Bypass -File windows\install.ps1   # Windows
```

## Features

- **Local-first, no cloud** — no account, no telemetry, no sync, no "pulsing" stats to a server
- **Privacy by design** — only daily totals are saved. The actual text / key sequence is never written to disk
- **Daily word count** — words, keys, chars, backspaces, and mouse clicks per day
- **Typing stats** — active typing time, average WPM, best burst WPM, words/keys per hour, streaks and best day
- **History & export** — 7-day, 30-day, 365-day and all-time totals; export CSV/JSON; a local HTML report (static file, no server)
- **Daily goal** — set a word goal and see progress in the CLI and widgets
- **Optional key heatmap** — per-key press counts (never the sequence), **off by default**, opt-in only
- **Widgets for every Linux desktop** — native KDE Plasma 6 plasmoid (popup with stat tiles + selectable-range chart), GNOME Shell extension, Cinnamon applet, XFCE genmon item, and Waybar/Polybar/i3blocks/Conky/MATE/LXQt snippets — all with pause/resume, all polling at most every 30s with a tiny bash command (~0.05% duty cycle, no Python on the poll path)
- **Standalone binaries for Windows/macOS** — PyInstaller builds attached to every GitHub release (counter + tray/menu-bar + CLI), so no Python install is needed; the installers fetch them automatically and fall back to the Python files if the download fails (see [packaging/](packaging/))
- **Very light** — event-driven (0% CPU idle), one tiny disk write per 2s max while typing, systemd-capped at 32 MB RAM / 5% CPU
- **Desktop- and OS-agnostic core** — the counting logic lives in `src/counter_core.py`; Linux reads kernel input via `libinput` (Wayland vs X11 and KDE vs XFCE do not matter), Windows uses low-level hooks, macOS uses a listen-only `CGEventTap` — same totals, same JSON everywhere
- **Pause anytime** — stop counting for passwords or private typing with one click/command

## Screenshots

<!-- KDE popup screenshot pending: docs/screenshots/kde-popup.png -->

XFCE screenshots welcome — see [docs/screenshots/](docs/screenshots/).

## How it works

```text
keyboard ──► kernel evdev ──► libinput debug-events --show-keycodes
                                      │
                                      ▼
                          src/keyount.py
                          (counts only, discards the key)
                                      │
                                      ▼
              ~/.local/share/keyount/YYYY-MM-DD.json
                                      │
                    ┌─────────────────┼─────────────────┐
                    ▼                 ▼                 ▼
              wordcount CLI     KDE plasmoid      XFCE genmon
              (today/week)      (30s poll)        (30s poll)
```

A "word" is counted when letters/digits are followed by a boundary
key (space, Enter, Tab, or punctuation). Backspace shrinks the
current word, so a fully deleted word is not counted. This is a
typing-volume estimate, like other word counters — code, shortcuts,
and gaming will count differently from prose. See
[Limitations](#limitations).

Active time counts gaps between events up to 10 seconds (longer
gaps are idle). Average WPM is words ÷ active minutes. Best burst
WPM is your fastest sustained burst of continuous typing (gaps
under 2.5s, at least 5s and 3 words).

## Commands

| Command | What it does |
| --- | --- |
| `wordcount today` | Today's words, keys, chars, backspaces, clicks, active time, WPM, goal % |
| `wordcount week` | Last 7 days |
| `wordcount month` | Last 30 days + totals and daily average |
| `wordcount year` | Last 365 days totals |
| `wordcount all` | All-time totals |
| `wordcount info` | Days tracked, streak, best day, data size, all-time totals |
| `wordcount export csv` | All days as CSV (stdout; pipe to a file). `export json` also works |
| `wordcount report` | Generate an interactive local HTML report (today / 3 / 7 / 30 days / all / custom range, hourly chart, daily table) and print its path |
| `wordcount goal 3000` | Set daily word goal (`goal 0` clears, `goal` alone shows config) |
| `wordcount goal --heatmap on\|off` | Enable/disable optional per-key heatmap counts |
| `wordcount goal --mouse on\|off` | Enable/disable mouse click counting |
| `wordcount heatmap` | Show today's top keys (only if heatmap is enabled) |
| `wordcount json` | Today's data as JSON (for scripts/widgets) |
| `wordcount history-json` | Last 31 days as JSON array (for widget charts) |
| `wordcount panel` | Short text: `⌨ 2,104 words (70%)` |
| `wordcount genmon` | XFCE genmon markup (`<txt>`, `<tool>`, `<txt-click>`) |
| `wordcount pause` | Stop counting (passwords, private typing) |
| `wordcount resume` | Start counting again |
| `wordcount toggle` | Pause if running, resume if paused (panel click actions) |
| `wordcount status` | Service status + today |

On Windows/macOS the shared CLI (`ports/wordcount.py`, shipped
as `wordcount.exe` / `wordcount` in the binary install)
covers today/week/month/json/history-json/panel/pause/resume/toggle.

### Configuration

Optional, at `~/.config/keyount/config.json`:

```json
{"daily_goal_words": 3000, "track_mouse": true, "track_heatmap": false}
```

The counter reloads this file automatically (checked every few
seconds, cached). The `wordcount goal` command edits it for you.

### Data format

`~/.local/share/keyount/YYYY-MM-DD.json`:

```json
{
  "date": "2026-11-27", "keys": 12345, "words": 2104, "chars": 9800,
  "backspaces": 300, "mouse_clicks": 812, "active_seconds": 5640,
  "hourly_words": [0, 0, 0, 0, 0, 0, 0, 0, 120, "..."],
  "hourly_keys": ["..."], "best_burst_wpm": 48
}
```

Old v1/v2 files without the new fields still load fine (missing
fields default to 0).

## Privacy

- No network code in the counter at all. Verify it yourself:
  `grep -Ei 'socket|urllib|requests|curl|wget|http' src/keyount.py src/counter_core.py windows/counter_win.py macos/counter_mac.py ports/wordcount.py` → no matches.
  (The installers download the source once, only when you run the
  one-liner install; the installed counter never touches the network.)
- No text, key sequence, window titles, or app names are stored
- Mouse tracking is click counts only — no position, no movement
- The optional heatmap stores per-key press *counts* (e.g. `KEY_E: 412`), never the order or sequence, and is off by default
- Data lives in `~/.local/share/keyount/` with `0700` dir / `0600` files — only your user can read it
- Pause before typing passwords: `wordcount pause` (or the widget button)
- See [SECURITY.md](SECURITY.md) for the full threat model

## Resource use

| Component | Cost (measured, see [BENCHMARKS.md](BENCHMARKS.md)) |
| --- | --- |
| Core counter | **0.0% CPU idle** (blocks on key events), 13 MB RSS, ~230,000 events/s throughput (~4 µs/event), 1 tiny write / 2s max while typing |
| systemd caps | `MemoryMax=32M`, `CPUQuota=5%`, `Nice=10`, idle IO scheduling |
| KDE / XFCE widget | one tiny bash command every 30s (6–16 ms), no Python startup |

Fast human typing is ~5–10 key events/sec, so the core has roughly
20,000× headroom. Full methodology and numbers: [BENCHMARKS.md](BENCHMARKS.md).
Run them on your own machine with `make bench`.

Check anytime: `systemctl --user status keyount`

## Widgets

All widgets poll at most every 30s with a tiny bash command and
support pause/resume. `scripts/install-widgets.sh` (run automatically
by the Linux installer) detects your desktop and sets up the right
one:

- **KDE Plasma 6** — native plasmoid, popup with stat tiles +
  selectable-range chart: [widgets/kde/](widgets/kde/)
- **XFCE** — genmon panel item: [widgets/xfce/](widgets/xfce/)
- **GNOME** — Shell extension: [widgets/gnome/](widgets/gnome/)
- **Cinnamon** — applet: [widgets/cinnamon/](widgets/cinnamon/)
- **Waybar / Polybar / i3blocks / Conky / MATE / LXQt** — snippets:
  [widgets/waybar/](widgets/waybar/), [widgets/polybar/](widgets/polybar/),
  [widgets/i3blocks/](widgets/i3blocks/), [widgets/conky/](widgets/conky/),
  [widgets/mate-lxqt/](widgets/mate-lxqt/)
- **Windows / macOS** — tray / menu-bar companions
  (`windows/tray.py`, `macos/menubar.py`), installed by default
  alongside the counter (as `keyount-tray.exe` /
  `keyount-menubar` in the binary install)

## Similar projects

There are several good tools in this space. None of them combine
local-only daily **word** counting with KDE + XFCE panel widgets
and hard resource caps, which is the gap this project fills:

| Project | What it does well | How this differs |
| --- | --- | --- |
| [WhatPulse](https://whatpulse.org) | Polished key/click/word stats, heatmaps, per-app stats | Cloud account + "pulsing" to a server; proprietary. This is local-only, no account |
| [RealTypeCoach](https://github.com/Dronakurl/realtypecoach) | Passive typing coaching on Linux/KDE Wayland: WPM, slowest keys/words, bursts | A coach, not a daily counter; heavier Qt tray app; no XFCE/KDE panel widget. We borrowed its WPM/burst ideas, kept totals-only storage |
| [InputScope](https://pypi.org/project/InputScope/) | Local SQLite + local web dashboard, keyboard/mouse heatmaps by day/month/year | Heatmap-focused, logs physical keys/combos, wxPython + web UI. We borrowed heatmap + mouse ideas as lightweight counters; report is a static file, no server |
| keyboardstats / KeyCounter.jl | Per-key frequency for keyboard-layout analysis | No daily words, no widget. Our optional heatmap covers per-key counts |
| [uLogMe](https://Naereen.GitHub.io/uLogMe/) | Local key-press frequency + timelines | X11-only tools, records window titles. We store no titles and work on Wayland |
| [ActivityWatch](https://activitywatch.net) | Full local time tracking: apps, windows, browser, AFK | Time tracking, not word counting; stores titles/URLs; much heavier. We borrowed only the "active time" idea, computed from input gaps |
| [ClackHouse](https://www.clack.house) | Local-first typing analytics, zero content capture | Linux support is still planned. This works on Linux today |

Features borrowed from the above (v2.1): active typing time and
WPM/burst stats (RealTypeCoach/ActivityWatch), mouse click counts
and optional per-key heatmap (WhatPulse/InputScope/keyboardstats),
hourly buckets and a local report (uLogMe/InputScope), and
history/export (InputScope/KeyGlow-style CSV/JSON). Deliberately
**not** borrowed: window titles/app tracking, per-word speed
tracking (needs reconstructing words), cloud sync, and always-on
web servers — all against the local-only, totals-only design.

## Limitations

- Counts only from when the service is running; nothing retroactive
- Word counting is approximate: code/shortcuts/gaming skew the
  number, and a word already counted is not un-counted if you
  later delete it with mouse selection + backspace
- The panel text polls every 30 seconds, so it can lag the true
  count by up to 30s; the popup's Refresh button re-reads
  immediately (totals are saved within 2s of typing)
- All keyboards are counted together (built-in + external)
- Active time/WPM are estimates from input gaps, not a stopwatch

## Troubleshooting

- **Counts stay 0** — you are probably not in the `input` group yet
  (`groups` should list `input`), or you need a fresh login. Test
  `libinput debug-events --show-keycodes` first. If you see
  `*** (-1)`, you forgot `--show-keycodes`. Note the Arch/CachyOS
  package for the `libinput` CLI is `libinput-tools`, not `libinput`.
  - If `id <user>` lists `input` but plain `id` doesn't, you were
    added to the group after login — this session (and the service)
    won't have it until you log out/in. The installer detects this
    and writes an `sg input` systemd drop-in so counting works
    immediately without re-login; remove it after your next login
    with `systemctl --user revert keyount`. (On distros
    whose util-linux ships `newgrp` but no `sg` symlink, e.g.
    CachyOS, the installer symlinks `~/.local/bin/sg` to `newgrp` —
    same binary, behaviour picked by name.)
- **Service fails** — `journalctl --user -u keyount -n 50`
- **Widget shows 0 but terminal shows data** — widgets poll every
  30s; also check the widget command uses the full
  `$HOME/.local/bin/wordcount` path.
- **External keyboard** — libinput sees all keyboards, no config needed.
- **macOS counts stay 0** — grant Input Monitoring permission (see
  [macos/README.md](macos/README.md)).

## Development

```bash
make test        # run the test suite (no keyboard / libinput needed)
make lint        # python compile + bash -n + JSON + systemd unit checks
make bench       # full benchmarks (see BENCHMARKS.md)
make bench-quick # small benchmark smoke test (also run in CI)
make install     # same as ./install.sh
```

The suite (80 Python tests + shell tests) feeds sample `libinput`
lines into the counter's `--selftest` mode, runs the live counter
end-to-end against a fake `libinput` shim (config, pause,
permissions, corrupted files, SIGTERM), unit-tests the shared
counting core (`src/counter_core.py`) and the Windows/macOS
key-classification tables directly, checks `wordcount` output
against a temporary `$HOME`, and statically verifies packaging
metadata, the systemd caps, docs/CLI consistency, and the
no-network-code rule — so everything runs anywhere, including CI.

Project layout:

```text
src/        counter_core.py (shared logic), keyount.py
            (Linux libinput front-end), wordcount (Linux CLI)
ports/      wordcount.py — shared Windows/macOS CLI
windows/    counter_win.py, install/uninstall .ps1, tray.py
macos/      counter_mac.py, install/uninstall .sh, menubar.py
widgets/    KDE plasmoid, GNOME extension, Cinnamon applet,
            XFCE/Waybar/Polybar/i3blocks/Conky/MATE/LXQt snippets
scripts/    install-widgets.sh (desktop auto-detect)
systemd/    user service unit
packaging/  PyInstaller standalone-binary builds (build.py)
tests/      unittest + shell tests
benchmarks/ bench.py
```

## Contributing

Issues and pull requests are welcome — see
[CONTRIBUTING.md](CONTRIBUTING.md). One hard rule: **never log the
key sequence, and never add network code.** Counters only.

## Security

See [SECURITY.md](SECURITY.md). In short: this tool reads keyboard
events to count them, which is exactly why it stores no text,
offers pause, and is short enough to audit in one sitting.

## License

[MIT](LICENSE) © 2026 Chandan Shakya

## Author

Chandan Shakya — [github.com/ChandanShakya](https://github.com/ChandanShakya)
