#!/usr/bin/env bash
# i3blocks block for Local Word Counter: click toggles pause/resume,
# otherwise prints today's panel text.
if [[ -n "${BLOCK_BUTTON:-}" ]]; then
  "$HOME/.local/bin/wordcount" toggle >/dev/null 2>&1
fi
exec "$HOME/.local/bin/wordcount" panel
