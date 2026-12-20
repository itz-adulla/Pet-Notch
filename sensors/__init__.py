"""Lightweight Windows system sensors for Notch Pet."""

from sensors.cpu_battery import read_cpu_and_battery
from sensors.idle import is_cursor_in_notch, read_cursor_side, read_idle_seconds
from sensors.media import MediaSessionReader
from sensors.system_context import read_meeting_active, read_mic_in_use
from sensors.window import read_active_window

__all__ = [
    "read_cpu_and_battery",
    "read_idle_seconds",
    "read_cursor_side",
    "is_cursor_in_notch",
    "MediaSessionReader",
    "read_meeting_active",
    "read_mic_in_use",
    "read_active_window",
]
