"""On-screen windows, read without a Screen Recording grant (road map "feature-videos" FV0):
what `record.record_once` checks before a take, so another app's floating window over the
recorded content (a player kept on top) is refused rather than recorded.

Ported from Doctored's `scripts/demo-video/terminal.py` (`_Rect`, the ctypes prototypes,
`screen_windows`, `overlaps`, `floating_over`); nothing else of that file, whose terminal and
Claude Code beats Frame Job's pipeline does not take.
"""

import ctypes

_CG = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
_CF = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")


class _Rect(ctypes.Structure):
    _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double),
                ("w", ctypes.c_double), ("h", ctypes.c_double)]


_CG.CGWindowListCopyWindowInfo.restype = ctypes.c_void_p
_CG.CGWindowListCopyWindowInfo.argtypes = [ctypes.c_uint32, ctypes.c_uint32]
_CG.CGRectMakeWithDictionaryRepresentation.restype = ctypes.c_bool
_CG.CGRectMakeWithDictionaryRepresentation.argtypes = [ctypes.c_void_p, ctypes.POINTER(_Rect)]
_CF.CFArrayGetCount.restype = ctypes.c_long
_CF.CFArrayGetCount.argtypes = [ctypes.c_void_p]
_CF.CFArrayGetValueAtIndex.restype = ctypes.c_void_p
_CF.CFArrayGetValueAtIndex.argtypes = [ctypes.c_void_p, ctypes.c_long]
_CF.CFDictionaryGetValue.restype = ctypes.c_void_p
_CF.CFDictionaryGetValue.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
_CF.CFStringCreateWithCString.restype = ctypes.c_void_p
_CF.CFStringCreateWithCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint32]
_CF.CFNumberGetValue.restype = ctypes.c_bool
_CF.CFNumberGetValue.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
_CF.CFRelease.argtypes = [ctypes.c_void_p]
_CF.CFStringGetCString.restype = ctypes.c_bool
_CF.CFStringGetCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_uint32]


def screen_windows():
    """Every on-screen window, front to back: {pid, owner, layer, bounds} with bounds in global
    points (top-left origin, y down). Bounds, layers and owners need no Screen Recording
    grant; window titles would, and are not read."""
    names = ("kCGWindowOwnerPID", "kCGWindowLayer", "kCGWindowBounds", "kCGWindowOwnerName")
    keys = {name: _CF.CFStringCreateWithCString(None, name.encode(), 0x08000100) for name in names}
    found = []
    info = _CG.CGWindowListCopyWindowInfo(1, 0)  # kCGWindowListOptionOnScreenOnly
    try:
        for i in range(_CF.CFArrayGetCount(info)):
            entry = _CF.CFArrayGetValueAtIndex(info, i)
            numbers = {}
            for name in ("kCGWindowOwnerPID", "kCGWindowLayer"):
                value = ctypes.c_long(0)
                _CF.CFNumberGetValue(_CF.CFDictionaryGetValue(entry, keys[name]), 4,
                                     ctypes.byref(value))  # kCFNumberLongType
                numbers[name] = value.value
            rect = _Rect()
            if not _CG.CGRectMakeWithDictionaryRepresentation(
                    _CF.CFDictionaryGetValue(entry, keys["kCGWindowBounds"]), ctypes.byref(rect)):
                continue
            owner, text = _CF.CFDictionaryGetValue(entry, keys["kCGWindowOwnerName"]), ""
            buffer = ctypes.create_string_buffer(256)
            if owner and _CF.CFStringGetCString(owner, buffer, 256, 0x08000100):
                text = buffer.value.decode(errors="replace")
            found.append({"pid": numbers["kCGWindowOwnerPID"], "owner": text,
                          "layer": numbers["kCGWindowLayer"],
                          "bounds": [rect.x, rect.y, rect.w, rect.h]})
    finally:
        _CF.CFRelease(info)
        for key in keys.values():
            _CF.CFRelease(key)
    return found


def overlaps(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def floating_over(rect, own_pids=()):
    """Other apps' windows that float over ordinary windows (layers 1…23: a picture-in-picture
    player, a floating utility; not the menu bar, the Dock or the system's overlays) and reach
    into `rect`. An app the take activates still sits under these, so one in the recorded
    rectangle is in the movie: Doctored's first MCP take showed a media player's floating window
    over the region's foot."""
    return [w for w in screen_windows() if 0 < w["layer"] < 24 and w["pid"] not in own_pids
            and w["owner"] != "Dock" and overlaps(w["bounds"], rect)]
