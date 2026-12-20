"""Local-only meeting detection: microphone ConsentStore registry + running apps/titles."""

import ctypes
from ctypes import wintypes
import os
import winreg

try:
    import psutil  # type: ignore
except ImportError:
    psutil = None

_MIC_STORE_PATH = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone"

# Secondary signal: known conferencing executables and browser/window title keywords
MEETING_EXES = frozenset({
    "zoom.exe",
    "zoom.us",
    "cpthost.exe",
    "teams.exe",
    "ms-teams.exe",
    "webex.exe",
    "ciscowebex.exe",
    "ciscowebexstart.exe",
    "atmgr.exe",
    "skype.exe",
    "skypeapp.exe",
})

MEETING_WINDOW_WORDS = (
    "zoom meeting",
    "google meet",
    "meet.google.com",
    "microsoft teams",
    "webex",
    "skype",
)


class _PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", ctypes.c_ulong),
        ("cntUsage", ctypes.c_ulong),
        ("th32ProcessID", ctypes.c_ulong),
        ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
        ("th32ModuleID", ctypes.c_ulong),
        ("cntThreads", ctypes.c_ulong),
        ("th32ParentProcessID", ctypes.c_ulong),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", ctypes.c_ulong),
        ("szExeFile", ctypes.c_wchar * 260),
    ]


def _check_mic_key(key):
    """Returns True if LastUsedTimeStart > 0 and LastUsedTimeStop == 0 (never reads audio)."""
    try:
        start, _ = winreg.QueryValueEx(key, "LastUsedTimeStart")
        stop, _ = winreg.QueryValueEx(key, "LastUsedTimeStop")
        return int(start) > 0 and int(stop) == 0
    except OSError:
        return False


def _clean_app_label(subkey_name):
    if "#" in subkey_name:
        return os.path.basename(subkey_name.replace("#", os.sep))
    return subkey_name.split("_", 1)[0]


def read_mic_in_use():
    """Reads HKCU CapabilityAccessManager microphone records. Returns (in_use, app_label)."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _MIC_STORE_PATH) as root:
            idx = 0
            while True:
                try:
                    sub = winreg.EnumKey(root, idx)
                    idx += 1
                except OSError:
                    break
                if sub == "NonPackaged":
                    try:
                        with winreg.OpenKey(root, sub) as np_key:
                            j = 0
                            while True:
                                try:
                                    nsub = winreg.EnumKey(np_key, j)
                                    j += 1
                                except OSError:
                                    break
                                try:
                                    with winreg.OpenKey(np_key, nsub) as app_key:
                                        if _check_mic_key(app_key):
                                            return True, _clean_app_label(nsub)
                                except OSError:
                                    continue
                    except OSError:
                        continue
                else:
                    try:
                        with winreg.OpenKey(root, sub) as app_key:
                            if _check_mic_key(app_key):
                                return True, _clean_app_label(sub)
                    except OSError:
                        continue
    except Exception:
        pass
    return False, ""


def _running_exe_names():
    """Returns lowercased set of running process basenames using psutil or Toolhelp32."""
    if psutil is not None:
        try:
            names = set()
            for p in psutil.process_iter(["name"]):
                nm = p.info.get("name")
                if nm:
                    names.add(nm.lower())
            return names
        except Exception:
            pass

    names = set()
    try:
        k32 = ctypes.windll.kernel32
        snap = k32.CreateToolhelp32Snapshot(0x00000002, 0)
        if not snap or snap == ctypes.c_void_p(-1).value:
            return names
        try:
            pe = _PROCESSENTRY32W()
            pe.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
            if k32.Process32FirstW(snap, ctypes.byref(pe)):
                while True:
                    if pe.szExeFile:
                        names.add(pe.szExeFile.lower())
                    if not k32.Process32NextW(snap, ctypes.byref(pe)):
                        break
        finally:
            k32.CloseHandle(snap)
    except Exception:
        pass
    return names


def _visible_window_titles():
    """Enumerates visible top-level window titles (read-only)."""
    titles = []
    try:
        user32 = ctypes.windll.user32
        enum_proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def _cb(hwnd, _lp):
            try:
                if not user32.IsWindowVisible(hwnd):
                    return True
                length = user32.GetWindowTextLengthW(hwnd)
                if 0 < length <= 256:
                    buf = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buf, length + 1)
                    if buf.value:
                        titles.append(buf.value)
            except Exception:
                pass
            return True

        user32.EnumWindows(enum_proc(_cb), 0)
    except Exception:
        pass
    return titles


def _match_meeting_title(title):
    low = (title or "").lower()
    if not low:
        return ""
    for word in MEETING_WINDOW_WORDS:
        if word in low:
            return word
    # Google Meet web tab titles often look like "Meet - abc-defg-hij"
    if low.startswith("meet - ") or low.startswith("meet — "):
        return "google meet"
    if "discord" in low and any(k in low for k in ("voice", "call", "huddle", "stage")):
        return "discord voice"
    return ""


def read_meeting_status(fg_exe="", fg_title=""):
    """Detects an active call locally without reading/recording any audio or content."""
    try:
        mic_active, mic_app = read_mic_in_use()
        if mic_active:
            return {
                "is_meeting": True,
                "mic_active": True,
                "meeting_source": f"mic:{mic_app}" if mic_app else "mic",
            }

        # Check foreground title/exe first, then background processes & visible windows
        hit_fg = _match_meeting_title(fg_title)
        if hit_fg:
            return {"is_meeting": True, "mic_active": False, "meeting_source": hit_fg}
        if (fg_exe or "").lower() in MEETING_EXES:
            return {"is_meeting": True, "mic_active": False, "meeting_source": fg_exe.lower()}

        procs = _running_exe_names()
        for ex in MEETING_EXES:
            if ex in procs:
                return {"is_meeting": True, "mic_active": False, "meeting_source": ex}

        for title in _visible_window_titles():
            hit = _match_meeting_title(title)
            if hit:
                return {"is_meeting": True, "mic_active": False, "meeting_source": hit}

        return {"is_meeting": False, "mic_active": False, "meeting_source": ""}
    except Exception:
        return {"is_meeting": False, "mic_active": False, "meeting_source": ""}
