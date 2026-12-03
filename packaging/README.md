# Packaging — standalone binaries

Keyount's counters are plain Python (standard library only), but
end users should not need to install Python. This directory builds
**standalone binaries** with [PyInstaller](https://pyinstaller.org)
that bundle the interpreter: download, run, done.

## What gets built

| Platform | Binaries | Release asset |
| --- | --- | --- |
| Windows | `keyount.exe` (counter), `keyount-tray.exe` (tray), `wordcount.exe` (CLI) | `keyount-windows-x64.zip` |
| macOS (Apple Silicon) | `keyount`, `keyount-menubar`, `wordcount` | `keyount-macos-arm64.zip` |
| Linux (x86_64) | `keyount` (counter; the bash `wordcount` CLI is unchanged) | `keyount-linux-x64.tar.gz` |

The Windows/macOS installers download these assets from the
latest GitHub release and install the tray/menu-bar companion
alongside the counter by default. If the download fails (offline,
no release yet), they fall back to installing the `.py` files,
which need Python 3.10+.

## Build locally

PyInstaller does not cross-compile — run this **on each target OS**:

```bash
python3 -m venv .venv
.venv/bin/pip install -r packaging/requirements-build.txt   # Windows: .venv\Scripts\pip
.venv/bin/python packaging/build.py                          # Windows: .venv\Scripts\python
```

Outputs land in `packaging/dist/<platform>/`. Requirements:
Python 3.10+; on Windows also `pystray` + `Pillow` (tray), on
macOS also `rumps` (menu bar) — `requirements-build.txt` carries
the platform markers.

Quick check of a Linux build:

```bash
printf 'event5  KEYBOARD_KEY    +1.0s  KEY_H (35) pressed\n' \
  | packaging/dist/linux/keyount --selftest
```

## Release automation

`.github/workflows/release-binaries.yml` (committed by the
maintainer — a prepared copy lives at
`packaging/release-binaries.yml`) builds all three platforms on
`windows-latest` / `macos-latest` / `ubuntu-latest` for every
`v*` tag and attaches the archives above to the GitHub release.

Note: `macos-latest` runners are Apple Silicon, so the macOS asset
is arm64. Intel Mac users can use the Python install path
(`macos/install.sh` falls back to it automatically when the
binary download fails, or run it from a clone).

## Antivirus false positives (Windows)

Unsigned PyInstaller executables are a well-known false-positive
trigger, and a process installing low-level keyboard hooks
(`WH_KEYBOARD_LL`) looks suspicious to heuristic scanners even
though Keyount only counts and stores no text. If your AV flags
`keyount.exe`:

1. Verify the download came from the official release page.
2. Audit the source — the counter is short, standard-library
   only, and contains no network code (`windows/counter_win.py`,
   `src/counter_core.py`).
3. Whitelist the install folder (`%LOCALAPPDATA%\keyount`), or
   use the Python install path instead (clone + `install.ps1`
   falls back to `.py` files when the binary download is blocked).

The binaries are not code-signed; signing certificates cost
money this free project does not spend. Building from source
(above) is always an option.
