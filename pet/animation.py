"""Parametric animation, easing, blink envelopes, and state blending."""

import math
import time

from pet.idle_life import IdleLifeController
from pet.play import YarnPlayController
from pet.traits import get_trait_meta

BLEND_DURATION = 0.28   # 280 ms smooth blend between states
BLINK_DURATION = 0.12   # 120 ms smooth eyelid close/open
PURR_DURATION = 2.0     # Auto-stop purring after 2 seconds


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, t):
    return a + (b - a) * t


def ease_in_out(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ease_out(t):
    t = clamp(t, 0.0, 1.0)
    inv = 1.0 - t
    return 1.0 - inv * inv


# Target pose parameters per state:
# curl: 0 (sitting) -> 1 (curled sleeping ball)
# body_y: vertical offset in normalized units
# head_y: vertical offset of head
# ear_droop: 0 (perky) -> 1 (droopy)
# eye_open: 0 (closed) -> 1 (open)
# mouth_mode: 0 (smile), 1 (open/pant/yawn), 2 (sad)
# tail_amp, tail_speed: tail sine amplitude and angular frequency
_STATE_POSES = {
    "idle": {"curl": 0.0, "body_y": 0.0, "head_y": 0.0, "ear_droop": 0.0, "eye_open": 1.0, "tail_amp": 0.75, "tail_speed": 2.1, "santa": 0.0},
    "sleep": {"curl": 0.65, "body_y": 1.2, "head_y": 2.4, "ear_droop": 0.25, "eye_open": 0.0, "tail_amp": 0.16, "tail_speed": 1.0, "santa": 1.0},
    "meeting": {"curl": 0.0, "body_y": 0.0, "head_y": 0.0, "ear_droop": 0.0, "eye_open": 0.56, "tail_amp": 0.02, "tail_speed": 0.4, "santa": 0.0},
    "wake": {"curl": 0.0, "body_y": -2.2, "head_y": -2.6, "ear_droop": -0.1, "eye_open": 0.15, "tail_amp": 1.15, "tail_speed": 5.5, "santa": 0.0},
    "dance": {"curl": 0.0, "body_y": -0.8, "head_y": -1.2, "ear_droop": -0.08, "eye_open": 1.0, "tail_amp": 1.25, "tail_speed": 6.2, "santa": 0.0},
    "hot": {"curl": 0.0, "body_y": 0.4, "head_y": 0.6, "ear_droop": 0.35, "eye_open": 0.82, "tail_amp": 0.45, "tail_speed": 3.4, "santa": 0.0},
    "focus": {"curl": 0.0, "body_y": 0.2, "head_y": 0.4, "ear_droop": 0.0, "eye_open": 0.95, "tail_amp": 0.30, "tail_speed": 1.5, "santa": 0.0},
    "love": {"curl": 0.0, "body_y": -0.9, "head_y": -1.2, "ear_droop": -0.08, "eye_open": 0.15, "tail_amp": 1.20, "tail_speed": 5.2, "santa": 0.0},
    "tired": {"curl": 0.20, "body_y": 0.9, "head_y": 1.2, "ear_droop": 0.65, "eye_open": 0.42, "tail_amp": 0.22, "tail_speed": 1.1, "santa": 0.0},
    "night": {"curl": 0.15, "body_y": 0.7, "head_y": 1.0, "ear_droop": 0.45, "eye_open": 0.45, "tail_amp": 0.28, "tail_speed": 1.2, "santa": 0.0},
    "eat": {"curl": 0.0, "body_y": 0.2, "head_y": 0.4, "ear_droop": 0.0, "eye_open": 0.30, "tail_amp": 1.0, "tail_speed": 4.8, "santa": 0.0},
    "sad": {"curl": 0.18, "body_y": 1.0, "head_y": 1.4, "ear_droop": 0.75, "eye_open": 0.55, "tail_amp": 0.15, "tail_speed": 0.9, "santa": 0.0},
    "charging": {"curl": 0.0, "body_y": 0.3, "head_y": 0.4, "ear_droop": 0.0, "eye_open": 0.40, "tail_amp": 0.50, "tail_speed": 1.8, "santa": 0.0},
    "battery_full": {"curl": 0.0, "body_y": 0.8, "head_y": 1.0, "ear_droop": -0.08, "eye_open": 0.20, "tail_amp": 0.85, "tail_speed": 3.0, "santa": 0.0},
    "hydrate": {"curl": 0.0, "body_y": -0.5, "head_y": -0.6, "ear_droop": -0.06, "eye_open": 0.30, "tail_amp": 0.90, "tail_speed": 3.2, "santa": 0.0},
    "watching": {"curl": 0.0, "body_y": 0.2, "head_y": 0.3, "ear_droop": 0.0, "eye_open": 0.92, "tail_amp": 0.45, "tail_speed": 1.6, "santa": 0.0},
    "gaming": {"curl": 0.0, "body_y": 0.3, "head_y": 0.5, "ear_droop": -0.05, "eye_open": 0.95, "tail_amp": 0.95, "tail_speed": 4.5, "santa": 0.0},
    "ram_panic": {"curl": 0.22, "body_y": 2.4, "head_y": 2.8, "ear_droop": 0.75, "eye_open": 0.65, "tail_amp": 0.35, "tail_speed": 5.0, "santa": 0.0},
    "zoomies": {"curl": 0.0, "body_y": -1.0, "head_y": -1.4, "ear_droop": -0.1, "eye_open": 1.0, "tail_amp": 1.4, "tail_speed": 8.0, "santa": 0.0},
    "bossy": {"curl": 0.0, "body_y": 0.0, "head_y": 0.0, "ear_droop": 0.15, "eye_open": 0.55, "tail_amp": 0.25, "tail_speed": 1.2, "santa": 0.0},
    "mug_knock": {"curl": 0.0, "body_y": 0.2, "head_y": 0.3, "ear_droop": -0.04, "eye_open": 1.0, "tail_amp": 0.85, "tail_speed": 2.8, "santa": 0.0},
    "eye_rest": {"curl": 0.0, "body_y": 0.1, "head_y": 0.1, "ear_droop": 0.05, "eye_open": 0.45, "tail_amp": 0.35, "tail_speed": 1.2, "santa": 0.0},
}


class PetAnimator:
    """Continuous time-based parametric animator with smooth state blending."""

    def __init__(self):
        now = time.monotonic()
        self.last_time = now
        self.phase = 0.0
        self.tail_phase = 0.0

        self.from_state = "idle"
        self.to_state = "idle"
        self.blend_start = now
        self.blend_t = 1.0

        self.cursor_smoothed = 0.0
        self.cursor_target = 0.0
        self.effective_cursor_target = 0.0

        self.next_blink_at = now + 3.4
        self.blink_start = 0.0
        self.next_twitch_at = now + 4.8
        self.twitch_start = 0.0
        self.twitch_side = 1

        self.state_entered_at = now
        self.play = YarnPlayController()
        self.idle_life = IdleLifeController()
        self.species = "cat"
        self.purring = False
        self.purr_until = 0.0
        self.purr_intensity = 0.0
        self.eat_kind = "plain"
        self.eat_started_at = 0.0
        self.eat_dur = 3.5
        self.chonk_until = 0.0
        self.active_costume = None
        self.pose = dict(_STATE_POSES["idle"])

    def trigger_eat(self, kind="plain", duration=3.5):
        self.eat_kind = kind
        self.eat_started_at = time.monotonic()
        self.eat_dur = max(0.5, float(duration))

    def trigger_chonk(self, duration=10.0):
        self.chonk_until = time.monotonic() + max(1.0, float(duration))

    def toggle_purr(self, duration=PURR_DURATION):
        """Toggle purring; automatically stops after `duration` seconds."""
        if self.purring:
            self.purring = False
            self.purr_until = 0.0
        else:
            self.purring = True
            self.purr_until = time.monotonic() + max(0.2, float(duration))
        return self.purring

    def set_state(self, state, cursor_side=0, costume=None):
        now = time.monotonic()
        self.cursor_target = float(clamp(cursor_side, -1.0, 1.0))
        self.active_costume = costume
        if state != self.to_state:
            self.from_state = self.to_state
            self.to_state = state
            self.blend_start = now
            self.blend_t = 0.0
            self.state_entered_at = now

    def is_high_motion(self):
        """True while ~30 fps is worthwhile (transitions, blinks, purr, yarn, active states)."""
        now = time.monotonic()
        if self.blend_t < 1.0:
            return True
        if abs(self.cursor_smoothed - self.effective_cursor_target) > 0.02:
            return True
        if self.play.is_moving() or self.idle_life.is_active() or self.purr_intensity > 0.03 or now < self.chonk_until:
            return True
        if self.blink_start > 0.0 and (now - self.blink_start) <= BLINK_DURATION:
            return True
        if self.twitch_start > 0.0 and (now - self.twitch_start) <= 0.24:
            return True
        if self.to_state == "meeting":
            return (now - self.state_entered_at) < 2.8
        return self.to_state in (
            "dance", "love", "wake", "eat", "hot", "focus",
            "charging", "battery_full", "hydrate", "watching", "gaming",
            "ram_panic", "zoomies", "mug_knock",
        )

    def recommended_interval(self):
        """Adaptive tick interval: ~30 fps when moving, ~4-6 fps when calm/sleeping/meeting."""
        if self.is_high_motion():
            return 0.033
        if self.to_state == "meeting":
            return 0.25
        if self.to_state in ("sleep", "tired", "night", "sad"):
            return 0.18
        return 0.085  # ~12 fps for gentle breathing & tail flow in idle

    def step(self, species=None, trait="curious", idle_life_on=True):
        """Advances parametric pose using real elapsed dt. Returns pose dict."""
        if species:
            self.species = species
        t_meta = get_trait_meta(trait) if self.to_state == "idle" else None
        now = time.monotonic()
        dt = clamp(now - self.last_time, 0.001, 0.25)
        self.last_time = now
        self.phase += dt

        # Smooth state blend over 280 ms
        if self.blend_t < 1.0:
            raw_t = (now - self.blend_start) / BLEND_DURATION
            self.blend_t = clamp(raw_t, 0.0, 1.0)
        k = ease_in_out(self.blend_t)

        src = _STATE_POSES.get(self.from_state, _STATE_POSES["idle"])
        dst = _STATE_POSES.get(self.to_state, _STATE_POSES["idle"])

        for key in src:
            self.pose[key] = lerp(src[key], dst[key], k)

        # Advance yarn ball physics, idle wander/groom/firefly & smooth purr blend
        play_snap = self.play.step(dt)
        can_idle_life = (
            idle_life_on
            and self.to_state == "idle"
            and self.blend_t >= 1.0
            and not play_snap["actively_playing"]
            and not self.purring
            and now >= self.chonk_until
        )
        idle_snap = self.idle_life.step(dt, can_idle_life, enabled=idle_life_on, species=self.species)
        if self.purring and self.purr_until > 0.0 and now >= self.purr_until:
            self.purring = False
            self.purr_until = 0.0
        if self.purring:
            self.purr_intensity = min(1.0, self.purr_intensity + dt / 0.22)
        else:
            self.purr_intensity = max(0.0, self.purr_intensity - dt / 0.30)

        # Accumulate tail phase smoothly so speed changes never jump backwards
        tail_mult = 1.9 if play_snap["actively_playing"] else 1.0
        if t_meta:
            tail_mult *= t_meta["tail_speed_mult"]
        if self.species == "dog" and self.purr_intensity > 0.05:
            tail_mult *= (1.0 + 2.4 * self.purr_intensity)
        self.tail_phase += dt * self.pose["tail_speed"] * tail_mult

        # Exponential ease-out for cursor / yarn-ball / firefly head-following
        if self.to_state == "meeting":
            cur_target = 0.0
        elif play_snap["actively_playing"]:
            cur_target = play_snap["target_cursor_x"]
        elif idle_snap["firefly"]:
            cur_target = clamp(idle_snap["fly_x"] / 12.0, -1.0, 1.0)
        else:
            cur_target = self.cursor_target
        self.effective_cursor_target = cur_target
        cur_alpha = 1.0 - math.exp(-dt * 8.0)
        self.cursor_smoothed += (cur_target - self.cursor_smoothed) * cur_alpha

        # Smooth blink envelope (very slow calm blink in meeting)
        b_dur = 0.24 if self.to_state == "meeting" else BLINK_DURATION
        b_period = (6.8 + (self.phase % 2.2)) if self.to_state == "meeting" else (3.6 + (self.phase % 1.8))
        if self.to_state in ("idle", "meeting", "focus", "hot", "tired", "night", "sad", "dance", "watching", "gaming", "bossy", "mug_knock", "eye_rest"):
            if self.blink_start == 0.0 and now >= self.next_blink_at:
                self.blink_start = now
            if self.blink_start > 0.0:
                b_elapsed = now - self.blink_start
                if b_elapsed >= b_dur:
                    self.blink_start = 0.0
                    self.next_blink_at = now + b_period
                    blink_factor = 1.0
                else:
                    half = b_dur * 0.5
                    if b_elapsed < half:
                        blink_factor = 1.0 - ease_in_out(b_elapsed / half)
                    else:
                        blink_factor = ease_in_out((b_elapsed - half) / half)
            else:
                blink_factor = 1.0
        else:
            self.blink_start = 0.0
            blink_factor = 1.0

        # Occasional eased ear twitch (suppressed in meeting)
        if self.to_state != "meeting" and self.twitch_start == 0.0 and now >= self.next_twitch_at:
            self.twitch_start = now
            self.twitch_side = -self.twitch_side
        ear_twitch = 0.0
        if self.twitch_start > 0.0 and self.to_state != "meeting":
            tw_elapsed = now - self.twitch_start
            if tw_elapsed >= 0.24:
                self.twitch_start = 0.0
                self.next_twitch_at = now + 4.5 + (self.phase % 2.4)
            else:
                ear_twitch = math.sin(math.pi * (tw_elapsed / 0.24))

        # Continuous state motions
        st = self.to_state
        breath = math.sin(self.phase * (0.9 if st == "meeting" else (1.8 if st == "sleep" else 2.6))) * (0.45 if st == "meeting" else 1.0)
        dance_sway = math.sin(self.phase * 6.2) if st == "dance" else 0.0
        dance_hop = abs(math.sin(self.phase * 6.2)) if st == "dance" else 0.0
        wake_hop = abs(math.sin(self.phase * 7.5)) if st in ("wake", "hydrate") else 0.0
        chomp = (0.5 + 0.5 * math.sin(self.phase * (12.0 if st == "eat" else 7.5))) if st in ("eat", "watching") else 0.0
        pant = (0.5 + 0.5 * math.sin(self.phase * 9.0)) if (st == "hot" or play_snap["tired"]) else 0.0
        yawn = (0.5 + 0.5 * math.sin(self.phase * 2.2)) if st == "night" else 0.0
        ab = self.purr_intensity if self.purr_intensity > 0.05 else 0.0
        purr_vib = math.sin(self.phase * 36.0) * 0.4 * ab if self.species == "cat" else 0.0
        ab_x = 0.0
        ab_y = 0.0
        if ab > 0.0:
            if self.species == "dog":
                ab_y = -abs(math.sin(self.phase * 9.5)) * 1.4 * ab
            elif self.species == "bunny":
                ab_y = -abs(math.sin(self.phase * 7.5)) * 3.1 * ab
            elif self.species == "penguin":
                ab_x = math.sin(self.phase * 4.5) * 6.0 * ab
                ab_y = 1.6 * ab
            elif self.species == "ghost":
                ab_y = -2.2 * ab
        eat_prog = clamp((now - self.eat_started_at) / self.eat_dur, 0.0, 1.0) if st in ("eat", "mug_knock") else 0.0
        zoom_x = math.sin(self.phase * 14.0) * 11.0 if st == "zoomies" else 0.0
        zoom_y = -abs(math.sin(self.phase * 28.0)) * 2.2 if st == "zoomies" else 0.0
        chonk = 1.0 if now < self.chonk_until else 0.0

        play_bx = 0.0
        play_by = 0.0
        if play_snap["pouncing"]:
            play_by = -2.1
            play_bx = 1.4 if play_snap["target_cursor_x"] >= 0 else -1.4
        elif play_snap["crouching"]:
            play_by = 0.9 + math.sin(self.phase * 14.0) * 0.3

        walk_bob = idle_snap["walk_bob"]
        groom_eye = 0.25 if idle_snap["grooming"] else 1.0

        return {
            "state": st,
            "prev_state": self.from_state,
            "blend": k,
            "phase": self.phase,
            "state_age": max(0.0, now - self.state_entered_at),
            "tail_phase": self.tail_phase,
            "tail_amp": self.pose["tail_amp"] * (t_meta["tail_amp_mult"] if t_meta else 1.0),
            "curl": self.pose["curl"],
            "body_y": self.pose["body_y"] - dance_hop * 1.8 - wake_hop * (1.8 if st == "hydrate" else 3.0) + play_by + ab_y + zoom_y - walk_bob,
            "head_y": self.pose["head_y"] - dance_hop * 2.1 - wake_hop * (2.0 if st == "hydrate" else 3.4) + play_by * 1.1 + ab_y + zoom_y - walk_bob * 0.9,
            "head_x": self.cursor_smoothed * 1.8 + dance_sway * 2.2 + play_bx * 1.1 + purr_vib + ab_x + zoom_x,
            "body_x": dance_sway * 0.9 + play_bx + purr_vib + ab_x + zoom_x,
            "wander_x": idle_snap["x"],
            "grooming": idle_snap["grooming"],
            "firefly": idle_snap["firefly"],
            "fly_x": idle_snap["fly_x"],
            "fly_y": idle_snap["fly_y"],
            "breath": breath,
            "eye_open": self.pose["eye_open"] * blink_factor * groom_eye * (t_meta["eye_mult"] if t_meta else 1.0),
            "ear_droop": self.pose["ear_droop"] + (t_meta["ear_offset"] if t_meta else 0.0),
            "ear_twitch": ear_twitch,
            "ear_twitch_side": self.twitch_side,
            "cursor_x": self.cursor_smoothed,
            "chomp": chomp,
            "pant": pant,
            "yawn": yawn,
            "santa": self.pose.get("santa", 0.0),
            "costume": self.active_costume,
            "eat_kind": self.eat_kind,
            "eat_prog": eat_prog,
            "purr_intensity": self.purr_intensity,
            "chonk": chonk,
            "play_tired": play_snap["tired"],
            "play": play_snap,
        }
