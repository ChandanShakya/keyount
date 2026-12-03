# Local Word Counter — macOS port

Counts words/keys per day on macOS, locally and privately. Same
counting core, same daily JSON format, and same privacy rules as
the Linux version: **counters only, no text stored, no network
code**.

> **Status:** new port. The shared counting core is fully tested
> (see `tests/test_counter_core.py` / `tests/test_keymaps.py`), but
> the CGEventTap layer has not yet been live-tested on real Mac
> hardware by the maintainer. Reports welcome.

## Requirements

- macOS 12+ (Monterey or newer recommended)
- Python 3.10+ (python.org or Homebrew; the counter uses only the
  standard library — ctypes against CoreGraphics/CoreFoundation)

No pip packages needed for the counter or CLI. The optional
menu-bar companion needs `rumps`.

## Install

From the repo root:

```bash
bash macos/install.sh
```

This copies `counter_mac.py`, `counter_core.py`, and
`wordcount.py` to `~/.local/bin`, writes a LaunchAgent
(`~/Library/LaunchAgents/com.chandan.localwordcounter.plist`,
RunAtLoad + KeepAlive, Nice 10), and loads it.

### Grant Input Monitoring permission (required, one time)

macOS withholds key events from event taps until you allow it:

1. Open **System Settings → Privacy & Security → Input Monitoring**
2. Enable the entry for your Python — if none is listed, click
   **+** and add the `python3` binary the installer printed
   (e.g. `/opt/homebrew/bin/python3` or
   `/Library/Frameworks/Python.framework/.../python3`)
3. Restart the agent so it picks up the permission:

   ```bash
   launchctl kickstart -k gui/$(id -u)/com.chandan.localwordcounter
   ```

Verify (type a few words first, wait ~2s):

```bash
python3 ~/.local/bin/wordcount.py today
```

## Usage

```bash
python3 ~/.local/bin/wordcount.py today
python3 ~/.local/bin/wordcount.py week
python3 ~/.local/bin/wordcount.py month
python3 ~/.local/bin/wordcount.py pause    # before passwords
python3 ~/.local/bin/wordcount.py resume
python3 ~/.local/bin/wordcount.py toggle
```

Optional menu-bar app (not installed by default):

```bash
pip install rumps
cp macos/menubar.py ~/.local/bin/
python3 ~/.local/bin/menubar.py
```

(shows ⌨ + today's words, with stats and Pause/Resume in the menu.)

## How it works

`counter_mac.py` creates a **listen-only** `CGEventTap`
(`kCGSessionEventTap`) for key-down and mouse-down events via
ctypes, classifies each ANSI keycode (word char / boundary /
backspace / other), and feeds the shared `counter_core.py`. If
macOS disables the tap (timeout/user input), the callback
re-enables it. Events are always passed through unmodified.

Data (same layout as Linux):

```text
~/.local/share/local-wordcounter/YYYY-MM-DD.json
~/.config/local-wordcounter/config.json   (optional)
```

Config keys are identical to Linux: `daily_goal_words`,
`track_mouse`, `track_heatmap` (heatmap off by default).

## Resource use

Event-driven run loop: 0% CPU when idle, one tiny disk write per
2s max while typing. Single `python3` process (~15 MB RAM
typical), LaunchAgent `Nice=10`.

## Privacy

- No network code. Verify: search `counter_mac.py` /
  `counter_core.py` for socket/urllib/requests — no matches.
- No text, key sequence, window titles, or app names stored.
- The tap is listen-only; it cannot block or alter your input.
- Pause before typing passwords: `wordcount.py pause`.

## Troubleshooting

- **Counts stay 0:** almost always the Input Monitoring
  permission (above). Check the log:
  `cat ~/.local/share/local-wordcounter/counter.log` — a tap
  failure prints instructions there. Also confirm the agent is
  running: `launchctl list | grep localwordcounter`.
- **Permission granted but still 0:** the permission is tied to
  the exact Python binary. If you switch Pythons (e.g. Homebrew
  upgrades), re-add the new binary and `launchctl kickstart -k`.
- **Non-US layouts:** keycodes are ANSI positions; letters/digits
  map correctly on most layouts, punctuation may differ.
- **Autorepeat:** holding a key counts repeatedly (each
  `kCGEventKeyDown`). The Linux libinput version counts physical
  presses; totals are therefore not perfectly comparable.

## Uninstall

```bash
bash macos/uninstall.sh           # keep totals
bash macos/uninstall.sh --purge   # delete totals too
```
