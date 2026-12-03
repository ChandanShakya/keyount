#!/usr/bin/env bash
# Remove Local Word Counter. By default keeps your daily totals;
# pass --purge to delete them too.
# Self-contained (only touches installed paths), so it also works
# without a clone:
#   curl -fsSL https://raw.githubusercontent.com/ChandanShakya/local-wordcounter/main/uninstall.sh | bash
#   (with --purge: ... | bash -s -- --purge)
set -euo pipefail

BIN_DIR="${HOME}/.local/bin"
DATA_DIR="${HOME}/.local/share/local-wordcounter"
UNIT_DIR="${HOME}/.config/systemd/user"

systemctl --user disable --now local-wordcounter.service 2>/dev/null || true
rm -f "$UNIT_DIR/local-wordcounter.service"
rm -rf "$UNIT_DIR/local-wordcounter.service.d"
rm -f "$BIN_DIR/local-wordcounter.py" "$BIN_DIR/counter_core.py" "$BIN_DIR/wordcount"
# Remove the sg->newgrp symlink only if we created it (points to newgrp)
if [ -L "$BIN_DIR/sg" ] && [ "$(readlink "$BIN_DIR/sg")" = "/usr/bin/newgrp" ]; then
  rm -f "$BIN_DIR/sg"
fi
systemctl --user daemon-reload 2>/dev/null || true

if command -v kpackagetool6 >/dev/null 2>&1; then
  kpackagetool6 -t Plasma/Applet -r org.chandan.localwordcounter 2>/dev/null || true
fi

if [[ "${1:-}" == "--purge" ]]; then
  rm -rf "$DATA_DIR"
  echo "Removed, including data in $DATA_DIR"
else
  echo "Removed. Your totals are kept in $DATA_DIR (use --purge to delete them)."
fi
echo "XFCE users: also remove the Generic Monitor item from your panel."
