---
title: macOS menu bar (optional)
description: Optional menu-bar companion for the macOS port.
---

The macOS port works headless out of the box (LaunchAgent +
CLI). An optional menu-bar companion, `macos/menubar.py`, shows
⌨ + today's words in the menu bar, with stats and Pause/Resume
in the menu. It is **not installed by default** and needs the
`rumps` package.

:::note
Like the macOS event-tap layer itself, the menu-bar script has
not yet been live-tested on real Mac hardware by the maintainer.
:::

## Setup

After the normal [macOS install](/getting-started/install/)
(including the Input Monitoring permission):

```bash
pip install rumps
cp macos/menubar.py ~/.local/bin/
python3 ~/.local/bin/menubar.py
```

## Daily use

Check stats any time with:

```bash
python3 ~/.local/bin/wordcount.py today
```

If counts stay 0, it is almost always the Input Monitoring
permission — see [Troubleshooting](/guides/troubleshooting/).
