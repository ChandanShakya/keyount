#!/usr/bin/env bash
# Install Keyount (macOS port): counter + menu bar + CLI + LaunchAgents.
#
# Binary-first: downloads keyount-macos-arm64.zip from the latest
# GitHub release (standalone binaries — no Python needed) and
# installs the counter and menu-bar companions with their own
# LaunchAgents. If the download fails, falls back to installing
# the Python files (needs Python 3.10+).
# Local only — the counter itself never uses the network. Safe to re-run.
#
# Two ways to run this:
#   1. From a clone:  bash macos/install.sh
#   2. Without cloning:
#        curl -fsSL https://raw.githubusercontent.com/ChandanShakya/keyount/main/macos/install.sh | bash
#      Overrides: KEYOUNT_RELEASE_BASE (release download base URL,
#      e.g. a fork or a local file:// dir for testing),
#      KEYOUNT_RAW_BASE (Python-fallback source base URL).
set -euo pipefail

BIN_DIR="${HOME}/.local/bin"
DATA_DIR="${HOME}/.local/share/keyount"
AGENT_DIR="${HOME}/Library/LaunchAgents"
AGENT_LABEL="com.chandan.keyount"
MENUBAR_LABEL="com.chandan.keyount.menubar"
PLIST="${AGENT_DIR}/${AGENT_LABEL}.plist"
MENUBAR_PLIST="${AGENT_DIR}/${MENUBAR_LABEL}.plist"

echo "== Keyount installer (macOS) =="

# Migration: unload + remove the pre-rebrand LaunchAgent if present.
# Data/config dirs are migrated by counter_core.py on first start.
OLD_PLIST="${AGENT_DIR}/com.chandan.localwordcounter.plist"
if [ -f "$OLD_PLIST" ]; then
  echo "Migrating: removing old com.chandan.localwordcounter agent..."
  launchctl unload "$OLD_PLIST" 2>/dev/null || true
  rm -f "$OLD_PLIST"
fi

mkdir -p "$BIN_DIR" "$DATA_DIR" "$AGENT_DIR"

# Downloader helper (used by both the binary and fallback paths).
if command -v curl >/dev/null 2>&1; then
  DL() { curl -fsSL "$1" -o "$2"; }
elif command -v wget >/dev/null 2>&1; then
  DL() { wget -qO "$2" "$1"; }
else
  echo "ERROR: need curl or wget to download." >&2
  echo "  Install one, or clone the repo and run bash macos/install.sh from it." >&2
  exit 1
fi

write_plist() { # $1=plist path  $2=label  $3=program  $4=keepalive(true/false)  $5=logfile
  cat > "$1" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>$2</string>
    <key>ProgramArguments</key>
    <array>
        <string>$3</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <$4/>
    <key>Nice</key>
    <integer>10</integer>
    <key>StandardOutPath</key>
    <string>$5</string>
    <key>StandardErrorPath</key>
    <string>$5</string>
</dict>
</plist>
EOF
}

permission_note() { # $1 = what to enable in Input Monitoring
  echo
  echo "IMPORTANT — macOS permission (one time):"
  echo "  System Settings -> Privacy & Security -> Input Monitoring"
  echo "  Enable the entry for $1 (add it with '+' if not listed)."
  echo "  Without it, macOS silently withholds key events and counts stay 0."
  echo "  After granting, restart the agent:"
  echo "    launchctl kickstart -k gui/\$(id -u)/${AGENT_LABEL}"
}

# --- Preferred: standalone binaries from the latest GitHub release ---
RELEASE_BASE="${KEYOUNT_RELEASE_BASE:-https://github.com/ChandanShakya/keyount/releases/latest/download}"
ZIP_URL="${RELEASE_BASE}/keyount-macos-arm64.zip"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

BINARY_OK=0
echo "Downloading standalone binaries from: $ZIP_URL"
if DL "$ZIP_URL" "$TMP_DIR/keyount-macos-arm64.zip" 2>/dev/null; then
  if command -v unzip >/dev/null 2>&1; then
    unzip -o -q "$TMP_DIR/keyount-macos-arm64.zip" -d "$TMP_DIR/bin" || true
  elif command -v ditto >/dev/null 2>&1; then
    ditto -x -k "$TMP_DIR/keyount-macos-arm64.zip" "$TMP_DIR/bin" || true
  fi
  if [ -f "$TMP_DIR/bin/keyount" ] && [ -f "$TMP_DIR/bin/keyount-menubar" ] && [ -f "$TMP_DIR/bin/wordcount" ]; then
    install -m 0755 "$TMP_DIR/bin/keyount" "$BIN_DIR/keyount"
    install -m 0755 "$TMP_DIR/bin/keyount-menubar" "$BIN_DIR/keyount-menubar"
    install -m 0755 "$TMP_DIR/bin/wordcount" "$BIN_DIR/wordcount"
    # Drop stale .py files from a previous Python-mode install.
    rm -f "$BIN_DIR/counter_mac.py" "$BIN_DIR/counter_core.py" \
          "$BIN_DIR/wordcount.py" "$BIN_DIR/menubar.py"
    BINARY_OK=1
  fi
fi

