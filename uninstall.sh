#!/usr/bin/env bash
# Remove Keyount. By default keeps your daily totals;
# pass --purge to delete them too.
# Cleans up both the current (keyount) and pre-rebrand
# (local-wordcounter) identifiers. Safe to re-run.
# Self-contained (only touches installed paths), so it also works
# without a clone:
#   curl -fsSL https://raw.githubusercontent.com/ChandanShakya/keyount/main/uninstall.sh | bash
#   (with --purge: ... | bash -s -- --purge)
set -euo pipefail

BIN_DIR="${HOME}/.local/bin"
DATA_DIR="${HOME}/.local/share/keyount"
OLD_DATA_DIR="${HOME}/.local/share/local-wordcounter"
UNIT_DIR="${HOME}/.config/systemd/user"

# Services (new + pre-rebrand)
systemctl --user disable --now keyount.service 2>/dev/null || true
systemctl --user disable --now local-wordcounter.service 2>/dev/null || true
rm -f "$UNIT_DIR/keyount.service" "$UNIT_DIR/local-wordcounter.service"
rm -rf "$UNIT_DIR/keyount.service.d" "$UNIT_DIR/local-wordcounter.service.d"
rm -f "$BIN_DIR/keyount.py" "$BIN_DIR/local-wordcounter.py" \
      "$BIN_DIR/counter_core.py" "$BIN_DIR/wordcount" "$BIN_DIR/keyount"
# Remove the sg->newgrp symlink only if we created it (points to newgrp)
if [ -L "$BIN_DIR/sg" ] && [ "$(readlink "$BIN_DIR/sg")" = "/usr/bin/newgrp" ]; then
  rm -f "$BIN_DIR/sg"
fi
systemctl --user daemon-reload 2>/dev/null || true

# KDE widget (new + pre-rebrand ids). Only call kpackagetool6 when
# the plasmoid is actually installed — removing a missing plugin
# prints a confusing "Error: Plugin  is not installed."
PLASMOID_DIR="${HOME}/.local/share/plasma/plasmoids"
for plugin in org.chandan.keyount org.chandan.localwordcounter; do
  if [ -d "$PLASMOID_DIR/$plugin" ]; then
    if command -v kpackagetool6 >/dev/null 2>&1; then
      kpackagetool6 -t Plasma/Applet -r "$plugin" >/dev/null 2>&1 || rm -rf "$PLASMOID_DIR/$plugin"
    else
      rm -rf "$PLASMOID_DIR/$plugin"
    fi
    echo "KDE widget removed ($plugin)."
  fi
done
if [ ! -d "$PLASMOID_DIR/org.chandan.keyount" ] && [ ! -d "$PLASMOID_DIR/org.chandan.localwordcounter" ]; then
  echo "KDE widget: not installed (already removed)."
fi

if [[ "${1:-}" == "--purge" ]]; then
  rm -rf "$DATA_DIR" "$OLD_DATA_DIR"
  echo "Removed, including data in $DATA_DIR"
else
  echo "Removed. Your totals are kept in $DATA_DIR (use --purge to delete them)."
fi
echo "XFCE users: also remove the Generic Monitor item from your panel."
