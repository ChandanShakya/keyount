"""Edge-case tests for the counting logic, via --selftest (plus a
temporary $HOME where pause behaviour matters).
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "src" / "local-wordcounter.py"


def press(key, code=30, t=0.0):
    return f"event5  KEYBOARD_KEY  +{t:.3f}s  {key} ({code}) pressed"


def run_selftest(lines, extra_args=(), home=None):
    env = dict(os.environ)
    if home is not None:
        env["HOME"] = str(home)
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--selftest", *extra_args],
        input="\n".join(lines) + ("\n" if lines else ""),
        capture_output=True, text=True, timeout=60, env=env,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


class TestEdgeCases(unittest.TestCase):
    def test_empty_input(self):
        data = run_selftest([])
        self.assertEqual(data["words"], 0)
        self.assertEqual(data["keys"], 0)

    def test_garbage_lines_only(self):
        data = run_selftest(["hello world", "", "event5 DEVICE_ADDED foo",
                             "KEY_A pressed without the libinput format"])
        self.assertEqual(data["keys"], 0)
        self.assertEqual(data["words"], 0)

    def test_all_boundary_keys_end_words(self):
        for boundary, code in (("KEY_DOT", 52), ("KEY_COMMA", 51), ("KEY_SEMICOLON", 39),
                               ("KEY_SLASH", 53), ("KEY_MINUS", 12), ("KEY_TAB", 15),
                               ("KEY_KPENTER", 96), ("KEY_GRAVE", 41)):
            data = run_selftest([press("KEY_A", 30), press(boundary, code)])
            self.assertEqual(data["words"], 1, boundary)

    def test_apostrophe_keeps_word_together(self):
        lines = [press("KEY_D", 32), press("KEY_O", 24), press("KEY_N", 49),
                 press("KEY_APOSTROPHE", 40), press("KEY_T", 20), press("KEY_SPACE", 57)]
        data = run_selftest(lines)
        self.assertEqual(data["words"], 1)
        self.assertEqual(data["chars"], 5)

    def test_digits_are_word_chars(self):
        lines = [press("KEY_1", 2), press("KEY_2", 3), press("KEY_3", 4), press("KEY_SPACE", 57)]
        data = run_selftest(lines)
        self.assertEqual(data["words"], 1)
        self.assertEqual(data["chars"], 3)

    def test_modifiers_only_count_as_keys(self):
        lines = [press("KEY_LEFTSHIFT", 42), press("KEY_LEFTCTRL", 29),
                 press("KEY_LEFTALT", 56), press("KEY_LEFTMETA", 125),
                 press("KEY_CAPSLOCK", 58), press("KEY_ESC", 1)]
        data = run_selftest(lines)
        self.assertEqual(data["keys"], 6)
        self.assertEqual(data["words"], 0)
        self.assertEqual(data["chars"], 0)

    def test_trailing_word_without_boundary_not_counted(self):
        data = run_selftest([press("KEY_A", 30), press("KEY_B", 48)])
        self.assertEqual(data["words"], 0)
        self.assertEqual(data["chars"], 2)

    def test_fractional_active_time_accumulates(self):
        # 0.5s gaps: int-truncating each gap would give 0; float
        # accumulation must give 2s total. Regression test.
        lines = [press("KEY_A", 30, t=t) for t in (0.0, 0.5, 1.0, 1.5, 2.0)]
        lines.append(press("KEY_SPACE", 57, t=2.0))
        data = run_selftest(lines)
        self.assertEqual(data["active_seconds"], 2)

    def test_slow_typing_forms_no_burst(self):
        lines = []
        t = 0.0
        for _ in range(4):  # words 10s apart: every gap ends the burst
            lines.append(press("KEY_A", 30, t=t)); t += 0.2
            lines.append(press("KEY_SPACE", 57, t=t)); t += 10.0
        data = run_selftest(lines)
        self.assertEqual(data["words"], 4)
        self.assertEqual(data["best_burst_wpm"], 0)

    def test_pointer_motion_and_scroll_ignored(self):
        lines = [
            "event10  POINTER_MOTION  +0.000s  1.00/ 2.00",
            "event10  POINTER_AXIS  +0.100s  vert 15.00/1* horiz 0.00/0 (wheel)",
            "event10  POINTER_BUTTON  +0.200s  BTN_SIDE (275) pressed, seat count: 1",
        ]
        data = run_selftest(lines)
        self.assertEqual(data["mouse_clicks"], 1)  # only BTN_SIDE press
        self.assertEqual(data["keys"], 0)

    def test_pause_file_blocks_selftest_counting(self):
        with tempfile.TemporaryDirectory() as td:
            data_dir = Path(td) / ".local/share/local-wordcounter"
            data_dir.mkdir(parents=True)
            (data_dir / "PAUSED").touch()
            data = run_selftest([press("KEY_A", 30), press("KEY_SPACE", 57)], home=Path(td))
            self.assertEqual(data["keys"], 0)
            self.assertEqual(data["words"], 0)

    def test_large_stream_performance_guard(self):
        # Generous bound: catches accidental O(n^2) regressions without
        # flaking on slow CI hardware. See benchmarks/bench.py for real numbers.
        lines = []
        t = 0.0
        for i in range(5000):
            lines.append(press("KEY_A", 30, t=t)); t += 0.1
            lines.append(press("KEY_SPACE", 57, t=t)); t += 0.1
        start = time.perf_counter()
        data = run_selftest(lines)
        elapsed = time.perf_counter() - start
        self.assertEqual(data["words"], 5000)
        self.assertLess(elapsed, 15.0, f"10k events took {elapsed:.1f}s")


if __name__ == "__main__":
    unittest.main()
