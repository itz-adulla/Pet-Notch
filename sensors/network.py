"""Local-only Wi-Fi / internet connectivity sensor (zero pings or network traffic)."""

import ctypes
import uuid

try:
    import psutil  # type: ignore
except ImportError:
    psutil = None

_CLSID_NLM = uuid.UUID("DCB00C01-570F-4A9B-8D69-199FDBA5723B").bytes_le
_IID_NLM = uuid.UUID("DCB00000-570F-4A9B-8D69-199FDBA5723B").bytes_le
_NLM_INTERNET_MASK = 0x0040 | 0x0400  # IPV4_INTERNET | IPV6_INTERNET


def _active_interface_up():
    """Checks psutil.net_if_stats() for any non-loopback interface being up."""
    if psutil is None:
        return True
    try:
        stats = psutil.net_if_stats()
        for name, st in stats.items():
            low = name.lower()
            if "loopback" in low or low == "lo":
                continue
            if st.isup:
                return True
        return False
    except Exception:
        return True


def _windows_nlm_connectivity():
    """Reads INetworkListManager::GetConnectivity locally via Windows COM."""
    try:
        ole32 = ctypes.OleDLL("ole32")
        try:
            ole32.CoInitializeEx(None, 2)
        except OSError:
            pass
        clsid = (ctypes.c_ubyte * 16).from_buffer_copy(_CLSID_NLM)
        iid = (ctypes.c_ubyte * 16).from_buffer_copy(_IID_NLM)
        ptr = ctypes.c_void_p()
        hr = ole32.CoCreateInstance(ctypes.byref(clsid), None, 1 | 4, ctypes.byref(iid), ctypes.byref(ptr))
        if hr != 0 or not ptr.value:
            return None
        try:
            vtbl = ctypes.cast(ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            fn_conn = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(ctypes.c_int))(vtbl[13])
            val = ctypes.c_int()
            if fn_conn(ptr, ctypes.byref(val)) == 0:
                return int(val.value)
            return None
        finally:
            ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vtbl[2])(ptr)
    except Exception:
        return None


def read_network_status():
    """Returns {connected: bool, internet: bool, iface_up: bool, nlm: int|None} locally."""
    try:
        iface_up = _active_interface_up()
        nlm = _windows_nlm_connectivity()
        if nlm is not None:
            has_internet = bool(nlm & _NLM_INTERNET_MASK)
            connected = iface_up and has_internet
        else:
            has_internet = iface_up
            connected = iface_up
        return {
            "connected": bool(connected),
            "internet": bool(has_internet),
            "iface_up": bool(iface_up),
            "nlm": nlm,
        }
    except Exception:
        return {"connected": True, "internet": True, "iface_up": True, "nlm": None}
