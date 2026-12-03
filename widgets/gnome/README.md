# GNOME Shell extension

Panel indicator showing today's words; click for full stats and
Pause/Resume. Polls `wordcount json` every 30s. GNOME Shell 45–48.

## Install

```bash
mkdir -p ~/.local/share/gnome-shell/extensions
cp -r widgets/gnome/local-wordcounter@chandanshakya.github.io \
  ~/.local/share/gnome-shell/extensions/
gnome-extensions enable local-wordcounter@chandanshakya.github.io
```

(On Wayland, log out/in after copying so Shell picks it up;
on X11, `Alt+F2` → `r` → Enter restarts Shell.)

`bash scripts/install-widgets.sh` does this automatically on GNOME.

## Remove

```bash
gnome-extensions disable local-wordcounter@chandanshakya.github.io
rm -rf ~/.local/share/gnome-shell/extensions/local-wordcounter@chandanshakya.github.io
```

For charts use `wordcount report` (HTML) — the extension is text-only.
