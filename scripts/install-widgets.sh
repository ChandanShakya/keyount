#!/usr/bin/env bash
# Install the panel widget for whichever desktop you are on.
# KDE Plasma 6  -> native plasmoid via kpackagetool6
# XFCE          -> xfce4-genmon-plugin pointed at `wordcount genmon`
# GNOME         -> Shell extension copied + enabled
# Cinnamon      -> applet copied (enable in Applets settings)
# Sway/i3/etc.  -> prints Waybar/Polybar/i3blocks pointers
# Safe to re-run. Local only, no network.
# Every widget polls at most every 30s with a tiny bash command
# (no Python startup on the poll path) — ~0.05% duty cycle.
set -euo pipefail
cd "$(dirname "$0")/.."

desktop="${XDG_CURRENT_DESKTOP:-}"
echo "Desktop: ${desktop:-unknown}"

case "$desktop" in
  *KDE*|*Plasma*)
    echo "Installing KDE Plasma 6 plasmoid..."
    # Migration: remove the pre-rebrand plasmoid id if present.
    if [ -d "$HOME/.local/share/plasma/plasmoids/org.chandan.localwordcounter" ]; then
      kpackagetool6 -t Plasma/Applet -r org.chandan.localwordcounter >/dev/null 2>&1 \
        || rm -rf "$HOME/.local/share/plasma/plasmoids/org.chandan.localwordcounter"
      echo "Removed old org.chandan.localwordcounter widget (replaced by org.chandan.keyount)."
    fi
    # -i installs, -u upgrades if already present. Pick based on whether
    # the plasmoid dir already exists, so first install doesn't print a
    # confusing "plugin is not installed" error from a failed upgrade try.
    if [ -d "$HOME/.local/share/plasma/plasmoids/org.chandan.keyount" ]; then
      # Upgrade; if kpackagetool refuses (same version), remove + install
      # so QML changes always land.
      kpackagetool6 -t Plasma/Applet -u widgets/kde/org.chandan.keyount \
        || { kpackagetool6 -t Plasma/Applet -r org.chandan.keyount \
             && kpackagetool6 -t Plasma/Applet -i widgets/kde/org.chandan.keyount; }
    else
      kpackagetool6 -t Plasma/Applet -i widgets/kde/org.chandan.keyount
    fi
    echo
    echo "Done. Right-click your panel or desktop -> Add Widgets ->"
    echo "search 'Keyount' and add it."
    echo "If it does not appear:  kquitapp6 plasmashell && kstart plasmashell"
    ;;
  *XFCE*)
    echo "XFCE uses the Generic Monitor (genmon) panel plugin."
    echo "1. Install it if needed:"
    echo "     Debian:        sudo apt install xfce4-genmon-plugin libinput-tools"
    echo "     CachyOS/Arch:  sudo pacman -S xfce4-genmon-plugin libinput-tools"
    echo "2. Right-click panel -> Panel -> Add New Items -> Generic Monitor"
    echo "3. Right-click the new item -> Properties:"
    echo "     Command:  $HOME/.local/bin/wordcount genmon"
    echo "     Period:   30 seconds"
    echo "     Label:    (leave empty)"
    echo "   Clicking the panel text toggles pause/resume."
    ;;
  *GNOME*)
    echo "Installing GNOME Shell extension..."
    # Migration: remove the pre-rebrand extension uuid if present.
    if [ -d "$HOME/.local/share/gnome-shell/extensions/local-wordcounter@chandanshakya.github.io" ]; then
      if command -v gnome-extensions >/dev/null 2>&1; then
        gnome-extensions disable local-wordcounter@chandanshakya.github.io 2>/dev/null || true
      fi
      rm -rf "$HOME/.local/share/gnome-shell/extensions/local-wordcounter@chandanshakya.github.io"
      echo "Removed old local-wordcounter@chandanshakya.github.io extension (replaced by keyount@chandanshakya.github.io)."
    fi
    EXT_DIR="$HOME/.local/share/gnome-shell/extensions/keyount@chandanshakya.github.io"
    mkdir -p "$EXT_DIR"
    cp widgets/gnome/keyount@chandanshakya.github.io/extension.js "$EXT_DIR/"
    cp widgets/gnome/keyount@chandanshakya.github.io/metadata.json "$EXT_DIR/"
    if command -v gnome-extensions >/dev/null 2>&1; then
      gnome-extensions enable keyount@chandanshakya.github.io || true
    fi
    echo "Done. On Wayland, log out/in if it does not appear in the top bar."
    ;;
  *Cinnamon*|*X-Cinnamon*)
    echo "Installing Cinnamon applet..."
    # Migration: remove the pre-rebrand applet uuid if present.
    if [ -d "$HOME/.local/share/cinnamon/applets/local-wordcounter@chandanshakya.github.io" ]; then
      rm -rf "$HOME/.local/share/cinnamon/applets/local-wordcounter@chandanshakya.github.io"
      echo "Removed old local-wordcounter@chandanshakya.github.io applet (replaced by keyount@chandanshakya.github.io)."
    fi
    APPLET_DIR="$HOME/.local/share/cinnamon/applets/keyount@chandanshakya.github.io"
    mkdir -p "$APPLET_DIR"
    cp widgets/cinnamon/keyount@chandanshakya.github.io/applet.js "$APPLET_DIR/"
    cp widgets/cinnamon/keyount@chandanshakya.github.io/metadata.json "$APPLET_DIR/"
    echo "Done. Right-click panel -> Applets -> enable 'Keyount'."
    ;;
  *sway*|*Sway*|*Hyprland*|*i3*|*bspwm*)
    echo "Tiling WM detected. Use your bar's script module (30s interval):"
    echo "  Waybar:   see widgets/waybar/wordcount.jsonc  (exec: wordcount panel)"
    echo "  Polybar:  see widgets/polybar/wordcount.ini   (exec: wordcount panel)"
    echo "  i3blocks: see widgets/i3blocks/wordcount-i3blocks.sh"
    echo "  Click action for pause/resume: wordcount toggle"
    ;;
  *MATE*|*LXQt*)
    echo "MATE/LXQt: use the panel's command widget (30s interval):"
    echo "  Command:  $HOME/.local/bin/wordcount panel"
    echo "  See widgets/mate-lxqt/README.md for step-by-step."
    ;;
  *)
    echo "Desktop not recognised. Manual options:"
    echo "  KDE:      kpackagetool6 -t Plasma/Applet -i widgets/kde/org.chandan.keyount"
    echo "  XFCE:     add Generic Monitor, command: \$HOME/.local/bin/wordcount genmon, period 30s"
    echo "  GNOME:    cp -r widgets/gnome/keyount@chandanshakya.github.io ~/.local/share/gnome-shell/extensions/"
    echo "  Cinnamon: cp -r widgets/cinnamon/keyount@chandanshakya.github.io ~/.local/share/cinnamon/applets/"
    echo "  Waybar/Polybar/i3blocks/Conky: see widgets/<name>/ (exec: wordcount panel, 30s)"
    echo "  Any:      wordcount panel   (short text for any panel/conky/waybar)"
    ;;
esac
