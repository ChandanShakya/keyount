# i3blocks widget (i3bar)

i3blocks runs a command per block. The helper script
[`wordcount-i3blocks.sh`](wordcount-i3blocks.sh) prints
`wordcount panel` output and toggles pause/resume on click
(i3blocks sets `BLOCK_BUTTON` on clicks).

## Setup

Copy the helper somewhere stable and add this block to
`~/.config/i3blocks/config`:

```ini
[wordcount]
command=$HOME/.local/bin/wordcount-i3blocks.sh
interval=30
```

```bash
cp widgets/i3blocks/wordcount-i3blocks.sh ~/.local/bin/
chmod +x ~/.local/bin/wordcount-i3blocks.sh
```

Panel shows `⌨ 2,104 words`. Click toggles pause/resume.
For full stats use `wordcount today` in a terminal, or
`wordcount report` for the HTML charts.
