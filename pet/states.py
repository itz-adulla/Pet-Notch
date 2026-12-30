"""Pet growth stages, XP rules, and state machine."""

import datetime as dt
import time

ALL_STATES = (
    "idle",
    "sleep",
    "meeting",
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
    "hydrate",
    "watching",
    "gaming",
    "ram_panic",
    "zoomies",
    "bossy",
    "mug_knock",
    "eye_rest",
)

STAGE_THRESHOLDS = (
    ("kitten", 0),
    ("young", 120),
    ("adult", 400),
)

DEFAULT_REACTION_TOGGLES = {
    "sleep": True,
    "meeting": True,
    "charging": True,
    "hydrate": True,
    "eye_rest": True,
    "costumes": True,
    "screen_aware": True,
    "chaos": True,
    "idle_life": True,
    "dance": True,
    "hot": True,
    "focus": True,
    "tired": True,
    "night": True,
    "eat": True,
    "window_focus": True,
}


MOOD_LABELS = {
    "idle": "Chill",
    "sleep": "Sleeping",
    "meeting": "In Call",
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
    "battery_full": "Charged",
    "hydrate": "Hydrate",
    "watching": "Watching",
    "gaming": "Gaming",
    "ram_panic": "RAM Panic!",
    "zoomies": "Zoomies!",
    "bossy": "Take Break!",
    "mug_knock": "Oops...",
    "eye_rest": "Look Away",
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
    """Evaluates current pet state from PC sensors, transient reactions, and toggles."""

    def __init__(self):
        self.transient_state = None
        self.transient_until = 0.0
        self.was_sleeping = False
        self.hot_since = 0.0

    def trigger(self, state, duration=3.0):
        self.transient_state = state
        self.transient_until = time.monotonic() + duration

    def evaluate(self, sensors_data, toggles, focus_active=False, ignored_days=0.0):
        now = time.monotonic()
        idle_sec = float(sensors_data.get("idle_seconds", 0.0))

        # 1. Highest priority: sleep (idle 5+ minutes); returning wakes gently
        if toggles.get("sleep", True):
            if idle_sec >= 300.0:
                self.was_sleeping = True
                return "sleep"
            if self.was_sleeping and idle_sec < 10.0:
                self.was_sleeping = False
                self.trigger("wake", duration=3.5)
                return "wake"

        # 2. Active call / mic usage -> calm quiet sitting pose
        if toggles.get("meeting", True) and sensors_data.get("is_meeting"):
            return "meeting"

        # 3. Transient reactions (love, eat, wake, charging, battery_full, hydrate)
        if self.transient_state and now < self.transient_until:
            return self.transient_state
        self.transient_state = None

        cpu = float(sensors_data.get("cpu_percent", 0.0))
        ram = float(sensors_data.get("ram_percent", 0.0))
        bat = sensors_data.get("battery_percent")
        plugged = bool(sensors_data.get("plugged_in", True))
        media_playing = bool(sensors_data.get("media_playing", False))
        is_coding = bool(sensors_data.get("is_coding", False))
        is_watching = bool(sensors_data.get("is_watching", False))
        is_gaming = bool(sensors_data.get("is_gaming", False))
        screen_on = toggles.get("screen_aware", True)
        chaos_on = toggles.get("chaos", True)
        hour = dt.datetime.now().hour

        # 4. Low battery (< 20% and unplugged) -> tired
        if toggles.get("tired", True) and bat is not None and not plugged and bat < 20:
            return "tired"

        # 4b. High RAM (>= 85%) -> squished under browser tabs
        if chaos_on and ram >= 85.0:
            return "ram_panic"

        # 5. Watching YouTube / Netflix / Movies -> popcorn (takes priority over generic media dance)
        if screen_on and is_watching:
            return "watching"

        # 6. Music / media playing -> dance
        if toggles.get("dance", True) and media_playing:
            return "dance"

        # 7. CPU sustained >= 85% -> hot (unless gaming, which shows headset + sweat)
        if toggles.get("hot", True) and cpu >= 85.0 and not (screen_on and is_gaming):
            if self.hot_since == 0.0:
                self.hot_since = now
            if now - self.hot_since >= 8.0:
                return "hot"
        else:
            self.hot_since = 0.0

        # 8. Gaming -> gaming headset (sweats if CPU >= 70%)
        if screen_on and is_gaming:
            return "gaming"

        # 9. Focus session running (manual timer or optional IDE window)
        if toggles.get("focus", True):
            if focus_active or (toggles.get("window_focus", True) and is_coding):
                return "focus"

        # 8. Late night (1am - 5am) -> night
        if toggles.get("night", True) and 1 <= hour < 5:
            return "night"

        # 9. Gentle sleepy/sad mood if ignored for multiple days (never dies)
        if ignored_days >= 3.0:
            return "sad"

        return "idle"
