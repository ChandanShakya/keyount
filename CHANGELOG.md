# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.4.3] - 2026-12-03

### Fixed
- Windows autostart now uses Startup-folder shortcuts instead of
  scheduled tasks: task registration kept failing across account
  types (any-user triggers need admin; bare usernames and SIDs
  fail to resolve on some Microsoft/renamed accounts). Startup
  shortcuts need no admin and always work. Uninstaller cleans up
  both shortcuts and legacy tasks.

### Added
- Heatmap toggle in the Windows tray menu and macOS menu bar
  (writes `track_heatmap` to config; the counter reloads config
  on change, so it takes effect immediately).

## [2.4.2] - 2026-12-03

### Added
- Report opens in its own app-style window (Edge/Chrome `--app`
  mode) from the Windows tray instead of a browser tab; left-click
  on the tray icon opens the report directly (right-click keeps
  the menu).
- Report page has a Refresh button and auto-reloads every 30s;
  the tray/menu-bar app regenerates report.html on the same cycle,
  so an open report window stays current without reopening.
- Linux widgets get a Report action too: KDE popup button, GNOME
  and Cinnamon menu items (generate + open report.html).

## [2.4.1] - 2026-12-03

### Changed
- `wordcount report` now generates a detailed interactive HTML
  report (same page on Linux and the Windows/macOS ports): all
  daily data embedded in one self-contained file, range selector
  (today / 3 / 7 / 30 days / all / custom), stat cards, per-day
  and per-hour charts, daily breakdown table, range-aggregated
  heatmap, dark-mode friendly. Still local-only, no server.

### Fixed
- Windows installer crashed on fresh machines: probing for the old
  scheduled task with `schtasks /Query` turns into a terminating
  error under PowerShell 7's `ErrorActionPreference=Stop`. Task
  handling now uses the ScheduledTask cmdlets throughout, and the
  logon trigger is scoped to the current user (an any-user trigger
  needs admin and failed with Access denied).
- Windows installer download on PowerShell 5.1: the built-in
  progress bar made downloads crawl and stall until Enter. 5.1 now
  uses a lightweight downloader with a console progress line;
  PowerShell 7 keeps its native bar. Re-runs skip the download
  when the binaries are already installed.
- Windows tray "Open report" opened a console window that flashed
  and closed (the ports CLI had no report mode). `wordcount.py`
  now has a `report` mode (same HTML report as Linux); the tray
  generates it hidden and opens it in the browser.
- KDE widget chart bars were flattened to the 3px minimum
  (layout-managed height bindings get overridden); bars are now
  positioned manually with proper heights.

### Added
- Windows tray menu shows full stats (words/goal, keys, chars,
  backspaces, clicks, active time, best burst) and a Refresh item;
  macOS menu bar stats extended likewise, with Open report.
- Windows installer creates a "Keyount Report" desktop shortcut
  (regenerates and opens the report); uninstaller removes it.

## [2.4.0] - 2026-12-03

### Added
- Standalone binaries (no Python install needed): PyInstaller
  builds (`packaging/build.py`) for Windows (`keyount.exe`,
  `keyount-tray.exe`, `wordcount.exe`), macOS (`keyount`,
  `keyount-menubar`, `wordcount`), and Linux (`keyount`),
  attached to GitHub releases by the "Release binaries"
  workflow. The Windows/macOS installers are now binary-first
  (download from the latest release, `.py` install kept as
  fallback) and install the tray/menu-bar companion by default
  with its own logon task / LaunchAgent; the Linux installer
  falls back to the standalone binary only when `python3` is
  missing (normal path unchanged). Tray/menu-bar scripts are
  frozen-binary aware (find the sibling `wordcount` binary)

