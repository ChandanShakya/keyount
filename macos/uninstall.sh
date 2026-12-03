#!/usr/bin/env bash
# Remove Local Word Counter (macOS port). By default keeps your
# daily totals; pass --purge to delete them too.
# Self-contained (only touches installed paths), so it also works
# without a clone:
#   curl -fsSL https://raw.githubusercontent.com/ChandanShakya/local-wordcounter/main/macos/uninstall.sh | bash
#   (with --purge: ... | bash -s -- --purge)
set -euo pipefail

BIN_DIR="${HOME}/.local/bin"
DATA_DIR="${HOME}/.local/share/local-wordcounter"
AGENT_LABEL="com.chandan.localwordcounter"
PLIST="${HOME}/Library/LaunchAgents/${AGENT_LABEL}.plist"

launchctl unload "$PLIST" 2>/dev/null || true
rm -f "$PLIST"
rm -f "$BIN_DIR/counter_mac.py" "$BIN_DIR/counter_core.py" "$BIN_DIR/wordcount.py"

if [[ "${1:-}" == "--purge" ]]; then
  rm -rf "$DATA_DIR"
  echo "Removed, including data in $DATA_DIR"
else
  echo "Removed. Your totals are kept in $DATA_DIR (use --purge to delete them)."
fi
echo "Optional: remove the Python entry under System Settings ->"
echo "Privacy & Security -> Input Monitoring if you no longer need it."
