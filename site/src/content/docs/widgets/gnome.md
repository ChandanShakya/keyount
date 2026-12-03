---
title: GNOME Shell extension
description: Top-bar indicator for GNOME Shell 45–48.
---

A GNOME Shell extension: panel indicator showing today's words;
click for full stats and Pause/Resume. Polls `wordcount json`
every 30s. Supports GNOME Shell 45–48.

:::note
The extension is syntax-validated and follows the same
poll pattern as the tested KDE/XFCE widgets, but it has not yet
been live-tested on a real GNOME system by the maintainer.
Reports welcome.
:::

## Install

The [Linux installer](/getting-started/install/) copies and
enables it automatically on GNOME. Manual install from a clone:

```bash
mkdir -p ~/.local/share/gnome-shell/extensions
cp -r widgets/gnome/local-wordcounter@chandanshakya.github.io \
  ~/.local/share/gnome-shell/extensions/
gnome-extensions enable local-wordcounter@chandanshakya.github.io
```

On Wayland, log out/in after copying so Shell picks it up; on
X11, `Alt+F2` → `r` → Enter restarts Shell.

## Remove

```bash
gnome-extensions disable local-wordcounter@chandanshakya.github.io
rm -rf ~/.local/share/gnome-shell/extensions/local-wordcounter@chandanshakya.github.io
```

The extension is text-only — for charts use `wordcount report`
(local HTML) or the [KDE-style history](/reference/commands/)
commands in a terminal.
