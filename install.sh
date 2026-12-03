#!/usr/bin/env bash
# Install Keyount: core + CLI + systemd user service + widget.
# Local only — the counter itself never uses the network. Safe to re-run
# (idempotent).
#
# Two ways to run this:
#   1. From a clone:  bash install.sh
#   2. Without cloning (downloads the source tarball to a temp dir):
#        curl -fsSL https://raw.githubusercontent.com/ChandanShakya/keyount/main/install.sh | bash
#      Set KEYOUNT_TARBALL_URL to override the download URL (e.g. a fork,
#      or a local file:// tarball for testing).
#
# If python3 is missing, the installer falls back to the standalone
# binary from the latest GitHub release (override its base URL with
# KEYOUNT_RELEASE_BASE). With python3 present (the normal case on
# every distro) nothing changes.
set -euo pipefail

# $USER is unset in some minimal environments; don't die on it under set -u.
USER="${USER:-$(id -un)}"

# --- Bootstrap: if the repo files aren't next to this script, fetch them ---
SCRIPT_DIR="$(cd "$(dirname "$0")" 2>/dev/null && pwd || echo ".")"
if [ ! -f "$SCRIPT_DIR/src/keyount.py" ]; then
  TARBALL_URL="${KEYOUNT_TARBALL_URL:-https://github.com/ChandanShakya/keyount/archive/refs/heads/main.tar.gz}"
  TMP_DIR="$(mktemp -d)"
  trap 'rm -rf "$TMP_DIR"' EXIT
  echo "== Keyount installer =="
  echo "Downloading source from: $TARBALL_URL"
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL "$TARBALL_URL" -o "$TMP_DIR/src.tar.gz"
  elif command -v wget >/dev/null 2>&1; then
    wget -qO "$TMP_DIR/src.tar.gz" "$TARBALL_URL"
  else
    echo "ERROR: need curl or wget to download the source." >&2
    echo "  Install one, or clone the repo and run bash install.sh from it." >&2
    exit 1
  fi
  tar -xzf "$TMP_DIR/src.tar.gz" -C "$TMP_DIR"
  # The tarball contains a single top-level dir (keyount-main/)
  SRC_DIR="$(find "$TMP_DIR" -mindepth 1 -maxdepth 1 -type d | head -n 1)"
  if [ -z "$SRC_DIR" ] || [ ! -f "$SRC_DIR/src/keyount.py" ]; then
    echo "ERROR: download/extract failed (src/keyount.py not found)." >&2
    exit 1
  fi
  cd "$SRC_DIR"
else
  cd "$SCRIPT_DIR"
fi

BIN_DIR="${HOME}/.local/bin"
DATA_DIR="${HOME}/.local/share/keyount"
UNIT_DIR="${HOME}/.config/systemd/user"

echo "== Keyount installer =="

# 0. Migration: remove the pre-rebrand service (local-wordcounter)
# if present, so only the new keyount.service runs. Data/config dirs
# are migrated by counter_core.py on first start.
OLD_UNIT="$UNIT_DIR/local-wordcounter.service"
if [ -f "$OLD_UNIT" ]; then
  echo "Migrating: removing old local-wordcounter.service..."
  systemctl --user disable --now local-wordcounter.service 2>/dev/null || true
  rm -f "$OLD_UNIT"
  rm -rf "$UNIT_DIR/local-wordcounter.service.d"
  rm -f "$BIN_DIR/local-wordcounter.py"
  systemctl --user daemon-reload 2>/dev/null || true
fi

# 1. Check libinput (we do not install packages for you)
if ! command -v libinput >/dev/null 2>&1; then
  echo "ERROR: 'libinput' not found." >&2
  echo "  CachyOS/Arch:  sudo pacman -S libinput-tools" >&2
  echo "  Debian:        sudo apt install libinput-tools" >&2
  exit 1
fi
echo "libinput: $(libinput --version 2>/dev/null || echo found)"

USE_BINARY=0
if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 not found — will use the standalone binary instead."
  USE_BINARY=1
fi
if [ "$USE_BINARY" = "1" ]; then
  COUNTER_CMD="$BIN_DIR/keyount"
else
  COUNTER_CMD="/usr/bin/python3 $BIN_DIR/keyount.py"
fi

# 2. input group (warn only — changing groups needs sudo + re-login)
# NOTE: `id -nG "$USER"` reads the account database, `id -nG` reads this
# session's actual credentials. A user added to the group after login is
# in the database but the running session (and systemd user services)
# won't have the group until re-login — check the session, not just the db.
DROPIN_DIR="$UNIT_DIR/keyount.service.d"
DROPIN_FILE="$DROPIN_DIR/sg-input.conf"
NEED_RESTART=0
if id -nG | grep -qw input; then
  echo "input group: OK"
  # Session has the group natively now; drop the sg workaround if present.
  if [ -f "$DROPIN_FILE" ]; then
    rm -f "$DROPIN_FILE"
    echo "Removed stale sg drop-in (session has 'input' natively now)."
    NEED_RESTART=1
  fi
