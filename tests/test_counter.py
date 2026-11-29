"""Tests for the word-counting logic via `local-wordcounter.py --selftest`.

No keyboard, libinput, or desktop is needed: sample libinput lines are
fed on stdin and the printed JSON totals are checked.
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "src" / "local-wordcounter.py"


def run_selftest(lines, extra_args=()):
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--selftest", *extra_args],
        input="\n".join(lines) + "\n",
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def press(key, code=30, t=0.0):
    return f"event5  KEYBOARD_KEY  +{t:.3f}s  {key} ({code}) pressed"


def click(btn="BTN_LEFT", code=272, t=0.0):
    return f"event10  POINTER_BUTTON  +{t:.3f}s  {btn} ({code}) pressed, seat count: 1"


class TestWordCounting(unittest.TestCase):
    def test_two_words(self):
        data = run_selftest([
            press("KEY_H", 35), press("KEY_I", 23), press("KEY_SPACE", 57),
            press("KEY_T", 20), press("KEY_H", 35), press("KEY_E", 18),
            press("KEY_R", 19), press("KEY_E", 18), press("KEY_ENTER", 28),
        ])
        self.assertEqual(data["words"], 2)
        self.assertEqual(data["chars"], 7)
        self.assertEqual(data["keys"], 9)
        self.assertEqual(data["backspaces"], 0)

    def test_released_and_other_lines_ignored(self):
        data = run_selftest([
            "event5  KEYBOARD_KEY  +0.000s  KEY_A (30) released",
            "-event5  DEVICE_ADDED  AT Translated Set 2 keyboard",
            press("KEY_A", 30), press("KEY_SPACE", 57),
        ])
        self.assertEqual(data["words"], 1)
        self.assertEqual(data["keys"], 2)

    def test_backspace_shrinks_word(self):
        # "ab" + backspace + space -> one (1-letter) word remains.
        data = run_selftest([
            press("KEY_LEFTSHIFT", 42), press("KEY_A", 30), press("KEY_B", 48),
            press("KEY_BACKSPACE", 14), press("KEY_SPACE", 57),
        ])
        self.assertEqual(data["backspaces"], 1)
        self.assertEqual(data["keys"], 5)
        self.assertEqual(data["words"], 1)

    def test_fully_deleted_word_not_counted(self):
        data = run_selftest([
            press("KEY_A", 30), press("KEY_BACKSPACE", 14), press("KEY_SPACE", 57),
        ])
        self.assertEqual(data["words"], 0)
        self.assertEqual(data["backspaces"], 1)

    def test_double_space_counts_one_word(self):
        data = run_selftest([
            press("KEY_A", 30), press("KEY_SPACE", 57), press("KEY_SPACE", 57),
        ])
        self.assertEqual(data["words"], 1)

    def test_mouse_clicks_counted_released_ignored(self):
        data = run_selftest([
            click(t=0.0), click("BTN_RIGHT", 273, t=0.5),
            "event10  POINTER_BUTTON  +0.600s  BTN_LEFT (272) released, seat count: 0",
            press("KEY_A", 30, t=1.0), press("KEY_SPACE", 57, t=1.1),
        ])
        self.assertEqual(data["mouse_clicks"], 2)
        self.assertEqual(data["words"], 1)

    def test_mouse_can_be_disabled(self):
        data = run_selftest([click(t=0.0)], extra_args=("--no-mouse",))
        self.assertEqual(data["mouse_clicks"], 0)

    def test_hourly_buckets_sum_to_totals(self):
        data = run_selftest([
            press("KEY_A", 30), press("KEY_SPACE", 57),
            press("KEY_B", 48), press("KEY_SPACE", 57),
        ])
        self.assertEqual(len(data["hourly_words"]), 24)
        self.assertEqual(sum(data["hourly_words"]), data["words"])
        self.assertEqual(sum(data["hourly_keys"]), data["keys"])

    def test_active_seconds_from_gaps(self):
        data = run_selftest([
            press("KEY_A", 30, t=0.0), press("KEY_B", 48, t=1.0),
            press("KEY_SPACE", 57, t=2.0),
            # 60s gap is idle, must not count as active
            press("KEY_C", 46, t=62.0), press("KEY_SPACE", 57, t=63.0),
        ])
        self.assertEqual(data["active_seconds"], 3)

    def test_best_burst_wpm(self):
        lines = []
        t = 0.0
        for _ in range(6):  # 6 one-letter words, 1s apart -> ~60 WPM burst
            lines.append(press("KEY_A", 30, t=t)); t += 0.5
            lines.append(press("KEY_SPACE", 57, t=t)); t += 0.5
        data = run_selftest(lines)
        self.assertEqual(data["words"], 6)
        self.assertGreater(data["best_burst_wpm"], 0)

    def test_heatmap_off_by_default(self):
        data = run_selftest([press("KEY_E", 18), press("KEY_SPACE", 57)])
        self.assertNotIn("heatmap", data)

    def test_heatmap_opt_in_counts_per_key(self):
        data = run_selftest(
            [press("KEY_E", 18), press("KEY_E", 18), press("KEY_SPACE", 57)],
            extra_args=("--heatmap",),
        )
        self.assertEqual(data["heatmap"]["KEY_E"], 2)
        self.assertEqual(data["heatmap"]["KEY_SPACE"], 1)

    def test_no_network_code(self):
        text = SCRIPT.read_text().lower()
        for needle in ("socket", "urllib", "requests", "http://", "https://"):
            self.assertNotIn(needle, text, f"network code found: {needle}")


if __name__ == "__main__":
    unittest.main()
