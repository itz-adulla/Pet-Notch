"""Bunny species: very long independent ears, round fluffy body, puff tail, & binky hop."""

import math
import fenn
from pet.shapes import (
    BLACK,
    WHITE,
    _r,
    _thin,
)
from pet.species.base import SpeciesRig


class BunnySpecies(SpeciesRig):
    species_id = "bunny"
    display_name = "Bunny"
    default_pet_name = "Clover"

    ANCHORS = {
        **SpeciesRig.ANCHORS,
        "body_y_off": 4.6,
        "head_y_off": -4.6,
        "head_r_base": 7.1,
        "compact_hr_base": 7.2,
        "compact_hy_frac": 0.69,
        # Fit cap/beanie strictly between long upright ear bases
        "cap_y_mult": 0.78,
        "beanie_y_mult": 0.78,
        "cap_width_mult": 0.56,
        "headset_arc_span": (-36, 36),
    }

    PERSONALITY = {
        "breath_freq_mult": 1.1,
        "breath_amp_mult": 1.0,
        "tail_speed_mult": 1.0,
        "tail_amp_mult": 0.85,
        "twitch_freq_mult": 1.85,
        "hop_mult": 1.25,
        "has_walk_legs": True,
    }

    def draw_tail(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        s = rig["s"]
        bx, by, bm = rig["bx"], rig["by"], rig["body_mult"]
        curl = pose.get("curl", 0.0)
        stretch_env = pose["beh_env"] if pose.get("behavior") == "stretch" else 0.0
        wiggle = math.sin(pose.get("tail_phase", 0.0) * 1.6) * pose.get("tail_amp", 0.5) * 0.45 * s
        tx = bx + (6.8 + 2.4 * stretch_env - 1.2 * curl) * s * bm
        ty = by + (3.6 + 1.4 * stretch_env) * s + wiggle
        shapes.append(fenn.circle(_r(tx), _r(ty), _r(2.0 * s), fill=col))
        shapes.append(fenn.circle(_r(tx + 0.8 * s), _r(ty - 0.6 * s), _r(1.35 * s), fill=col))
        shapes.append(fenn.circle(_r(tx - 0.4 * s), _r(ty - 0.8 * s), _r(1.3 * s), fill=col))

    def draw_body(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        s = rig["s"]
        bx, by, bm = rig["bx"], rig["by"], rig["body_mult"]
        curl = pose.get("curl", 0.0)
        breath = pose.get("breath", 0.0)
        beh = pose.get("behavior")
        stretch_env = pose["beh_env"] if beh == "stretch" else 0.0

        b_scale = bm * (1.0 + 0.024 * breath)
        if stretch_env > 0.08:
            # Long lazy flop horizontally flat along the bottom
            r_mid = 5.8 * s * b_scale * (1.0 - 0.14 * stretch_env)
            fl_y = by + 2.2 * s * stretch_env
            front_x = bx - 5.2 * s * stretch_env
            back_x = bx + 6.4 * s * stretch_env
            shapes.append(fenn.circle(_r(front_x), _r(fl_y), _r(r_mid * 0.9), fill=col))
            shapes.append(fenn.circle(_r(back_x), _r(fl_y), _r(r_mid * 1.02), fill=col))
            shapes.append(fenn.circle(_r(bx), _r(fl_y - 0.4 * s), _r(r_mid * 1.05), fill=col))
        else:
            # Round fluffy bunny body
            top_r = 5.4 * s * b_scale * (1.0 + 0.1 * curl)
            bot_r = 7.7 * s * b_scale * (1.0 + 0.08 * curl)
            top_y = by - 3.2 * s * (1.0 - 0.55 * curl)
            bot_y = by + 2.6 * s
            shapes.append(fenn.circle(_r(bx), _r(bot_y), _r(bot_r), fill=col))
            shapes.append(fenn.circle(_r(bx), _r(top_y), _r(top_r), fill=col))
            shapes.append(fenn.polygon([
                [_r(bx - top_r * 0.94), _r(top_y)],
                [_r(bx + top_r * 0.94), _r(top_y)],
                [_r(bx + bot_r * 0.96), _r(bot_y)],
                [_r(bx - bot_r * 0.96), _r(bot_y)],
            ], fill=col))

    def draw_limbs(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        s = rig["s"]
        bx, bottom_y = rig["bx"], rig["bottom_y"]
        hx, hy = rig["hx"], rig["hy"]
        curl = pose.get("curl", 0.0)
        beh = pose.get("behavior")
        env = pose.get("beh_env", 0.0)
        prog = pose.get("beh_prog", 0.0)
        thin = _thin(s)
        stretch_env = env if beh == "stretch" else 0.0

        # Long bunny hind feet (kicked far back on lazy flop)
        for side in (-1, 1):
            bpx = bx + side * (4.6 + 3.4 * stretch_env) * s
            bpy = bottom_y - 0.7 * s
            shapes.append(fenn.circle(_r(bpx - side * 0.6 * s), _r(bpy), _r(1.75 * s), fill=col))
            shapes.append(fenn.circle(_r(bpx + side * 0.9 * s), _r(bpy), _r(1.55 * s), fill=col))

        if curl > 0.78:
            return

        paw_scale = 1.0 - curl * 0.45
        pw = 1.55 * s * paw_scale
        top_y = bottom_y - 3.6 * s * paw_scale
        paw_y = bottom_y - 0.3 * s
        sep_w = _r(max(0.6, 0.68 * s))
        custom_both = (beh == "groom" and env > 0.05)
        custom_right = False

        for side in (-1, 1):
            fx = bx + side * 1.9 * s
            py = paw_y
            if custom_both:
                # Groom variant: washes ears with BOTH front paws symmetrically
                rub = math.sin(pose["phase"] * 7.5) * 1.1 * s
                gx = hx + side * 2.6 * s
                gy = hy - 2.6 * s + rub
                fx = fx + (gx - fx) * env
                py = py + (gy - py) * env
                shapes.append(fenn.line([[_r(bx + side * 2.4 * s), _r(top_y)], [_r(fx), _r(py)]], color=col, width=_r(pw * 1.2)))
            elif stretch_env > 0.02:
                fx = bx + (side * 1.4 - 4.4 * stretch_env) * s
            elif pose.get("state") == "eat" and pose.get("eat_kind") == "full" and side == 1:
                custom_right = True
                rub = math.sin(pose["phase"] * 7.0) * 1.2 * s
                fx = bx + 0.6 * s + rub
                py = bottom_y - 3.6 * s
                shapes.append(fenn.line([[_r(bx + 2.6 * s), _r(top_y)], [_r(fx), _r(py)]], color=col, width=_r(pw * 1.15)))
                if not silhouette_only:
                    shapes.append(fenn.arc(_r(fx), _r(py), _r(pw * 1.05), -60, 120, color=BLACK, width=thin))
            elif pose.get("state") == "meeting" and pose.get("state_age", 9.9) < 3.0 and side == 1:
                custom_right = True
                age = float(pose.get("state_age", 0.0))
                shhh = (age / 0.35) if age < 0.35 else (max(0.0, (3.0 - age) / 0.65) if age > 2.35 else 1.0)
                shhh = shhh * shhh * (3.0 - 2.0 * shhh)
                fx = fx + (hx + 0.8 * s - fx) * shhh
                py = py + (hy + 3.0 * s - py) * shhh
                if shhh > 0.08:
                    shapes.append(fenn.line([[_r(bx + 2.2 * s), _r(top_y)], [_r(fx), _r(py)]], color=BLACK, width=_r(pw * 1.15 + thin * 1.5)))
                    shapes.append(fenn.line([[_r(bx + 2.2 * s), _r(top_y)], [_r(fx), _r(py)]], color=col, width=_r(pw * 1.1)))
                    shapes.append(fenn.line([[_r(fx), _r(py)], [_r(fx), _r(py - 1.8 * s * shhh)]], color=BLACK, width=_r(1.3 * s + thin)))
                    shapes.append(fenn.line([[_r(fx), _r(py)], [_r(fx), _r(py - 1.8 * s * shhh)]], color=col, width=_r(1.1 * s)))
            elif beh == "knock" and side == 1 and 0.30 <= prog <= 0.68:
                custom_right = True
                swipe = math.sin(((prog - 0.30) / 0.38) * math.pi)
                fx += swipe * 6.5 * s
                py -= swipe * 1.4 * s
                shapes.append(fenn.line([[_r(bx + 2.2 * s), _r(paw_y - 1.2 * s)], [_r(fx), _r(py)]], color=col, width=_r(pw * 1.2)))

            shapes.append(fenn.circle(_r(fx), _r(py), _r(pw), fill=col))
            if not silhouette_only and not custom_both and (not custom_right or side == -1) and stretch_env < 0.2:
                shapes.append(fenn.line([[_r(fx + side * pw * 0.92), _r(top_y)], [_r(fx + side * pw * 0.92), _r(paw_y + pw * 0.3)]], color=BLACK, width=sep_w))

        if not silhouette_only and not custom_both and not custom_right and stretch_env < 0.2:
            shapes.append(fenn.line([[_r(bx), _r(top_y + 0.4 * s)], [_r(bx), _r(paw_y + pw * 0.85)]], color=BLACK, width=sep_w))

    def draw_head(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        hx, hy, hr, s = rig["hx"], rig["hy"], rig["hr"], rig["s"]
        beh = pose.get("behavior")
        stretch_env = pose["beh_env"] if beh == "stretch" else 0.0
        # On lazy flop stretch, head rests lower forward
        hx_eff = hx - stretch_env * 2.2 * s
        hy_eff = hy + stretch_env * 3.8 * s
        rig["hx_eff"] = hx_eff
        rig["hy_eff"] = hy_eff

        shapes.append(fenn.circle(_r(hx_eff - hr * 0.16), _r(hy_eff + hr * 0.08), _r(hr * 0.92), fill=col))
        shapes.append(fenn.circle(_r(hx_eff + hr * 0.16), _r(hy_eff + hr * 0.08), _r(hr * 0.92), fill=col))
        shapes.append(fenn.circle(_r(hx_eff), _r(hy_eff), _r(hr * 0.95), fill=col))

    def draw_ears(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        hx = rig.get("hx_eff", rig["hx"])
        hy = rig.get("hy_eff", rig["hy"])
        hr, s = rig["hr"], rig["s"]

        st = pose.get("state", "idle")
        beh = pose.get("behavior")
        env = pose.get("beh_env", 0.0)
        # Droop strongly when sulking, sleeping, or tired; pull gently during ear wash
        ear_droop = pose.get("ear_droop", 0.0)
        if st in ("sleep", "tired") or pose.get("mood_label") == "sulking":
            ear_droop = max(ear_droop, 0.72)
        stretch_env = env if beh == "stretch" else 0.0
        twitch = pose.get("ear_twitch", 0.0)
        tw_side = pose.get("ear_twitch_side", 1)

        for side in (-1, 1):
            base_x = hx + side * hr * 0.46
            base_y = hy - hr * 0.72
            ind_tw = twitch * 1.1 if side == tw_side else 0.0
            groom_pull = 0.28 * env if beh == "groom" else 0.0
            bend = min(1.25, ear_droop * 0.78 + stretch_env * 0.52 + groom_pull + ind_tw * 0.18)

            # Smooth quadratic Bezier curve spine for long ear (5 discs, zero knobby steps when drooped!)
            ear_len = hr * 1.50
            ctrl_x = base_x + side * hr * (0.14 + bend * 0.42)
            ctrl_y = base_y - ear_len * (0.58 - bend * 0.34)
            tip_x = base_x + side * (hr * (0.28 + bend * 0.98) - ind_tw * 0.5 * s)
            tip_y = base_y - ear_len * (1.0 - bend * 0.88) + bend * 1.6 * s

            for idx in range(9):
                t = idx / 8.0
                mt = 1.0 - t
                px = mt * mt * base_x + 2 * mt * t * ctrl_x + t * t * tip_x
                py = mt * mt * base_y + 2 * mt * t * ctrl_y + t * t * tip_y
                rad = hr * (0.24 - 0.07 * t)
                shapes.append(fenn.circle(_r(px), _r(py), _r(rad), fill=col))

    def draw_face(self, shapes, rig, pose):
        if pose.get("facing_away", 0.0) >= 0.5:
            return
        hx = rig.get("hx_eff", rig["hx"])
        hy = rig.get("hy_eff", rig["hy"])
        hr, s = rig["hr"], rig["s"]

        cur_x = pose.get("cursor_x", 0.0) * 1.0 * s
        eye_y = hy - hr * 0.04
        sep = hr * 0.42
        eye_open = pose.get("eye_open", 1.0)
        st = pose.get("state", "idle")
        beh = pose.get("behavior")
        happy_b = pose.get("happy_blend", 0.0)

        if st in ("love", "wake", "battery_full", "net_reconnect") or beh == "reunion_joy":
            for side in (-1, 1):
                ex = hx + side * sep + cur_x * 0.35
                shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.55 * s), _r(1.55 * s), -65, 65, color=BLACK, width=_r(max(1.05, 1.25 * s))))
        elif pose.get("purr_intensity", 0.0) > 0.45 or st == "charging":
            for side in (-1, 1):
                ex = hx + side * sep + cur_x * 0.25
                shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.35 * s), _r(1.55 * s), -58, 58, color=BLACK, width=_r(max(1.0, 1.2 * s))))
        elif st == "meeting":
            if eye_open <= 0.26:
                for side in (-1, 1):
                    ex = hx + side * sep
                    shapes.append(fenn.line([[_r(ex - 1.4 * s), _r(eye_y)], [_r(ex + 1.4 * s), _r(eye_y)]], color=BLACK, width=_r(max(1.0, 1.2 * s))))
            else:
                er = 0.95 * s
                for side in (-1, 1):
                    ex = hx + side * sep
                    shapes.append(fenn.circle(_r(ex), _r(eye_y + 0.2 * s), _r(max(0.55, er)), fill=BLACK))
                    shapes.append(fenn.circle(_r(ex), _r(eye_y - 0.5 * s), _r(er * 1.15), fill=WHITE))
                    shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.1 * s), _r(1.5 * s), -60, 60, color=BLACK, width=_r(max(0.95, 1.1 * s))))
        elif (st == "idle" and happy_b > 0.55) or beh in ("groom", "reunion_nudge"):
            for side in (-1, 1):
                ex = hx + side * sep + cur_x * 0.3
                shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.35 * s), _r(1.5 * s), -55, 55, color=BLACK, width=_r(max(1.0, 1.2 * s))))
        elif eye_open <= 0.26:
            for side in (-1, 1):
                ex = hx + side * sep + cur_x * 0.5
                if st in ("sleep", "tired", "night"):
                    shapes.append(fenn.arc(_r(ex), _r(eye_y - 0.5 * s), _r(1.55 * s), 120, 240, color=BLACK, width=_r(max(1.0, 1.2 * s))))
                else:
                    shapes.append(fenn.line([[_r(ex - 1.4 * s), _r(eye_y)], [_r(ex + 1.4 * s), _r(eye_y)]], color=BLACK, width=_r(max(1.0, 1.2 * s))))
        else:
            er = 1.0 * s * min(1.0, eye_open)
            ov = 0.32 * s * min(1.0, eye_open)
            for side in (-1, 1):
                ex = hx + side * sep + cur_x
                shapes.append(fenn.circle(_r(ex), _r(eye_y - ov), _r(max(0.55, er)), fill=BLACK))
                shapes.append(fenn.circle(_r(ex), _r(eye_y + ov), _r(max(0.55, er)), fill=BLACK))
                if eye_open < 0.72:
                    lid_y = eye_y - er * (0.55 + (0.72 - eye_open) * 0.8)
                    shapes.append(fenn.circle(_r(ex), _r(lid_y), _r(er * 1.2), fill=WHITE))

        # Subtle rapid twitching bunny nose
        nose_tw = math.sin(pose["phase"] * 15.0) * 0.22 * s if st not in ("sleep", "meeting") else 0.0
        nx = hx + cur_x * 0.72
        ny = eye_y + 1.85 * s + nose_tw
        shapes.append(fenn.polygon([
            [_r(nx - 0.8 * s), _r(ny - 0.35 * s)],
            [_r(nx + 0.8 * s), _r(ny - 0.35 * s)],
            [_r(nx), _r(ny + 0.6 * s)],
        ], fill=BLACK))

        # Tiny bunny Y/W mouth
        mw = _r(max(0.85, 0.95 * s))
        if (st == "hot" or pose.get("play_tired")) and pose.get("pant", 0.0) > 0.25:
            shapes.append(fenn.circle(_r(nx), _r(ny + 1.55 * s), _r(1.05 * s), fill=BLACK))
        elif st == "eat" and pose.get("eat_kind") != "full" and 0.38 <= pose.get("eat_prog", 0.0) < 0.82:
            shapes.append(fenn.circle(_r(nx), _r(ny + 1.5 * s), _r(1.15 * s * (0.35 + 0.65 * pose.get("chomp", 0.5))), fill=BLACK))
        elif st in ("tired", "sad"):
            shapes.append(fenn.arc(_r(nx), _r(ny + 2.3 * s), _r(1.3 * s), -55, 55, color=BLACK, width=mw))
        elif st != "sleep":
            shapes.append(fenn.arc(_r(nx - 0.85 * s), _r(ny + 0.65 * s), _r(0.95 * s), 105, 240, color=BLACK, width=mw))
            shapes.append(fenn.arc(_r(nx + 0.85 * s), _r(ny + 0.65 * s), _r(0.95 * s), 120, 255, color=BLACK, width=mw))

    def draw_compact_head(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        self.draw_head(shapes, rig, pose, col=col, silhouette_only=silhouette_only)
        self.draw_ears(shapes, rig, pose, col=col, silhouette_only=silhouette_only)
        if not silhouette_only:
            self.draw_face(shapes, rig, pose)
