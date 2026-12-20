"""Local-only gaming mode detection & performance-drop proxy (never hooks games)."""

import ctypes
import time

# Configurable default list of known game executables (lowercased).
# Unreal Engine builds ending in "-win64-shipping.exe" are also matched automatically.
DEFAULT_GAME_EXES = [
    "valorant.exe",
    "cs2.exe",
    "csgo.exe",
    "dota2.exe",
    "league of legends.exe",
    "overwatch.exe",
    "r5apex.exe",
    "apex_legends.exe",
    "minecraft.exe",
    "eldenring.exe",
    "cyberpunk2077.exe",
    "bg3.exe",
    "bg3_dx11.exe",
    "gta5.exe",
    "rdr2.exe",
    "helldivers2.exe",
    "rocketleague.exe",
    "hollow_knight.exe",
    "hades.exe",
    "hades2.exe",
    "celeste.exe",
    "stardew valley.exe",
    "factorio.exe",
    "balatro.exe",
    "robloxplayerbeta.exe",
    "genshinimpact.exe",
    "starrail.exe",
    "wow.exe",
    "ffxiv_dx11.exe",
    "destiny2.exe",
    "tslgame.exe",
]


class _PDH_FMT_COUNTERVALUE_ITEM_DOUBLE(ctypes.Structure):
    _fields_ = [
        ("szName", ctypes.c_wchar_p),
        ("CStatus", ctypes.c_ulong),
        ("padding", ctypes.c_ulong),
        ("doubleValue", ctypes.c_double),
    ]


class GpuLoadReader:
    """Reads Windows PDH 3D GPU Engine utilization without injecting or spawning tools."""

    _COUNTER_PATH = r"\GPU Engine(*engtype_3D)\Utilization Percentage"

    def __init__(self, refresh_sec=25.0):
        self._pdh = None
        self._query = None
        self._counter = None
        self._primed = False
        self._opened_at = 0.0
        self._refresh_sec = refresh_sec
        self._last_fg_exe = ""

    def _close(self):
        if self._pdh is not None and self._query:
            try:
                self._pdh.PdhCloseQuery(self._query)
            except Exception:
                pass
        self._query = None
        self._counter = None
        self._primed = False

    def _ensure_open(self):
        if self._pdh is None:
            self._pdh = ctypes.WinDLL("pdh")
        if self._query is not None:
            return True
        q = ctypes.c_void_p()
        c = ctypes.c_void_p()
        if self._pdh.PdhOpenQueryW(None, 0, ctypes.byref(q)) != 0:
            return False
        if self._pdh.PdhAddEnglishCounterW(q, self._COUNTER_PATH, 0, ctypes.byref(c)) != 0:
            self._pdh.PdhCloseQuery(q)
            return False
        self._query = q
        self._counter = c
        self._primed = False
        self._opened_at = time.monotonic()
        return True

    def read(self, fg_exe=""):
        """Returns aggregate 3D GPU utilization percentage [0..100], or None on failure."""
        try:
            now = time.monotonic()
            # Re-open periodically or on app switch so new game PIDs appear in PDH wildcards
            if self._query is not None and (
                (now - self._opened_at) >= self._refresh_sec
                or (fg_exe and fg_exe != self._last_fg_exe)
            ):
                self._close()
            self._last_fg_exe = fg_exe

            if not self._ensure_open():
                return None

            if self._pdh.PdhCollectQueryData(self._query) != 0:
                self._close()
                return None

            if not self._primed:
                self._primed = True
                return 0.0

            buf_sz = ctypes.c_ulong(0)
            item_cnt = ctypes.c_ulong(0)
            self._pdh.PdhGetFormattedCounterArrayW(
                self._counter, 0x00000200, ctypes.byref(buf_sz), ctypes.byref(item_cnt), None
            )
            if buf_sz.value == 0 or item_cnt.value == 0:
                return 0.0

            raw = (ctypes.c_ubyte * buf_sz.value)()
            rc = self._pdh.PdhGetFormattedCounterArrayW(
                self._counter, 0x00000200, ctypes.byref(buf_sz), ctypes.byref(item_cnt), raw
            )
            if rc != 0:
                return None

            arr = ctypes.cast(raw, ctypes.POINTER(_PDH_FMT_COUNTERVALUE_ITEM_DOUBLE))
            by_luid = {}
            for idx in range(item_cnt.value):
                item = arr[idx]
                if item.CStatus != 0:
                    continue
                name = item.szName or ""
                # Group by adapter LUID so iGPU + dGPU engines don't double-count
                luid_key = "default"
                pos = name.find("luid_")
                if pos != -1:
                    end = name.find("_phys", pos)
                    luid_key = name[pos:end] if end != -1 else name[pos:]
                by_luid[luid_key] = by_luid.get(luid_key, 0.0) + max(0.0, float(item.doubleValue))

            if not by_luid:
                return 0.0
            return max(0.0, min(100.0, max(by_luid.values())))
        except Exception:
            self._close()
            return None

    def close(self):
        self._close()


