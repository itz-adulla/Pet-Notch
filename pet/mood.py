"""Lasting mood system (0-100), decay/gain hooks, reunion check, and 500ms visual blender."""

import time

DEFAULT_MOOD_SCORE = 65.0
DECAY_INTERVAL_SEC = 20 * 60.0  # 1 point per 20 minutes of active PC time without interaction
REUNION_ABSENCE_SEC = 12 * 3600.0
MOOD_BLEND_DURATION = 0.50      # 500 ms smooth visual transition between moods

MOOD_TARGETS = {
    "sulking": {
        "facing_away": 1.0,
        "slump": 0.65,
        "ear_droop_add": 0.70,
        "tail_speed_mult": 0.40,
        "happy_blend": 0.0,
        "look_around": 0.0,
        "blink_mult": 1.2,
    },
    "bored": {
        "facing_away": 0.0,
        "slump": 1.0,
        "ear_droop_add": 0.28,
        "tail_speed_mult": 0.65,
        "happy_blend": 0.0,
        "look_around": 1.0,
        "blink_mult": 1.85,
    },
    "content": {
        "facing_away": 0.0,
        "slump": 0.0,
        "ear_droop_add": 0.0,
        "tail_speed_mult": 1.0,
        "happy_blend": 0.0,
        "look_around": 0.0,
        "blink_mult": 1.0,
    },
    "happy": {
        "facing_away": 0.0,
        "slump": 0.0,
        "ear_droop_add": -0.05,
        "tail_speed_mult": 0.78,
        "happy_blend": 1.0,
        "look_around": 0.0,
        "blink_mult": 1.1,
    },
}


def _clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def _ease_in_out(t):
    t = _clamp(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def mood_label_from_score(score):
    """Maps 0-100 mood score to sulking, bored, content, or happy."""
    s = float(score)
    if s <= 20.0:
        return "sulking"
    if s <= 40.0:
        return "bored"
    if s <= 70.0:
        return "content"
    return "happy"


def add_mood(data, amount):
    """Public hook to adjust lasting mood (0-100). Never exceeds [0, 100]."""
    cur = float(data.get("mood_score", DEFAULT_MOOD_SCORE))
    nxt = _clamp(cur + float(amount), 0.0, 100.0)
    data["mood_score"] = round(nxt, 2)
    data["mood_label"] = mood_label_from_score(nxt)
    if amount > 0:
        data["last_interaction_ts"] = time.time()
        data["mood_decay_bucket_sec"] = 0.0
    return data["mood_score"]


def decay_mood_active(data, active_dt_sec):
    """Decays mood by 1 point per 20 minutes of active PC time with no interaction."""
    if active_dt_sec <= 0.0:
        return False
    bucket = float(data.get("mood_decay_bucket_sec", 0.0)) + active_dt_sec
    if bucket < DECAY_INTERVAL_SEC:
        data["mood_decay_bucket_sec"] = bucket
        return False

    points = int(bucket // DECAY_INTERVAL_SEC)
    data["mood_decay_bucket_sec"] = bucket - points * DECAY_INTERVAL_SEC
    cur = float(data.get("mood_score", DEFAULT_MOOD_SCORE))
    nxt = max(0.0, cur - points)
    data["mood_score"] = round(nxt, 2)
    data["mood_label"] = mood_label_from_score(nxt)
    return nxt != cur


def check_reunion_kind(data):
    """On startup after >= 12h away, returns 'reunion_joy' or 'reunion_nudge', else None."""
    last_ts = float(data.get("last_active_ts") or time.time())
    away = time.time() - last_ts
    if away < REUNION_ABSENCE_SEC:
        return None
    score = float(data.get("mood_score", DEFAULT_MOOD_SCORE))
    return "reunion_nudge" if score <= 20.0 else "reunion_joy"


class MoodBlender:
    """Blends visual mood parameters smoothly over ~500 ms."""

    def __init__(self, initial_label="content"):
        self.from_label = initial_label if initial_label in MOOD_TARGETS else "content"
        self.to_label = self.from_label
        self.blend_start = time.monotonic()
        self.blend_t = 1.0
        self.current = dict(MOOD_TARGETS[self.to_label])

    def set_mood(self, label):
        if label not in MOOD_TARGETS:
            label = "content"
        if label != self.to_label:
            self.from_label = self.to_label
            self.to_label = label
            self.blend_start = time.monotonic()
            self.blend_t = 0.0

    def is_blending(self):
        return self.blend_t < 1.0

    def step(self):
        now = time.monotonic()
        if self.blend_t < 1.0:
            self.blend_t = _clamp((now - self.blend_start) / MOOD_BLEND_DURATION, 0.0, 1.0)
        k = _ease_in_out(self.blend_t)
        src = MOOD_TARGETS[self.from_label]
        dst = MOOD_TARGETS[self.to_label]
        for key in src:
            self.current[key] = src[key] + (dst[key] - src[key]) * k
        return dict(self.current)
