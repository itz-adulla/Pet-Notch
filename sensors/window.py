"""Active window title and process detection via ctypes (fails silently)."""

import ctypes
import os
from ctypes import wintypes

CODING_EXES = {
    "code.exe", "cursor.exe", "windsurf.exe", "antigravity.exe", "pycharm64.exe",
    "devenv.exe", "idea64.exe", "zed.exe", "sublime_text.exe",
    "windowsterminal.exe", "wt.exe", "powershell.exe", "cmd.exe",
}

VIDEO_EXES = {
    "vlc.exe", "mpv.exe", "mpc-hc64.exe", "mpc-hc.exe",
    "potplayermini64.exe", "potplayermini.exe", "video.ui.exe",
}

VIDEO_TITLE_KEYWORDS = (
    "youtube", "netflix", "twitch", "disney+", "prime video",
    "hulu", "crunchyroll", "plex", "vimeo",
)

GAME_EXES = {
    "minecraft.exe", "javaw.exe", "robloxplayerbeta.exe", "valorant-win64-shipping.exe",
    "fortniteclient-win64-shipping.exe", "cs2.exe", "dota2.exe", "eldenring.exe",
    "cyberpunk2077.exe", "witcher3.exe", "gta5.exe", "rocketleague.exe",
    "r5apex.exe", "overwatch.exe", "genshinimpact.exe", "starrail.exe",
    "terraria.exe", "stardew valley.exe", "hollow_knight.exe", "hades.exe",
    "hades2.exe", "balatro.exe", "helldivers2.exe", "palworld-win64-shipping.exe",
}

_NON_GAME_EXES = CODING_EXES | VIDEO_EXES | {
    "explorer.exe", "fenn.exe", "chrome.exe", "msedge.exe", "firefox.exe",
    "brave.exe", "opera.exe", "vivaldi.exe", "arc.exe", "discord.exe",
    "slack.exe", "teams.exe", "ms-teams.exe", "zoom.exe", "spotify.exe",
    "notion.exe", "obsidian.exe", "notepad.exe", "applicationframehost.exe",
    "shellexperiencehost.exe", "searchhost.exe", "taskmgr.exe", "dwm.exe",
}


_k32 = ctypes.windll.kernel32
_u32 = ctypes.windll.user32

_k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
_k32.OpenProcess.restype = wintypes.HANDLE
_k32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
_k32.QueryFullProcessImageNameW.restype = wintypes.BOOL
_k32.CloseHandle.argtypes = [wintypes.HANDLE]
_k32.CloseHandle.restype = wintypes.BOOL

_u32.GetForegroundWindow.argtypes = []
_u32.GetForegroundWindow.restype = wintypes.HWND
_u32.GetShellWindow.argtypes = []
_u32.GetShellWindow.restype = wintypes.HWND
_u32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
_u32.GetWindowTextLengthW.restype = ctypes.c_int
_u32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_u32.GetWindowTextW.restype = ctypes.c_int
_u32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
_u32.GetWindowThreadProcessId.restype = wintypes.DWORD
_u32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
_u32.GetWindowRect.restype = wintypes.BOOL


def _exe_from_pid(pid):
    handle = _k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(520)
        size = wintypes.DWORD(520)
        if _k32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            return os.path.basename(buf.value).lower()
        return ""
    finally:
        _k32.CloseHandle(handle)


def _is_fullscreen(hwnd):
    try:
        rc = wintypes.RECT()
        if not _u32.GetWindowRect(hwnd, ctypes.byref(rc)):
            return False
        sw = _u32.GetSystemMetrics(0)
        sh = _u32.GetSystemMetrics(1)
        return (rc.right - rc.left) >= (sw - 4) and (rc.bottom - rc.top) >= (sh - 4)
    except Exception:
        return False


def read_active_window():
    """Returns {title, exe, is_coding, is_watching, is_gaming}, failing silently."""
    try:
        hwnd = _u32.GetForegroundWindow()
        if not hwnd or hwnd == _u32.GetShellWindow():
            return {"title": "", "exe": "", "is_coding": False, "is_watching": False, "is_gaming": False}
        length = _u32.GetWindowTextLengthW(hwnd)
        title = ""
        if length > 0:
            buf = ctypes.create_unicode_buffer(length + 1)
            _u32.GetWindowTextW(hwnd, buf, length + 1)
            title = buf.value
        pid = wintypes.DWORD()
        _u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        exe = _exe_from_pid(pid.value) if pid.value else ""
        t_low = title.lower()
        is_coding = exe in CODING_EXES
        is_watching = (exe in VIDEO_EXES) or (not is_coding and any(k in t_low for k in VIDEO_TITLE_KEYWORDS))
        is_gaming = (not is_coding) and (
            (exe in GAME_EXES) or (bool(exe) and exe not in _NON_GAME_EXES and not is_watching and _is_fullscreen(hwnd))
        )
        return {
            "title": title,
            "exe": exe,
            "is_coding": is_coding,
            "is_watching": is_watching,
            "is_gaming": is_gaming,
        }
    except Exception:
        return {"title": "", "exe": "", "is_coding": False, "is_watching": False, "is_gaming": False}
