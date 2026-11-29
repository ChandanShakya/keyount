"""End-to-end tests: run the live counter against a fake `libinput`
shim on PATH, with a temporary $HOME. No real keyboard, libinput,
desktop, or systemd needed — this exercises main(), config loading,
pause handling, day-file loading/saving, and file permissions.
"""
import json
import os
import signal
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "src" / "local-wordcounter.py"


def press(key, code=30, t=0.0):
    return f"event5  KEYBOARD_KEY  +{t:.3f}s  {key} ({code}) pressed"


def click(t=0.0):
    return f"event10  POINTER_BUTTON  +{t:.3f}s  BTN_LEFT (272) pressed, seat count: 1"


class LiveRun:
    """Context: tmp HOME + fake libinput that prints $FAKE_LINES then exits."""

    def __init__(self, lines, config=None, paused=False, preexisting=None, sleep=False):
        self.lines = lines
        self.config = config
        self.paused = paused
        self.preexisting = preexisting
        self.sleep = sleep

    def __enter__(self):
        self.td = tempfile.TemporaryDirectory()
        self.home = Path(self.td.name)
        self.data_dir = self.home / ".local/share/local-wordcounter"
        self.data_dir.mkdir(parents=True)
        bindir = self.home / "bin"
        bindir.mkdir()
        lines_file = self.home / "lines.txt"
        lines_file.write_text("\n".join(self.lines) + "\n")
        shim = bindir / "libinput"
        if self.sleep:
            shim.write_text("#!/usr/bin/env python3\nimport time\ntime.sleep(5)\n")
        else:
            shim.write_text(
                "#!/usr/bin/env python3\nimport os, sys\n"
                "sys.stdout.write(open(os.environ['FAKE_LINES']).read())\n"
                "sys.stdout.flush()\n"
            )
        shim.chmod(0o755)
        if self.config is not None:
            cfg_dir = self.home / ".config/local-wordcounter"
            cfg_dir.mkdir(parents=True)
            (cfg_dir / "config.json").write_text(json.dumps(self.config))
        if self.paused:
            (self.data_dir / "PAUSED").touch()
        if self.preexisting is not None:
            (self.data_dir / f"{date.today().isoformat()}.json").write_text(self.preexisting)
        self.env = dict(os.environ, HOME=str(self.home),
                        PATH=f"{bindir}:{os.environ['PATH']}",
                        FAKE_LINES=str(lines_file))
        return self

    def __exit__(self, *exc):
        self.td.cleanup()

    def run(self):
        return subprocess.run([sys.executable, str(SCRIPT)], env=self.env,
                              capture_output=True, text=True, timeout=30)

    def today_json(self):
        p = self.data_dir / f"{date.today().isoformat()}.json"
        return json.loads(p.read_text()), p


class TestLiveCounter(unittest.TestCase):
    def test_live_run_counts_and_saves_with_permissions(self):
        lines = [press("KEY_H", 35, 0.0), press("KEY_I", 23, 0.1),
                 press("KEY_SPACE", 57, 0.2), click(0.3)]
        with LiveRun(lines) as lr:
            proc = lr.run()
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data, path = lr.today_json()
            self.assertEqual(data["words"], 1)
            self.assertEqual(data["keys"], 3)
            self.assertEqual(data["mouse_clicks"], 1)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(lr.data_dir.stat().st_mode), 0o700)

    def test_live_pause_counts_nothing(self):
        lines = [press("KEY_A", 30, 0.0), press("KEY_SPACE", 57, 0.1)]
        with LiveRun(lines, paused=True) as lr:
            proc = lr.run()
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data, _ = lr.today_json()
            self.assertEqual(data["words"], 0)
            self.assertEqual(data["keys"], 0)

    def test_live_config_heatmap_on_and_mouse_off(self):
        lines = [press("KEY_E", 18, 0.0), press("KEY_E", 18, 0.1),
                 press("KEY_SPACE", 57, 0.2), click(0.3)]
        cfg = {"track_heatmap": True, "track_mouse": False, "daily_goal_words": 100}
        with LiveRun(lines, config=cfg) as lr:
            proc = lr.run()
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data, _ = lr.today_json()
            self.assertEqual(data["heatmap"]["KEY_E"], 2)
            self.assertEqual(data["mouse_clicks"], 0)

    def test_live_loads_old_v1_format(self):
        old = json.dumps({"date": date.today().isoformat(), "keys": 500,
                          "words": 100, "chars": 400, "backspaces": 10})
        lines = [press("KEY_A", 30, 0.0), press("KEY_SPACE", 57, 0.1)]
        with LiveRun(lines, preexisting=old) as lr:
            proc = lr.run()
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data, _ = lr.today_json()
            self.assertEqual(data["words"], 101)
            self.assertEqual(data["keys"], 502)
            self.assertEqual(len(data["hourly_words"]), 24)  # new field defaulted

    def test_live_survives_corrupted_day_file(self):
        lines = [press("KEY_A", 30, 0.0), press("KEY_SPACE", 57, 0.1)]
        with LiveRun(lines, preexisting="not json {{{") as lr:
            proc = lr.run()
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data, _ = lr.today_json()
            self.assertEqual(data["words"], 1)

    def test_live_survives_corrupted_config(self):
        lines = [press("KEY_A", 30, 0.0), press("KEY_SPACE", 57, 0.1)]
        with LiveRun(lines) as lr:
            cfg_dir = lr.home / ".config/local-wordcounter"
            cfg_dir.mkdir(parents=True)
            (cfg_dir / "config.json").write_text("{{{ broken")
            proc = lr.run()
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data, _ = lr.today_json()
            self.assertEqual(data["words"], 1)

    def test_sigterm_saves_and_exits_cleanly(self):
        with LiveRun([], sleep=True) as lr:
            proc = subprocess.Popen([sys.executable, str(SCRIPT)], env=lr.env,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(1.0)
            proc.send_signal(signal.SIGTERM)
            rc = proc.wait(timeout=10)
            self.assertEqual(rc, 0)
            data, _ = lr.today_json()  # saved on shutdown even with no events
            self.assertEqual(data["words"], 0)


if __name__ == "__main__":
    unittest.main()
