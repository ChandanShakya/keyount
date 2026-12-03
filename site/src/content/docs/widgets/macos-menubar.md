---
title: macOS menu bar
description: Menu-bar companion for the macOS port, installed by default.
---

The macOS install includes a menu-bar companion,
`keyount-menubar`, loaded via its own LaunchAgent
(`com.chandan.keyount.menubar`) alongside the counter. It shows
⌨ + today's words in the menu bar, with stats and Pause/Resume
in the menu. No Python is needed — it ships inside the
standalone binary download.

:::note
Like the macOS event-tap layer itself, the menu-bar app has not
yet been live-tested on real Mac hardware by the maintainer.
:::

## Daily use

Check stats any time with:

```bash
~/.local/bin/wordcount today
```

If counts stay 0, it is almost always the Input Monitoring
permission — see [Troubleshooting](/guides/troubleshooting/).

## Python fallback install

If the binary download failed during install (e.g. on an Intel
Mac), the installer fell back to the Python files. In that mode
the menu bar is `macos/menubar.py` and needs the `rumps`
package:

```bash
pip install rumps
python3 ~/.local/bin/menubar.py
```

Re-running the installer after installing it loads the
menu-bar LaunchAgent automatically.
