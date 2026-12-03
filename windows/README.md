# Local Word Counter — Windows port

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
- Python 3.10+ from [python.org](https://www.python.org) — tick
  **"Add python.exe to PATH"** in the installer (the Microsoft
  Store build also works, but python.org is smoother for
  scheduled tasks)

No pip packages needed for the counter or CLI (standard library
only). The optional tray companion needs `pystray` + `Pillow`.

## Install

From the repo root in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File windows\install.ps1
```

This copies `counter_win.py`, `counter_core.py`, and
`wordcount.py` to `%LOCALAPPDATA%\local-wordcounter`, registers a
logon scheduled task (`LocalWordCounter`, runs as you, no admin),
and starts the counter.

Verify (type a few words first, wait ~2s):

```powershell
python "$env:LOCALAPPDATA\local-wordcounter\wordcount.py" today
```

## Usage

```powershell
python "$env:LOCALAPPDATA\local-wordcounter\wordcount.py" today
python "$env:LOCALAPPDATA\local-wordcounter\wordcount.py" week
python "$env:LOCALAPPDATA\local-wordcounter\wordcount.py" month
python "$env:LOCALAPPDATA\local-wordcounter\wordcount.py" pause    # before passwords
python "$env:LOCALAPPDATA\local-wordcounter\wordcount.py" resume
python "$env:LOCALAPPDATA\local-wordcounter\wordcount.py" toggle
```

Tip: add `%LOCALAPPDATA%\local-wordcounter` to your PATH or make a
`wordcount.cmd` shim if you want the short name.

Optional tray icon (not installed by default):

```powershell
pip install pystray Pillow
pythonw "$env:LOCALAPPDATA\local-wordcounter\tray.py"
```

(copy `windows\tray.py` there first; it shows today's words in the
tooltip with Pause/Resume in the menu.)

## How it works

`counter_win.py` installs low-level hooks (`WH_KEYBOARD_LL` /
`WH_MOUSE_LL`) via ctypes and runs a message loop. Every event is
classified (word char / boundary / backspace / other) and passed
to the shared `counter_core.py`; the hook always calls
`CallNextHookEx` and never blocks or modifies input. Mouse
tracking is button-press counts only.

Data (same layout as Linux, under your home directory):

```text
C:\Users\<you>\.local\share\local-wordcounter\YYYY-MM-DD.json
C:\Users\<you>\.config\local-wordcounter\config.json   (optional)
```

Config keys are identical to Linux: `daily_goal_words`,
`track_mouse`, `track_heatmap` (heatmap off by default).

## Resource use

Event-driven message loop: 0% CPU when idle, one tiny disk write
per 2s max while typing. The counter is a single `pythonw`
process (~15 MB RAM typical for CPython). There is no systemd-style
hard cap on Windows; Task Scheduler runs it at normal priority —
lower it in Task Scheduler if you want.

## Privacy

- No network code. Verify: search `counter_win.py` /
  `counter_core.py` for socket/urllib/requests — no matches.
- No text, key sequence, window titles, or app names stored.
- Pause before typing passwords: `wordcount.py pause`.

## Troubleshooting

- **Antivirus flags the counter:** low-level keyboard hooks are
  also used by keyloggers, so some AVs are suspicious of any
  process installing one. This script only counts and is short
  enough to audit; whitelist `pythonw.exe` + the install folder if
  your AV quarantines it.
- **Counts stay 0:** is the task running? Task Scheduler →
  `LocalWordCounter` → Run. Also check you are not paused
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
