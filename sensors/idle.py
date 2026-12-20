"""User idle time and cursor glance direction via Windows ctypes."""

import ctypes
from ctypes import wintypes


class _LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def read_idle_seconds():
    """Returns seconds since last keyboard or mouse input (0.0 on failure)."""
    try:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        lii = _LASTINPUTINFO(cbSize=ctypes.sizeof(_LASTINPUTINFO))
        if not user32.GetLastInputInfo(ctypes.byref(lii)):
            return 0.0
        tick = kernel32.GetTickCount()
        elapsed_ms = (tick - lii.dwTime) & 0xFFFFFFFF
        return elapsed_ms / 1000.0
    except Exception:
        return 0.0


def read_cursor_side():
    """Returns -1 (left), 0 (center), or +1 (right) relative to primary monitor center."""
    try:
        user32 = ctypes.windll.user32
        pt = wintypes.POINT()
        if not user32.GetCursorPos(ctypes.byref(pt)):
            return 0
        width = max(1, user32.GetSystemMetrics(0))
        norm = (pt.x - width * 0.5) / (width * 0.5)
        if norm < -0.25:
            return -1
        if norm > 0.25:
            return 1
        return 0
    except Exception:
        return 0


def is_cursor_in_notch():
    """True when cursor is near the top-center notch area (for hover name tag)."""
    try:
        user32 = ctypes.windll.user32
        pt = wintypes.POINT()
        if not user32.GetCursorPos(ctypes.byref(pt)):
            return False
        width = max(1, user32.GetSystemMetrics(0))
        return (0 <= pt.y <= 220) and (width * 0.25 <= pt.x <= width * 0.75)
    except Exception:
        return False


def read_cursor_norm():
    """Returns normalized cursor (nx, ny) in [0..1] across primary monitor."""
    try:
        user32 = ctypes.windll.user32
        pt = wintypes.POINT()
        if not user32.GetCursorPos(ctypes.byref(pt)):
            return 0.5, 0.5
        w = max(1, user32.GetSystemMetrics(0))
        h = max(1, user32.GetSystemMetrics(1))
        return max(0.0, min(1.0, pt.x / w)), max(0.0, min(1.0, pt.y / h))
    except Exception:
        return 0.5, 0.5
