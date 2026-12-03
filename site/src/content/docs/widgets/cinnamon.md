---
title: Cinnamon applet
description: Panel applet for the Cinnamon desktop.
---

A Cinnamon applet: panel label showing today's words; click for
full stats and Pause/Resume. Polls `wordcount json` every 30s.

:::note
The applet is syntax-validated and follows the same poll pattern
as the tested KDE/XFCE widgets, but it has not yet been
live-tested on a real Cinnamon system by the maintainer. Reports
welcome.
:::

## Install

The [Linux installer](/getting-started/install/) copies it
automatically on Cinnamon. Manual install from a clone:

```bash
mkdir -p ~/.local/share/cinnamon/applets
cp -r widgets/cinnamon/local-wordcounter@chandanshakya.github.io \
  ~/.local/share/cinnamon/applets/
```

Then right-click panel → **Applets** → enable **Local Word Counter**.

## Remove

Disable it in **Applets**, then:

```bash
rm -rf ~/.local/share/cinnamon/applets/local-wordcounter@chandanshakya.github.io
```

The applet is text-only — for charts use `wordcount report`
(local HTML).
