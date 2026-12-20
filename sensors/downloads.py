"""Read-only Windows Downloads folder watcher (never reads, opens, or moves files)."""

import ctypes
import os
import time
import uuid

PARTIAL_EXTS = (".crdownload", ".part", ".tmp", ".download", ".opdownload", ".partial")
_FOLDERID_DOWNLOADS = uuid.UUID("374DE290-123F-4565-9164-39C4925E467B").bytes_le


def get_downloads_dir():
    """Resolves the Windows Downloads Known Folder path, falling back to ~/Downloads."""
    try:
        ptr = ctypes.c_wchar_p()
        rc = ctypes.windll.shell32.SHGetKnownFolderPath(_FOLDERID_DOWNLOADS, 0, None, ctypes.byref(ptr))
        if rc == 0 and ptr.value:
            path = str(ptr.value)
            ctypes.windll.ole32.CoTaskMemFree(ptr)
            if os.path.isdir(path):
                return path
    except Exception:
        pass
    return os.path.join(os.path.expanduser("~"), "Downloads")


class DownloadsWatcher:
    """Detects newly finished downloads with 2s size-stability & multi-file debounce."""

    def __init__(self, stable_sec=2.0, debounce_sec=8.0):
        self.folder = get_downloads_dir()
        self.stable_sec = stable_sec
        self.debounce_sec = debounce_sec
        self.seen = set()
        self.pending = {}  # filename -> (size, first_stable_mono)
        self.initialized = False
        self.last_trigger_ts = 0.0

    def poll(self):
        """Returns newly completed filename (or None). Read-only scandir; debounced."""
        try:
            if not self.folder or not os.path.isdir(self.folder):
                return None

            entries = {}
            with os.scandir(self.folder) as it:
                for entry in it:
                    name = entry.name
                    if name.startswith(".") or name.lower() == "desktop.ini":
                        continue
                    try:
                        if not entry.is_file():
                            continue
                        st = entry.stat()
                        entries[name] = (st.st_size, st.st_mtime)
                    except OSError:
                        continue

            if not self.initialized:
                self.seen = set(entries.keys())
                self.initialized = True
                return None

            now_mono = time.monotonic()
            now_wall = time.time()
            completed = []

            for name, (sz, mtime) in entries.items():
                if name in self.seen:
                    continue
                if name.lower().endswith(PARTIAL_EXTS):
                    continue
                prev = self.pending.get(name)
                if prev is None or prev[0] != sz:
                    self.pending[name] = (sz, now_mono)
                elif (now_mono - prev[1]) >= self.stable_sec and (now_wall - mtime) < 120.0:
                    completed.append(name)

            # Remove disappeared pending items
            for k in list(self.pending.keys()):
                if k not in entries:
                    self.pending.pop(k, None)

            if not completed:
                return None

            # Mark all simultaneously finished files as seen so 10 files produce 1 reaction
            for name in completed:
                self.seen.add(name)
                self.pending.pop(name, None)

            if (now_mono - self.last_trigger_ts) >= self.debounce_sec:
                self.last_trigger_ts = now_mono
                return completed[0]
            return None
        except Exception:
            return None
