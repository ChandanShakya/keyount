#!/usr/bin/env python3
"""
Keyount — macOS front-end.

Captures key/mouse presses with a listen-only CGEventTap via
ctypes (standard library only, no pyobjc) and feeds classified
events to the shared counting core in counter_core.py. Install
counter_core.py next to this file (install.sh does that).

Privacy by design (same as the Linux version):
- No network code at all.
- No text is stored. Only daily totals are saved to
  ~/.local/share/keyount/YYYY-MM-DD.json.
- The event tap is listen-only (kCGEventTapOptionListenOnly): it
  observes events and always passes them through unmodified.
- Pause anytime with `wordcount.py pause` (PAUSED file).

Permission required: macOS will not deliver key events to an event
tap until the process is allowed under System Settings → Privacy &
Security → Input Monitoring. If the tap cannot be created this
script exits with instructions. See macos/README.md.

Approximations vs the Linux libinput version:
- Keycodes below are the ANSI (US) layout positions. Other layouts
  share most positions; punctuation may differ.
- Key autorepeat generates repeated kCGEventKeyDown events and is
  counted each time.

Resource use: event-driven run loop, 0% CPU when idle, one tiny
disk write per 2s max while typing (counter_core throttle).

Runs as the standalone `keyount` binary (PyInstaller build — no
Python needed) or, in the Python fallback install, with Python
3.10+. See macos/README.md and packaging/README.md.
"""
import os
import sys
import time

# counter_core.py ships next to this file when installed.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from counter_core import Counter  # noqa: E402

# ---------------------------------------------------------------------------
# macOS keycode classification (pure Python — importable/testable anywhere)
# ANSI keycodes (kVK_* from Carbon HIToolbox Events.h).
# ---------------------------------------------------------------------------

MAC_BACKSPACE = 51  # kVK_Delete

MAC_WORD = {
    # letters (ANSI positions)
    0,   # A
    1,   # S
    2,   # D
    3,   # F
    4,   # H
    5,   # G
    6,   # Z
    7,   # X
    8,   # C
    9,   # V
    11,  # B
    12,  # Q
    13,  # W
    14,  # E
    15,  # R
    16,  # Y
    17,  # T
    31,  # O
    32,  # U
    34,  # I
    35,  # P
    37,  # L
    38,  # J
    40,  # K
    45,  # N
    46,  # M
    # digits (top row)
    18,  # 1
    19,  # 2
    20,  # 3
    21,  # 4
    22,  # 6
    23,  # 5
    25,  # 9
    26,  # 7
    28,  # 8
    29,  # 0
    # keypad digits
    82, 83, 84, 85, 86, 87, 88, 89, 91, 92,  # KP0..KP9
}

MAC_BOUNDARY = {
    49,  # Space
    36,  # Return
    48,  # Tab
    76,  # Keypad Enter
    # punctuation (ANSI positions)
    24,  # = (Equal)
    27,  # - (Minus)
    30,  # ] (RightBracket)
    33,  # [ (LeftBracket)
    39,  # ' (Quote)
    41,  # ; (Semicolon)
    42,  # \ (Backslash)
    43,  # , (Comma)
    44,  # / (Slash)
    47,  # . (Period)
    50,  # ` (Grave)
    # keypad operators
    67,  # KP *
    69,  # KP +
    75,  # KP /
    78,  # KP -
    81,  # KP =
    65,  # KP .
}

_MAC_NAMES = {
    0: "A", 1: "S", 2: "D", 3: "F", 4: "H", 5: "G", 6: "Z", 7: "X",
    8: "C", 9: "V", 11: "B", 12: "Q", 13: "W", 14: "E", 15: "R",
    16: "Y", 17: "T", 31: "O", 32: "U", 34: "I", 35: "P", 37: "L",
    38: "J", 40: "K", 45: "N", 46: "M",
    18: "1", 19: "2", 20: "3", 21: "4", 22: "6", 23: "5", 25: "9",
    26: "7", 28: "8", 29: "0",
    36: "ENTER", 48: "TAB", 49: "SPACE", 51: "BACKSPACE",
    24: "EQUAL", 27: "MINUS", 30: "RIGHTBRACE", 33: "LEFTBRACE",
    39: "APOSTROPHE", 41: "SEMICOLON", 42: "BACKSLASH", 43: "COMMA",
    44: "SLASH", 47: "DOT", 50: "GRAVE",
}


def classify_keycode(code):
    """Map a macOS ANSI keycode to a counter_core category."""
    if code in MAC_WORD:
        return "word"
    if code in MAC_BOUNDARY:
        return "boundary"
    if code == MAC_BACKSPACE:
        return "backspace"
    return "other"


