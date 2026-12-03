"""Tests for the platform-independent counting core (src/counter_core.py).

These exercise the same state machine the Linux, Windows, and macOS
front-ends share, using classified feed_key()/feed_click() calls and
a temporary data dir — no keyboard, libinput, hooks, or event taps.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import counter_core  # noqa: E402
from counter_core import Counter, empty_day, load_config  # noqa: E402


def type_word(c, word="hi", t=0.0, hour=10, step=0.1):
    """Feed one word plus a trailing space boundary."""
    for _ in word:
        c.feed_key("word", ev_time=t, hour=hour)
        t += step
    c.feed_key("boundary", ev_time=t, hour=hour)
    return t + step


class CoreTestCase(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.td.name) / "data"
        self.config_file = Path(self.td.name) / "config.json"

    def tearDown(self):
        self.td.cleanup()

    def make_counter(self, config=None):
        return Counter(config=config, data_dir=self.data_dir,
                       config_file=self.config_file)


class TestCounting(CoreTestCase):
    def test_two_words(self):
        c = self.make_counter()
        t = type_word(c, "hi", t=0.0)
        type_word(c, "there", t=t)
        self.assertEqual(c.data["words"], 2)
        self.assertEqual(c.data["chars"], 7)
        self.assertEqual(c.data["keys"], 9)
        self.assertEqual(c.data["backspaces"], 0)

    def test_trailing_word_without_boundary_not_counted(self):
        c = self.make_counter()
        c.feed_key("word", ev_time=0.0)
        c.feed_key("word", ev_time=0.1)
        self.assertEqual(c.data["words"], 0)
        self.assertEqual(c.data["chars"], 2)

    def test_double_boundary_counts_one_word(self):
        c = self.make_counter()
        c.feed_key("word", ev_time=0.0)
        c.feed_key("boundary", ev_time=0.1)
        c.feed_key("boundary", ev_time=0.2)
        self.assertEqual(c.data["words"], 1)

    def test_backspace_shrinks_and_deletes_word(self):
        c = self.make_counter()
        c.feed_key("word", ev_time=0.0)
        c.feed_key("word", ev_time=0.1)
        c.feed_key("backspace", ev_time=0.2)
        c.feed_key("boundary", ev_time=0.3)
        self.assertEqual(c.data["words"], 1)  # one letter remains
        self.assertEqual(c.data["backspaces"], 1)

        c2 = self.make_counter()
        c2.feed_key("word", ev_time=0.0)
        c2.feed_key("backspace", ev_time=0.1)
        c2.feed_key("boundary", ev_time=0.2)
        self.assertEqual(c2.data["words"], 0)  # fully deleted

    def test_other_keys_count_as_keys_only(self):
        c = self.make_counter()
        for i in range(4):
            c.feed_key("other", ev_time=i * 0.1)
        self.assertEqual(c.data["keys"], 4)
        self.assertEqual(c.data["words"], 0)
        self.assertEqual(c.data["chars"], 0)

    def test_hourly_buckets(self):
        c = self.make_counter()
        type_word(c, "a", t=0.0, hour=9)
        type_word(c, "bb", t=1.0, hour=9)
        type_word(c, "ccc", t=2.0, hour=15)
        self.assertEqual(len(c.data["hourly_words"]), 24)
        self.assertEqual(c.data["hourly_words"][9], 2)
        self.assertEqual(c.data["hourly_words"][15], 1)
        self.assertEqual(sum(c.data["hourly_words"]), c.data["words"])
        self.assertEqual(sum(c.data["hourly_keys"]), c.data["keys"])

    def test_hour_wraps_mod_24(self):
        c = self.make_counter()
        type_word(c, "a", t=0.0, hour=25)  # 25 % 24 == 1
        self.assertEqual(c.data["hourly_words"][1], 1)


class TestActivityAndBurst(CoreTestCase):
    def test_active_seconds_from_gaps(self):
        c = self.make_counter()
        c.feed_key("word", ev_time=0.0)
        c.feed_key("word", ev_time=1.0)
        c.feed_key("boundary", ev_time=2.0)
        # 60s gap is idle, must not count as active
        c.feed_key("word", ev_time=62.0)
        c.feed_key("boundary", ev_time=63.0)
        self.assertEqual(c.data["active_seconds"], 3)

    def test_fractional_active_time_accumulates(self):
        c = self.make_counter()
        for t in (0.0, 0.5, 1.0, 1.5, 2.0):
            c.feed_key("word", ev_time=t)
        c.feed_key("boundary", ev_time=2.0)
        self.assertEqual(c.data["active_seconds"], 2)

    def test_best_burst_wpm(self):
        c = self.make_counter()
        t = 0.0
        for _ in range(6):  # 6 one-letter words, 1s apart -> ~60 WPM burst
            t = type_word(c, "a", t=t, step=0.5)
        c.finish()
        self.assertEqual(c.data["words"], 6)
        self.assertGreater(c.data["best_burst_wpm"], 0)

    def test_slow_typing_forms_no_burst(self):
        c = self.make_counter()
        t = 0.0
        for _ in range(4):  # words 10s apart: every gap ends the burst
            c.feed_key("word", ev_time=t)
            c.feed_key("boundary", ev_time=t + 0.2)
            t += 10.2
        c.finish()
        self.assertEqual(c.data["words"], 4)
        self.assertEqual(c.data["best_burst_wpm"], 0)


class TestClicksPauseConfig(CoreTestCase):
    def test_clicks_counted(self):
        c = self.make_counter()
        c.feed_click(ev_time=0.0)
        c.feed_click(ev_time=0.5)
        self.assertEqual(c.data["mouse_clicks"], 2)

    def test_mouse_can_be_disabled(self):
        c = self.make_counter(config={"track_mouse": False})
        c.feed_click(ev_time=0.0)
        self.assertEqual(c.data["mouse_clicks"], 0)

    def test_pause_file_blocks_counting(self):
        self.data_dir.mkdir(parents=True, exist_ok=True)
        (self.data_dir / "PAUSED").touch()
        c = self.make_counter()
        c._last_check = 0.0  # force the cached pause check to run
        c.feed_key("word", ev_time=0.0)
        c.feed_key("boundary", ev_time=0.1)
        c.feed_click(ev_time=0.2)
        self.assertEqual(c.data["keys"], 0)
        self.assertEqual(c.data["words"], 0)
        self.assertEqual(c.data["mouse_clicks"], 0)
        self.assertTrue(c.paused)

    def test_heatmap_off_by_default_on_opt_in(self):
        c = self.make_counter()
        c.feed_key("word", key_name="KEY_E", ev_time=0.0)
        self.assertNotIn("heatmap", c.data)

        c2 = self.make_counter(config={"track_heatmap": True})
        c2.feed_key("word", key_name="KEY_E", ev_time=0.0)
        c2.feed_key("word", key_name="KEY_E", ev_time=0.1)
        c2.feed_key("boundary", key_name="KEY_SPACE", ev_time=0.2)
        self.assertEqual(c2.data["heatmap"]["KEY_E"], 2)
        self.assertEqual(c2.data["heatmap"]["KEY_SPACE"], 1)

    def test_load_config_defaults_and_overrides(self):
        cfg = load_config(self.config_file)
        self.assertEqual(cfg, counter_core.DEFAULT_CONFIG)
        self.config_file.write_text(json.dumps(
            {"daily_goal_words": 3000, "track_mouse": False, "bogus": 1}))
        cfg = load_config(self.config_file)
        self.assertEqual(cfg["daily_goal_words"], 3000)
        self.assertFalse(cfg["track_mouse"])
        self.assertNotIn("bogus", cfg)

    def test_load_config_survives_corruption(self):
        self.config_file.write_text("{{{ broken")
        self.assertEqual(load_config(self.config_file),
                         counter_core.DEFAULT_CONFIG)


class TestSaveLoad(CoreTestCase):
    def test_save_load_round_trip(self):
        c = self.make_counter()
        type_word(c, "hello", t=0.0)
        c.feed_click(ev_time=1.0)
        c.finish()

        saved = json.loads((self.data_dir / f"{c.day}.json").read_text())
        self.assertEqual(saved["words"], 1)
        self.assertEqual(saved["mouse_clicks"], 1)

        c2 = self.make_counter()
        self.assertEqual(c2.data["words"], 1)
        self.assertEqual(c2.data["keys"], saved["keys"])
        type_word(c2, "again", t=2.0)
        self.assertEqual(c2.data["words"], 2)

    def test_load_old_format_defaults_new_fields(self):
        self.data_dir.mkdir(parents=True, exist_ok=True)
        from datetime import date
        today = date.today().isoformat()
        (self.data_dir / f"{today}.json").write_text(json.dumps(
            {"date": today, "keys": 500, "words": 100, "chars": 400,
             "backspaces": 10}))
        c = self.make_counter()
        self.assertEqual(c.data["words"], 100)
        self.assertEqual(len(c.data["hourly_words"]), 24)
        self.assertEqual(c.data["best_burst_wpm"], 0)

    def test_load_survives_corrupted_day_file(self):
        self.data_dir.mkdir(parents=True, exist_ok=True)
        from datetime import date
        today = date.today().isoformat()
        (self.data_dir / f"{today}.json").write_text("not json {{{")
        c = self.make_counter()
        type_word(c, "ok", t=0.0)
        self.assertEqual(c.data["words"], 1)

    def test_empty_day_shape(self):
        d = empty_day("2026-01-01")
        self.assertEqual(d["date"], "2026-01-01")
        self.assertEqual(len(d["hourly_words"]), 24)
        self.assertEqual(len(d["hourly_keys"]), 24)
        self.assertEqual(d["words"], 0)


if __name__ == "__main__":
    unittest.main()
