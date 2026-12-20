"""Pet growth stages, XP rules, and state machine with priority order."""

import datetime as dt
import time

ALL_STATES = (
    "idle",
    "sleep",
    "meeting",
    "gaming",
    "wake",
    "dance",
    "hot",
    "focus",
    "love",
    "tired",
    "night",
    "eat",
    "sad",
    "charging",
    "battery_full",
    "net_drop",
    "net_reconnect",
    "download_done",
)

STAGE_THRESHOLDS = (
    ("kitten", 0),
    ("young", 120),
    ("adult", 400),
)

DEFAULT_REACTION_TOGGLES = {
    "sleep": True,
    "meeting": True,
    "gaming": True,
    "dance": True,
    "hot": True,
    "focus": True,
    "tired": True,
    "night": True,
    "eat": True,
    "downloads": True,
    "window_focus": True,
}


MOOD_LABELS = {
    "idle": "Chill",
    "sleep": "Sleeping",
    "meeting": "In Meeting",
    "gaming": "Gaming",
    "wake": "Perky",
    "dance": "Vibing",
    "hot": "Overheating",
    "focus": "Focused",
    "love": "Affectionate",
    "tired": "Low Battery",
    "night": "Late Night",
    "eat": "Snack Time",
    "sad": "Misses You",
    "charging": "Charging",
    "battery_full": "Charged!",
    "net_drop": "Offline?",
    "net_reconnect": "Back Online!",
    "download_done": "Delivered!",
}


def mood_label(state):
    """Human-readable mood label for a pet state."""
    return MOOD_LABELS.get(state, "Chill")


def compute_stage(xp):
    """Returns 'kitten', 'young', or 'adult' from accumulated XP."""
    stage = "kitten"
    for name, req in STAGE_THRESHOLDS:
        if xp >= req:
            stage = name
    return stage


def xp_for_next_stage(xp):
    """Returns (current_floor, next_target) for progress display."""
    if xp < 120:
        return 0, 120
    if xp < 400:
        return 120, 400
    return 400, 400


class PetStateMachine:
    """Evaluates current pet state: sleep > meeting > system reactions > gaming > other states."""

    def __init__(self):
        self.transient_state = None
        self.transient_until = 0.0
        self.was_sleeping = False
        self.hot_since = 0.0

    def trigger(self, state, duration=3.0):
        self.transient_state = state
        self.transient_until = time.monotonic() + duration

    def evaluate(self, sensors_data, toggles, focus_active=False, ignored_days=0.0, sys_reaction=None):
        now = time.monotonic()
        idle_sec = float(sensors_data.get("idle_seconds", 0.0))

        # 1. Highest priority: sleep (idle 5+ minutes) — santa cap overrides all
        if toggles.get("sleep", True):
            if idle_sec >= 300.0:
                self.was_sleeping = True
                return "sleep"
            if self.was_sleeping and idle_sec < 10.0:
                self.was_sleeping = False
                self.trigger("wake", duration=3.5)
                return "wake"

        # 2. Meeting mode (mic active or conferencing app/tab running)
        if toggles.get("meeting", True) and sensors_data.get("is_meeting"):
            return "meeting"

        # 3. Explicit transient interactions (love, eat, wake, debug idle)
        if self.transient_state and now < self.transient_until:
            return self.transient_state
        self.transient_state = None

        # 4. Temporary system reactions (charging, battery_full, net_drop, net_reconnect, download_done)
        if sys_reaction:
            return sys_reaction

        # 5. Gaming mode (known game, fullscreen app, or sustained high GPU load)
        if toggles.get("gaming", True) and sensors_data.get("is_gaming"):
            return "gaming"

        cpu = float(sensors_data.get("cpu_percent", 0.0))
        bat = sensors_data.get("battery_percent")
        plugged = bool(sensors_data.get("plugged_in", True))
        media_playing = bool(sensors_data.get("media_playing", False))
        is_coding = bool(sensors_data.get("is_coding", False))
        hour = dt.datetime.now().hour

        # 6. Low battery (< 20% and unplugged) -> tired (shaking at <= 10%)
        if toggles.get("tired", True) and bat is not None and not plugged and bat < 20:
            return "tired"

        # 6. Music / media playing -> dance
        if toggles.get("dance", True) and media_playing:
            return "dance"

        # 7. CPU sustained > 85% -> hot
        if toggles.get("hot", True) and cpu >= 85.0:
            if self.hot_since == 0.0:
                self.hot_since = now
            if now - self.hot_since >= 8.0:
                return "hot"
        else:
            self.hot_since = 0.0

        # 8. Focus session running (manual timer or optional IDE window)
        if toggles.get("focus", True):
            if focus_active or (toggles.get("window_focus", True) and is_coding):
                return "focus"

        # 9. Late night (1am - 5am) -> night
        if toggles.get("night", True) and 1 <= hour < 5:
            return "night"

        # 10. Gentle sleepy/sad mood if ignored for multiple days
        if ignored_days >= 3.0:
            return "sad"

        return "idle"