### Changed
- Renamed to **Keyount** everywhere, including internal identifiers:
  data dir `~/.local/share/keyount`, config dir `~/.config/keyount`,
  systemd unit `keyount.service`, Linux front-end `src/keyount.py`,
  KDE widget `org.chandan.keyount`, GNOME/Cinnamon uuid
  `keyount@chandanshakya.github.io`, macOS LaunchAgent
  `com.chandan.keyount`, Windows install dir `%LOCALAPPDATA%\keyount`
  and scheduled task `Keyount`, installer env overrides
  `KEYOUNT_TARBALL_URL` / `KEYOUNT_RAW_BASE`. The `wordcount` CLI
  name is unchanged. Existing installs migrate automatically:
  `counter_core.py` moves the old data/config dirs on first start
  (only when the new dir is missing or empty), and the installers
  remove the old service/task/agent and old widget ids. Uninstall
  scripts clean up both new and old identifiers and are safe to
  re-run (fixed a spurious "Plugin is not installed" error when
  the KDE widget was already removed)
- One-command install without cloning, for every platform:
  `install.sh` (Linux) downloads the source tarball to a temp dir
  when run via `curl ... | bash` (override with `KEYOUNT_TARBALL_URL`),
  and always runs `scripts/install-widgets.sh` at the end (widget
  failure warns but does not fail the core install);
  `windows/install.ps1` downloads its three Python files when
  local copies are missing (`irm ... | iex`); `macos/install.sh`
  does the same via raw file downloads (override with
  `KEYOUNT_RAW_BASE`). Clone-based installs behave exactly as before.
  Uninstall scripts were verified self-contained, so the same
  one-liners work for removal
- README cleaned up: Install section first with one command per
  platform/DE, per-desktop setup table, condensed troubleshooting

## [2.3.0] - 2026-12-03

### Added
- Windows port (`windows/`): counter using `WH_KEYBOARD_LL` /
  `WH_MOUSE_LL` hooks via ctypes (stdlib only), PowerShell
  install/uninstall with a logon scheduled task, optional
  pystray tray companion (not installed by default)
- macOS port (`macos/`): counter using a listen-only `CGEventTap`
  via ctypes (stdlib only, no pyobjc), LaunchAgent install/
  uninstall scripts, optional rumps menu-bar companion (not
  installed by default)
- Shared cross-platform CLI (`ports/wordcount.py`):
  today/week/month/json/history-json/panel/pause/resume/toggle
  with the same output formats and data layout as the Linux CLI
- Tests for the shared core and the Windows/macOS keymaps
  (`tests/test_counter_core.py`, `tests/test_keymaps.py`)

### Changed
- Extracted the platform-independent counting state machine from
  `src/local-wordcounter.py` into `src/counter_core.py`; the Linux
  counter is now a thin libinput front-end over it. Behavior,
  data format, `--selftest`, and the test suite are unchanged.
  `install.sh`/`uninstall.sh` now also copy/remove
  `counter_core.py`

## [2.2.0] - 2026-12-03

### Added
- KDE widget popup: words-per-hour bar chart for today (24 hourly
  buckets from the daily JSON, current hour highlighted, hover a
  bar for its exact count)
- KDE widget popup: selectable chart range — Today (hourly), 3 days,
  7 days, 30 days (daily bars, today highlighted, hover for date +
  count), plus a "Yesterday: N words" line. New CLI mode
  `wordcount history-json` (last 31 days as JSON) feeds it
- Widgets for all other Linux desktops: GNOME Shell extension,
  Cinnamon applet, and Waybar/Polybar/i3blocks/Conky/MATE/LXQt
  snippets (all poll `wordcount panel|json` every 30s, bash only).
  New CLI mode `wordcount toggle` for panel click actions.
  `install-widgets.sh` auto-detects GNOME/Cinnamon/tiling WMs/MATE/LXQt

### Changed
- KDE widget popup redesigned: big count header, stat tiles
  (keys/chars/backspaces/clicks/active/best burst), chart in a card,
  icon buttons; dropped the "Counting locally only" line (paused
  state still shown when paused)

## [2.1.1] - 2026-12-03

### Fixed
- Installer/docs: Arch/CachyOS package for the `libinput` CLI is
  `libinput-tools` (split package), not `libinput`
- Installer: check session group credentials, not just the account
  database; when the `input` group was added after login, write an
  `sg input` systemd drop-in so counting works without re-login
  (auto-removed on a later install once the session has the group)
- Widget installer: no confusing "plugin is not installed" error on
  first install
