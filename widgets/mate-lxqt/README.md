# MATE / LXQt widgets

MATE and LXQt have no native applet in this repo (MATE applets are
Python/GTK, LXQt plugins are C++), but both panels can run a command
on an interval — which is all `wordcount panel` needs.

## MATE

1. Right-click panel → **Add to Panel → Command** (the "Command"
   applet from `mate-applets`; install it if missing).
2. Set **Command:** `/home/YOU/.local/bin/wordcount panel`
3. Set **Interval:** 30 seconds.

Panel shows `⌨ 2,104 words`.

## LXQt

1. Right-click panel → **Add Widgets → Custom Command**.
2. Set **Command:** `/home/YOU/.local/bin/wordcount panel`
3. Set **Repeat every:** 30 seconds.

Panel shows `⌨ 2,104 words`.

## Pause / resume

Use `wordcount pause` / `wordcount resume` / `wordcount toggle`
from a terminal or a keyboard shortcut. For full stats:
`wordcount today`; for charts: `wordcount report`.
