---
title: Install
description: One-command install for Linux (all desktops), Windows and macOS — no clone needed.
---

One command per platform. Safe to re-run. No clone needed — the
installers download the source once, only when you run them; the
installed counter never touches the network.

## Linux (all desktops)

```bash
curl -fsSL https://raw.githubusercontent.com/ChandanShakya/local-wordcounter/main/install.sh | bash
```

This installs the counter + CLI to `~/.local/bin/`, enables the
systemd user service, and sets up the widget for your desktop
(auto-detected).

**Prerequisites:** `libinput-tools` (Arch/CachyOS:
`sudo pacman -S libinput-tools`; Debian: `sudo apt install libinput-tools`),
Python 3, systemd.

If you still need the `input` group, the installer says so and
applies a no-re-login workaround (see
[Troubleshooting](/guides/troubleshooting/)):

```bash
sudo usermod -aG input "$USER"   # then log out / in
```

### What the one command sets up per desktop

| Desktop | Widget set up | Extra manual step |
| --- | --- | --- |
| KDE Plasma 6 | Native plasmoid registered | Right-click panel/desktop → **Add Widgets** → **Local Word Counter** |
| XFCE | Prints genmon instructions | Install `xfce4-genmon-plugin`, add **Generic Monitor** once (command `$HOME/.local/bin/wordcount genmon`, period 30s) |
| GNOME | Shell extension copied + enabled | On Wayland, log out/in if it doesn't appear |
| Cinnamon | Applet copied | Enable **Local Word Counter** under panel → **Applets** |
| Sway / Hyprland / i3 / bspwm | Prints bar pointers | Merge the snippet for your bar — see [bars & snippets](/widgets/bars-and-snippets/) |
| MATE / LXQt | Prints command-widget steps | See [bars & snippets](/widgets/bars-and-snippets/) |
| Conky / any panel | — | Run `wordcount panel` every 30s |

Tested on CachyOS (KDE Plasma 6, Wayland) and Debian (XFCE, X11).

## Windows

Prerequisite: Python 3.10+ from [python.org](https://www.python.org),
with **"Add python.exe to PATH"** ticked. Then, in PowerShell:

```powershell
irm https://raw.githubusercontent.com/ChandanShakya/local-wordcounter/main/windows/install.ps1 | iex
```

Installs to `%LOCALAPPDATA%\local-wordcounter`, registers a logon
scheduled task (`LocalWordCounter`, runs as you, no admin), and
starts the counter. No pip packages needed — standard library only.

:::note
The Windows port is new: the shared counting core and
key-classification tables are covered by the test suite, but the
hook layer has not yet been live-tested on real Windows hardware
by the maintainer. Reports welcome.
:::

## macOS

```bash
curl -fsSL https://raw.githubusercontent.com/ChandanShakya/local-wordcounter/main/macos/install.sh | bash
```

Installs to `~/.local/bin` and loads a LaunchAgent
(`~/Library/LaunchAgents/com.chandan.localwordcounter.plist`,
RunAtLoad + KeepAlive, Nice 10). Requires macOS 12+ and Python
3.10+ (python.org or Homebrew); standard library only.

One manual step afterwards — grant **Input Monitoring** permission:

1. Open **System Settings → Privacy & Security → Input Monitoring**
2. Enable the entry for your Python — if none is listed, click
   **+** and add the `python3` binary the installer printed
3. Restart the agent so it picks up the permission:

```bash
launchctl kickstart -k gui/$(id -u)/com.chandan.localwordcounter
```

:::note
The macOS port is new: the shared counting core is fully tested,
but the CGEventTap layer has not yet been live-tested on real Mac
hardware by the maintainer. Reports welcome.
:::

## Uninstall

```bash
# Linux
curl -fsSL https://raw.githubusercontent.com/ChandanShakya/local-wordcounter/main/uninstall.sh | bash
# macOS
curl -fsSL https://raw.githubusercontent.com/ChandanShakya/local-wordcounter/main/macos/uninstall.sh | bash
```

```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/ChandanShakya/local-wordcounter/main/windows/uninstall.ps1 | iex
```

Your daily totals are kept unless you pass `--purge` (Linux/macOS:
`... | bash -s -- --purge`; Windows: run from a clone with `-Purge`).

## From source (clone)

```bash
git clone https://github.com/ChandanShakya/local-wordcounter.git
cd local-wordcounter
bash install.sh            # Linux
bash macos/install.sh      # macOS
```

```powershell
powershell -ExecutionPolicy Bypass -File windows\install.ps1   # Windows
```

Next: [First run](/getting-started/first-run/).
