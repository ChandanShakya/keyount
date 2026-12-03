#!/usr/bin/env bash
# Install the panel widget for whichever desktop you are on.
# KDE Plasma 6  -> native plasmoid via kpackagetool6
# XFCE          -> xfce4-genmon-plugin pointed at `wordcount genmon`
# Safe to re-run. Local only, no network.
set -euo pipefail
cd "$(dirname "$0")/.."

desktop="${XDG_CURRENT_DESKTOP:-}"
echo "Desktop: ${desktop:-unknown}"

case "$desktop" in
  *KDE*|*Plasma*)
    echo "Installing KDE Plasma 6 plasmoid..."
    # -i installs, -u upgrades if already present. Pick based on whether
    # the plasmoid dir already exists, so first install doesn't print a
    # confusing "plugin is not installed" error from a failed upgrade try.
    if [ -d "$HOME/.local/share/plasma/plasmoids/org.chandan.localwordcounter" ]; then
      # Upgrade; if kpackagetool refuses (same version), remove + install
      # so QML changes always land.
      kpackagetool6 -t Plasma/Applet -u widgets/kde/org.chandan.localwordcounter \
        || { kpackagetool6 -t Plasma/Applet -r org.chandan.localwordcounter \
             && kpackagetool6 -t Plasma/Applet -i widgets/kde/org.chandan.localwordcounter; }
    else
      kpackagetool6 -t Plasma/Applet -i widgets/kde/org.chandan.localwordcounter
    fi
    echo
    echo "Done. Right-click your panel or desktop -> Add Widgets ->"
    echo "search 'Local Word Counter' and add it."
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
  *)
    echo "Desktop not recognised. Manual options:"
    echo "  KDE:  kpackagetool6 -t Plasma/Applet -i widgets/kde/org.chandan.localwordcounter"
    echo "  XFCE: add Generic Monitor, command: \$HOME/.local/bin/wordcount genmon, period 30s"
    echo "  Any:  wordcount panel   (short text for any panel/conky/waybar)"
    ;;
esac
