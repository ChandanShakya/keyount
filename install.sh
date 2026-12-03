#!/usr/bin/env bash
# Install Local Word Counter: core + CLI + systemd user service + widget.
# Local only, no network. Safe to re-run (idempotent).
set -euo pipefail
cd "$(dirname "$0")"

BIN_DIR="${HOME}/.local/bin"
DATA_DIR="${HOME}/.local/share/local-wordcounter"
UNIT_DIR="${HOME}/.config/systemd/user"

echo "== Local Word Counter installer =="

# 1. Check libinput (we do not install packages for you)
if ! command -v libinput >/dev/null 2>&1; then
  echo "ERROR: 'libinput' not found." >&2
  echo "  CachyOS/Arch:  sudo pacman -S libinput-tools" >&2
  echo "  Debian:        sudo apt install libinput-tools" >&2
  exit 1
fi
echo "libinput: $(libinput --version 2>/dev/null || echo found)"

if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 not found." >&2
  exit 1
fi

# 2. input group (warn only — changing groups needs sudo + re-login)
if id -nG "$USER" | grep -qw input; then
  echo "input group: OK"
else
  echo "WARNING: you are not in the 'input' group yet."
  echo "  Run:  sudo usermod -aG input \"$USER\""
  echo "  Then log out and log back in, and re-run this installer"
  echo "  (or just restart the service: systemctl --user restart local-wordcounter)."
fi

# 3. Install core + CLI + service
mkdir -p "$BIN_DIR" "$DATA_DIR" "$UNIT_DIR"
install -m 0755 src/local-wordcounter.py "$BIN_DIR/local-wordcounter.py"
install -m 0755 src/wordcount "$BIN_DIR/wordcount"
install -m 0644 systemd/local-wordcounter.service "$UNIT_DIR/local-wordcounter.service"
echo "Installed: $BIN_DIR/local-wordcounter.py, $BIN_DIR/wordcount"

# 4. Enable the user service
systemctl --user daemon-reload
systemctl --user enable --now local-wordcounter.service
echo "Service: enabled and started (local-wordcounter.service)"

# 5. Widget for the current desktop
echo
bash ./scripts/install-widgets.sh || true

echo
echo "Done. Try:"
echo "  wordcount today"
echo "  wordcount week"
echo "  wordcount pause    # before passwords"
echo "Data (totals only): $DATA_DIR"
