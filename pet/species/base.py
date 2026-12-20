"""Species-agnostic rig definition & anchor contract for Notch Pet."""

import math
import fenn
from pet.shapes import (
    BLACK,
    WHITE,
    _r,
    _thin,
    _white_alpha,
    add_focus_beanie,
    add_gaming_headset,
    add_santa_cap,
)


class SpeciesRig:
    """Base rig defining part geometry, anchors, idle personality, & draw hooks.

    Subclasses override draw_* methods and customize ANCHORS / PERSONALITY
    without duplicating state machines, animation envelopes, or prop code.
    """

    species_id = "cat"
    display_name = "Cat"
    default_pet_name = "Mochi"

    # Normalized stage multipliers: {stage: (head_mult, body_mult)}
    STAGE_SCALE = {
        "kitten": (0.94, 0.85),
        "young": (0.98, 0.96),
        "adult": (1.02, 1.05),
    }

    # Named geometry & accessory anchors (all multipliers relative to head radius `hr` or scale `s`)
    ANCHORS = {
        "base_cx_frac": 0.44,
        "base_cy_frac": 0.56,
        "body_y_off": 4.2,
        "head_y_off": -5.2,
        "head_r_base": 7.4,
        "bottom_off": 9.2,
        "compact_hr_base": 9.0,
        "compact_hy_frac": 0.60,
        # Accessory anchors
        "cap_y_mult": 0.74,       # how high above hy the santa cap brim sits (multiplier * hr)
        "beanie_y_mult": 0.76,    # how high above hy the focus beanie sits (multiplier * hr)
        "cap_width_mult": 1.0,    # scale for santa cap / beanie to fit between ears
        "cap_sway_sign": 1.0,
        "headset_ear_side": -1,   # -1 left cheek, +1 right cheek
        "headset_arc_span": (-58, 42),
        # Prop anchor offsets (from bx/by/hx/hy in units of `s`)
        "shhh_paw_x": 0.8,
        "shhh_paw_y": 3.2,
        "plug_x_off": -5.2,
        "plug_y_off": -3.6,
        "pkg_x_off": 9.2,
        "treat_x_off": 11.5,
    }

    # Idle personality timing multipliers
    PERSONALITY = {
        "breath_freq_mult": 1.0,
        "breath_amp_mult": 1.0,
        "tail_speed_mult": 1.0,
        "tail_amp_mult": 1.0,
        "twitch_freq_mult": 1.0,
        "hop_mult": 1.0,
        "has_walk_legs": True,
    }

    def compute_rig_layout(self, w, h, stage, pose, compact=False):
        """Computes shared head, body, scale, & bottom_y anchor coordinates."""
        a = self.ANCHORS
        if compact:
            s = min(w, h) / 34.0
            hr = a["compact_hr_base"] * s
            hx = w * 0.5 + pose.get("head_x", 0.0) * 0.45 * s
            hy = h * a["compact_hy_frac"] + pose.get("head_y", 0.0) * 0.35 * s + pose.get("breath", 0.0) * 0.35 * s
            return {"w": w, "h": h, "s": s, "hx": hx, "hy": hy, "hr": hr, "bx": hx, "by": hy, "bottom_y": h, "body_mult": 1.0}

        head_mult, body_mult = self.STAGE_SCALE.get(stage, (0.98, 0.96))
        s = min(w / 50.0, h / 42.0)
        cx = w * a["base_cx_frac"]
        cy = h * a["base_cy_frac"]
        curl = pose.get("curl", 0.0)
        stretch_spin = pose.get("spin_scale", 1.0)

        bx = cx + pose.get("body_x", 0.0) * s
        by = cy + (a["body_y_off"] + pose.get("body_y", 0.0)) * s
        hx = cx + pose.get("head_x", 0.0) * s - curl * 1.4 * s
        hy = cy + (a["head_y_off"] + pose.get("head_y", 0.0)) * s
        hr = a["head_r_base"] * s * head_mult
        bottom_y = by + a["bottom_off"] * s * body_mult
        return {
            "w": w, "h": h, "s": s,
            "cx": cx, "cy": cy,
            "bx": bx, "by": by, "bottom_y": bottom_y,
            "hx": hx, "hy": hy, "hr": hr,
            "head_mult": head_mult, "body_mult": body_mult,
            "spin_scale": stretch_spin,
        }

    # --- Overridable drawing hooks -------------------------------------------

    def draw_tail(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        pass

    def draw_body(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        pass

    def draw_limbs(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        pass

    def draw_head(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        pass

    def draw_ears(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        pass

    def draw_face(self, shapes, rig, pose):
        pass

    def draw_compact_head(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        self.draw_head(shapes, rig, pose, col=col, silhouette_only=silhouette_only)
        self.draw_ears(shapes, rig, pose, col=col, silhouette_only=silhouette_only)
        if not silhouette_only:
            self.draw_face(shapes, rig, pose)

    def draw_headpiece(self, shapes, rig, pose, equipped_hat=None):
        """Draws at most ONE headpiece anchored per species (sleep santa cap always wins)."""
        a = self.ANCHORS
        hx, hy, hr, s = rig["hx"], rig["hy"], rig["hr"], rig["s"]
        cap_scale = a.get("cap_width_mult", 1.0)
        brim_mult = a.get("cap_y_mult", 0.74)
        beanie_mult = a.get("beanie_y_mult", brim_mult)

        if equipped_hat == "beanie":
            add_focus_beanie(shapes, hx, hy, hr, s, brim_mult=beanie_mult, cap_scale=cap_scale)
            return
        if equipped_hat == "santa":
            add_santa_cap(shapes, hx, hy, hr, s, 1.0, pose.get("breath", 0.0), brim_mult=brim_mult, cap_scale=cap_scale)
            return

        santa_settle = pose.get("santa", 0.0)
        if santa_settle > 0.02:
            add_santa_cap(shapes, hx, hy, hr, s, santa_settle, pose.get("breath", 0.0), brim_mult=brim_mult, cap_scale=cap_scale)
            return

        st = pose.get("state")
        if st == "gaming":
            add_gaming_headset(shapes, hx, hy, hr, s, arc_span=a.get("headset_arc_span", (-58, 42)))
            return
        if st == "focus":
            add_focus_beanie(shapes, hx, hy, hr, s, brim_mult=beanie_mult, cap_scale=cap_scale)

    def body_alpha(self, pose):
        """Opacity [0..1] for the white body (overridden by Ghost)."""
        return 1.0
