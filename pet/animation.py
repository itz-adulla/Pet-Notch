"""Parametric animation, easing, blink envelopes, mood blending, and behaviors."""

import math
import time

from pet.behaviors import BehaviorController
from pet.interactions import FeedController, HoldPetController, PlayController
from pet.mood import MoodBlender
from pet.species import get_species

BLEND_DURATION = 0.28   # 280 ms smooth blend between states
BLINK_DURATION = 0.12   # 120 ms smooth eyelid close/open


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, t):
    return a + (b - a) * t


def ease_in_out(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


_STATE_POSES = {
    "idle": {"curl": 0.0, "body_y": 0.0, "head_y": 0.0, "ear_droop": 0.0, "eye_open": 1.0, "tail_amp": 0.75, "tail_speed": 2.1, "santa": 0.0},
    "sleep": {"curl": 0.65, "body_y": 1.2, "head_y": 2.4, "ear_droop": 0.25, "eye_open": 0.0, "tail_amp": 0.16, "tail_speed": 1.0, "santa": 1.0},
    "meeting": {"curl": 0.0, "body_y": 0.0, "head_y": 0.0, "ear_droop": 0.0, "eye_open": 0.56, "tail_amp": 0.02, "tail_speed": 0.4, "santa": 0.0},
    "gaming": {"curl": 0.0, "body_y": 0.1, "head_y": 0.2, "ear_droop": -0.05, "eye_open": 1.0, "tail_amp": 0.85, "tail_speed": 4.2, "santa": 0.0},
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
    "net_drop": {"curl": 0.0, "body_y": 0.2, "head_y": 0.5, "ear_droop": 0.10, "eye_open": 1.0, "tail_amp": 0.30, "tail_speed": 1.2, "santa": 0.0},
    "net_reconnect": {"curl": 0.0, "body_y": -1.8, "head_y": -2.2, "ear_droop": -0.12, "eye_open": 1.0, "tail_amp": 1.20, "tail_speed": 5.5, "santa": 0.0},
    "download_done": {"curl": 0.0, "body_y": 0.0, "head_y": 0.0, "ear_droop": -0.08, "eye_open": 1.0, "tail_amp": 1.05, "tail_speed": 4.2, "santa": 0.0},
}


class PetAnimator:
    """Continuous parametric animator combining state, mood (500ms blend), & behaviors."""

    def __init__(self, initial_mood="content", species="cat"):
        now = time.monotonic()
        self.last_time = now
        self.species_id = species
        self.phase = 0.0
        self.tail_phase = 0.0

        self.from_state = "idle"
        self.to_state = "idle"
        self.blend_start = now
        self.blend_t = 1.0

        self.mood_label = initial_mood
        self.mood_blender = MoodBlender(initial_mood)
        self.behaviors = BehaviorController()
        self.feed = FeedController()
        self.play = PlayController()
        self.hold = HoldPetController()
        self._pending_mood_points = 0

        self.cursor_smoothed = 0.0
        self.cursor_target = 0.0
        self.effective_cursor_target = 0.0

        self.next_blink_at = now + 3.4
        self.blink_start = 0.0
        self.next_twitch_at = now + 4.8
        self.twitch_start = 0.0
        self.twitch_side = 1

        self.state_entered_at = now
        self.critical_low_bat = False
        self.sys_reaction_prog = 0.0
        self.gaming_stress = 0
        self.relax_until = 0.0
        self.unlock_until = 0.0
        self.unlock_started_at = 0.0
        self.unlock_banner = None
        self.pose = dict(_STATE_POSES["idle"])

    def trigger_unlock_celebration(self, species_display_name, duration=3.8):
        now = time.monotonic()
        self.unlock_started_at = now
        self.unlock_until = now + duration
        self.unlock_banner = f"Unlocked {species_display_name}!"

    def set_species(self, species):
        self.species_id = str(species or "cat").lower()

    def set_state(self, state, cursor_side=0, mood_label="content", critical_low_bat=False,
                  sys_reaction_prog=0.0, gaming_stress=0):
        now = time.monotonic()
        self.cursor_target = float(clamp(cursor_side, -1.0, 1.0))
        self.mood_label = mood_label
        self.mood_blender.set_mood(mood_label)
        self.critical_low_bat = bool(critical_low_bat)
        self.sys_reaction_prog = float(sys_reaction_prog)
        self.gaming_stress = int(gaming_stress or 0)
        if state != self.to_state:
            prev = self.to_state
            self.from_state = prev
            self.to_state = state
            self.blend_start = now
            self.blend_t = 0.0
            self.state_entered_at = now
            if state != "idle":
                self.behaviors.cancel()
            # Quiet stretch on meeting end; subtle relax settle when closing a game
            if prev == "meeting" and state != "sleep":
                if state == "idle":
                    self.behaviors.trigger("stretch")
                self.relax_until = now + 2.2
            elif prev == "gaming" and state != "sleep":
                self.relax_until = now + 1.6

    def pop_mood_points(self):
        pts = self._pending_mood_points
        self._pending_mood_points = 0
        return pts

    def is_high_motion(self):
        """True while ~30 fps is needed (blends, behaviors, interactions, blinks)."""
        now = time.monotonic()
        if self.blend_t < 1.0 or self.mood_blender.is_blending():
            return True
        if self.behaviors.active is not None or self.feed.active:
            return True
        if self.hold.holding or self.hold.release_blend > 0.0:
            return True
        if abs(self.play.vx) > 0.02 or abs(self.play.vy) > 0.02 or self.play.laser_active:
            return True
        if abs(self.cursor_smoothed - self.effective_cursor_target) > 0.02:
            return True
        if self.blink_start > 0.0 and (now - self.blink_start) <= BLINK_DURATION:
            return True
        if self.twitch_start > 0.0 and (now - self.twitch_start) <= 0.24:
            return True
        if self.critical_low_bat and self.to_state == "tired":
            return True
        if now < self.unlock_until:
            return True
        if self.to_state == "meeting":
            # Only 30fps during initial 3.0s 'shhh'/'quiet' gesture, then ultra-low FPS
            return (now - self.state_entered_at) < 3.0
        if self.to_state == "gaming":
            return self.gaming_stress >= 1
        return self.to_state in ("dance", "love", "wake", "eat", "hot", "focus", "charging", "battery_full", "net_reconnect", "download_done")

    def recommended_interval(self):
        """Adaptive tick interval: ~30 fps when moving, ~5 fps when still/asleep."""
        if self.is_high_motion():
            return 0.033
        if self.to_state in ("sleep", "meeting", "tired", "night", "sad", "net_drop") or self.mood_label == "sulking":
            return 0.25 if self.to_state == "meeting" else 0.20  # ~4-5 fps when still/sleeping
        return 0.10      # ~10 fps for gentle breathing in calm idle or relaxed gaming

    def step(self, cursor_nx=None, cursor_ny=None):
        """Advances parametric pose using real elapsed dt. Returns pose dict."""
        now = time.monotonic()
        dt = clamp(now - self.last_time, 0.001, 0.25)
        self.last_time = now
        self.phase += dt

        # 1. State blend (280 ms)
        if self.blend_t < 1.0:
            self.blend_t = clamp((now - self.blend_start) / BLEND_DURATION, 0.0, 1.0)
        k = ease_in_out(self.blend_t)
        src = _STATE_POSES.get(self.from_state, _STATE_POSES["idle"])
        dst = _STATE_POSES.get(self.to_state, _STATE_POSES["idle"])
        for key in src:
            self.pose[key] = lerp(src[key], dst[key], k)

        # 2. Mood blend (500 ms)
        m = self.mood_blender.step()

        # 3. Idle random behavior / startup reunion
        beh_name, beh_prog, beh_env = self.behaviors.update(self.to_state, self.mood_label)

        # 4. Interactions (feed, play, hold-purr)
        eat_kind, eat_prog = self.feed.sample()
        play_snap = self.play.step(cursor_nx=cursor_nx, cursor_ny=cursor_ny)
        purr_intensity, purr_pts = self.hold.step(dt)
        if purr_pts > 0:
            self._pending_mood_points += purr_pts

        sp = get_species(self.species_id)
        pers = sp.PERSONALITY

        # Tail phase accumulation (driven by species idle personality + mood)
        tail_mult = m["tail_speed_mult"] * pers["tail_speed_mult"]
        if beh_name == "tail_chase" and beh_prog < 0.72:
            tail_mult *= 2.8
        elif play_snap["actively_playing"]:
            tail_mult *= 2.0
        elif self.to_state == "gaming" and self.gaming_stress >= 1:
            tail_mult *= 1.85
        self.tail_phase += dt * self.pose["tail_speed"] * tail_mult

        # Cursor ease-out + toy tracking + bored slow looking around
        cur_target = self.cursor_target
        if self.to_state == "meeting":
            cur_target = 0.0  # stay centered & still in meetings
        elif self.to_state == "gaming":
            cur_target = clamp(self.cursor_target * 0.25, -0.25, 0.25)
        self.effective_cursor_target = cur_target
        if play_snap["actively_playing"]:
            cur_target = clamp(play_snap["target_cursor_x"], -1.0, 1.0)
        elif eat_kind in ("fish", "plain") and eat_prog < 0.4:
            cur_target = 0.85
        elif m["look_around"] > 0.2 and self.to_state == "idle" and beh_name is None:
            cur_target = lerp(cur_target, math.sin(self.phase * 0.9) * 0.75, m["look_around"])
        cur_alpha = 1.0 - math.exp(-dt * 8.0)
        self.cursor_smoothed += (cur_target - self.cursor_smoothed) * cur_alpha

        # Smooth blink envelope (very slow calm blink in meeting, slower when bored)
        blink_period = (6.8 + (self.phase % 2.2)) if self.to_state == "meeting" else (3.6 + (self.phase % 1.8)) * m["blink_mult"]
        b_dur = 0.24 if self.to_state == "meeting" else BLINK_DURATION
        if self.to_state in ("idle", "meeting", "gaming", "focus", "hot", "tired", "night", "sad", "dance"):
            if self.blink_start == 0.0 and now >= self.next_blink_at:
                self.blink_start = now
            if self.blink_start > 0.0:
                b_elapsed = now - self.blink_start
                if b_elapsed >= b_dur:
                    self.blink_start = 0.0
                    self.next_blink_at = now + blink_period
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

        # Eased ear twitch (suppressed in meeting so the pet stays still)
        if self.to_state != "meeting" and self.twitch_start == 0.0 and now >= self.next_twitch_at:
            self.twitch_start = now
            self.twitch_side = -self.twitch_side
        ear_twitch = 0.0
        if self.twitch_start > 0.0 and self.to_state != "meeting":
            tw_elapsed = now - self.twitch_start
            if tw_elapsed >= 0.24:
                self.twitch_start = 0.0
                self.next_twitch_at = now + (4.5 + (self.phase % 2.4)) / pers["twitch_freq_mult"]
            else:
                ear_twitch = math.sin(math.pi * (tw_elapsed / 0.24))

        # Continuous state + behavior offsets
        st = self.to_state
        if st == "meeting":
            breath_freq = 0.9
            breath = math.sin(self.phase * breath_freq) * 0.42
        else:
            breath_freq = (1.8 if st == "sleep" else (2.0 if m["happy_blend"] > 0.5 else 2.6)) * pers["breath_freq_mult"]
            breath = math.sin(self.phase * breath_freq) * (1.25 if m["happy_blend"] > 0.5 else 1.0) * pers["breath_amp_mult"]
        hop_mult = pers["hop_mult"]
        dance_sway = math.sin(self.phase * 6.2) if st == "dance" else 0.0
        dance_hop = abs(math.sin(self.phase * 6.2)) * hop_mult if st == "dance" else 0.0
        wake_hop = abs(math.sin(self.phase * 7.5)) * hop_mult if st == "wake" else 0.0
        # Bunny cheerful binky mini-hop when happy in idle
        binky_hop = 0.0
        if self.species_id == "bunny" and st == "idle" and m["happy_blend"] > 0.55 and beh_name is None:
            cycle = self.phase % 4.4
            if cycle < 0.48:
                binky_hop = math.sin((cycle / 0.48) * math.pi) * 2.6
        # Unlock celebratory hop
        unlock_prog = 0.0
        if now < self.unlock_until:
            unlock_prog = clamp((now - self.unlock_started_at) / max(0.1, self.unlock_until - self.unlock_started_at), 0.0, 1.0)
            binky_hop = max(binky_hop, abs(math.sin(self.phase * 9.0)) * 2.4)
        elif self.unlock_banner is not None:
            self.unlock_banner = None
        chomp = (0.5 + 0.5 * math.sin(self.phase * 14.0)) if st == "eat" else 0.0
        pant = (0.5 + 0.5 * math.sin(self.phase * 9.0)) if (st == "hot" or play_snap["tired"]) else 0.0
        yawn = (0.5 + 0.5 * math.sin(self.phase * 2.2)) if st == "night" else 0.0

        eat_bx = 0.0
        eat_by = 0.0
        eat_hx = 0.0
        if st == "eat" and eat_kind in ("fish", "plain"):
            if eat_prog < 0.22:
                # Crouch before pouncing
                eat_by = 1.0 * (eat_prog / 0.22)
            elif eat_prog < 0.38:
                # Pounce toward treat
                pt = (eat_prog - 0.22) / 0.16
                arc_p = math.sin(pt * math.pi)
                eat_bx = arc_p * 3.4
                eat_by = -arc_p * 2.2
        elif st == "eat" and eat_kind == "full":
            eat_hx = math.sin(self.phase * 8.0) * 1.1

        play_bx = 0.0
        play_by = 0.0
        if play_snap["pouncing"]:
            play_by = -2.2
            play_bx = 1.5 if play_snap["target_cursor_x"] >= 0 else -1.5
        elif play_snap["laser_active"]:
            play_bx = clamp(play_snap["target_cursor_x"] * 2.6, -2.6, 2.6)

        purr_vib = math.sin(self.phase * 36.0) * 0.42 * purr_intensity if purr_intensity > 0.05 else 0.0

        # System reaction motions
        sys_bx = 0.0
        sys_by = 0.0
        sys_hx = 0.0
        if st == "tired" and self.critical_low_bat:
            shiver = math.sin(self.phase * 32.0) * 0.52
            sys_bx += shiver
            sys_hx += shiver
        elif st == "net_drop":
            sys_hx += 1.4
        elif st == "net_reconnect":
            sys_by -= abs(math.sin(self.phase * 7.5)) * 2.6
        elif st == "download_done":
            dp = self.sys_reaction_prog
            if dp < 0.25:
                trot = dp / 0.25
                sys_bx -= (1.0 - trot) * 10.0
                if pers["has_walk_legs"]:
                    sys_by -= abs(math.sin(trot * math.pi * 3.0)) * 1.6

        if self.species_id == "penguin" and st == "eat" and eat_kind == "fish":
            eat_by -= abs(math.sin(self.phase * 10.0)) * 2.1

        beh_body_x = 0.0
        beh_body_y = 0.0
        beh_head_x = 0.0
        beh_head_y = 0.0
        beh_cur_x = self.cursor_smoothed

        if beh_name == "groom":
            beh_head_x = -0.8 * beh_env
            beh_head_y = 0.6 * beh_env + math.sin(self.phase * 6.5) * 0.35 * beh_env
        elif beh_name == "tail_chase":
            if beh_prog < 0.72:
                ang = (beh_prog / 0.72) * math.pi * 4.0
                beh_body_x = math.sin(ang) * 3.6 * beh_env
                beh_body_y = -abs(math.cos(ang)) * 1.1 * beh_env
                beh_head_x = math.sin(ang + 0.5) * 4.0 * beh_env
            else:
                # Sit dizzy for ~1s
                wob = math.sin(self.phase * 14.0) * 0.85 * beh_env
                beh_head_x = wob
        elif beh_name == "stretch":
            beh_body_y = 1.4 * beh_env
            beh_head_y = 1.9 * beh_env
            beh_head_x = -1.2 * beh_env
        elif beh_name == "knock":
            if beh_prog < 0.35:
                beh_cur_x = lerp(self.cursor_smoothed, 1.0, beh_env)
            elif beh_prog < 0.55:
                beh_cur_x = 0.0
                beh_head_x = 0.6 * beh_env
        elif beh_name == "reunion_joy":
            hop = abs(math.sin(self.phase * 8.0)) * 2.8 * beh_env
            beh_body_y = -hop
            beh_head_y = -hop * 1.1
        elif beh_name == "reunion_nudge":
            beh_head_x = math.sin(beh_prog * math.pi) * 1.4 * beh_env
            beh_head_y = 0.8 * beh_env

        slump_y = m["slump"] * 1.1
        relax_env = 0.0
        if now < self.relax_until and st not in ("meeting", "gaming", "sleep"):
            relax_env = math.sin(((self.relax_until - now) / 2.2) * math.pi) * 0.55

        tail_amp_out = self.pose["tail_amp"] * pers["tail_amp_mult"]
        if st == "gaming":
            # Focused twitch; nervous rapid jitter when performance proxy trips
            if self.gaming_stress >= 1:
                tail_amp_out *= 1.35 + 0.35 * abs(math.sin(self.phase * 11.0))

        return {
            "state": st,
            "prev_state": self.from_state,
            "blend": k,
            "phase": self.phase,
            "state_age": max(0.0, now - self.state_entered_at),
            "tail_phase": self.tail_phase,
            "tail_amp": tail_amp_out,
            "curl": self.pose["curl"],
            "body_y": self.pose["body_y"] + slump_y + relax_env - dance_hop * 1.8 - wake_hop * 3.0 - binky_hop + beh_body_y + eat_by + play_by + sys_by,
            "head_y": self.pose["head_y"] + slump_y * 1.35 + relax_env * 1.2 - dance_hop * 2.1 - wake_hop * 3.4 - binky_hop * 1.1 + beh_head_y + eat_by * 1.1 + play_by + sys_by,
            "head_x": beh_cur_x * 1.8 + dance_sway * 2.2 + beh_head_x + eat_hx + play_bx * 1.1 + purr_vib + sys_hx + sys_bx,
            "body_x": dance_sway * 0.9 + beh_body_x + eat_bx + play_bx + purr_vib + sys_bx,
            "breath": breath,
            "eye_open": self.pose["eye_open"] * blink_factor,
            "ear_droop": clamp(self.pose["ear_droop"] + m["ear_droop_add"], -0.2, 1.2),
            "ear_twitch": ear_twitch,
            "ear_twitch_side": self.twitch_side,
            "cursor_x": beh_cur_x,
            "chomp": chomp,
            "pant": pant,
            "yawn": yawn,
            "santa": self.pose.get("santa", 0.0),
            # Mood, behavior & interaction fields
            "mood_label": self.mood_label,
            "facing_away": 0.0 if st == "meeting" else m["facing_away"],
            "happy_blend": 0.0 if st == "meeting" else m["happy_blend"],
            "behavior": beh_name,
            "beh_prog": beh_prog,
            "beh_env": beh_env,
            "eat_kind": eat_kind or "plain",
            "eat_prog": eat_prog,
            "play": play_snap,
            "play_tired": play_snap["tired"],
            "purr_intensity": purr_intensity,
            "sys_prog": self.sys_reaction_prog,
            "critical_low_bat": self.critical_low_bat,
            "gaming_stress": self.gaming_stress,
            "unlock_banner": self.unlock_banner,
            "unlock_prog": unlock_prog,
        }
