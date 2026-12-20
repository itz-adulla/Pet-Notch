"""Lightweight Windows system sensors for Notch Pet."""

from sensors.cpu_battery import read_cpu_and_battery
from sensors.downloads import DownloadsWatcher
from sensors.gaming import GamingMonitor
from sensors.idle import is_cursor_in_notch, read_cursor_norm, read_cursor_side, read_idle_seconds
from sensors.media import MediaSessionReader
from sensors.meeting import read_meeting_status
from sensors.network import read_network_status
from sensors.window import read_active_window

__all__ = [
    "read_cpu_and_battery",
    "DownloadsWatcher",
    "GamingMonitor",
    "read_idle_seconds",
    "read_cursor_side",
    "read_cursor_norm",
    "is_cursor_in_notch",
    "MediaSessionReader",
    "read_meeting_status",
    "read_network_status",
    "read_active_window",
]
