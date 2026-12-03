#!/usr/bin/env bash
# Tests for the wordcount CLI, using a temporary $HOME.
set -euo pipefail
cd "$(dirname "$0")/.."

TMPHOME="$(mktemp -d)"
trap 'rm -rf "$TMPHOME"' EXIT
mkdir -p "$TMPHOME/.local/share/keyount"
printf '{"date": "%s", "keys": 12345, "words": 2104, "chars": 9800, "backspaces": 300, "mouse_clicks": 812, "active_seconds": 5640, "hourly_words": [0,0,0,0,0,0,0,0,0,2104,0,0,0,0,0,0,0,0,0,0,0,0,0,0], "hourly_keys": [0,0,0,0,0,0,0,0,0,12345,0,0,0,0,0,0,0,0,0,0,0,0,0,0], "best_burst_wpm": 48}\n' "$(date +%F)" \
  > "$TMPHOME/.local/share/keyount/$(date +%F).json"

fail() { echo "FAIL: $1" >&2; exit 1; }
wc_run() { HOME="$TMPHOME" bash src/wordcount "$@"; }

out="$(wc_run today)"
[[ "$out" == *"words=2104"* && "$out" == *"keys=12345"* && "$out" == *"clicks=812"* && "$out" == *"wpm=22"* && "$out" == *"best_burst_wpm=48"* ]] || fail "today: $out"

out="$(wc_run json)"
[[ "$out" == *'"words": 2104'* ]] || fail "json: $out"

out="$(wc_run panel)"
[[ "$out" == *"2,104 words"* ]] || fail "panel: $out"

out="$(wc_run genmon)"
[[ "$out" == *"<txt>⌨ 2104</txt>"* && "$out" == *"<tool>"* && "$out" == *"812 clicks"* && "$out" == *"pause</txt-click>"* ]] || fail "genmon: $out"

wc_run pause >/dev/null
out="$(wc_run genmon)"
[[ "$out" == *"(paused)"* && "$out" == *"resume</txt-click>"* ]] || fail "genmon paused: $out"

wc_run resume >/dev/null
out="$(wc_run today)"
[[ "$out" != *"PAUSED"* ]] || fail "resume: $out"

# Goal: set, show in today/panel, then clear
wc_run goal 3000 >/dev/null
out="$(wc_run today)"
[[ "$out" == *"goal=3000 (70%)"* ]] || fail "goal today: $out"
out="$(wc_run panel)"
[[ "$out" == *"(70%)"* ]] || fail "goal panel: $out"
out="$(wc_run goal)"
[[ "$out" == *"daily_goal_words=3000"* ]] || fail "goal show: $out"
wc_run goal 0 >/dev/null

# History / export / info / report / heatmap
out="$(wc_run month)"
[[ "$out" == *"TOTAL last 30 days: words=2104"* ]] || fail "month: $out"
out="$(wc_run all)"
[[ "$out" == *"ALL TIME"* && "$out" == *"words=2104"* ]] || fail "all: $out"
out="$(wc_run info)"
[[ "$out" == *"days_tracked=1"* && "$out" == *"streak_days=1"* && "$out" == *"best_words=2104"* ]] || fail "info: $out"
out="$(wc_run export csv)"
[[ "$out" == *"date,words,keys,chars,backspaces,mouse_clicks,active_seconds,best_burst_wpm"* && "$out" == *"2104,12345,9800,300,812,5640,48"* ]] || fail "export csv: $out"
out="$(wc_run export json)"
[[ "$out" == *'"words": 2104'* ]] || fail "export json: $out"
out="$(wc_run heatmap)"
[[ "$out" == *"Heatmap is off"* ]] || fail "heatmap off: $out"
out="$(wc_run report)"
[[ -f "$TMPHOME/.local/share/keyount/report.html" ]] || fail "report file missing: $out"
grep -q '"words":2104' "$TMPHOME/.local/share/keyount/report.html" || fail "report content (embedded data)"
grep -q 'data-range="custom"' "$TMPHOME/.local/share/keyount/report.html" || fail "report content (range selector)"

# Corrupted day file must not crash any mode
BADHOME="$(mktemp -d)"
mkdir -p "$BADHOME/.local/share/keyount"
printf 'not json {{{\n' > "$BADHOME/.local/share/keyount/$(date +%F).json"
for mode in today panel genmon json week month info heatmap; do
  HOME="$BADHOME" bash src/wordcount "$mode" >/dev/null || fail "corrupted $mode exited non-zero"
done
HOME="$BADHOME" bash src/wordcount export csv >/dev/null || fail "corrupted export exited non-zero"
HOME="$BADHOME" bash src/wordcount report >/dev/null || fail "corrupted report exited non-zero"
rm -rf "$BADHOME"

# genmon output must be well-formed XML when wrapped in a root element
wc_run genmon > "$TMPHOME/genmon.xml"
python3 - "$TMPHOME/genmon.xml" <<'PY'
import sys, xml.etree.ElementTree as ET
ET.fromstring("<root>" + open(sys.argv[1]).read() + "</root>")
PY

# Empty day must still succeed (regression: [[ ]] && echo under set -e)
EMPTYHOME="$(mktemp -d)"
HOME="$EMPTYHOME" bash src/wordcount today >/dev/null || fail "empty today exited non-zero"
HOME="$EMPTYHOME" bash src/wordcount panel >/dev/null || fail "empty panel exited non-zero"
HOME="$EMPTYHOME" bash src/wordcount genmon >/dev/null || fail "empty genmon exited non-zero"
HOME="$EMPTYHOME" bash src/wordcount info >/dev/null || fail "empty info exited non-zero"
HOME="$EMPTYHOME" bash src/wordcount export csv >/dev/null || fail "empty export exited non-zero"
rm -rf "$EMPTYHOME"

echo "test_wordcount.sh: all OK"
