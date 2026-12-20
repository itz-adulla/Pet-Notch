"""Local-only call/meeting sensor via Windows microphone ConsentStore & window titles."""

import ctypes
from ctypes import wintypes
import winreg

_MIC_STORE_PATH = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone"

_MEETING_EXES = frozenset({
    "zoom.exe",
    "zoom.us",
    "cpthost.exe",
    "teams.exe",
    "ms-teams.exe",
    "webex.exe",
    "ciscowebex.exe",
    "skype.exe",
})

_MEETING_WORDS = (
    "zoom meeting",
    "google meet",
    "meet.google.com",
    "microsoft teams",
    "webex",
    "skype",
)


def _key_mic_active(key):
    try:
        start, _ = winreg.QueryValueEx(key, "LastUsedTimeStart")
        stop, _ = winreg.QueryValueEx(key, "LastUsedTimeStop")
        return int(start) > 0 and int(stop) == 0
    except OSError:
        return False


def read_mic_in_use():
    """Returns True if any Windows app actively holds the microphone (never reads audio)."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _MIC_STORE_PATH) as root:
            i = 0
            while True:
                try:
                    sub = winreg.EnumKey(root, i)
                    i += 1
                except OSError:
                    break
                if sub == "NonPackaged":
                    try:
                        with winreg.OpenKey(root, sub) as np:
                            j = 0
                            while True:
                                try:
                                    nsub = winreg.EnumKey(np, j)
                                    j += 1
                                except OSError:
                                    break
                                try:
                                    with winreg.OpenKey(np, nsub) as ak:
                                        if _key_mic_active(ak):
                                            return True
                                except OSError:
                                    continue
                    except OSError:
                        continue
                else:
                    try:
                        with winreg.OpenKey(root, sub) as ak:
                            if _key_mic_active(ak):
                                return True
                    except OSError:
                        continue
    except Exception:
        pass
    return False


def _visible_meeting_title():
    """Checks visible top-level window titles for active web/desktop calls."""
    found = [False]
    try:
        user32 = ctypes.windll.user32
        enum_proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def _cb(hwnd, _lp):
            if found[0]:
                return False
            try:
                if not user32.IsWindowVisible(hwnd):
                    return True
                ln = user32.GetWindowTextLengthW(hwnd)
                if 0 < ln <= 256:
                    buf = ctypes.create_unicode_buffer(ln + 1)
                    user32.GetWindowTextW(hwnd, buf, ln + 1)
                    low = buf.value.lower()
                    if any(w in low for w in _MEETING_WORDS) or low.startswith("meet - ") or low.startswith("meet — "):
                        found[0] = True
                        return False
                    if "discord" in low and any(k in low for k in ("voice", "call", "huddle", "stage")):
                        found[0] = True
                        return False
            except Exception:
                pass
            return True

        user32.EnumWindows(enum_proc(_cb), 0)
    except Exception:
        pass
    return found[0]


def read_meeting_active(fg_exe="", fg_title=""):
    """Detects active call/meeting locally without recording or reading audio."""
    try:
        if read_mic_in_use():
            return True
        ex = (fg_exe or "").lower()
        low = (fg_title or "").lower()
        if ex in _MEETING_EXES:
            return True
        if any(w in low for w in _MEETING_WORDS) or low.startswith("meet - ") or low.startswith("meet — "):
            return True
        return _visible_meeting_title()
    except Exception:
        return False