if [ "$BINARY_OK" = "1" ]; then
  echo "Installed standalone binaries: $BIN_DIR/keyount, $BIN_DIR/keyount-menubar, $BIN_DIR/wordcount (no Python needed)"

  write_plist "$PLIST" "$AGENT_LABEL" "$BIN_DIR/keyount" "true" "$DATA_DIR/counter.log"
  write_plist "$MENUBAR_PLIST" "$MENUBAR_LABEL" "$BIN_DIR/keyount-menubar" "false" "$DATA_DIR/menubar.log"

  launchctl unload "$PLIST" 2>/dev/null || true
  launchctl load "$PLIST"
  launchctl unload "$MENUBAR_PLIST" 2>/dev/null || true
  launchctl load "$MENUBAR_PLIST"
  echo "LaunchAgents loaded (${AGENT_LABEL} + ${MENUBAR_LABEL})."

  permission_note "the keyount binary (${BIN_DIR}/keyount)"
  echo
  echo "Verify (type a few words first, wait ~2s):"
  echo "  $BIN_DIR/wordcount today"
  echo "Pause before passwords:"
  echo "  $BIN_DIR/wordcount pause"
  echo "Data (totals only): $DATA_DIR"
  exit 0
fi

echo "Binary download failed; falling back to the Python install."

# --- Fallback: Python files (needs Python 3.10+) ---
if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: binary download failed and python3 not found." >&2
  echo "  Check your connection and re-run, or install Python 3.10+" >&2
  echo "  (python.org or Homebrew) and re-run." >&2
  exit 1
fi
PYTHON3="$(command -v python3)"
echo "python3: $PYTHON3"

# Local files if present, else download them.
REPO_DIR="$(cd "$(dirname "$0")/.." 2>/dev/null && pwd || echo ".")"
if [ -f "$REPO_DIR/macos/counter_mac.py" ] && [ -f "$REPO_DIR/src/counter_core.py" ] && [ -f "$REPO_DIR/ports/wordcount.py" ]; then
  install -m 0755 "$REPO_DIR/macos/counter_mac.py" "$BIN_DIR/counter_mac.py"
  install -m 0644 "$REPO_DIR/src/counter_core.py" "$BIN_DIR/counter_core.py"
  install -m 0755 "$REPO_DIR/ports/wordcount.py" "$BIN_DIR/wordcount.py"
  [ -f "$REPO_DIR/macos/menubar.py" ] && install -m 0755 "$REPO_DIR/macos/menubar.py" "$BIN_DIR/menubar.py"
else
  RAW_BASE="${KEYOUNT_RAW_BASE:-https://raw.githubusercontent.com/ChandanShakya/keyount/main}"
  echo "Downloading source files from: $RAW_BASE"
  DL "$RAW_BASE/macos/counter_mac.py" "$BIN_DIR/counter_mac.py"
  DL "$RAW_BASE/src/counter_core.py" "$BIN_DIR/counter_core.py"
  DL "$RAW_BASE/ports/wordcount.py" "$BIN_DIR/wordcount.py"
  DL "$RAW_BASE/macos/menubar.py" "$BIN_DIR/menubar.py"
  for f in counter_mac.py counter_core.py wordcount.py menubar.py; do
    if [ ! -s "$BIN_DIR/$f" ]; then
      echo "ERROR: download failed ($f is missing or empty)." >&2
      exit 1
    fi
  done
  chmod 0755 "$BIN_DIR/counter_mac.py" "$BIN_DIR/wordcount.py" "$BIN_DIR/menubar.py"
  chmod 0644 "$BIN_DIR/counter_core.py"
fi
echo "Installed: $BIN_DIR/counter_mac.py, $BIN_DIR/counter_core.py, $BIN_DIR/wordcount.py, $BIN_DIR/menubar.py"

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

# Menu-bar agent too, but only if rumps is importable — in Python
# mode the menu bar needs it. Never fail the counter install over it.
if "$PYTHON3" -c "import rumps" 2>/dev/null; then
  cat > "$MENUBAR_PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>${MENUBAR_LABEL}</string>
    <key>ProgramArguments</key>
    <array>
        <string>${PYTHON3}</string>
        <string>${BIN_DIR}/menubar.py</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <false/>
    <key>Nice</key>
    <integer>10</integer>
    <key>StandardOutPath</key>
    <string>${DATA_DIR}/menubar.log</string>
    <key>StandardErrorPath</key>
    <string>${DATA_DIR}/menubar.log</string>
</dict>
</plist>
EOF
  launchctl unload "$MENUBAR_PLIST" 2>/dev/null || true
  launchctl load "$MENUBAR_PLIST"
  echo "Menu-bar LaunchAgent loaded (${MENUBAR_LABEL})."
else
  echo "Menu bar not started (needs: pip install rumps, then re-run this installer)."
fi

permission_note "your Python (${PYTHON3})"
echo
echo "Verify (type a few words first, wait ~2s):"
echo "  python3 $BIN_DIR/wordcount.py today"
echo "Pause before passwords:"
echo "  python3 $BIN_DIR/wordcount.py pause"
echo "Data (totals only): $DATA_DIR"
