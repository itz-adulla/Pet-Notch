"""Active window title and process detection via ctypes (fails silently)."""

import ctypes
import os
from ctypes import wintypes

CODING_EXES = {
    "code.exe", "cursor.exe", "windsurf.exe", "antigravity.exe", "pycharm64.exe",
    "devenv.exe", "idea64.exe", "zed.exe", "sublime_text.exe",
    "windowsterminal.exe", "wt.exe", "powershell.exe", "cmd.exe",
}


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


def read_active_window():
    """Returns {title: str, exe: str, is_coding: bool}, failing silently."""
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd or hwnd == user32.GetShellWindow():
            return {"title": "", "exe": "", "is_coding": False}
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
        }
    except Exception:
        return {"title": "", "exe": "", "is_coding": False}
