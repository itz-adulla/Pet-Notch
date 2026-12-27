"""Autonomous idle behaviors: gentle stroll, paw grooming, and firefly chase."""

import math
import time


def _clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


class IdleLifeController:
    """Drives natural idle wandering, grooming pauses, and firefly/butterfly chases."""

    def __init__(self):
        now = time.monotonic()
        self.mode = "rest"  # rest | stroll | groom | firefly
        self.mode_until = now + 8.0
        self.next_event_at = now + 10.0
        self.last_event = "firefly"

        self.x = 0.0
        self.target_x = 0.0
        self.firefly_t = 0.0

    def cancel(self):
        if self.mode != "rest":
            self.mode = "rest"
            self.target_x = 0.0
            self.next_event_at = time.monotonic() + 12.0

    def is_active(self):
        return self.mode != "rest" or abs(self.x) > 0.15

    def step(self, dt, is_idle, enabled=True, species="cat"):
        now = time.monotonic()
        if not enabled or not is_idle:
            self.cancel()
            # Smoothly return to center when leaving idle
            self.x += (0.0 - self.x) * min(1.0, dt * 6.0)
            return self._snapshot(species)

        if now >= self.mode_until:
            if self.mode != "rest":
                self.mode = "rest"
                self.target_x = 0.0 if abs(self.x) < 2.0 else self.x
                self.mode_until = now + 7.0
                self.next_event_at = now + 9.0
            elif now >= self.next_event_at:
                # Alternate naturally between stroll, groom, and firefly
                order = ("stroll", "groom", "firefly")
                nxt_idx = (order.index(self.last_event) + 1) % len(order) if self.last_event in order else 0
                nxt = order[nxt_idx]
                self.last_event = nxt
                self.mode = nxt
                if nxt == "stroll":
                    if species == "rock":
                        self.target_x = 0.0
                        self.mode_until = now + 2.5
                    else:
                        self.target_x = -8.5 if self.x >= 0.0 else 8.5
                        self.mode_until = now + 4.8
                elif nxt == "groom":
                    self.target_x = self.x
                    self.mode_until = now + 3.4
                else:  # firefly
                    self.firefly_t = 0.0
                    self.mode_until = now + 5.5

        if self.mode == "firefly":
            self.firefly_t += dt
            fly_x = math.sin(self.firefly_t * 1.9) * 12.0
            if species != "rock":
                self.target_x = _clamp(fly_x * 0.55, -8.5, 8.5)
        elif self.mode == "rest" and now >= self.mode_until:
            self.target_x = 0.0

        speed = 4.2 if self.mode in ("stroll", "firefly") else 3.0
        diff = self.target_x - self.x
        step_d = speed * dt
        if abs(diff) <= step_d:
            self.x = self.target_x
        else:
            self.x += step_d if diff > 0 else -step_d

        return self._snapshot(species)

    def _snapshot(self, species):
        moving = abs(self.target_x - self.x) > 0.25 and species != "rock"
        walk_bob = abs(math.sin(time.monotonic() * 10.0)) * 0.75 if moving else 0.0
        fly_x = math.sin(self.firefly_t * 1.9) * 12.0 if self.mode == "firefly" else 0.0
        fly_y = -6.5 + math.sin(self.firefly_t * 3.8) * 2.6 if self.mode == "firefly" else 0.0
        return {
            "mode": self.mode,
            "x": self.x,
            "moving": moving,
            "walk_bob": walk_bob,
            "grooming": self.mode == "groom",
            "firefly": self.mode == "firefly",
            "fly_x": fly_x,
            "fly_y": fly_y,
            "fly_t": self.firefly_t,
        }
