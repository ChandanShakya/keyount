#!/usr/bin/env bash
# Install Local Word Counter (macOS port): counter + CLI + LaunchAgent.
# Local only, no network. Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")/.."

BIN_DIR="${HOME}/.local/bin"
DATA_DIR="${HOME}/.local/share/local-wordcounter"
AGENT_DIR="${HOME}/Library/LaunchAgents"
AGENT_LABEL="com.chandan.localwordcounter"
PLIST="${AGENT_DIR}/${AGENT_LABEL}.plist"

echo "== Local Word Counter installer (macOS) =="

if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 not found. Install Python 3.10+ (python.org or Homebrew)." >&2
  exit 1
fi
PYTHON3="$(command -v python3)"
echo "python3: $PYTHON3"

mkdir -p "$BIN_DIR" "$DATA_DIR" "$AGENT_DIR"
install -m 0755 macos/counter_mac.py "$BIN_DIR/counter_mac.py"
install -m 0644 src/counter_core.py "$BIN_DIR/counter_core.py"
install -m 0755 ports/wordcount.py "$BIN_DIR/wordcount.py"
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