- Save throttle 30s → 2s so the widget Refresh button shows current
  totals immediately (still one tiny write per interval while typing)
- KDE widget Refresh button now uses a dedicated one-shot data source
  (disconnect+reconnect on the 30s interval source could serve stale
  data); popup also refreshes on open. Installer always restarts the
  service so re-installs pick up new code

## [2.1.0] - 2026-11-27

### Added
- Active typing time, average WPM, and best burst WPM (ideas from
  RealTypeCoach / ActivityWatch, computed from input gaps only)
- Mouse click counting via libinput `POINTER_BUTTON` events
  (counts only, no position; can be disabled)
- Hourly buckets (`hourly_words` / `hourly_keys`) in the daily JSON
- Optional per-key heatmap counts, **off by default**
  (`wordcount goal --heatmap on`); counts only, never the sequence
- Daily word goal with progress in CLI, KDE popup, and XFCE tooltip
- `wordcount month|year|all|info` (totals, streak, best day),
  `wordcount export csv|json`, and `wordcount report` (static local
  HTML report — no server)
- Config file `~/.config/local-wordcounter/config.json`
  (`daily_goal_words`, `track_mouse`, `track_heatmap`)
- README "Similar projects" comparison section
- Benchmark suite (`benchmarks/bench.py`, `make bench`) and
  `BENCHMARKS.md` with recorded results: ~230k events/s core
  throughput, 0.0% idle CPU, 13 MB RSS, 6–16 ms widget polls
- Expanded test suite: edge cases, fake-`libinput` integration
  tests (config/pause/permissions/corruption/SIGTERM), and static
  packaging/privacy checks (39 Python tests + shell tests); CI
  also runs `systemd-analyze verify` and a benchmark smoke test

### Changed
- Backspace now shrinks the current word, so a fully deleted word
  is no longer counted
- `wordcount` widget modes now read the day file once and match
  fields with bash regex instead of forking grep per field
  (`today` poll: 47 ms → 16 ms in benchmarks)
- KDE plasmoid popup and XFCE tooltip now show clicks, active
  time, WPM, best burst, and goal progress
- Daily JSON gains new fields; old files still load (missing = 0)

## [2.0.0] - 2026-11-27

### Added
- KDE Plasma 6 plasmoid widget (`widgets/kde/org.chandan.localwordcounter`)
  with 30s polling, detail popup, and Pause/Resume
- XFCE Generic Monitor support via `wordcount genmon`
  (`<txt>` / `<tool>` / `<txt-click>` markup, click toggles pause)
- `wordcount json` and `wordcount panel` modes for scripts and other panels
- `install.sh`, `uninstall.sh`, `scripts/install-widgets.sh`, and a `Makefile`
- Test suite (`tests/`) and GitHub Actions CI
- `CONTRIBUTING.md`, `SECURITY.md`, issue/PR templates

### Changed
- Core counter is now desktop-agnostic: same code on KDE/Wayland and XFCE/X11
- Save throttle raised from 2s to 30s; pause/date checks are cached
  instead of running on every keystroke
- systemd unit now caps resources: `MemoryMax=32M`, `CPUQuota=5%`,
  `Nice=10`, idle IO scheduling
- Widget modes (`today`/`panel`/`genmon`/`json`) use bash+grep only,
  no Python startup, so 30s polling costs almost nothing

### Fixed
- `wordcount` could exit non-zero when the PAUSED file did not exist
  (`[[ ... ]] && echo` under `set -e`); replaced with `if` blocks

## [1.0.0] - 2026-11-27

### Added
- Initial local-only word/key counter for CachyOS (KDE Plasma, Wayland)
- `libinput debug-events --show-keycodes` based counting, daily JSON totals
- `wordcount` CLI: `today`, `week`, `pause`, `resume`, `status`
- systemd user service

[2.1.0]: https://github.com/ChandanShakya/keyount/releases/tag/v2.1.0
[2.0.0]: https://github.com/ChandanShakya/keyount/releases/tag/v2.0.0
[1.0.0]: https://github.com/ChandanShakya/keyount/releases/tag/v1.0.0
