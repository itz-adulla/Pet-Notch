"""Interactive yarn ball 2D physics, cat bat/pounce tracking, & 60s play fatigue."""

import math
import time

PLAY_FATIGUE_SEC = 60.0     # cat gets tired & pants after ~60s continuous play
TIRED_REST_SEC = 18.0
SESSION_COOLDOWN_SEC = 120.0


def _clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


class YarnPlayController:
    """2D yarn ball with gravity, wall/floor squash bounces, and cat batting."""

    def __init__(self):
        self.bx = 0.84
        self.by = 0.82
        self.vx = 0.0
        self.vy = 0.0
        self.spin = 0.0
        self.squash = 0.0

        self.pounce_rem = 0.0
        self.bat_cooldown_rem = 0.0
        self.bats_remaining = 0
        self.play_seconds = 0.0
        self.tired_rem = 0.0
        self.last_session_ts = 0.0

    def is_tired(self):
        return self.tired_rem > 0.0

    def hit_test(self, nx, ny):
        """True if normalized canvas click (nx, ny) hits near the yarn ball."""
        return math.hypot(nx - self.bx, ny - self.by) <= 0.16

    def should_count_session(self):
        now = time.monotonic()
        if (now - self.last_session_ts) >= SESSION_COOLDOWN_SEC:
            self.last_session_ts = now
            return True
        return False

    def flick(self, click_nx=None, click_ny=None):
        """Applies a playful flick impulse to the yarn ball. Returns True if accepted."""
        if self.is_tired():
            return False

        if click_nx is not None and click_ny is not None:
            dx = self.bx - float(click_nx)
            dy = self.by - float(click_ny)
            dist = math.hypot(dx, dy)
            if dist < 0.045:
                # Direct center tap tosses toward cat and slightly up
                self.vx = -1.05 if self.bx >= 0.44 else 1.05
                self.vy = -1.15
            else:
                dx /= dist
                dy /= dist
                self.vx = _clamp(dx * 1.45, -1.7, 1.7)
                self.vy = _clamp(dy * 1.35 - 0.55, -1.6, 1.4)
        else:
            # Dock button toss: send toward the cat with a playful arc
            self.vx = -1.05 if self.bx >= 0.46 else 1.05
            self.vy = -1.10
        self.bats_remaining = 2
        return True

    def is_moving(self):
        return (
            abs(self.vx) > 0.015
            or abs(self.vy) > 0.015
            or self.squash > 0.03
            or self.pounce_rem > 0.0
        )

    def step(self, dt):
        """Advances yarn physics using elapsed dt. Returns state dict for animation & render."""
        if self.tired_rem > 0.0:
            self.tired_rem = max(0.0, self.tired_rem - dt)
            if self.tired_rem == 0.0:
                self.play_seconds = 0.0
        tired = self.tired_rem > 0.0

        self.pounce_rem = max(0.0, self.pounce_rem - dt)
        self.bat_cooldown_rem = max(0.0, self.bat_cooldown_rem - dt)

        moving_before = self.is_moving()
        self.squash = max(0.0, self.squash - dt * 5.2)

        if moving_before:
            # Gravity + gentle air damping
            self.vy += 2.2 * dt
            self.bx += self.vx * dt
            self.by += self.vy * dt
            self.vx *= (0.985 ** (dt * 30.0))
            self.vy *= (0.990 ** (dt * 30.0))
            self.spin += self.vx * dt * 7.5

            # Bounds & squashy bounce
            if self.bx < 0.08:
                self.bx = 0.08
                self.vx = abs(self.vx) * 0.78
                self.squash = max(self.squash, min(0.85, abs(self.vx) * 0.65))
            elif self.bx > 0.92:
                self.bx = 0.92
                self.vx = -abs(self.vx) * 0.78
                self.squash = max(self.squash, min(0.85, abs(self.vx) * 0.65))

            if self.by < 0.18:
                self.by = 0.18
                self.vy = abs(self.vy) * 0.72
                self.squash = max(self.squash, min(0.85, abs(self.vy) * 0.6))
            elif self.by >= 0.82:
                self.by = 0.82
                if abs(self.vy) > 0.18:
                    self.vy = -abs(self.vy) * 0.62
                    self.squash = max(self.squash, min(0.9, abs(self.vy) * 0.75))
                else:
                    self.vy = 0.0
                    # Rolling floor friction
                    self.vx *= (0.90 ** (dt * 30.0))

            if abs(self.vx) < 0.015 and self.by >= 0.819 and abs(self.vy) < 0.05:
                self.vx = 0.0
                self.vy = 0.0

            # Cat pounces/bats ball up to 2 times per flick so it naturally comes to rest
            if (
                not tired
                and self.bats_remaining > 0
                and abs(self.bx - 0.44) <= 0.13
                and self.by >= 0.52
                and (abs(self.vx) > 0.10 or abs(self.vy) > 0.10)
                and self.bat_cooldown_rem <= 0.0
            ):
                dir_out = 1.0 if self.bx >= 0.44 else -1.0
                self.vx = dir_out * 1.18
                self.vy = -0.92
                self.squash = 0.65
                self.pounce_rem = 0.28
                self.bat_cooldown_rem = 1.0
                self.bats_remaining -= 1

            # Track continuous play duration toward 60s fatigue
            if not tired:
                self.play_seconds += dt
                if self.play_seconds >= PLAY_FATIGUE_SEC:
                    self.tired_rem = TIRED_REST_SEC

        actively_playing = self.is_moving()
        pouncing = self.pounce_rem > 0.0
        crouching = actively_playing and not pouncing and abs(self.bx - 0.44) < 0.25
        tired = self.tired_rem > 0.0

        return {
            "bx": self.bx,
            "by": self.by,
            "spin": self.spin,
            "squash": self.squash,
            "actively_playing": actively_playing,
            "pouncing": pouncing,
            "crouching": crouching,
            "tired": tired,
            "target_cursor_x": _clamp((self.bx - 0.44) * 2.2, -1.0, 1.0),
        }
