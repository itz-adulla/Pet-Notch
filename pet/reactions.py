"""Temporary system reactions: battery/charging, Wi-Fi/internet drops, and downloads."""

import time

NET_DROP_DEBOUNCE_SEC = 3.0   # connection must stay down 3s before reacting
NET_DROP_BUBBLE_SWITCH = 10.0  # switch '?' -> '...' after 10s


class SystemReactionController:
    """Tracks local battery, network, and download transitions into temporary reactions."""

    def __init__(self):
        self.prev_plugged = None
        self.prev_bat_pct = None
        self.net_down_since = 0.0
        self.net_reacted_drop = False
        self.was_net_down = False

        self.active_reaction = None
        self.started_at = 0.0
        self.until = 0.0

    def trigger(self, name, duration=4.0):
        now = time.monotonic()
        self.active_reaction = name
        self.started_at = now
        self.until = now + duration

    def update(self, sensors_data, toggles):
        """Evaluates sensors and returns (reaction_name_or_None, age_sec, progress_01, critical_low_bat)."""
        now = time.monotonic()

        bat = sensors_data.get("battery_percent")
        plugged = bool(sensors_data.get("plugged_in", True))
        critical_low_bat = (bat is not None and not plugged and bat <= 10)

        # 1. Battery & charging transitions (skip desktop PCs where bat is None)
        if bat is not None and toggles.get("tired", True):
            if self.prev_plugged is False and plugged:
                self.trigger("charging", duration=4.4)
            elif self.prev_bat_pct is not None and plugged and self.prev_bat_pct < 99 and bat >= 99:
                self.trigger("battery_full", duration=4.0)
            self.prev_plugged = plugged
            self.prev_bat_pct = bat

        # 2. Local Wi-Fi / internet drop & reconnect (3s loss debounce)
        net_ok = bool(sensors_data.get("net_connected", True))
        if not net_ok:
            if self.net_down_since == 0.0:
                self.net_down_since = now
            down_for = now - self.net_down_since
            if down_for >= NET_DROP_DEBOUNCE_SEC:
                self.was_net_down = True
                if not self.net_reacted_drop:
                    self.net_reacted_drop = True
                    self.trigger("net_drop", duration=15.0)
        else:
            self.net_down_since = 0.0
            self.net_reacted_drop = False
            if self.was_net_down:
                self.was_net_down = False
                self.trigger("net_reconnect", duration=3.5)

        # 3. Completed download trigger
        if sensors_data.get("download_done") and toggles.get("downloads", True):
            self.trigger("download_done", duration=5.2)

        if self.active_reaction:
            if now >= self.until:
                self.active_reaction = None
            else:
                age = max(0.0, now - self.started_at)
                dur = max(0.1, self.until - self.started_at)
                return self.active_reaction, age, min(1.0, age / dur), critical_low_bat

        return None, 0.0, 0.0, critical_low_bat
