---
title: Windows tray (optional)
description: Optional system-tray companion for the Windows port.
---

The Windows port works headless out of the box (scheduled task +
CLI). An optional system-tray companion, `windows/tray.py`, adds
a tray icon showing today's words in the tooltip, with
Pause/Resume in the menu. It is **not installed by default** and
needs two pip packages.

:::note
Like the Windows hook layer itself, the tray script has not yet
been live-tested on real Windows hardware by the maintainer.
:::

## Setup

After the normal [Windows install](/getting-started/install/):

```powershell
pip install pystray Pillow
copy windows\tray.py "$env:LOCALAPPDATA\local-wordcounter\"
pythonw "$env:LOCALAPPDATA\local-wordcounter\tray.py"
```

(Adjust the `copy` source path if you are not in a clone — the
file is in the repo's `windows/` folder.)

## Daily use

The counter itself needs no window: check stats any time with

```powershell
python "$env:LOCALAPPDATA\local-wordcounter\wordcount.py" today
```

Tip: add `%LOCALAPPDATA%\local-wordcounter` to your PATH or make
a `wordcount.cmd` shim if you want the short name.

See [Troubleshooting](/guides/troubleshooting/) if your antivirus
flags the counter — low-level keyboard hooks are also used by
keyloggers, so some AVs are suspicious of any process installing
one; this one only counts and is short enough to audit.
