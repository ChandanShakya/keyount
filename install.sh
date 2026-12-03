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
# NOTE: `id -nG "$USER"` reads the account database, `id -nG` reads this
# session's actual credentials. A user added to the group after login is
# in the database but the running session (and systemd user services)
# won't have the group until re-login — check the session, not just the db.
DROPIN_DIR="$UNIT_DIR/local-wordcounter.service.d"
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
  # with: systemctl --user revert local-wordcounter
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
ExecStart=$SG_BIN input -c "/usr/bin/python3 $BIN_DIR/local-wordcounter.py"
EOF
    echo "  Wrote sg drop-in so counting works NOW without re-login:"
    echo "    $DROPIN_FILE"
    echo "  After your next login you can remove it:"
    echo "    systemctl --user revert local-wordcounter"
    NEED_RESTART=1
  else
    echo "  The service will get 'Permission denied' on /dev/input/event*"
    echo "  until you log out and log back in. Then:"
    echo "    systemctl --user restart local-wordcounter"
  fi
else
  echo "WARNING: you are not in the 'input' group yet."
  echo "  Run:  sudo usermod -aG input \"$USER\""
  echo "  Then log out and log back in, and re-run this installer"
  echo "  (or just restart the service: systemctl --user restart local-wordcounter)."
fi

# 3. Install core + CLI + service
mkdir -p "$BIN_DIR" "$DATA_DIR" "$UNIT_DIR"
install -m 0755 src/local-wordcounter.py "$BIN_DIR/local-wordcounter.py"
install -m 0644 src/counter_core.py "$BIN_DIR/counter_core.py"
install -m 0755 src/wordcount "$BIN_DIR/wordcount"
install -m 0644 systemd/local-wordcounter.service "$UNIT_DIR/local-wordcounter.service"
echo "Installed: $BIN_DIR/local-wordcounter.py, $BIN_DIR/counter_core.py, $BIN_DIR/wordcount"

# 4. Enable the user service
systemctl --user daemon-reload
systemctl --user enable --now local-wordcounter.service
# Always restart: picks up new code/drop-in changes on re-install
# (enable --now alone would leave an already-running old process).
systemctl --user restart local-wordcounter.service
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
