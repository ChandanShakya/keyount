#!/usr/bin/env python3
"""
Keyount — Windows front-end.

Captures key/mouse presses with low-level Windows hooks
(WH_KEYBOARD_LL / WH_MOUSE_LL) via ctypes (standard library only)
and feeds classified events to the shared counting core in
counter_core.py. Install counter_core.py next to this file
(install.ps1 does that).

Privacy by design (same as the Linux version):
- No network code at all.
- No text is stored. Only daily totals are saved to
  ~/.local/share/keyount/YYYY-MM-DD.json
  (on Windows: C:\\Users\\<you>\\.local\\share\\keyount\\).
- The hook only observes: it always calls CallNextHookEx and never
  blocks, modifies, or swallows input.
- Pause anytime with `wordcount.py pause` (PAUSED file).

Approximations vs the Linux libinput version:
- Every WM_KEYDOWN / WM_SYSKEYDOWN is counted, including
  autorepeat while a key is held (libinput reports physical
  presses). Holding a key down inflates key counts slightly.
- Virtual-key codes are layout-dependent for punctuation; the
  OEM ranges below match US/ANSI layouts best.

Resource use: event-driven message loop, 0% CPU when idle, one
tiny disk write per 2s max while typing (counter_core throttle).

Runs as the standalone keyount.exe (PyInstaller build — no Python
needed) or, in the Python fallback install, with Python 3.10+
(python.org build) under pythonw.exe for no console window.
See windows/README.md and packaging/README.md.
"""
import os
import sys
import time

# counter_core.py ships next to this file when installed.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from counter_core import Counter  # noqa: E402

# ---------------------------------------------------------------------------
# Virtual-key classification (pure Python — importable/testable anywhere)
# ---------------------------------------------------------------------------

VK_BACKSPACE = 0x08
VK_TAB = 0x09
VK_RETURN = 0x0D
VK_SPACE = 0x20

# Letters A-Z and digits 0-9 (top row + numpad) are word characters.
VK_WORD = (
    set(range(0x41, 0x5A + 1))        # A-Z
    | set(range(0x30, 0x39 + 1))      # 0-9
    | set(range(0x60, 0x69 + 1))      # numpad 0-9
)

# Space/enter/tab + OEM punctuation + numpad operators end a word.
VK_BOUNDARY = (
    {VK_SPACE, VK_RETURN, VK_TAB}
    | set(range(0xBA, 0xC0 + 1))      # ; = , - . / ` (OEM_1..OEM_3 etc.)
    | set(range(0xDB, 0xDF + 1))      # [ \ ] ' (OEM_4..OEM_7)
    | set(range(0x6A, 0x6F + 1))      # numpad * + sep - . /
)

# Friendly names for the optional heatmap (counts only, off by default).
_VK_NAMES = {0x08: "BACKSPACE", 0x09: "TAB", 0x0D: "ENTER", 0x20: "SPACE",
             0xBA: "SEMICOLON", 0xBB: "EQUAL", 0xBC: "COMMA", 0xBD: "MINUS",
             0xBE: "DOT", 0xBF: "SLASH", 0xC0: "GRAVE", 0xDB: "LEFTBRACE",
             0xDC: "BACKSLASH", 0xDD: "RIGHTBRACE", 0xDE: "APOSTROPHE"}


def classify_vk(vk):
    """Map a Windows virtual-key code to a counter_core category."""
    if vk in VK_WORD:
        return "word"
    if vk in VK_BOUNDARY:
        return "boundary"
    if vk == VK_BACKSPACE:
        return "backspace"
    return "other"


def vk_name(vk):
    """Stable heatmap name for a virtual-key code (counts only)."""
    if 0x41 <= vk <= 0x5A:
        return "KEY_" + chr(vk)
    if 0x30 <= vk <= 0x39:
        return "KEY_" + chr(vk)
    if 0x60 <= vk <= 0x69:
        return "KEY_KP" + str(vk - 0x60)
    if vk in _VK_NAMES:
        return "KEY_" + _VK_NAMES[vk]
    return f"VK_{vk:02X}"


# ---------------------------------------------------------------------------
# Windows hook layer (only touched on win32)
# ---------------------------------------------------------------------------

WH_KEYBOARD_LL = 13
WH_MOUSE_LL = 14
WM_KEYDOWN = 0x0100
WM_SYSKEYDOWN = 0x0104
WM_LBUTTONDOWN = 0x0201
WM_RBUTTONDOWN = 0x0204
WM_MBUTTONDOWN = 0x0207


def main():
    if sys.platform != "win32":
        print("counter_win.py only runs on Windows.", file=sys.stderr)
        return 1

    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    class KBDLLHOOKSTRUCT(ctypes.Structure):
        _fields_ = [
            ("vkCode", wintypes.DWORD),
            ("scanCode", wintypes.DWORD),
            ("flags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ctypes.c_void_p),
        ]

    HOOKPROC = ctypes.WINFUNCTYPE(
        ctypes.c_long, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)

    user32.SetWindowsHookExW.restype = wintypes.HHOOK
    user32.SetWindowsHookExW.argtypes = [
        ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
    user32.CallNextHookEx.restype = ctypes.c_long
    user32.CallNextHookEx.argtypes = [
        wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
    user32.GetMessageW.restype = ctypes.c_int
    user32.GetMessageW.argtypes = [
        ctypes.POINTER(wintypes.MSG), wintypes.HWND, ctypes.c_uint, ctypes.c_uint]
    kernel32.GetModuleHandleW.restype = wintypes.HMODULE
    kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]

    counter = Counter()
    hooks = {}

    def keyboard_proc(n_code, w_param, l_param):
        try:
            if n_code >= 0 and w_param in (WM_KEYDOWN, WM_SYSKEYDOWN):
                info = ctypes.cast(l_param, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                vk = int(info.vkCode)
                counter.feed_key(classify_vk(vk), key_name=vk_name(vk),
                                 ev_time=time.monotonic())
        except Exception:
            pass  # never let counting break input handling
        return user32.CallNextHookEx(hooks.get("kbd"), n_code, w_param, l_param)

    def mouse_proc(n_code, w_param, l_param):
        try:
            if n_code >= 0 and w_param in (WM_LBUTTONDOWN, WM_RBUTTONDOWN, WM_MBUTTONDOWN):
                counter.feed_click(ev_time=time.monotonic())
        except Exception:
            pass
        return user32.CallNextHookEx(hooks.get("mouse"), n_code, w_param, l_param)

    # Keep callback objects alive for the lifetime of the hooks.
    kbd_cb = HOOKPROC(keyboard_proc)
    mouse_cb = HOOKPROC(mouse_proc)
    h_mod = kernel32.GetModuleHandleW(None)

    hooks["kbd"] = user32.SetWindowsHookExW(WH_KEYBOARD_LL, kbd_cb, h_mod, 0)
    if not hooks["kbd"]:
        print(f"SetWindowsHookExW(keyboard) failed: {ctypes.get_last_error()}",
              file=sys.stderr)
        return 1
    hooks["mouse"] = user32.SetWindowsHookExW(WH_MOUSE_LL, mouse_cb, h_mod, 0)
    if not hooks["mouse"]:
        print(f"SetWindowsHookExW(mouse) failed: {ctypes.get_last_error()}",
              file=sys.stderr)
        user32.UnhookWindowsHookEx(hooks["kbd"])
        return 1

    msg = wintypes.MSG()
    try:
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
    except KeyboardInterrupt:
        pass
    finally:
        user32.UnhookWindowsHookEx(hooks["kbd"])
        user32.UnhookWindowsHookEx(hooks["mouse"])
        counter.finish()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
