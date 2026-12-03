#!/usr/bin/env bash
# Remove Keyount (macOS port). By default keeps your
# daily totals; pass --purge to delete them too.
# Cleans up both the current (keyount) and pre-rebrand
# (local-wordcounter) identifiers. Safe to re-run.
# Self-contained (only touches installed paths), so it also works
# without a clone:
#   curl -fsSL https://raw.githubusercontent.com/ChandanShakya/keyount/main/macos/uninstall.sh | bash
#   (with --purge: ... | bash -s -- --purge)
set -euo pipefail

BIN_DIR="${HOME}/.local/bin"
DATA_DIR="${HOME}/.local/share/keyount"
OLD_DATA_DIR="${HOME}/.local/share/local-wordcounter"
AGENT_DIR="${HOME}/Library/LaunchAgents"

for label in com.chandan.keyount com.chandan.keyount.menubar com.chandan.localwordcounter; do
  plist="${AGENT_DIR}/${label}.plist"
  launchctl unload "$plist" 2>/dev/null || true
  rm -f "$plist"
done
# Standalone binaries + Python-mode files
rm -f "$BIN_DIR/keyount" "$BIN_DIR/keyount-menubar" "$BIN_DIR/wordcount" \
      "$BIN_DIR/counter_mac.py" "$BIN_DIR/counter_core.py" \
      "$BIN_DIR/wordcount.py" "$BIN_DIR/menubar.py"

if [[ "${1:-}" == "--purge" ]]; then
  rm -rf "$DATA_DIR" "$OLD_DATA_DIR"
  echo "Removed, including data in $DATA_DIR"
else
  echo "Removed. Your totals are kept in $DATA_DIR (use --purge to delete them)."
fi
echo "Optional: remove the keyount/Python entry under System Settings ->"
echo "Privacy & Security -> Input Monitoring if you no longer need it."