elif id -nG "$USER" | grep -qw input; then
  echo "WARNING: you are in the 'input' group, but this login session"
  echo "  doesn't have it yet (added after login?)."
  # No-restart fallback: run the service via `sg input`, which applies
  # the group immediately without a re-login. Remove after next login
  # with: systemctl --user revert keyount
  # Note: some distros (e.g. CachyOS util-linux) ship `newgrp` but not
  # the `sg` symlink. Same binary, behaviour picked by argv[0] — so a
  # symlink named `sg` in ~/.local/bin works as sg.
  SG_BIN=""
  if command -v sg >/dev/null 2>&1; then
    SG_BIN="$(command -v sg)"
  elif [ -x /usr/bin/newgrp ]; then
    mkdir -p "$BIN_DIR"
    ln -sf /usr/bin/newgrp "$BIN_DIR/sg"
    SG_BIN="$BIN_DIR/sg"
    echo "  (no sg binary; using newgrp via symlink $SG_BIN)"
  fi
  if [ -n "$SG_BIN" ]; then
    mkdir -p "$DROPIN_DIR"
    cat > "$DROPIN_FILE" <<EOF
[Service]
ExecStart=
ExecStart=$SG_BIN input -c "$COUNTER_CMD"
EOF
    echo "  Wrote sg drop-in so counting works NOW without re-login:"
    echo "    $DROPIN_FILE"
    echo "  After your next login you can remove it:"
    echo "    systemctl --user revert keyount"
    NEED_RESTART=1
  else
    echo "  The service will get 'Permission denied' on /dev/input/event*"
    echo "  until you log out and log back in. Then:"
    echo "    systemctl --user restart keyount"
  fi
else
  echo "WARNING: you are not in the 'input' group yet."
  echo "  Run:  sudo usermod -aG input \"$USER\""
  echo "  Then log out and log back in, and re-run this installer"
  echo "  (or just restart the service: systemctl --user restart keyount)."
fi

# 3. Install core + CLI + service
mkdir -p "$BIN_DIR" "$DATA_DIR" "$UNIT_DIR"
if [ "$USE_BINARY" = "1" ]; then
  # Standalone binary from the latest GitHub release (no python3).
  RELEASE_BASE="${KEYOUNT_RELEASE_BASE:-https://github.com/ChandanShakya/keyount/releases/latest/download}"
  BTMP="$(mktemp -d)"
  echo "Downloading standalone binary from: $RELEASE_BASE/keyount-linux-x64.tar.gz"
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL "$RELEASE_BASE/keyount-linux-x64.tar.gz" -o "$BTMP/keyount.tar.gz" || {
      echo "ERROR: binary download failed. Install python3 and re-run," >&2
      echo "  or check your connection." >&2
      rm -rf "$BTMP"; exit 1; }
  elif command -v wget >/dev/null 2>&1; then
    wget -qO "$BTMP/keyount.tar.gz" "$RELEASE_BASE/keyount-linux-x64.tar.gz" || {
      echo "ERROR: binary download failed. Install python3 and re-run," >&2
      echo "  or check your connection." >&2
      rm -rf "$BTMP"; exit 1; }
  else
    echo "ERROR: need curl or wget for the binary download." >&2
    rm -rf "$BTMP"; exit 1
  fi
  tar -xzf "$BTMP/keyount.tar.gz" -C "$BTMP"
  if [ ! -f "$BTMP/keyount" ]; then
    echo "ERROR: binary archive did not contain 'keyount'." >&2
    rm -rf "$BTMP"; exit 1
  fi
  install -m 0755 "$BTMP/keyount" "$BIN_DIR/keyount"
  rm -rf "$BTMP"
  install -m 0755 src/wordcount "$BIN_DIR/wordcount"
  sed "s|^ExecStart=.*|ExecStart=$BIN_DIR/keyount|" systemd/keyount.service > "$UNIT_DIR/keyount.service"
  echo "Installed: $BIN_DIR/keyount (standalone binary), $BIN_DIR/wordcount"
  echo "Note: without python3, wordcount's heavy modes (month/year/all/"
  echo "  info/export/report/goal/heatmap/history-json) won't run;"
  echo "  today/panel/genmon/json/pause/resume/toggle still work."
else
  install -m 0755 src/keyount.py "$BIN_DIR/keyount.py"
  install -m 0644 src/counter_core.py "$BIN_DIR/counter_core.py"
  install -m 0755 src/wordcount "$BIN_DIR/wordcount"
  install -m 0644 systemd/keyount.service "$UNIT_DIR/keyount.service"
  echo "Installed: $BIN_DIR/keyount.py, $BIN_DIR/counter_core.py, $BIN_DIR/wordcount"
fi

# 4. Enable the user service
systemctl --user daemon-reload
systemctl --user enable --now keyount.service
# Always restart: picks up new code/drop-in changes on re-install
# (enable --now alone would leave an already-running old process).
systemctl --user restart keyount.service
echo "Service: enabled and started (keyount.service)"

# 5. Widget for the current desktop (auto-detects KDE/XFCE/GNOME/
# Cinnamon/tiling/MATE/LXQt). A widget failure must not fail the
# core install — warn and continue.
echo
if ! bash ./scripts/install-widgets.sh; then
  echo "WARNING: widget setup did not complete. The counter itself is"
  echo "  installed and running; re-run scripts/install-widgets.sh from"
  echo "  a clone later, or see the README's widget table."
fi

echo
echo "Done. Try:"
echo "  wordcount today"
echo "  wordcount week"
echo "  wordcount pause    # before passwords"
echo "Data (totals only): $DATA_DIR"
