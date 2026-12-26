"""CPU and battery sensors using psutil with Win32 ctypes fallback."""

import ctypes
from ctypes import wintypes

try:
    import psutil  # type: ignore
except ImportError:
    psutil = None


class _FILETIME(ctypes.Structure):
    _fields_ = [("lo", wintypes.DWORD), ("hi", wintypes.DWORD)]

    def value(self):
        return (self.hi << 32) | self.lo


class _SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [
        ("ACLineStatus", ctypes.c_ubyte),
        ("BatteryFlag", ctypes.c_ubyte),
        ("BatteryLifePercent", ctypes.c_ubyte),
        ("SystemStatusFlag", ctypes.c_ubyte),
        ("BatteryLifeTime", wintypes.DWORD),
        ("BatteryFullLifeTime", wintypes.DWORD),
    ]


_last_times = None


def _ctypes_cpu_percent():
    global _last_times
    try:
        idle, kernel, user = _FILETIME(), _FILETIME(), _FILETIME()
        if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
            return 0.0
        now = (idle.value(), kernel.value() + user.value())
        prev, _last_times = _last_times, now
        if prev is None or now[1] == prev[1]:
            return 0.0
        busy = (now[1] - prev[1]) - (now[0] - prev[0])
        return max(0.0, min(100.0, 100.0 * busy / (now[1] - prev[1])))
    except Exception:
        return 0.0


def _ctypes_battery():
    try:
        st = _SYSTEM_POWER_STATUS()
        if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(st)):
            return None, True
        has_battery = not (st.BatteryFlag & 128) and st.BatteryFlag != 255
        if not has_battery:
            return None, True
        pct = int(st.BatteryLifePercent) if st.BatteryLifePercent <= 100 else None
        plugged = st.ACLineStatus == 1
        return pct, plugged
    except Exception:
        return None, True


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", wintypes.DWORD),
        ("dwMemoryLoad", wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def _ctypes_ram_percent():
    try:
        ms = _MEMORYSTATUSEX()
        ms.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms)):
            return float(max(0, min(100, int(ms.dwMemoryLoad))))
        return 0.0
    except Exception:
        return 0.0


def read_cpu_and_battery():
    """Returns dict: {cpu_percent: float, battery_percent: int|None, plugged_in: bool}."""
    cpu = 0.0
    bat_pct = None
    plugged = True

    if psutil is not None:
        try:
            cpu = float(psutil.cpu_percent(interval=None))
        except Exception:
            cpu = _ctypes_cpu_percent()
        try:
            bat = psutil.sensors_battery()
            if bat is not None:
                bat_pct = int(round(bat.percent))
                plugged = bool(bat.power_plugged)
        except Exception:
            bat_pct, plugged = _ctypes_battery()
    else:
        cpu = _ctypes_cpu_percent()
        bat_pct, plugged = _ctypes_battery()

    return {
        "cpu_percent": max(0.0, min(100.0, cpu)),
        "battery_percent": bat_pct,
        "plugged_in": plugged,
        "ram_percent": _ctypes_ram_percent(),
    }
