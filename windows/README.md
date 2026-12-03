# Keyount — Windows port

Counts words/keys per day on Windows, locally and privately.
Same counting core, same daily JSON format, and same privacy rules
as the Linux version: **counters only, no text stored, no network
code**.

> **Status:** new port. The shared counting core is fully tested
> (see `tests/test_counter_core.py` / `tests/test_keymaps.py`), but
> the Windows hook layer has not yet been live-tested on real
> Windows hardware by the maintainer. Reports welcome.

## Requirements

- Windows 10/11
- Nothing else for the default install: the installer downloads
  **standalone binaries** (`keyount.exe`, `keyount-tray.exe`,
  `wordcount.exe`) from the latest GitHub release — no Python
  needed.
- Only the fallback install (used automatically if the binary
  download fails) needs Python 3.10+ from
  [python.org](https://www.python.org) — tick
  **"Add python.exe to PATH"** in the installer (the Microsoft
  Store build also works, but python.org is smoother for
  scheduled tasks). In fallback mode the tray additionally needs
  `pystray` + `Pillow` (`pip install pystray Pillow`).

## Install

One command in PowerShell (no clone needed):

```powershell
irm https://raw.githubusercontent.com/ChandanShakya/keyount/main/windows/install.ps1 | iex
```

Or from a clone, from the repo root:

```powershell
powershell -ExecutionPolicy Bypass -File windows\install.ps1
```

This downloads `keyount-windows-x64.zip` from the latest GitHub
release into `%LOCALAPPDATA%\keyount`, registers two logon
scheduled tasks (`Keyount` + `Keyount Tray`, run as you, no
admin), and starts both. If the download fails, it falls back to
copying/downloading `counter_win.py`, `counter_core.py`,
`wordcount.py`, and `tray.py` and running them with `pythonw`
(the tray task is then only registered if `pystray`/`Pillow` are
importable).

Verify (type a few words first, wait ~2s):

```powershell
& "$env:LOCALAPPDATA\keyount\wordcount.exe" today
# Python fallback install instead:
python "$env:LOCALAPPDATA\keyount\wordcount.py" today
```

## Usage

```powershell
& "$env:LOCALAPPDATA\keyount\wordcount.exe" today
& "$env:LOCALAPPDATA\keyount\wordcount.exe" week
& "$env:LOCALAPPDATA\keyount\wordcount.exe" month
& "$env:LOCALAPPDATA\keyount\wordcount.exe" pause    # before passwords
& "$env:LOCALAPPDATA\keyount\wordcount.exe" resume
& "$env:LOCALAPPDATA\keyount\wordcount.exe" toggle
```

(Python fallback install: use `python "...\wordcount.py"` with
the same arguments.)

Tip: add `%LOCALAPPDATA%\keyount` to your PATH if you want the
short `wordcount` name.

The tray icon is installed and started by default: it shows
today's words in the tooltip with Pause/Resume in the menu.

## How it works

`counter_win.py` installs low-level hooks (`WH_KEYBOARD_LL` /
`WH_MOUSE_LL`) via ctypes and runs a message loop. Every event is
classified (word char / boundary / backspace / other) and passed
to the shared `counter_core.py`; the hook always calls
`CallNextHookEx` and never blocks or modifies input. Mouse
tracking is button-press counts only.

Data (same layout as Linux, under your home directory):

```text
C:\Users\<you>\.local\share\keyount\YYYY-MM-DD.json
C:\Users\<you>\.config\keyount\config.json   (optional)
```

Config keys are identical to Linux: `daily_goal_words`,
`track_mouse`, `track_heatmap` (heatmap off by default).

## Resource use

Event-driven message loop: 0% CPU when idle, one tiny disk write
per 2s max while typing. The counter is a single process
(`keyount.exe`, or `pythonw` in the fallback install; ~15 MB RAM
typical for CPython). The tray polls the day file every 30s.
There is no systemd-style hard cap on Windows; Task Scheduler
runs it at normal priority — lower it in Task Scheduler if you
want.

## Privacy

- No network code. Verify: search `counter_win.py` /
  `counter_core.py` for socket/urllib/requests — no matches.
- No text, key sequence, window titles, or app names stored.
- Pause before typing passwords: `wordcount.py pause`.

## Troubleshooting

- **Antivirus flags the counter:** low-level keyboard hooks are
  also used by keyloggers, so some AVs are suspicious of any
  process installing one — and unsigned PyInstaller executables
  (`keyount.exe`) are a common false-positive trigger on their
  own. This code only counts and is short enough to audit;
  whitelist the install folder (`%LOCALAPPDATA%\keyount`) if your
  AV quarantines it, or use the Python fallback install. See
  [packaging/README.md](../packaging/README.md).
- **Counts stay 0:** is the task running? Task Scheduler →
  `Keyount` → Run. Also check you are not paused
  (`wordcount.py today` prints `PAUSED`).
- **pythonw vs python:** `pythonw.exe` = no console window (used
  by the task). Use `python.exe` in a terminal when debugging so
  errors are visible: `python counter_win.py`.
- **Autorepeat:** holding a key counts repeatedly (each
  `WM_KEYDOWN`). The Linux libinput version counts physical
  presses; totals are therefore not perfectly comparable.

## Uninstall

```powershell
powershell -ExecutionPolicy Bypass -File windows\uninstall.ps1          # keep totals
powershell -ExecutionPolicy Bypass -File windows\uninstall.ps1 -Purge   # delete totals too
```
