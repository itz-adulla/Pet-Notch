"""Interactive mechanics: feeding (file drops), playing (yarn & laser), and hold-purr."""

import math
import os
import time

IMAGE_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".avif", ".svg", ".ico", ".tif", ".tiff",
}

MAX_CONSECUTIVE_FEEDS = 5
FEED_COOLDOWN_SEC = 180.0   # 3 minutes before full cat eats again
PLAY_FATIGUE_SEC = 60.0     # tired & panting after ~60s continuous play
PLAY_MOOD_COOLDOWN = 180.0  # prevents farming +8 play mood
PURR_RELEASE_SEC = 0.30     # 300 ms ease-out on purr release
KEY_HOLD_TIMEOUT = 0.34     # gap without key-repeat counts as key release


def _clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def is_image_path(path):
    """Checks extension only; never reads, moves, copies, or deletes the file."""
    _, ext = os.path.splitext(str(path or ""))
    return ext.lower() in IMAGE_EXTS


class FeedController:
    """Handles file-drop feeding, fish treats vs plain food, and fullness cap."""

    def __init__(self):
        self.feed_count = 0
        self.window_start = 0.0
        self.full_until = 0.0
        self.active = False
        self.treat_kind = "plain"  # "fish" | "plain" | "full"
        self.started_at = 0.0
        self.duration = 3.8

    def is_full(self):
        now = time.monotonic()
        if now < self.full_until:
            return True
        if self.window_start > 0.0 and (now - self.window_start) >= FEED_COOLDOWN_SEC:
            self.feed_count = 0
            self.window_start = 0.0
        return False

    def feed(self, paths):
        """Processes dropped file paths without touching files on disk.

        Returns (accepted: bool, treat_kind: str, mood_gain: int).
        """
        if not paths:
            return False, "none", 0

        now = time.monotonic()
        if self.is_full():
            self.active = True
            self.treat_kind = "full"
            self.started_at = now
            self.duration = 2.6
            return False, "full", 0

        if self.window_start == 0.0 or (now - self.window_start) >= FEED_COOLDOWN_SEC:
            self.window_start = now
            self.feed_count = 0

        self.feed_count += 1
        if self.feed_count > MAX_CONSECUTIVE_FEEDS:
            self.full_until = now + FEED_COOLDOWN_SEC
            self.active = True
            self.treat_kind = "full"
            self.started_at = now
            self.duration = 2.6
            return False, "full", 0

        is_fish = any(is_image_path(p) for p in paths)
        self.treat_kind = "fish" if is_fish else "plain"
        self.active = True
        self.started_at = now
        self.duration = 4.0 if is_fish else 3.5

        if self.feed_count >= MAX_CONSECUTIVE_FEEDS:
            self.full_until = now + FEED_COOLDOWN_SEC

        return True, self.treat_kind, (10 if is_fish else 5)

    def sample(self):
        if not self.active:
            return None, 0.0
        elapsed = time.monotonic() - self.started_at
        if elapsed >= self.duration:
            self.active = False
            return None, 0.0
        return self.treat_kind, _clamp(elapsed / self.duration, 0.0, 1.0)


