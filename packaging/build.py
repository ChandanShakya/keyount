#!/usr/bin/env python3
"""
Build standalone Keyount binaries with PyInstaller (no Python
install needed by end users).

Run this ON each target OS (PyInstaller does not cross-compile):

    python3 -m venv .venv
    .venv/bin/pip install -r packaging/requirements-build.txt   # Windows: .venv\\Scripts\\pip
    .venv/bin/python packaging/build.py                          # Windows: .venv\\Scripts\\python

Outputs land in packaging/dist/<platform>/:

    Windows:  keyount.exe (counter, no console)
              keyount-tray.exe (tray companion, no console)
              wordcount.exe (CLI, console)
    macOS:    keyount (counter, no console)
              keyount-menubar (menu-bar companion, no console)
              wordcount (CLI, console)
    Linux:    keyount (counter; the bash `wordcount` CLI is
              unchanged and needs no build)

The release workflow (.github/workflows/release-binaries.yml,
committed by the maintainer) runs this on windows-latest /
macos-latest / ubuntu-latest for every `v*` tag and attaches
keyount-windows-x64.zip / keyount-macos-arm64.zip /
keyount-linux-x64.tar.gz to the GitHub release.

Note: unsigned PyInstaller executables are a common antivirus
false-positive trigger (especially combined with low-level
keyboard hooks). See packaging/README.md.
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_BASE = ROOT / "packaging" / "dist"
WORK_BASE = ROOT / "packaging" / "build"

# (output name, entry script, console?, extra --paths dirs)
TARGETS = {
    "win32": [
        ("keyount", "windows/counter_win.py", False, ["src"]),
        ("keyount-tray", "windows/tray.py", False, []),
        ("wordcount", "ports/wordcount.py", True, []),
    ],
    "darwin": [
        ("keyount", "macos/counter_mac.py", False, ["src"]),
        ("keyount-menubar", "macos/menubar.py", False, []),
        ("wordcount", "ports/wordcount.py", True, []),
    ],
    "linux": [
        ("keyount", "src/keyount.py", True, ["src"]),
    ],
}

PLATFORM_DIR = {"win32": "windows", "darwin": "macos", "linux": "linux"}


def fail(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    return 1


def main():
    platform = sys.platform
    if platform not in TARGETS:
        return fail(f"unsupported platform: {platform} "
                    "(expected win32, darwin, or linux)")

    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        return fail("PyInstaller is not installed. Run:\n"
                    "  pip install -r packaging/requirements-build.txt")

    # Tray/menu-bar deps are only needed on their own platforms;
    # requirements-build.txt carries the markers, but fail with a
    # clear message instead of a cryptic PyInstaller error.
    if platform == "win32":
        for mod in ("pystray", "PIL"):
            try:
                __import__(mod)
            except ImportError:
                return fail(f"{mod} is not installed (needed for keyount-tray). Run:\n"
                            "  pip install -r packaging/requirements-build.txt")
    if platform == "darwin":
        try:
            import rumps  # noqa: F401
        except ImportError:
            return fail("rumps is not installed (needed for keyount-menubar). Run:\n"
                        "  pip install -r packaging/requirements-build.txt")

    out_dir = OUT_BASE / PLATFORM_DIR[platform]
    work_dir = WORK_BASE / PLATFORM_DIR[platform]
    out_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    for name, script, console, paths in TARGETS[platform]:
        script_path = ROOT / script
        if not script_path.is_file():
            return fail(f"entry script not found: {script_path}")
        cmd = [
            sys.executable, "-m", "PyInstaller",
            "--onefile",
            "--name", name,
            "--distpath", str(out_dir),
            "--workpath", str(work_dir),
            "--specpath", str(work_dir),
            "--noconfirm",
            "--clean",
        ]
        if not console:
            cmd.append("--noconsole")
        for p in paths:
            cmd += ["--paths", str(ROOT / p)]
        cmd.append(str(script_path))
        print(f"== building {name} from {script} ==")
        result = subprocess.run(cmd)
        if result.returncode != 0:
            return fail(f"PyInstaller failed for {name} (exit {result.returncode})")

    built = sorted(p.name for p in out_dir.iterdir() if p.is_file())
    print(f"\nDone. Binaries in {out_dir}:")
    for b in built:
        print(f"  {b}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
