# Contributing

Thanks for your interest in Local Word Counter.

## Hard rules (privacy first)

This project reads keyboard events in order to count them. That makes
two rules non-negotiable for any contribution:

1. **Never log, store, or transmit the key sequence or typed text.**
   Counters only. The one exception is the opt-in heatmap, which
   stores per-key press *counts* (never order/sequence/timing) and
   must stay off by default. Anything that needs to know *which*
   key was pressed beyond "word char / boundary / backspace /
   other" — or that reconstructs words — does not belong here.
2. **No network code.** No uploads, no telemetry, no update checks,
   no analytics. Local files only.

Pull requests that break either rule will be declined, however useful
the feature.

## Development setup

No dependencies beyond Python 3 (standard library), bash, and —
for live testing — `libinput` plus membership in the `input` group.

```bash
git clone https://github.com/ChandanShakya/local-wordcounter.git
cd local-wordcounter
make test
make lint
```

## Running the tests

```bash
make test
# or directly:
python3 -m unittest discover -s tests -v
bash tests/test_wordcount.sh
```

Tests do not need a keyboard or a running desktop: they feed sample
`libinput` lines into `local-wordcounter.py --selftest` and run
`wordcount` against a temporary `$HOME`.

## Live testing

```bash
bash install.sh
wordcount today
journalctl --user -u local-wordcounter -f
```

Please test on the desktop(s) your change touches (KDE Plasma 6
and/or XFCE) and say which in your pull request.

## Code style

- Python: standard library only, `python3 -m py_compile` must pass,
  keep functions small and commented where intent is not obvious
- Bash: `set -euo pipefail`, quote variables, `bash -n` must pass
- QML: Plasma 6 APIs (`org.kde.plasma.plasma5support` for the
  executable DataSource, `Kirigami.Icon`), 30s poll intervals —
  do not add fast polling loops
- Keep resource use low: event-driven, throttled writes, no busy loops

## Submitting changes

1. Fork the repo and create a branch: `git checkout -b fix/short-description`
2. Make your change, add/adjust tests, run `make test && make lint`
3. Update `CHANGELOG.md` under an "Unreleased" heading
4. Open a pull request describing what changed, why, and how you tested it

## Reporting bugs

Use the bug report template. Please include your distro, desktop
(KDE/XFCE, Wayland/X11), `libinput --version`, and
`journalctl --user -u local-wordcounter -n 50` output if the service
is involved. **Never paste actual typed text or passwords.**
