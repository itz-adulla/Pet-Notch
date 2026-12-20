"""Penguin species: oval body, flippers, thin-outlined belly/face mask, beak, & waddle."""

import math
import fenn
from pet.shapes import BLACK, WHITE, _r, _thin
from pet.species.base import SpeciesRig


class PenguinSpecies(SpeciesRig):
    species_id = "penguin"
    display_name = "Penguin"
    default_pet_name = "Pip"

    ANCHORS = {
        **SpeciesRig.ANCHORS,
        "body_y_off": 4.0,
        "head_y_off": -5.0,
        "head_r_base": 6.8,
        "bottom_off": 9.2,
        "compact_hr_base": 8.8,
        "compact_hy_frac": 0.58,
        "cap_y_mult": 0.80,
        "beanie_y_mult": 0.80,
        "cap_width_mult": 1.0,
        "headset_arc_span": (-58, 42),
    }

    PERSONALITY = {
        "breath_freq_mult": 0.92,
        "breath_amp_mult": 0.85,
        "tail_speed_mult": 0.85,
        "tail_amp_mult": 0.65,
        "twitch_freq_mult": 0.75,
        "hop_mult": 0.95,
        "has_walk_legs": True,
    }

    def draw_tail(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        s = rig["s"]
        bx, by, bm = rig["bx"], rig["by"], rig["body_mult"]
        wag = math.sin(pose.get("tail_phase", 0.0)) * pose.get("tail_amp", 0.5) * 0.7 * s
        tx = bx + 6.4 * s * bm
        ty = by + 4.8 * s
        shapes.append(fenn.polygon([
            [_r(tx - 1.2 * s), _r(ty - 1.4 * s)],
            [_r(tx - 0.8 * s), _r(ty + 1.4 * s)],
            [_r(tx + 3.2 * s), _r(ty + 0.5 * s + wag)],
        ], fill=col))

    def draw_body(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        s = rig["s"]
        bx, by, bm = rig["bx"], rig["by"], rig["body_mult"]
        curl = pose.get("curl", 0.0)
        breath = pose.get("breath", 0.0)
        beh = pose.get("behavior")
        stretch_env = pose["beh_env"] if beh == "stretch" else (0.75 if pose.get("state") == "battery_full" else 0.0)

        # Formal waddle sway when moving/dancing/happy
        st = pose.get("state", "idle")
        waddle = 0.0
        if st in ("dance", "wake", "download_done", "net_reconnect") or beh in ("tail_chase", "reunion_joy"):
            waddle = math.sin(pose["phase"] * 7.0) * 1.15 * s
        rig["waddle"] = waddle

        b_scale = bm * (1.0 + 0.02 * breath)
        top_r = 5.4 * s * b_scale * (1.0 + 0.10 * curl)
        bot_r = 7.6 * s * b_scale * (1.0 + 0.08 * curl)
        # Tall stretch lifts shoulders cleanly
        top_y = by - 4.0 * s * (1.0 - 0.5 * curl) - 1.8 * s * stretch_env
        bot_y = by + 2.4 * s
        cx = bx + waddle * 0.45

        shapes.append(fenn.circle(_r(cx), _r(bot_y), _r(bot_r), fill=col))
        shapes.append(fenn.circle(_r(cx), _r(top_y), _r(top_r), fill=col))
        shapes.append(fenn.polygon([
            [_r(cx - top_r * 0.95), _r(top_y)],
            [_r(cx + top_r * 0.95), _r(top_y)],
            [_r(cx + bot_r * 0.97), _r(bot_y)],
            [_r(cx - bot_r * 0.97), _r(bot_y)],
        ], fill=col))

        # Thin black outline-only belly patch (NO filled black!)
        if not silhouette_only and curl < 0.7:
            thin = _thin(s)
            belly_y = by + 2.1 * s
            belly_r = bot_r * 0.72
            shapes.append(fenn.arc(_r(cx), _r(belly_y), _r(belly_r), -145, 145, color=BLACK, width=_r(max(0.6, 0.7 * s))))

    def draw_limbs(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        s = rig["s"]
        bx, by, bottom_y = rig["bx"], rig["by"], rig["bottom_y"]
        bm = rig["body_mult"]
        waddle = rig.get("waddle", 0.0)
        curl = pose.get("curl", 0.0)
        beh = pose.get("behavior")
        env = pose.get("beh_env", 0.0)
        prog = pose.get("beh_prog", 0.0)
        st = pose.get("state", "idle")
        thin = _thin(s)

        # Short webbed feet at bottom
        for side in (-1, 1):
            step = max(0.0, side * waddle * 0.7)
            fx = bx + side * 3.8 * s
            fy = bottom_y - 0.55 * s - step
            shapes.append(fenn.circle(_r(fx), _r(fy), _r(1.55 * s), fill=col))
            shapes.append(fenn.circle(_r(fx + side * 0.9 * s), _r(fy + 0.1 * s), _r(1.35 * s), fill=col))
            if not silhouette_only:
                shapes.append(fenn.line([[_r(fx - 0.8 * s), _r(fy + 1.2 * s)], [_r(fx + side * 1.6 * s), _r(fy + 1.2 * s)]], color=BLACK, width=_r(max(0.6, 0.65 * s))))

        if curl > 0.78:
            return

        # Flippers instead of arms (flap on happy/dance/fish, fan when hot, preen on groom)
        happy_flap = (st in ("dance", "wake", "love", "net_reconnect") or pose.get("happy_blend", 0.0) > 0.45 or (st == "eat" and pose.get("eat_kind") == "fish"))
        fanning = (st == "hot" or pose.get("play_tired"))
        stretching = (beh == "stretch" and env > 0.05)

        for side in (-1, 1):
            sh_x = bx + waddle * 0.4 + side * 5.6 * s * bm
            sh_y = by - 2.4 * s

            if beh == "groom" and side == 1 and env > 0.05:
                # Preening one raised flipper
                preen = math.sin(pose["phase"] * 6.5) * 0.9 * s
                tip_x = bx + 2.6 * s
                tip_y = by - 0.2 * s + preen
            elif beh == "knock" and side == 1 and 0.30 <= prog <= 0.68:
                swipe = math.sin(((prog - 0.30) / 0.38) * math.pi)
                tip_x = sh_x + (3.2 + swipe * 5.2) * s
                tip_y = sh_y + 1.8 * s - swipe * 1.6 * s
            elif pose.get("state") == "meeting" and pose.get("state_age", 9.9) < 3.0 and side == 1:
                age = float(pose.get("state_age", 0.0))
                shhh = (age / 0.35) if age < 0.35 else (max(0.0, (3.0 - age) / 0.65) if age > 2.35 else 1.0)
                shhh = shhh * shhh * (3.0 - 2.0 * shhh)
                tip_x = sh_x + (rig["hx"] + 0.8 * s - sh_x) * shhh
                tip_y = sh_y + 4.4 * s + (rig["hy"] + 2.6 * s - (sh_y + 4.4 * s)) * shhh
            elif fanning:
                fan = math.sin(pose["phase"] * 16.0) * 2.4 * s
                tip_x = sh_x + side * (3.6 * s)
                tip_y = sh_y - 2.2 * s + fan
            elif stretching:
                tip_x = sh_x + side * (2.8 * s)
                tip_y = sh_y - 5.0 * s * env + 4.0 * s * (1.0 - env)
            elif happy_flap:
                flap = math.sin(pose["phase"] * 12.0) * 3.0 * s
                tip_x = sh_x + side * (4.2 * s)
                tip_y = sh_y + 0.6 * s - abs(flap)
            else:
                tip_x = sh_x + side * 2.3 * s
                tip_y = sh_y + 5.2 * s

            mid_x = (sh_x + tip_x) * 0.5 + side * 0.8 * s
            mid_y = (sh_y + tip_y) * 0.5
            shapes.append(fenn.line([[_r(sh_x), _r(sh_y)], [_r(mid_x), _r(mid_y)], [_r(tip_x), _r(tip_y)]], color=col, width=_r(2.7 * s)))
            shapes.append(fenn.circle(_r(tip_x), _r(tip_y), _r(1.05 * s), fill=col))
            if not silhouette_only:
                # Subtle separation arc along inner edge of flipper
                shapes.append(fenn.line([
                    [_r(sh_x - side * 0.4 * s), _r(sh_y + 0.8 * s)],
                    [_r(tip_x - side * 0.6 * s), _r(tip_y)],
                ], color=BLACK, width=_r(max(0.6, 0.68 * s))))

    def draw_head(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        hx = rig["hx"] + rig.get("waddle", 0.0) * 0.65
        hy = rig["hy"]
        hr, s = rig["hr"], rig["s"]
        if pose.get("behavior") == "groom":
            hx += 0.9 * s * pose.get("beh_env", 0.0)
            hy += 1.2 * s * pose.get("beh_env", 0.0)
        rig["hx_eff"] = hx
        rig["hy_eff"] = hy
        shapes.append(fenn.circle(_r(hx), _r(hy), _r(hr * 0.98), fill=col))

    def draw_face(self, shapes, rig, pose):
        if pose.get("facing_away", 0.0) >= 0.5:
            return
        hx = rig.get("hx_eff", rig["hx"])
        hy = rig.get("hy_eff", rig["hy"])
        hr, s = rig["hr"], rig["s"]
        thin = _thin(s)

        # Thin black outline-only face contour (non-crossing left/right temple-to-cheek curves, NO black fill!)
        shapes.append(fenn.arc(_r(hx - hr * 0.34), _r(hy + 0.3 * s), _r(hr * 0.50), -55, 65, color=BLACK, width=_r(max(0.6, 0.68 * s))))
        shapes.append(fenn.arc(_r(hx + hr * 0.34), _r(hy + 0.3 * s), _r(hr * 0.50), -65, 55, color=BLACK, width=_r(max(0.6, 0.68 * s))))
        shapes.append(fenn.arc(_r(hx), _r(hy + 0.5 * s), _r(hr * 0.72), 115, 245, color=BLACK, width=_r(max(0.55, 0.65 * s))))

        cur_x = pose.get("cursor_x", 0.0) * 0.9 * s
        eye_y = hy - hr * 0.06
        sep = hr * 0.42
        eye_open = pose.get("eye_open", 1.0)
        st = pose.get("state", "idle")
        beh = pose.get("behavior")
        happy_b = pose.get("happy_blend", 0.0)

        if st in ("love", "wake", "battery_full", "net_reconnect") or beh == "reunion_joy":
            for side in (-1, 1):
                ex = hx + side * sep + cur_x * 0.35
                shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.5 * s), _r(1.45 * s), -65, 65, color=BLACK, width=_r(max(1.0, 1.2 * s))))
        elif pose.get("purr_intensity", 0.0) > 0.45 or st == "charging":
            for side in (-1, 1):
                ex = hx + side * sep + cur_x * 0.25
                shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.3 * s), _r(1.45 * s), -58, 58, color=BLACK, width=_r(max(1.0, 1.2 * s))))
        elif st == "meeting":
            if eye_open <= 0.26:
                for side in (-1, 1):
                    ex = hx + side * sep
                    shapes.append(fenn.line([[_r(ex - 1.3 * s), _r(eye_y)], [_r(ex + 1.3 * s), _r(eye_y)]], color=BLACK, width=_r(max(1.0, 1.2 * s))))
            else:
                er = 0.9 * s
                for side in (-1, 1):
                    ex = hx + side * sep
                    shapes.append(fenn.circle(_r(ex), _r(eye_y + 0.2 * s), _r(max(0.55, er)), fill=BLACK))
                    shapes.append(fenn.circle(_r(ex), _r(eye_y - 0.5 * s), _r(er * 1.15), fill=WHITE))
                    shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.1 * s), _r(1.4 * s), -60, 60, color=BLACK, width=_r(max(0.95, 1.1 * s))))
        elif (st == "idle" and happy_b > 0.55) or beh in ("groom", "reunion_nudge"):
            for side in (-1, 1):
                ex = hx + side * sep + cur_x * 0.3
                shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.3 * s), _r(1.4 * s), -55, 55, color=BLACK, width=_r(max(1.0, 1.2 * s))))
        elif eye_open <= 0.26:
            for side in (-1, 1):
                ex = hx + side * sep + cur_x * 0.5
                shapes.append(fenn.line([[_r(ex - 1.3 * s), _r(eye_y)], [_r(ex + 1.3 * s), _r(eye_y)]], color=BLACK, width=_r(max(1.0, 1.2 * s))))
        else:
            er = 0.95 * s * min(1.0, eye_open)
            ov = 0.28 * s * min(1.0, eye_open)
            for side in (-1, 1):
                ex = hx + side * sep + cur_x
                shapes.append(fenn.circle(_r(ex), _r(eye_y - ov), _r(max(0.55, er)), fill=BLACK))
                shapes.append(fenn.circle(_r(ex), _r(eye_y + ov), _r(max(0.55, er)), fill=BLACK))
                if eye_open < 0.72:
                    lid_y = eye_y - er * (0.55 + (0.72 - eye_open) * 0.8)
                    shapes.append(fenn.circle(_r(ex), _r(lid_y), _r(er * 1.2), fill=WHITE))

        # Small white penguin beak with thin black outline (opens cleanly when chewing/panting)
        bx_k = hx + cur_x * 0.7
        by_k = eye_y + 1.8 * s
        open_gap = 0.0
        if st == "eat" and pose.get("eat_kind") != "full" and 0.38 <= pose.get("eat_prog", 0.0) < 0.82:
            open_gap = 0.95 * s * (0.3 + 0.7 * pose.get("chomp", 0.5))
        elif (st == "hot" or pose.get("play_tired")) and pose.get("pant", 0.0) > 0.25:
            open_gap = 0.75 * s * pose.get("pant", 0.5)

        if open_gap > 0.15:
            shapes.append(fenn.circle(_r(bx_k), _r(by_k + 0.8 * s), _r(0.95 * s), fill=BLACK))
        pts_beak = [
            [_r(bx_k - 1.55 * s), _r(by_k)],
            [_r(bx_k), _r(by_k - 0.65 * s)],
            [_r(bx_k + 1.55 * s), _r(by_k)],
            [_r(bx_k), _r(by_k + 1.45 * s + open_gap * 0.5)],
        ]
        shapes.append(fenn.polygon(pts_beak, fill=WHITE))
        shapes.append(fenn.line(pts_beak, color=BLACK, width=thin, closed=True))

    def draw_compact_head(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        self.draw_head(shapes, rig, pose, col=col, silhouette_only=silhouette_only)
        if not silhouette_only:
            self.draw_face(shapes, rig, pose)