class PlayController:
    """Yarn ball 2D physics + laser dot chase + 60s play fatigue."""

    def __init__(self):
        self.mode = "yarn"  # "yarn" | "laser" | "none"
        self.yarn_visible = True
        # Normalized coordinates in [0.08 .. 0.92] of canvas box
        self.bx = 0.82
        self.by = 0.80
        self.vx = 0.0
        self.vy = 0.0
        self.squash = 0.0  # >0 on wall bounce

        # Laser dot normalized position & hold state
        self.lx = 0.72
        self.ly = 0.74
        self.laser_active = False
        self.laser_key_until = 0.0

        # Cat pounce animation state
        self.pounce_until = 0.0
        self.bat_cooldown_until = 0.0

        # Fatigue & mood reward tracking
        self.play_seconds = 0.0
        self.tired_until = 0.0
        self.last_mood_reward_ts = 0.0
        self.last_step_ts = time.monotonic()

    def is_tired(self):
        return time.monotonic() < self.tired_until

    def can_reward_mood(self):
        now = time.monotonic()
        if (now - self.last_mood_reward_ts) >= PLAY_MOOD_COOLDOWN:
            self.last_mood_reward_ts = now
            return True
        return False

    def flick_yarn(self, click_nx=None, click_ny=None):
        """Impulses yarn ball on click/flick inside canvas. Returns True if rewarded."""
        now = time.monotonic()
        self.mode = "yarn"
        self.yarn_visible = True
        if self.is_tired():
            return False

        if click_nx is not None and click_ny is not None:
            dx = self.bx - click_nx
            dy = self.by - click_ny
            dist = math.hypot(dx, dy)
            if dist < 0.04:
                dx, dy = -0.6, -0.7
            else:
                dx /= max(0.05, dist)
                dy /= max(0.05, dist)
            self.vx = _clamp(dx * 1.35, -1.6, 1.6)
            self.vy = _clamp(dy * 1.35 - 0.35, -1.6, 1.6)
        else:
            self.vx = -0.95 if self.bx > 0.5 else 0.95
            self.vy = -0.85

        return self.can_reward_mood()

    def hit_test_yarn(self, click_nx, click_ny):
        return self.yarn_visible and math.hypot(click_nx - self.bx, click_ny - self.by) <= 0.16

    def pulse_laser(self, nx=None, ny=None):
        """Activates laser dot while key is held or laser mode toggled."""
        now = time.monotonic()
        self.mode = "laser"
        self.laser_active = True
        self.laser_key_until = now + KEY_HOLD_TIMEOUT
        if nx is not None and ny is not None:
            self.lx = _clamp(nx, 0.08, 0.92)
            self.ly = _clamp(ny, 0.18, 0.90)
        return (not self.is_tired()) and self.can_reward_mood()

    def toggle_laser_mode(self):
        if self.mode == "laser" and self.laser_active:
            self.mode = "yarn"
            self.laser_active = False
            return False
        self.mode = "laser"
        self.laser_active = True
        self.laser_key_until = float("inf")
        return (not self.is_tired()) and self.can_reward_mood()

    def step(self, cursor_nx=None, cursor_ny=None):
        now = time.monotonic()
        dt = _clamp(now - self.last_step_ts, 0.001, 0.12)
        self.last_step_ts = now

        tired = self.is_tired()
        if not tired and self.play_seconds >= PLAY_FATIGUE_SEC:
            self.tired_until = now + 18.0
            self.play_seconds = 0.0
            tired = True

        # Decay squash deformation smoothly
        self.squash = max(0.0, self.squash - dt * 5.0)

        # Update yarn ball 2D physics
        ball_moving = abs(self.vx) > 0.02 or abs(self.vy) > 0.02
        if self.mode == "yarn" and ball_moving:
            self.bx += self.vx * dt
            self.by += self.vy * dt
            # Gentle gravity + floor friction
            self.vy += 1.45 * dt
            damp = math.exp(-dt * 2.2)
            self.vx *= damp
            self.vy *= damp

            if self.bx <= 0.08:
                self.bx = 0.08
                self.vx = abs(self.vx) * 0.78
                self.squash = 0.32
            elif self.bx >= 0.92:
                self.bx = 0.92
                self.vx = -abs(self.vx) * 0.78
                self.squash = 0.32

            if self.by <= 0.18:
                self.by = 0.18
                self.vy = abs(self.vy) * 0.72
                self.squash = 0.30
            elif self.by >= 0.84:
                self.by = 0.84
                if abs(self.vy) > 0.18:
                    self.vy = -abs(self.vy) * 0.62
                    self.squash = 0.35
                else:
                    self.vy = 0.0

            # Cat pounces & bats the ball when it approaches center-ish area
            if not tired and now >= self.bat_cooldown_until and abs(self.bx - 0.45) < 0.16 and self.by > 0.55:
                self.pounce_until = now + 0.32
                self.bat_cooldown_until = now + 0.9
                self.vx = -1.05 if self.bx < 0.45 else 1.05
                self.vy = -0.65

        # Update laser dot
        if self.mode == "laser" and self.laser_active:
            if now > self.laser_key_until:
                self.laser_active = False
                self.mode = "yarn"
            elif cursor_nx is not None and cursor_ny is not None:
                alpha = 1.0 - math.exp(-dt * 12.0)
                self.lx += (_clamp(cursor_nx, 0.08, 0.92) - self.lx) * alpha
                self.ly += (_clamp(cursor_ny, 0.20, 0.88) - self.ly) * alpha

        actively_playing = (not tired) and (ball_moving or (self.mode == "laser" and self.laser_active))
        if actively_playing:
            self.play_seconds += dt
        else:
            self.play_seconds = max(0.0, self.play_seconds - dt * 0.35)

        target_x = self.lx if (self.mode == "laser" and self.laser_active) else self.bx
        return {
            "mode": self.mode,
            "yarn_visible": self.yarn_visible,
            "bx": self.bx,
            "by": self.by,
            "ball_moving": ball_moving,
            "squash": self.squash,
            "laser_active": self.mode == "laser" and self.laser_active,
            "lx": self.lx,
            "ly": self.ly,
            "pouncing": now < self.pounce_until,
            "tired": tired,
            "actively_playing": actively_playing,
            "target_cursor_x": (target_x - 0.5) * 2.0,
        }


