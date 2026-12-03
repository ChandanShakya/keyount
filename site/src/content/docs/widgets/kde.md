---
title: KDE Plasma widget
description: Native Plasma 6 plasmoid with stat tiles and a selectable-range chart.
---

The KDE widget is a native Plasma 6 plasmoid — the richest of all
the widgets, and the one the maintainer uses daily (tested on
CachyOS, KDE Plasma 6.8, Wayland).

## Setup

The [Linux installer](/getting-started/install/) registers it
automatically. Then right-click your panel or desktop →
**Add Widgets** → search **Local Word Counter**.

If it does not appear after install, restart Plasma:
`kquitapp6 plasmashell && kstart plasmashell`.

## What you see

- **Panel:** `⌨ 2,104` — today's words, updated every 30s.
- **Popup:** big word count with the date and yesterday's total,
  six stat tiles (keys, chars, backspaces, mouse clicks, active
  time + WPM, best burst), daily-goal progress, and a bar chart.
- **Chart ranges:** Today (words per hour, current hour
  highlighted, hover a bar for its exact count, peak label like
  "peak 753 at 14:00"), 3 days, 7 days, and 30 days (daily bars,
  today highlighted, hover for date + count).
- **Buttons:** Pause/Resume and Refresh. Refresh re-reads
  immediately; totals are saved within 2s of typing, so the popup
  is effectively live.
- **Paused state** is shown in the popup while counting is paused.

Resize the popup like any Plasma widget (edit mode drag) — Plasma
remembers the size per widget.

## Resource use

The plasmoid polls with tiny bash commands every 30s
(`wordcount json` and friends — 6–16 ms each, no Python startup).
The one heavier call, `wordcount history-json` (last 31 days),
runs only when you open the popup or hit Refresh — never on a
timer. See [Resource use](/guides/resource-use/).
