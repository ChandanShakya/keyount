# Cinnamon applet

Panel label showing today's words; click for full stats and
Pause/Resume. Polls `wordcount json` every 30s.

## Install

```bash
mkdir -p ~/.local/share/cinnamon/applets
cp -r widgets/cinnamon/local-wordcounter@chandanshakya.github.io \
  ~/.local/share/cinnamon/applets/
```

Then right-click panel → **Applets** → enable **Local Word Counter**.

`bash scripts/install-widgets.sh` copies it automatically on Cinnamon.

## Remove

Disable it in **Applets**, then:

```bash
rm -rf ~/.local/share/cinnamon/applets/local-wordcounter@chandanshakya.github.io
```

For charts use `wordcount report` (HTML) — the applet is text-only.