class HoldPetController:
    """Handles hold-to-purr via keyboard repeat (keys=True) or simulated press/release."""

    def __init__(self):
        self.holding = False
        self.hold_source = None   # "key" | "click"
        self.hold_until = 0.0
        self.release_start = 0.0
        self.release_blend = 0.0  # 1.0 while holding -> eases 1.0..0.0 over 300ms
        self.last_click_ts = 0.0
        self.mood_bucket = 0.0

    def on_key_hold(self):
        """Called on native key-down / repeat events (Space/P) while page canvas focused."""
        now = time.monotonic()
        self.holding = True
        self.hold_source = "key"
        self.hold_until = now + KEY_HOLD_TIMEOUT
        self.release_blend = 1.0

    def toggle_click_hold(self):
        """Explicit hold-toggle or double-click hold simulation."""
        now = time.monotonic()
        if self.holding:
            self.release()
            return False
        self.holding = True
        self.hold_source = "click"
        self.hold_until = now + 10.0  # auto-releases cleanly after 10s
        self.release_blend = 1.0
        return True

    def on_cat_click(self):
        """Normal click gives short heart pet; rapid second click engages simulated hold."""
        now = time.monotonic()
        if self.holding:
            self.release()
            return "released"
        if (now - self.last_click_ts) <= 0.85:
            self.last_click_ts = 0.0
            self.holding = True
            self.hold_source = "click"
            self.hold_until = now + 8.0
            self.release_blend = 1.0
            return "hold_start"
        self.last_click_ts = now
        return "short_pet"

    def release(self):
        if self.holding:
            self.holding = False
            self.hold_source = None
            self.release_start = time.monotonic()

    def step(self, dt):
        """Returns (purr_intensity_01, mood_points_earned_int)."""
        now = time.monotonic()
        if self.holding and now >= self.hold_until:
            self.release()

        earned = 0
        if self.holding:
            self.release_blend = 1.0
            self.mood_bucket += dt
            if self.mood_bucket >= 1.0:
                earned = int(self.mood_bucket)
                self.mood_bucket -= earned
            return 1.0, earned

        if self.release_blend > 0.0:
            elapsed = now - self.release_start
            t = _clamp(elapsed / PURR_RELEASE_SEC, 0.0, 1.0)
            # Smooth ease-out over 300 ms
            self.release_blend = 1.0 - (t * t * (3.0 - 2.0 * t))
            if t >= 1.0:
                self.release_blend = 0.0
        self.mood_bucket = 0.0
        return self.release_blend, 0
