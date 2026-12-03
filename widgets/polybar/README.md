# Polybar widget (i3 / bspwm / X11 bars)

Polybar's **custom/script** module runs `wordcount panel` every 30s.

## Setup

Add this to your Polybar config (`~/.config/polybar/config.ini`) and
put `wordcount` in your bar's `modules-right` (or wherever you like):

```ini
[module/wordcount]
type = custom/script
exec = $HOME/.local/bin/wordcount panel
interval = 30
click-left = $HOME/.local/bin/wordcount toggle
```

A ready-to-merge copy is in [`wordcount.ini`](wordcount.ini).

Panel shows `⌨ 2,104 words`. Left-click toggles pause/resume.
For full stats use `wordcount today` in a terminal, or
`wordcount report` for the HTML charts.
