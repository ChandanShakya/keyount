"""Tests for the Windows/macOS key-classification tables.

The platform front-ends guard all OS API access behind
sys.platform checks, so their pure-Python classification functions
import and run anywhere — including this Linux test environment.
The hook/event-tap layers themselves need real Windows/macOS
hardware and are not exercised here.
"""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


win = load_module("counter_win", ROOT / "windows" / "counter_win.py")
mac = load_module("counter_mac", ROOT / "macos" / "counter_mac.py")


class TestWindowsKeymap(unittest.TestCase):
    def test_letters_and_digits_are_word_chars(self):
        for vk in (0x41, 0x5A, 0x30, 0x39, 0x60, 0x69):  # A Z 0 9 KP0 KP9
            self.assertEqual(win.classify_vk(vk), "word", hex(vk))

    def test_boundaries(self):
        for vk in (0x20, 0x0D, 0x09,  # space, enter, tab
                   0xBA, 0xBC, 0xBE, 0xBF, 0xC0,  # ; , . / `
                   0xDB, 0xDC, 0xDD, 0xDE,  # [ \ ] '
                   0x6A, 0x6B, 0x6D, 0x6E, 0x6F):  # numpad ops
            self.assertEqual(win.classify_vk(vk), "boundary", hex(vk))

    def test_backspace(self):
        self.assertEqual(win.classify_vk(0x08), "backspace")

    def test_modifiers_and_function_keys_are_other(self):
        for vk in (0x10, 0x11, 0x12, 0x5B, 0x70, 0x1B, 0x14):  # shift ctrl alt win F1 esc caps
            self.assertEqual(win.classify_vk(vk), "other", hex(vk))

    def test_no_overlap_between_categories(self):
        self.assertFalse(win.VK_WORD & win.VK_BOUNDARY)
        self.assertNotIn(win.VK_BACKSPACE, win.VK_WORD)
        self.assertNotIn(win.VK_BACKSPACE, win.VK_BOUNDARY)

    def test_vk_names(self):
        self.assertEqual(win.vk_name(0x45), "KEY_E")
        self.assertEqual(win.vk_name(0x20), "KEY_SPACE")
        self.assertEqual(win.vk_name(0x08), "KEY_BACKSPACE")
        self.assertEqual(win.vk_name(0x61), "KEY_KP1")


class TestMacKeymap(unittest.TestCase):
    def test_letters_and_digits_are_word_chars(self):
        for code in (0, 14, 46, 12,  # A E M Q
                     18, 29, 25,  # 1 0 9
                     82, 92):  # KP0 KP9
            self.assertEqual(mac.classify_keycode(code), "word", code)

    def test_boundaries(self):
        for code in (49, 36, 48, 76,  # space return tab KP-enter
                     24, 27, 30, 33, 39, 41, 42, 43, 44, 47, 50):  # punctuation
            self.assertEqual(mac.classify_keycode(code), "boundary", code)

    def test_backspace_is_delete_key(self):
        self.assertEqual(mac.classify_keycode(51), "backspace")

    def test_modifiers_are_other(self):
        for code in (56, 59, 58, 55, 53, 122):  # shift ctrl option cmd esc F1
            self.assertEqual(mac.classify_keycode(code), "other", code)

    def test_no_overlap_between_categories(self):
        self.assertFalse(mac.MAC_WORD & mac.MAC_BOUNDARY)
        self.assertNotIn(mac.MAC_BACKSPACE, mac.MAC_WORD)
        self.assertNotIn(mac.MAC_BACKSPACE, mac.MAC_BOUNDARY)

    def test_keycode_names(self):
        self.assertEqual(mac.keycode_name(14), "KEY_E")
        self.assertEqual(mac.keycode_name(49), "KEY_SPACE")
        self.assertEqual(mac.keycode_name(51), "KEY_BACKSPACE")
        self.assertEqual(mac.keycode_name(83), "KEY_KP1")

    def test_full_alphabet_covered(self):
        letters = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 14, 15,
                   16, 17, 31, 32, 34, 35, 37, 38, 40, 45, 46}
        self.assertEqual(len(letters), 26)
        self.assertTrue(letters <= mac.MAC_WORD)


class TestPortFilesImportCleanly(unittest.TestCase):
    def test_main_guards_platform(self):
        # On Linux both mains must refuse cleanly (return 1), not crash
        # trying to load Windows/macOS APIs.
        self.assertEqual(win.main(), 1)
        self.assertEqual(mac.main(), 1)

    def test_no_network_code_in_ports(self):
        for rel in ("windows/counter_win.py", "macos/counter_mac.py",
                    "ports/wordcount.py", "src/counter_core.py"):
            text = (ROOT / rel).read_text().lower()
            for needle in ("socket", "urllib", "requests", "http://", "https://"):
                self.assertNotIn(needle, text, f"{needle} found in {rel}")


if __name__ == "__main__":
    unittest.main()
