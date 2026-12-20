"""Dog species: floppy bouncing ears, short snout + nose, wagging tail, & happy tongue."""

import math
import fenn
from pet.shapes import (
    BLACK,
    WHITE,
    _r,
    _thin,
    add_face_cutouts,
    add_pear_body,
)
from pet.species.base import SpeciesRig

_DOG_TAIL_TS = (0.0, 0.25, 0.5, 0.75, 1.0)


class DogSpecies(SpeciesRig):
    species_id = "dog"
    display_name = "Dog"
    default_pet_name = "Biscuit"

    ANCHORS = {
        **SpeciesRig.ANCHORS,
        "head_r_base": 7.5,
        "cap_y_mult": 0.80,
        "beanie_y_mult": 0.80,
        "cap_width_mult": 0.86,
        "headset_arc_span": (-52, 42),
    }

    PERSONALITY = {
        "breath_freq_mult": 1.15,
        "breath_amp_mult": 1.05,
        "tail_speed_mult": 1.45,
        "tail_amp_mult": 1.25,
        "twitch_freq_mult": 0.9,
        "hop_mult": 1.12,
        "has_walk_legs": True,
    }

    def draw_tail(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        s = rig["s"]
        bx, by = rig["bx"], rig["by"]
        bm = rig["body_mult"]
        curl = pose.get("curl", 0.0)
        beh = pose.get("behavior")
        stretch_env = pose["beh_env"] if beh == "stretch" else (0.75 if pose.get("state") == "battery_full" else 0.0)
        # Play bow lifts hind tail higher & wags enthusiastically
        wag_boost = 1.65 if (pose.get("happy_blend", 0.0) > 0.45 or stretch_env > 0.2 or pose.get("state") in ("love", "wake")) else 1.0
        amp = pose.get("tail_amp", 0.8) * wag_boost * (1.0 - 0.5 * curl)
        wag = math.sin(pose.get("tail_phase", 0.0) * 1.45) * amp * 2.6 * s

        base_x = bx + 5.8 * s * bm
        base_y = by + 3.2 * s - stretch_env * 2.2 * s
        for t in _DOG_TAIL_TS:
            rad = (2.1 - 1.0 * t) * s
            px = base_x + t * 5.6 * s * (1.0 - 0.25 * curl) + wag * t * 0.55
            py = base_y - (t ** 1.2) * 6.0 * s + wag * t * 0.35
            shapes.append(fenn.circle(_r(px), _r(py), _r(rad), fill=col))

    def draw_body(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        s = rig["s"]
        bx, by, bm = rig["bx"], rig["by"], rig["body_mult"]
        curl = pose.get("curl", 0.0)
        beh = pose.get("behavior")
        stretch_env = pose["beh_env"] if beh == "stretch" else (0.75 if pose.get("state") == "battery_full" else 0.0)

        if stretch_env > 0.1 and curl < 0.3:
            # Play bow: chest drops low near floor while hind hips stay up high
            b_scale = bm * (1.0 + 0.022 * pose.get("breath", 0.0))
            chest_r = 5.5 * s * b_scale
            hip_r = 7.2 * s * b_scale
            chest_x = bx - 2.6 * s * stretch_env
            chest_y = by + 1.8 * s * stretch_env - 1.0 * s * (1.0 - stretch_env)
            hip_x = bx + 2.2 * s * stretch_env
            hip_y = by + 0.8 * s
            shapes.append(fenn.circle(_r(hip_x), _r(hip_y), _r(hip_r), fill=col))
            shapes.append(fenn.circle(_r(chest_x), _r(chest_y), _r(chest_r), fill=col))
            shapes.append(fenn.polygon([
                [_r(chest_x - chest_r * 0.6), _r(chest_y - chest_r * 0.6)],
                [_r(hip_x + hip_r * 0.6), _r(hip_y - hip_r * 0.7)],
                [_r(hip_x + hip_r * 0.7), _r(hip_y + hip_r * 0.65)],
                [_r(chest_x - chest_r * 0.5), _r(chest_y + chest_r * 0.85)],
            ], fill=col))
        else:
            add_pear_body(shapes, bx, by, s, bm, pose.get("breath", 0.0), curl, stretch_env=0.0)

    def draw_limbs(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        s = rig["s"]
        bx, bottom_y = rig["bx"], rig["bottom_y"]
        hx, hy = rig["hx"], rig["hy"]
        curl = pose.get("curl", 0.0)
        beh = pose.get("behavior")
        env = pose.get("beh_env", 0.0)
        prog = pose.get("beh_prog", 0.0)
        thin = _thin(s)

        # Groom variant: back right leg raises up to scratch the floppy ear!
        scratching = (beh == "groom" and env > 0.05)

        for side in (-1, 1):
            bpx = bx + side * 4.8 * s
            bpy = bottom_y - 0.8 * s
            if scratching and side == 1:
                kick = math.sin(pose["phase"] * 18.0) * 1.1 * s * env
                lx = bpx + (hx + 6.2 * s - bpx) * env * 0.55
                ly = bpy + (hy + 3.2 * s + kick - bpy) * env
                shapes.append(fenn.line([[_r(bpx), _r(bpy - 1.5 * s)], [_r(lx), _r(ly)]], color=col, width=_r(2.4 * s)))
                shapes.append(fenn.circle(_r(lx), _r(ly), _r(1.6 * s), fill=col))
            else:
                shapes.append(fenn.circle(_r(bpx - side * 0.35 * s), _r(bpy), _r(1.85 * s), fill=col))
                shapes.append(fenn.circle(_r(bpx + side * 0.45 * s), _r(bpy), _r(1.65 * s), fill=col))

        if curl > 0.78:
            return

        stretch_env = env if beh == "stretch" else 0.0
        paw_scale = 1.0 - curl * 0.45
        pw = 1.65 * s * paw_scale
        top_y = bottom_y - 3.8 * s * paw_scale
        paw_y = bottom_y - 0.3 * s
        sep_w = _r(max(0.6, 0.68 * s))
        custom_right = False

        for side in (-1, 1):
            fx = bx + side * 2.0 * s
            py = paw_y
            if stretch_env > 0.02:
                # Play bow pushes both front paws forward
                fx = bx + (side * 1.8 - 3.6 * stretch_env) * s
                py = paw_y + 0.2 * s
            elif pose.get("state") == "eat" and pose.get("eat_kind") == "full" and side == 1:
                custom_right = True
                rub = math.sin(pose["phase"] * 7.0) * 1.2 * s
                fx = bx + 0.6 * s + rub
                py = bottom_y - 3.6 * s
                shapes.append(fenn.line([[_r(bx + 2.8 * s), _r(top_y)], [_r(fx), _r(py)]], color=col, width=_r(pw * 1.2)))
                if not silhouette_only:
                    shapes.append(fenn.arc(_r(fx), _r(py), _r(pw * 1.05), -60, 120, color=BLACK, width=thin))
            elif pose.get("state") == "meeting" and pose.get("state_age", 9.9) < 3.0 and side == 1:
                custom_right = True
                age = float(pose.get("state_age", 0.0))
                shhh = (age / 0.35) if age < 0.35 else (max(0.0, (3.0 - age) / 0.65) if age > 2.35 else 1.0)
                shhh = shhh * shhh * (3.0 - 2.0 * shhh)
                fx = fx + (hx + 0.8 * s - fx) * shhh
                py = py + (hy + 3.2 * s - py) * shhh
                if shhh > 0.08:
                    shapes.append(fenn.line([[_r(bx + 2.4 * s), _r(top_y)], [_r(fx), _r(py)]], color=BLACK, width=_r(pw * 1.15 + thin * 1.5)))
                    shapes.append(fenn.line([[_r(bx + 2.4 * s), _r(top_y)], [_r(fx), _r(py)]], color=col, width=_r(pw * 1.1)))
                    shapes.append(fenn.line([[_r(fx), _r(py)], [_r(fx), _r(py - 1.8 * s * shhh)]], color=BLACK, width=_r(1.35 * s + thin)))
                    shapes.append(fenn.line([[_r(fx), _r(py)], [_r(fx), _r(py - 1.8 * s * shhh)]], color=col, width=_r(1.15 * s)))
            elif beh == "knock" and side == 1 and 0.30 <= prog <= 0.68:
                custom_right = True
                swipe = math.sin(((prog - 0.30) / 0.38) * math.pi)
                fx += swipe * 6.5 * s
                py -= swipe * 1.4 * s
                shapes.append(fenn.line([[_r(bx + 2.2 * s), _r(paw_y - 1.2 * s)], [_r(fx), _r(py)]], color=col, width=_r(pw * 1.25)))

            shapes.append(fenn.circle(_r(fx), _r(py), _r(pw), fill=col))
            if not silhouette_only and (not custom_right or side == -1) and stretch_env < 0.2:
                shapes.append(fenn.line([[_r(fx + side * pw * 0.92), _r(top_y)], [_r(fx + side * pw * 0.92), _r(paw_y + pw * 0.3)]], color=BLACK, width=sep_w))

        if not silhouette_only and not custom_right and stretch_env < 0.2:
            shapes.append(fenn.line([[_r(bx), _r(top_y + 0.4 * s)], [_r(bx), _r(paw_y + pw * 0.85)]], color=BLACK, width=sep_w))

    def draw_head(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        hx, hy, hr, s = rig["hx"], rig["hy"], rig["hr"], rig["s"]
        beh = pose.get("behavior")
        stretch_env = pose["beh_env"] if beh == "stretch" else 0.0
        # Play bow lowers head slightly toward front paws
        hy_eff = hy + stretch_env * 2.2 * s
        rig["hx_eff"] = hx
        rig["hy_eff"] = hy_eff

        shapes.append(fenn.circle(_r(hx - hr * 0.08), _r(hy_eff), _r(hr * 0.96), fill=col))
        shapes.append(fenn.circle(_r(hx + hr * 0.08), _r(hy_eff), _r(hr * 0.96), fill=col))
        shapes.append(fenn.circle(_r(hx), _r(hy_eff), _r(hr * 0.98), fill=col))
        # Short rounded dog snout bump below eye line
        cur_x = pose.get("cursor_x", 0.0) * 0.7 * s
        shapes.append(fenn.circle(_r(hx + cur_x * 0.6), _r(hy_eff + hr * 0.38), _r(hr * 0.44), fill=col))

    def draw_ears(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        hx = rig.get("hx_eff", rig["hx"])
        hy = rig.get("hy_eff", rig["hy"])
        hr, s = rig["hr"], rig["s"]
        thin = _thin(s)

        # Floppy ears bounce when moving, jumping, waking, or twitching
        motion_flop = min(1.0, abs(pose.get("head_x", 0.0)) * 0.14 + abs(pose.get("body_y", 0.0)) * 0.15)
        droop = pose.get("ear_droop", 0.0)
        twitch = pose.get("ear_twitch", 0.0)
        tw_side = pose.get("ear_twitch_side", 1)

        for side in (-1, 1):
            tw = twitch * 1.4 * s if side == tw_side else 0.0
            swing = (motion_flop * 1.9 * s + tw) * (1.0 - min(0.6, droop * 0.4))
            top_x = hx + side * hr * 0.86
            top_y = hy - hr * 0.42
            bot_x = hx + side * (hr * 1.12 + swing)
            bot_y = hy + hr * 0.62 - swing * 0.45 + droop * 1.0 * s

            shapes.append(fenn.circle(_r(top_x), _r(top_y), _r(hr * 0.32), fill=col))
            shapes.append(fenn.circle(_r(bot_x), _r(bot_y), _r(hr * 0.38), fill=col))
            shapes.append(fenn.polygon([
                [_r(top_x - side * hr * 0.24), _r(top_y)],
                [_r(top_x + side * hr * 0.26), _r(top_y - hr * 0.12)],
                [_r(bot_x + side * hr * 0.34), _r(bot_y)],
                [_r(bot_x - side * hr * 0.26), _r(bot_y + hr * 0.06)],
            ], fill=col))
            if not silhouette_only:
                # Subtle inner fold separation line along cheek seam
                shapes.append(fenn.line([
                    [_r(top_x - side * hr * 0.16), _r(top_y + hr * 0.18)],
                    [_r(bot_x - side * hr * 0.22), _r(bot_y + hr * 0.08)],
                ], color=BLACK, width=_r(max(0.65, 0.72 * s))))

    def draw_face(self, shapes, rig, pose):
        if pose.get("facing_away", 0.0) >= 0.5:
            return
        hx = rig.get("hx_eff", rig["hx"])
        hy = rig.get("hy_eff", rig["hy"])
        hr, s = rig["hr"], rig["s"]
        thin = _thin(s)

        # Reuse shared eye rendering cleanly via face cutouts helper's eye logic? Let's keep dog's snout/nose/tongue crisp!
        cur_x = pose.get("cursor_x", 0.0) * 1.05 * s
        eye_y = hy - hr * 0.08
        sep = hr * 0.40
        eye_open = pose.get("eye_open", 1.0)
        st = pose.get("state", "idle")
        beh = pose.get("behavior")
        beh_prog = pose.get("beh_prog", 0.0)
        happy_b = pose.get("happy_blend", 0.0)

        # Eyes
        if st in ("love", "wake", "battery_full", "net_reconnect") or beh == "reunion_joy":
            for side in (-1, 1):
                ex = hx + side * sep + cur_x * 0.35
                shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.6 * s), _r(1.6 * s), -65, 65, color=BLACK, width=_r(max(1.1, 1.3 * s))))
        elif pose.get("purr_intensity", 0.0) > 0.45 or st == "charging":
            for side in (-1, 1):
                ex = hx + side * sep + cur_x * 0.25
                shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.35 * s), _r(1.6 * s), -58, 58, color=BLACK, width=_r(max(1.0, 1.25 * s))))
        elif st == "meeting":
            if eye_open <= 0.26:
                for side in (-1, 1):
                    ex = hx + side * sep
                    shapes.append(fenn.line([[_r(ex - 1.45 * s), _r(eye_y)], [_r(ex + 1.45 * s), _r(eye_y)]], color=BLACK, width=_r(max(1.0, 1.2 * s))))
            else:
                er = 0.98 * s
                for side in (-1, 1):
                    ex = hx + side * sep
                    shapes.append(fenn.circle(_r(ex), _r(eye_y + 0.22 * s), _r(max(0.55, er)), fill=BLACK))
                    shapes.append(fenn.circle(_r(ex), _r(eye_y - 0.50 * s), _r(er * 1.15), fill=WHITE))
                    shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.1 * s), _r(1.5 * s), -60, 60, color=BLACK, width=_r(max(0.95, 1.15 * s))))
        elif eye_open <= 0.26:
            for side in (-1, 1):
                ex = hx + side * sep + cur_x * 0.5
                if st in ("sleep", "tired", "night"):
                    shapes.append(fenn.arc(_r(ex), _r(eye_y - 0.5 * s), _r(1.6 * s), 120, 240, color=BLACK, width=_r(max(1.0, 1.25 * s))))
                else:
                    shapes.append(fenn.line([[_r(ex - 1.4 * s), _r(eye_y)], [_r(ex + 1.4 * s), _r(eye_y)]], color=BLACK, width=_r(max(1.0, 1.25 * s))))
        else:
            er = 1.05 * s * min(1.0, eye_open)
            ov = 0.32 * s * min(1.0, eye_open)
            for side in (-1, 1):
                ex = hx + side * sep + cur_x
                shapes.append(fenn.circle(_r(ex), _r(eye_y - ov), _r(max(0.6, er)), fill=BLACK))
                shapes.append(fenn.circle(_r(ex), _r(eye_y + ov), _r(max(0.6, er)), fill=BLACK))
                if eye_open < 0.72:
                    lid_y = eye_y - er * (0.55 + (0.72 - eye_open) * 0.8)
                    shapes.append(fenn.circle(_r(ex), _r(lid_y), _r(er * 1.2), fill=WHITE))

        # Big round dog snout nose cut-out
        nx = hx + cur_x * 0.7
        ny = eye_y + 2.0 * s
        shapes.append(fenn.circle(_r(nx - 0.4 * s), _r(ny - 0.1 * s), _r(0.85 * s), fill=BLACK))
        shapes.append(fenn.circle(_r(nx + 0.4 * s), _r(ny - 0.1 * s), _r(0.85 * s), fill=BLACK))
        shapes.append(fenn.circle(_r(nx), _r(ny + 0.35 * s), _r(0.75 * s), fill=BLACK))

        # Mouth + open tongue when happy, hot, excited, or play-tired
        mw = _r(max(0.85, 1.0 * s))
        show_tongue = (
            st in ("hot", "love", "wake", "battery_full", "net_reconnect")
            or happy_b > 0.45
            or pose.get("play_tired")
            or (beh == "stretch" and pose.get("beh_env", 0.0) > 0.3)
        )
        if st == "eat" and pose.get("eat_kind") != "full" and 0.38 <= pose.get("eat_prog", 0.0) < 0.82:
            shapes.append(fenn.circle(_r(nx), _r(ny + 1.8 * s), _r(1.25 * s * (0.35 + 0.65 * pose.get("chomp", 0.5))), fill=BLACK))
        elif st == "night" and pose.get("yawn", 0.0) > 0.45:
            shapes.append(fenn.circle(_r(nx), _r(ny + 1.8 * s), _r(1.2 * s * pose["yawn"]), fill=BLACK))
        elif show_tongue and st != "sleep" and st != "meeting":
            # Open happy mouth arc + small white tongue with thin black outline
            pant_bob = math.sin(pose["phase"] * 9.0) * 0.25 * s if (st == "hot" or pose.get("play_tired")) else 0.0
            shapes.append(fenn.arc(_r(nx - 0.85 * s), _r(ny + 0.85 * s), _r(0.95 * s), 105, 240, color=BLACK, width=mw))
            shapes.append(fenn.arc(_r(nx + 0.85 * s), _r(ny + 0.85 * s), _r(0.95 * s), 120, 255, color=BLACK, width=mw))
            tx = nx
            ty = ny + 2.0 * s + pant_bob
            shapes.append(fenn.circle(_r(tx), _r(ty + 0.45 * s), _r(0.92 * s), fill=WHITE, stroke=BLACK, width=thin))
            shapes.append(fenn.line([[_r(tx), _r(ty - 0.1 * s)], [_r(tx), _r(ty + 0.75 * s)]], color=BLACK, width=_r(max(0.55, 0.65 * s))))
        elif st in ("tired", "sad"):
            shapes.append(fenn.arc(_r(nx), _r(ny + 2.6 * s), _r(1.4 * s), -55, 55, color=BLACK, width=mw))
        elif st != "sleep":
            shapes.append(fenn.arc(_r(nx - 0.9 * s), _r(ny + 0.9 * s), _r(1.0 * s), 105, 240, color=BLACK, width=mw))
            shapes.append(fenn.arc(_r(nx + 0.9 * s), _r(ny + 0.9 * s), _r(1.0 * s), 120, 255, color=BLACK, width=mw))

    def draw_compact_head(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        self.draw_head(shapes, rig, pose, col=col, silhouette_only=silhouette_only)
        self.draw_ears(shapes, rig, pose, col=col, silhouette_only=silhouette_only)
        if not silhouette_only:
            self.draw_face(shapes, rig, pose)
