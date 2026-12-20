"""Active window title, process, and fullscreen detection via ctypes (fails silently)."""

import ctypes
import os
from ctypes import wintypes

CODING_EXES = {
    "code.exe", "cursor.exe", "windsurf.exe", "antigravity.exe", "pycharm64.exe",
    "devenv.exe", "idea64.exe", "zed.exe", "sublime_text.exe",
    "windowsterminal.exe", "wt.exe", "powershell.exe", "cmd.exe",
}

_SHELL_EXES = frozenset({
    "explorer.exe", "searchhost.exe", "shellexperiencehost.exe",
    "startmenuexperiencehost.exe", "lockapp.exe", "fenn.exe",
})
_SHELL_CLASSES = frozenset({"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"})
_GWL_STYLE = -16
_WS_CAPTION = 0x00C00000
_MONITOR_DEFAULTTONEAREST = 2


class _MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
    ]


def _exe_from_pid(pid):
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(520)
        size = wintypes.DWORD(520)
        if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            return os.path.basename(buf.value).lower()
        return ""
    finally:
        kernel32.CloseHandle(handle)


def _is_fullscreen_window(user32, hwnd, exe):
    """Returns True if a non-shell foreground window covers its entire monitor."""
    try:
        if exe in _SHELL_EXES or not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
            return False
        cls_buf = ctypes.create_unicode_buffer(64)
        if user32.GetClassNameW(hwnd, cls_buf, 64) and cls_buf.value in _SHELL_CLASSES:
            return False

        rect = wintypes.RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return False
        mon = user32.MonitorFromWindow(hwnd, _MONITOR_DEFAULTTONEAREST)
        if not mon:
            return False
        mi = _MONITORINFO()
        mi.cbSize = ctypes.sizeof(_MONITORINFO)
        if not user32.GetMonitorInfoW(mon, ctypes.byref(mi)):
            return False

        m = mi.rcMonitor
        w = mi.rcWork
        covers_mon = (
            rect.left <= m.left + 1
            and rect.top <= m.top + 1
            and rect.right >= m.right - 1
            and rect.bottom >= m.bottom - 1
        )
        if not covers_mon:
            return False

        # If taskbar is visible (rcWork != rcMonitor), maximized windows stop above taskbar
        # (unless extending only by DWM shadow); borderless/fullscreen windows cover rcMonitor.
        if (m.bottom - w.bottom) > 4 or (m.top - w.top) < -4:
            return rect.bottom >= m.bottom - 1 and abs(rect.left - m.left) <= 2

        # Auto-hide taskbar fallback: exclude standard titled maximized DWM frames (-7/-8px inset)
        style = user32.GetWindowLongW(hwnd, _GWL_STYLE)
        has_caption = (style & _WS_CAPTION) == _WS_CAPTION
        if not has_caption:
            return True
        return abs(rect.left - m.left) <= 2 and abs(rect.right - m.right) <= 2
    except Exception:
        return False


def read_active_window():
    """Returns {title, exe, is_coding, is_fullscreen}, failing silently."""
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd or hwnd == user32.GetShellWindow():
            return {"title": "", "exe": "", "is_coding": False, "is_fullscreen": False}
        length = user32.GetWindowTextLengthW(hwnd)
        title = ""
        if length > 0:
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            title = buf.value
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        exe = _exe_from_pid(pid.value) if pid.value else ""
        return {
            "title": title,
            "exe": exe,
            "is_coding": exe in CODING_EXES,
            "is_fullscreen": _is_fullscreen_window(user32, hwnd, exe),
        }
    except Exception:
        return {"title": "", "exe": "", "is_coding": False, "is_fullscreen": False}