def keycode_name(code):
    """Stable heatmap name for a macOS keycode (counts only)."""
    name = _MAC_NAMES.get(code)
    if name:
        return "KEY_" + name
    if 82 <= code <= 92:
        return "KEY_KP" + str(code - 82)
    return f"MAC_{code}"


# ---------------------------------------------------------------------------
# macOS event-tap layer (only touched on darwin)
# ---------------------------------------------------------------------------

kCGSessionEventTap = 1
kCGHeadInsertEventTap = 0
kCGEventTapOptionListenOnly = 1
kCGEventKeyDown = 10
kCGEventLeftMouseDown = 1
kCGEventRightMouseDown = 3
kCGEventOtherMouseDown = 25
kCGEventTapDisabledByTimeout = 0xFFFFFFFE
kCGEventTapDisabledByUserInput = 0xFFFFFFFF
kCGKeyboardEventKeycode = 9


def main():
    if sys.platform != "darwin":
        print("counter_mac.py only runs on macOS.", file=sys.stderr)
        return 1

    import ctypes
    import ctypes.util

    cg = ctypes.CDLL(ctypes.util.find_library("CoreGraphics"))
    cf = ctypes.CDLL(ctypes.util.find_library("CoreFoundation"))

    # CGEventRef CGEventTapCreate(CGEventTapLocation, CGEventTapPlacement,
    #   CGEventTapOptions, CGEventMask, CGEventTapCallBack, void*)
    TAP_CALLBACK = ctypes.CFUNCTYPE(
        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32,
        ctypes.c_void_p, ctypes.c_void_p)
    cg.CGEventTapCreate.restype = ctypes.c_void_p
    cg.CGEventTapCreate.argtypes = [
        ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32,
        ctypes.c_uint64, TAP_CALLBACK, ctypes.c_void_p]
    cg.CGEventGetIntegerValueField.restype = ctypes.c_int64
    cg.CGEventGetIntegerValueField.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    cg.CGEventTapEnable.argtypes = [ctypes.c_void_p, ctypes.c_bool]
    cf.CFMachPortCreateRunLoopSource.restype = ctypes.c_void_p
    cf.CFMachPortCreateRunLoopSource.argtypes = [
        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_long]
    cf.CFRunLoopGetCurrent.restype = ctypes.c_void_p
    cf.CFRunLoopAddSource.argtypes = [
        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
    # kCFRunLoopCommonModes is a CFStringRef global in CoreFoundation.
    common_modes = ctypes.c_void_p.in_dll(cf, "kCFRunLoopCommonModes")

    counter = Counter()
    tap_holder = {}

    def tap_callback(proxy, event_type, event, refcon):
        try:
            if event_type in (kCGEventTapDisabledByTimeout,
                              kCGEventTapDisabledByUserInput):
                # macOS disabled the tap (slow callback / user action):
                # re-enable it or counting silently stops.
                if tap_holder.get("tap"):
                    cg.CGEventTapEnable(tap_holder["tap"], True)
            elif event_type == kCGEventKeyDown:
                code = int(cg.CGEventGetIntegerValueField(
                    event, kCGKeyboardEventKeycode))
                counter.feed_key(classify_keycode(code),
                                 key_name=keycode_name(code),
                                 ev_time=time.monotonic())
            elif event_type in (kCGEventLeftMouseDown, kCGEventRightMouseDown,
                                kCGEventOtherMouseDown):
                counter.feed_click(ev_time=time.monotonic())
        except Exception:
            pass  # never let counting break input handling
        return event  # listen-only: always pass the event through

    callback = TAP_CALLBACK(tap_callback)  # keep alive for tap lifetime
    mask = ((1 << kCGEventKeyDown) | (1 << kCGEventLeftMouseDown)
            | (1 << kCGEventRightMouseDown) | (1 << kCGEventOtherMouseDown))
    tap = cg.CGEventTapCreate(kCGSessionEventTap, kCGHeadInsertEventTap,
                              kCGEventTapOptionListenOnly, mask,
                              callback, None)
    if not tap:
        print(
            "Could not create the event tap. macOS needs Input Monitoring\n"
            "permission for this process:\n"
            "  System Settings → Privacy & Security → Input Monitoring\n"
            "  → enable your Python/Terminal, then run this again.\n"
            "See macos/README.md for the walkthrough.",
            file=sys.stderr)
        return 1
    tap_holder["tap"] = tap

    source = cf.CFMachPortCreateRunLoopSource(None, tap, 0)
    cf.CFRunLoopAddSource(cf.CFRunLoopGetCurrent(), source, common_modes)
    cg.CGEventTapEnable(tap, True)
    try:
        cf.CFRunLoopRun()
    except KeyboardInterrupt:
        pass
    finally:
        counter.finish()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
