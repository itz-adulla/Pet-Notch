"""Idle random behaviors (groom, tail_chase, stretch, knock) & startup reunion."""

import random
import time

IDLE_BEHAVIORS = ("groom", "tail_chase", "stretch", "knock")
REUNION_BEHAVIORS = ("reunion_joy", "reunion_nudge")

BEHAVIOR_DURATIONS = {
    "groom": 3.4,
    "tail_chase": 4.0,
    "stretch": 3.4,
    "knock": 4.2,
    "reunion_joy": 3.6,
    "reunion_nudge": 3.6,
}

EASE_EDGE_SEC = 0.28  # 280 ms smooth ease-in and ease-out


def _clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def _ease_in_out(t):
    t = _clamp(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


class BehaviorController:
    """Schedules random idle behaviors every 20-60s and supports instant cancel."""

    def __init__(self, min_gap=20.0, max_gap=60.0):
        self.min_gap = min_gap
        self.max_gap = max_gap
        self.active = None
        self.started_at = 0.0
        self.duration = 0.0
        self.last_behavior = None
        self.next_at = time.monotonic() + random.uniform(self.min_gap, self.max_gap)
        self.interact_cooldown_until = 0.0

    def note_interaction(self, cooldown=3.5):
        """Cancels any active idle behavior immediately and postpones next random roll."""
        if self.active in IDLE_BEHAVIORS:
            self.active = None
        now = time.monotonic()
        self.interact_cooldown_until = max(self.interact_cooldown_until, now + cooldown)
        if self.next_at < self.interact_cooldown_until + 4.0:
            self.next_at = self.interact_cooldown_until + random.uniform(self.min_gap * 0.6, self.max_gap)

    def cancel(self):
        """Instantly cancels any active behavior."""
        if self.active is not None:
            self.active = None

    def trigger(self, name):
        """Forces a specific behavior (used for reunion or testing)."""
        if name not in BEHAVIOR_DURATIONS:
            return
        self.active = name
        self.started_at = time.monotonic()
        self.duration = BEHAVIOR_DURATIONS[name]
        if name in IDLE_BEHAVIORS:
            self.last_behavior = name

    def update(self, state, mood_label):
        """Updates/schedules behaviors; returns (name_or_None, progress_01, env_01)."""
        now = time.monotonic()

        # Reunion animations are allowed right on launch even before normal idle
        if self.active in REUNION_BEHAVIORS:
            elapsed = now - self.started_at
            if elapsed >= self.duration:
                self.active = None
            else:
                return self._sample(now)

        # Cancel immediately if state is no longer idle or if sulking
        if state != "idle" or mood_label == "sulking":
            if self.active in IDLE_BEHAVIORS:
                self.active = None
            return None, 0.0, 0.0

        if self.active is not None:
            elapsed = now - self.started_at
            if elapsed >= self.duration:
                self.active = None
                self.next_at = now + random.uniform(self.min_gap, self.max_gap)
                return None, 0.0, 0.0
            return self._sample(now)

        # Pick a random idle behavior every 20-60s when not interacting
        if now >= self.next_at and now >= self.interact_cooldown_until:
            choices = [b for b in IDLE_BEHAVIORS if b != self.last_behavior]
            pick = random.choice(choices)
            self.trigger(pick)
            return self._sample(now)

        return None, 0.0, 0.0

    def _sample(self, now):
        elapsed = max(0.0, now - self.started_at)
        prog = _clamp(elapsed / max(0.1, self.duration), 0.0, 1.0)
        if elapsed < EASE_EDGE_SEC:
            env = _ease_in_out(elapsed / EASE_EDGE_SEC)
        elif (self.duration - elapsed) < EASE_EDGE_SEC:
            env = _ease_in_out((self.duration - elapsed) / EASE_EDGE_SEC)
        else:
            env = 1.0
        return self.active, prog, env
