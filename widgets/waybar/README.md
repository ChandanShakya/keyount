# Waybar widget (Sway / Hyprland / wlroots)

Waybar has a built-in **custom module** — no binary needed, it runs
`wordcount panel` every 30s.

## Setup

Add this module to your Waybar config (`~/.config/waybar/config.jsonc`)
and place `"custom/wordcount"` in `modules-right` (or wherever you like):

```jsonc
"custom/wordcount": {
    "exec": "$HOME/.local/bin/wordcount panel",
    "interval": 30,
    "tooltip": true,
    "tooltip-format": "Local Word Counter — click to pause/resume",
    "on-click": "$HOME/.local/bin/wordcount toggle"
}
```

A ready-to-merge copy is in [`wordcount.jsonc`](wordcount.jsonc).

Panel shows `⌨ 2,104 words`. Click toggles pause/resume.
For full stats use `wordcount today` in a terminal, or
`wordcount report` for the HTML charts.

## Styling (optional)

```css
#custom-wordcount {
    padding: 0 8px;
}
```
