# Conky widget (desktop overlay, any DE/WM)

Conky can run `wordcount panel` on an interval and draw it on the
desktop. Add this to your `conky.text` section:

```lua
${execi 30 $HOME/.local/bin/wordcount panel}
```

A fuller snippet with today's stats is in
[`wordcount.conkyrc`](wordcount.conkyrc) — merge the `conky.text`
lines into your config.

For charts use `wordcount report` (HTML with hourly + 14-day bars).