class GamingMonitor:
    """Evaluates gaming state & CPU/GPU performance-drop proxy without injecting."""

    def __init__(self, game_exes=None):
        self.game_exes = set(DEFAULT_GAME_EXES)
        if game_exes:
            self.game_exes.update(str(e).lower() for e in game_exes if e)
        self.gpu_reader = GpuLoadReader()
        self.gpu_high_since = 0.0
        self.stress_since = 0.0
        self.very_high_since = 0.0
        self.base_cpu = 0.0
        self.base_gpu = 0.0

    def update_game_list(self, custom_list):
        self.game_exes = set(DEFAULT_GAME_EXES)
        if isinstance(custom_list, (list, tuple, set)):
            self.game_exes.update(str(e).strip().lower() for e in custom_list if str(e).strip())

    def _is_known_game(self, exe):
        ex = (exe or "").lower()
        if not ex:
            return False
        if ex in self.game_exes:
            return True
        if ex.endswith("-win64-shipping.exe") or ex.endswith("-win64-test.exe"):
            return True
        return False

    def poll(self, fg_exe="", is_fullscreen=False, cpu_percent=0.0):
        """Returns {is_gaming, gpu_percent, gaming_stress (0=calm,1=twitch,2=sweat)}."""
        try:
            now = time.monotonic()
            gpu_pct = self.gpu_reader.read(fg_exe=fg_exe)
            gpu = float(gpu_pct) if gpu_pct is not None else 0.0
            cpu = float(cpu_percent or 0.0)

            if gpu >= 65.0:
                if self.gpu_high_since == 0.0:
                    self.gpu_high_since = now
            else:
                self.gpu_high_since = 0.0

            sustained_gpu = (self.gpu_high_since > 0.0 and (now - self.gpu_high_since) >= 10.0)
            is_gaming = bool(self._is_known_game(fg_exe) or is_fullscreen or sustained_gpu)

            # Performance-drop proxy (no game hooking): sudden CPU/GPU spikes or sustained high load
            cpu_spike = (cpu >= 75.0 and (cpu - self.base_cpu) >= 25.0)
            gpu_spike = (gpu >= 82.0 and (gpu - self.base_gpu) >= 25.0)
            high_load = (cpu >= 80.0 or gpu >= 85.0)
            very_high_load = (cpu >= 88.0 or gpu >= 92.0)

            self.base_cpu = self.base_cpu * 0.75 + cpu * 0.25
            self.base_gpu = self.base_gpu * 0.75 + gpu * 0.25

            stress = 0
            if is_gaming:
                if high_load:
                    if self.stress_since == 0.0:
                        self.stress_since = now
                else:
                    self.stress_since = 0.0

                if very_high_load:
                    if self.very_high_since == 0.0:
                        self.very_high_since = now
                else:
                    self.very_high_since = 0.0

                if self.very_high_since > 0.0 and (now - self.very_high_since) >= 14.0:
                    stress = 2  # escalate: nervous tail twitch + sweat drop
                elif cpu_spike or gpu_spike or (self.stress_since > 0.0 and (now - self.stress_since) >= 8.0):
                    stress = 1  # proxy perf drop -> nervous tail twitch
            else:
                self.stress_since = 0.0
                self.very_high_since = 0.0

            return {
                "is_gaming": is_gaming,
                "gpu_percent": gpu,
                "gaming_stress": stress,
            }
        except Exception:
            return {"is_gaming": False, "gpu_percent": 0.0, "gaming_stress": 0}

    def close(self):
        self.gpu_reader.close()
