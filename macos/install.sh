#!/usr/bin/env bash
# Install Keyount (macOS port): counter + CLI + LaunchAgent.
# Local only — the counter itself never uses the network. Safe to re-run.
#
# Two ways to run this:
#   1. From a clone:  bash macos/install.sh
#   2. Without cloning (downloads the three Python files):
#        curl -fsSL https://raw.githubusercontent.com/ChandanShakya/keyount/main/macos/install.sh | bash
#      Set KEYOUNT_RAW_BASE to override the download base URL (e.g. a fork,
#      or a local file:// directory for testing).
set -euo pipefail

BIN_DIR="${HOME}/.local/bin"
DATA_DIR="${HOME}/.local/share/keyount"
AGENT_DIR="${HOME}/Library/LaunchAgents"
AGENT_LABEL="com.chandan.keyount"
PLIST="${AGENT_DIR}/${AGENT_LABEL}.plist"

echo "== Keyount installer (macOS) =="

# Migration: unload + remove the pre-rebrand LaunchAgent if present.
# Data/config dirs are migrated by counter_core.py on first start.
OLD_PLIST="${AGENT_DIR}/com.chandan.localwordcounter.plist"
if [ -f "$OLD_PLIST" ]; then
  echo "Migrating: removing old com.chandan.localwordcounter agent..."
  launchctl unload "$OLD_PLIST" 2>/dev/null || true
  rm -f "$OLD_PLIST"
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 not found. Install Python 3.10+ (python.org or Homebrew)." >&2
  exit 1
fi
PYTHON3="$(command -v python3)"
echo "python3: $PYTHON3"

# --- Bootstrap: local files if present, else download them ---
REPO_DIR="$(cd "$(dirname "$0")/.." 2>/dev/null && pwd || echo ".")"
mkdir -p "$BIN_DIR" "$DATA_DIR" "$AGENT_DIR"
if [ -f "$REPO_DIR/macos/counter_mac.py" ] && [ -f "$REPO_DIR/src/counter_core.py" ] && [ -f "$REPO_DIR/ports/wordcount.py" ]; then
  install -m 0755 "$REPO_DIR/macos/counter_mac.py" "$BIN_DIR/counter_mac.py"
  install -m 0644 "$REPO_DIR/src/counter_core.py" "$BIN_DIR/counter_core.py"
  install -m 0755 "$REPO_DIR/ports/wordcount.py" "$BIN_DIR/wordcount.py"
else
  RAW_BASE="${KEYOUNT_RAW_BASE:-https://raw.githubusercontent.com/ChandanShakya/keyount/main}"
  echo "Downloading source files from: $RAW_BASE"
  if command -v curl >/dev/null 2>&1; then
    DL() { curl -fsSL "$1" -o "$2"; }
  elif command -v wget >/dev/null 2>&1; then
    DL() { wget -qO "$2" "$1"; }
  else
    echo "ERROR: need curl or wget to download the source." >&2
    echo "  Install one, or clone the repo and run bash macos/install.sh from it." >&2
    exit 1
  fi
  DL "$RAW_BASE/macos/counter_mac.py" "$BIN_DIR/counter_mac.py"
  DL "$RAW_BASE/src/counter_core.py" "$BIN_DIR/counter_core.py"
  DL "$RAW_BASE/ports/wordcount.py" "$BIN_DIR/wordcount.py"
  for f in counter_mac.py counter_core.py wordcount.py; do
    if [ ! -s "$BIN_DIR/$f" ]; then
      echo "ERROR: download failed ($f is missing or empty)." >&2
      exit 1
    fi
  done
  chmod 0755 "$BIN_DIR/counter_mac.py" "$BIN_DIR/wordcount.py"
  chmod 0644 "$BIN_DIR/counter_core.py"
fi
echo "Installed: $BIN_DIR/counter_mac.py, $BIN_DIR/counter_core.py, $BIN_DIR/wordcount.py"

cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>${AGENT_LABEL}</string>
    <key>ProgramArguments</key>
    <array>
        <string>${PYTHON3}</string>
        <string>${BIN_DIR}/counter_mac.py</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>Nice</key>
    <integer>10</integer>
    <key>StandardOutPath</key>
    <string>${DATA_DIR}/counter.log</string>
    <key>StandardErrorPath</key>
    <string>${DATA_DIR}/counter.log</string>
</dict>
</plist>
EOF

launchctl unload "$PLIST" 2>/dev/null || true
launchctl load "$PLIST"
echo "LaunchAgent loaded (${AGENT_LABEL})."

echo
echo "IMPORTANT — macOS permission (one time):"
echo "  System Settings -> Privacy & Security -> Input Monitoring"
echo "  Enable the entry for your Python (or add ${PYTHON3} with '+')."
echo "  Without it, macOS silently withholds key events and counts stay 0."
echo "  After granting, restart the agent:"
echo "    launchctl kickstart -k gui/\$(id -u)/${AGENT_LABEL}"
echo
echo "Verify (type a few words first, wait ~2s):"
echo "  python3 $BIN_DIR/wordcount.py today"
echo "Pause before passwords:"
echo "  python3 $BIN_DIR/wordcount.py pause"
echo "Data (totals only): $DATA_DIR"
