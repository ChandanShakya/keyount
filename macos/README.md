# Keyount — macOS port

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
- Nothing else for the default install: the installer downloads
  **standalone binaries** (`keyount`, `keyount-menubar`,
  `wordcount`) from the latest GitHub release — no Python needed.
  (The release binary is Apple Silicon/arm64.)
- Only the fallback install (used automatically if the binary
  download fails, e.g. on Intel Macs) needs Python 3.10+
  (python.org or Homebrew; the counter uses only the standard
  library — ctypes against CoreGraphics/CoreFoundation). In
  fallback mode the menu bar additionally needs `rumps`
  (`pip install rumps`).

## Install

One command (no clone needed):

```bash
curl -fsSL https://raw.githubusercontent.com/ChandanShakya/keyount/main/macos/install.sh | bash
```

Or from a clone, from the repo root: `bash macos/install.sh`

This downloads `keyount-macos-arm64.zip` from the latest GitHub
release into `~/.local/bin`, writes two LaunchAgents
(`~/Library/LaunchAgents/com.chandan.keyount.plist` for the
counter, RunAtLoad + KeepAlive, Nice 10; and
`com.chandan.keyount.menubar.plist` for the menu bar), and loads
both. If the download fails, it falls back to copying/downloading
`counter_mac.py`, `counter_core.py`, `wordcount.py`, and
`menubar.py` and running them with `python3` (the menu-bar agent
is then only loaded if `rumps` is importable).

### Grant Input Monitoring permission (required, one time)

macOS withholds key events from event taps until you allow it:

1. Open **System Settings → Privacy & Security → Input Monitoring**
2. Enable the entry for the `keyount` binary
   (`~/.local/bin/keyount`) — if none is listed, click **+** and
   add it. (Python fallback install: enable your `python3`
   binary instead, e.g. `/opt/homebrew/bin/python3`.)
3. Restart the agent so it picks up the permission:

   ```bash
   launchctl kickstart -k gui/$(id -u)/com.chandan.keyount
   ```

Verify (type a few words first, wait ~2s):

```bash
~/.local/bin/wordcount today
# Python fallback install instead:
python3 ~/.local/bin/wordcount.py today
```

## Usage

```bash
~/.local/bin/wordcount today
~/.local/bin/wordcount week
~/.local/bin/wordcount month
~/.local/bin/wordcount pause    # before passwords
~/.local/bin/wordcount resume
~/.local/bin/wordcount toggle
```

(Python fallback install: use `python3 ~/.local/bin/wordcount.py`
with the same arguments.)

The menu-bar app is installed and loaded by default: it shows
⌨ + today's words, with stats and Pause/Resume in the menu.

## How it works

`counter_mac.py` creates a **listen-only** `CGEventTap`
(`kCGSessionEventTap`) for key-down and mouse-down events via
ctypes, classifies each ANSI keycode (word char / boundary /
backspace / other), and feeds the shared `counter_core.py`. If
macOS disables the tap (timeout/user input), the callback
re-enables it. Events are always passed through unmodified.

Data (same layout as Linux):

```text
~/.local/share/keyount/YYYY-MM-DD.json
~/.config/keyount/config.json   (optional)
```

Config keys are identical to Linux: `daily_goal_words`,
`track_mouse`, `track_heatmap` (heatmap off by default).

## Resource use

Event-driven run loop: 0% CPU when idle, one tiny disk write per
2s max while typing. Single process (`keyount` binary, or
`python3` in the fallback install; ~15 MB RAM typical),
LaunchAgent `Nice=10`. The menu bar polls the day file every 30s.

## Privacy

- No network code. Verify: search `counter_mac.py` /
  `counter_core.py` for socket/urllib/requests — no matches.
- No text, key sequence, window titles, or app names stored.
- The tap is listen-only; it cannot block or alter your input.
- Pause before typing passwords: `wordcount.py pause`.

## Troubleshooting

- **Counts stay 0:** almost always the Input Monitoring
  permission (above). Check the log:
  `cat ~/.local/share/keyount/counter.log` — a tap
  failure prints instructions there. Also confirm the agent is
  running: `launchctl list | grep keyount`.
- **Permission granted but still 0:** the permission is tied to
  the exact binary. If you switch between the standalone binary
  and a Python install (or switch Pythons, e.g. Homebrew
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
