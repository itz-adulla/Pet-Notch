"""Ghost species: rounded sheet with trailing wavy hem, no legs, stub arms, & dreamy float."""

import math
import fenn
from pet.shapes import BLACK, WHITE, _r, _thin
from pet.species.base import SpeciesRig

_HEM_FRACS = (-0.82, -0.42, 0.0, 0.42, 0.82)


class GhostSpecies(SpeciesRig):
    species_id = "ghost"
    display_name = "Ghost"
    default_pet_name = "Boo"

    ANCHORS = {
        **SpeciesRig.ANCHORS,
        "body_y_off": 3.0,
        "head_y_off": -4.6,
        "head_r_base": 7.2,
        "bottom_off": 9.4,
        "compact_hr_base": 7.8,
        "compact_hy_frac": 0.52,
        "cap_y_mult": 0.82,
        "beanie_y_mult": 0.82,
        "cap_width_mult": 1.0,
        "headset_arc_span": (-58, 42),
    }

    PERSONALITY = {
        "breath_freq_mult": 0.72,
        "breath_amp_mult": 0.9,
        "tail_speed_mult": 0.75,
        "tail_amp_mult": 0.8,
        "twitch_freq_mult": 0.65,
        "hop_mult": 0.85,
        "has_walk_legs": False,
    }

    def body_alpha(self, pose):
        # Solid pure white avoids internal overlap seams across circle/polygon/hem primitives
        return 1.0

    def _geometry(self, rig, pose):
        s = rig["s"]
        st = pose.get("state", "idle")
        beh = pose.get("behavior")
        phase = pose.get("phase", 0.0)

        # Gentle vertical float bob (calm floating even in sleep!)
        float_y = math.sin(phase * 1.9) * (1.35 if st != "meeting" else 0.35) * s
        # Hot shrinks & wobbles; Stretch spins 360 in place
        shrink = 0.86 if st == "hot" else 1.0
        wobble_x = math.sin(phase * 14.0) * 1.15 * s if st == "hot" else 0.0
        spin_x = 1.0
        if beh == "stretch":
            prog = pose.get("beh_prog", 0.0)
            spin_x = max(0.32, abs(math.cos(prog * math.pi * 2.0)))

        cx = rig["bx"] + wobble_x
        top_y = rig["hy"] + float_y * 0.8
        hr = rig["hr"] * shrink
        bot_y = rig["bottom_y"] - 1.4 * s + float_y
        rig["g_cx"] = cx
        rig["g_top_y"] = top_y
        rig["g_hr"] = hr
        rig["g_bot_y"] = bot_y
        rig["g_spin_x"] = spin_x
        rig["hx_eff"] = cx + (rig["hx"] - rig["bx"]) * 0.4 * spin_x
        rig["hy_eff"] = top_y
        return cx, top_y, hr, bot_y, spin_x

    def draw_body(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        s = rig["s"]
        cx, top_y, hr, bot_y, spin_x = self._geometry(rig, pose)
        half_w = hr * 1.04 * spin_x
        phase = pose.get("phase", 0.0)
        hem_r = 2.05 * s * spin_x

        # Flowing sheet body connecting rounded dome down to trailing wavy hem
        shapes.append(fenn.polygon([
            [_r(cx - hr * 0.94 * spin_x), _r(top_y)],
            [_r(cx + hr * 0.94 * spin_x), _r(top_y)],
            [_r(cx + half_w), _r(bot_y)],
            [_r(cx - half_w), _r(bot_y)],
        ], fill=col))

        # Smooth scalloped wavy hem across bottom (NO legs!)
        lag = -pose.get("body_x", 0.0) * 0.16 * s
        for idx, frac in enumerate(_HEM_FRACS):
            hx_w = cx + frac * half_w * 0.82 + lag * (0.4 + idx * 0.12)
            wave = math.sin(phase * 3.1 - idx * 1.15) * 1.25 * s
            shapes.append(fenn.circle(_r(hx_w), _r(bot_y + wave), _r(max(0.8, hem_r)), fill=col))

    def draw_limbs(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        # Two cute stub arms (no legs!) + ghostly push on knock
        s = rig["s"]
        cx = rig.get("g_cx", rig["bx"])
        top_y = rig.get("g_top_y", rig["hy"])
        hr = rig.get("g_hr", rig["hr"])
        spin_x = rig.get("g_spin_x", 1.0)
        beh = pose.get("behavior")
        prog = pose.get("beh_prog", 0.0)
        env = pose.get("beh_env", 0.0)
        st = pose.get("state", "idle")
        thin = _thin(s)

        if spin_x < 0.45:
            return

        sh_y = top_y + hr * 0.72
        for side in (-1, 1):
            sh_x = cx + side * hr * 0.92 * spin_x
            arm_x = sh_x + side * 2.2 * s * spin_x
            arm_y = sh_y + 1.0 * s

            if st in ("dance", "love", "wake", "net_reconnect"):
                arm_y -= (1.8 + abs(math.sin(pose["phase"] * 6.0)) * 1.4) * s
            elif beh == "groom":
                # Ghostly pats own head gently
                arm_x = cx + side * hr * 0.55
                arm_y = top_y - hr * 0.25 + math.sin(pose["phase"] * 6.0) * 0.8 * s
            elif beh == "knock" and side == 1 and 0.25 <= prog <= 0.72:
                push = math.sin(((prog - 0.25) / 0.47) * math.pi)
                arm_x += push * 4.4 * s
                arm_y -= push * 0.8 * s
                if not silhouette_only:
                    # Ghostly push pulse ring toward object
                    shapes.append(fenn.arc(_r(arm_x + 2.4 * s), _r(arm_y), _r(2.0 * s), 30, 150, color=WHITE, width=thin))
            elif st == "meeting" and pose.get("state_age", 9.9) < 3.0 and side == 1:
                age = float(pose.get("state_age", 0.0))
                shhh = (age / 0.35) if age < 0.35 else (max(0.0, (3.0 - age) / 0.65) if age > 2.35 else 1.0)
                shhh = shhh * shhh * (3.0 - 2.0 * shhh)
                arm_x = arm_x + (cx + 0.8 * s - arm_x) * shhh
                arm_y = arm_y + (top_y + 2.6 * s - arm_y) * shhh

            shapes.append(fenn.line([[_r(sh_x), _r(sh_y)], [_r(arm_x), _r(arm_y)]], color=col, width=_r(2.4 * s)))
            shapes.append(fenn.circle(_r(arm_x), _r(arm_y), _r(1.15 * s), fill=col))
            if not silhouette_only:
                shapes.append(fenn.arc(_r(sh_x), _r(sh_y + 0.4 * s), _r(1.2 * s), 20 if side == 1 else 200, 160 if side == 1 else 340, color=BLACK, width=_r(max(0.6, 0.65 * s))))

    def draw_head(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        cx = rig.get("g_cx", rig["hx"])
        top_y = rig.get("g_top_y", rig["hy"])
        hr = rig.get("g_hr", rig["hr"])
        spin_x = rig.get("g_spin_x", 1.0)
        if spin_x < 0.9:
            shapes.append(fenn.circle(_r(cx), _r(top_y), _r(hr * max(0.55, spin_x)), fill=col))
        else:
            shapes.append(fenn.circle(_r(cx), _r(top_y), _r(hr * 0.98), fill=col))

    def draw_face(self, shapes, rig, pose):
        if pose.get("facing_away", 0.0) >= 0.5 or rig.get("g_spin_x", 1.0) < 0.42:
            return
        hx = rig.get("hx_eff", rig["hx"])
        hy = rig.get("hy_eff", rig["hy"])
        hr = rig.get("g_hr", rig["hr"])
        s = rig["s"]
        spin_x = rig.get("g_spin_x", 1.0)

        cur_x = pose.get("cursor_x", 0.0) * 0.9 * s * spin_x
        eye_y = hy - hr * 0.04
        sep = hr * 0.40 * spin_x
        eye_open = pose.get("eye_open", 1.0)
        st = pose.get("state", "idle")
        beh = pose.get("behavior")
        happy_b = pose.get("happy_blend", 0.0)

        # Big round ghost eyes (#000000 cut-outs)
        if st in ("love", "wake", "battery_full", "net_reconnect") or beh == "reunion_joy":
            for side in (-1, 1):
                ex = hx + side * sep + cur_x * 0.35
                shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.5 * s), _r(1.65 * s), -65, 65, color=BLACK, width=_r(max(1.1, 1.3 * s))))
        elif pose.get("purr_intensity", 0.0) > 0.45 or st == "charging":
            for side in (-1, 1):
                ex = hx + side * sep + cur_x * 0.25
                shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.3 * s), _r(1.6 * s), -58, 58, color=BLACK, width=_r(max(1.0, 1.25 * s))))
        elif st == "meeting":
            if eye_open <= 0.26:
                for side in (-1, 1):
                    ex = hx + side * sep
                    shapes.append(fenn.line([[_r(ex - 1.5 * s), _r(eye_y)], [_r(ex + 1.5 * s), _r(eye_y)]], color=BLACK, width=_r(max(1.0, 1.2 * s))))
            else:
                er = 1.2 * s
                for side in (-1, 1):
                    ex = hx + side * sep
                    shapes.append(fenn.circle(_r(ex), _r(eye_y + 0.2 * s), _r(er), fill=BLACK))
                    shapes.append(fenn.circle(_r(ex), _r(eye_y - 0.65 * s), _r(er * 1.15), fill=WHITE))
                    shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.1 * s), _r(1.65 * s), -60, 60, color=BLACK, width=_r(max(0.95, 1.15 * s))))
        elif (st == "idle" and happy_b > 0.55) or beh in ("groom", "reunion_nudge"):
            for side in (-1, 1):
                ex = hx + side * sep + cur_x * 0.3
                shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.35 * s), _r(1.55 * s), -55, 55, color=BLACK, width=_r(max(1.0, 1.2 * s))))
        elif eye_open <= 0.26:
            for side in (-1, 1):
                ex = hx + side * sep + cur_x * 0.5
                if st in ("sleep", "tired", "night"):
                    shapes.append(fenn.arc(_r(ex), _r(eye_y - 0.5 * s), _r(1.6 * s), 120, 240, color=BLACK, width=_r(max(1.0, 1.2 * s))))
                else:
                    shapes.append(fenn.line([[_r(ex - 1.5 * s), _r(eye_y)], [_r(ex + 1.5 * s), _r(eye_y)]], color=BLACK, width=_r(max(1.0, 1.2 * s))))
        else:
            er = 1.38 * s * min(1.0, eye_open)
            for side in (-1, 1):
                ex = hx + side * sep + cur_x
                shapes.append(fenn.circle(_r(ex), _r(eye_y), _r(max(0.65, er)), fill=BLACK))
                if eye_open < 0.72:
                    lid_y = eye_y - er * (0.55 + (0.72 - eye_open) * 0.8)
                    shapes.append(fenn.circle(_r(ex), _r(lid_y), _r(er * 1.15), fill=WHITE))

        # Small cute ghost mouth (tiny 'o' / smile, no nose)
        mx = hx + cur_x * 0.7
        my = eye_y + 2.4 * s
        if st == "eat" and pose.get("eat_kind") != "full" and 0.38 <= pose.get("eat_prog", 0.0) < 0.82:
            shapes.append(fenn.circle(_r(mx), _r(my), _r(1.25 * s * (0.35 + 0.65 * pose.get("chomp", 0.5))), fill=BLACK))
        elif st in ("tired", "sad"):
            shapes.append(fenn.arc(_r(mx), _r(my + 0.9 * s), _r(1.2 * s), -55, 55, color=BLACK, width=_r(max(0.9, 1.0 * s))))
        elif st != "sleep":
            shapes.append(fenn.circle(_r(mx), _r(my), _r(0.82 * s), fill=BLACK))

    def draw_compact_head(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        # Compact pill icon: rounded top + mini 3-wave wavy hem + big round eyes + small mouth
        hx, hy, hr, s = rig["hx"], rig["hy"], rig["hr"], rig["s"]
        hem_y = hy + hr * 0.78
        hem_r = 1.9 * s
        shapes.append(fenn.circle(_r(hx), _r(hy), _r(hr * 0.92), fill=col))
        shapes.append(fenn.polygon([
            [_r(hx - hr * 0.92), _r(hy)],
            [_r(hx + hr * 0.92), _r(hy)],
            [_r(hx + hr * 0.88), _r(hem_y)],
            [_r(hx - hr * 0.88), _r(hem_y)],
        ], fill=col))
        for idx, frac in enumerate((-0.62, 0.0, 0.62)):
            wave = math.sin(pose.get("phase", 0.0) * 3.0 - idx * 1.2) * 0.7 * s
            shapes.append(fenn.circle(_r(hx + frac * hr * 0.9), _r(hem_y + wave), _r(hem_r), fill=col))
        if not silhouette_only:
            rig["hx_eff"] = hx
            rig["hy_eff"] = hy
            rig["g_hr"] = hr * 0.94
            rig["g_spin_x"] = 1.0
            self.draw_face(shapes, rig, pose)
