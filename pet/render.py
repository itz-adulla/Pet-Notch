"""Smooth vector Canvas renderer for Notch Pet (full cat & compact head-only cat)."""

import math
import fenn
from pet.shapes import (
    BLACK,
    WHITE,
    _r,
    _thin,
    _white_alpha,
    add_charging_plug,
    add_curled_tail,
    add_download_package,
    add_face_cutouts,
    add_fish_treat,
    add_focus_beanie,
    add_gaming_headset,
    add_head_and_ears,
    add_knock_object,
    add_laser_dot,
    add_lightning_bolt,
    add_music_note,
    add_name_tag,
    add_paws,
    add_pear_body,
    add_purr_lines,
    add_santa_cap,
    add_speech_bubble,
    add_sweat_drop,
    add_vector_heart,
    add_yarn_ball,
)

# Growth stage body proportions
_STAGE_SCALE = {
    "kitten": (0.94, 0.85),  # (head_mult, body_mult)
    "young": (0.98, 0.96),
    "adult": (1.02, 1.05),
}


def _add_headpiece(shapes, hx, hy, hr, s, pose, equipped_hat=None):
    """Draws at most ONE headpiece (sleep santa cap > gaming headset > focus beanie)."""
    if equipped_hat == "beanie":
        add_focus_beanie(shapes, hx, hy, hr, s)
        return
    if equipped_hat == "santa":
        add_santa_cap(shapes, hx, hy, hr, s, 1.0, pose["breath"])
        return

    santa_settle = pose.get("santa", 0.0)
    if santa_settle > 0.02:
        add_santa_cap(shapes, hx, hy, hr, s, santa_settle, pose["breath"])
        return

    if pose["state"] == "gaming":
        add_gaming_headset(shapes, hx, hy, hr, s)
        return

    if pose["state"] == "focus":
        add_focus_beanie(shapes, hx, hy, hr, s)


def _add_state_overlays(shapes, hx, hy, hr, s, pose, muted):
    """Draws pure-white anti-aliased floating mood overlays (no belly/body clutter)."""
    if muted:
        return

    st = pose["state"]
    phase = pose["phase"]

    if st == "love":
        for i in range(2):
            prog = (phase * 0.9 + i * 0.5) % 1.0
            scale_h = max(0.35, 1.0 - prog * 0.65)
            fx = hx + (-9.5 + i * 19.0) * s + math.sin(phase * 3.0 + i) * 1.4 * s
            fy = hy - hr * 0.9 - prog * 10.5 * s
            add_vector_heart(shapes, fx, fy, 4.2 * s * scale_h, alpha=1.0)

    elif st == "sleep":
        for i in range(2):
            prog = (phase * 0.45 + i * 0.5) % 1.0
            alpha = 1.0 - prog * 0.82
            zx = hx + 9.0 * s + prog * 3.5 * s
            zy = hy - 3.5 * s - prog * 9.5 * s
            shapes.append(fenn.label(
                _r(zx), _r(zy), "z" if i == 0 else "Z",
                size=max(8, int(round((8 + i * 2) * s))),
                color=_white_alpha(alpha), anchor="center", bold=True,
            ))

    elif st == "dance":
        bob = abs(math.sin(phase * 5.0)) * 3.2 * s
        add_music_note(shapes, hx + hr + 5.2 * s, hy - 4.5 * s - bob, 6.2 * s)

    elif st == "hot" or (st == "gaming" and pose.get("gaming_stress", 0) >= 2):
        prog = (phase * 1.4) % 1.0
        add_sweat_drop(shapes, hx + hr + 3.2 * s, hy - 3.0 * s + prog * 6.5 * s, 3.8 * s, alpha=1.0 - prog * 0.7)

    elif st == "meeting":
        # Small "quiet" bubble ONCE at the start (< 3.0s), then zero bubbles/clutter
        age = float(pose.get("state_age", 9.9))
        if age < 3.0:
            alpha = 1.0 if age < 2.2 else max(0.0, (3.0 - age) / 0.8)
            add_speech_bubble(shapes, hx + hr + 6.5 * s, hy - 5.2 * s, "quiet", s, alpha=alpha)

    elif st == "tired":
        bx_i = hx + hr + 2.5 * s
        by_i = hy - 2.0 * s
        shapes.append(fenn.rect(_r(bx_i), _r(by_i), _r(7.5 * s), _r(4.4 * s), radius=_r(1.2 * s), stroke=WHITE, width=_r(max(1.0, 1.2 * s))))
        shapes.append(fenn.rect(_r(bx_i + 7.7 * s), _r(by_i + 1.2 * s), _r(1.2 * s), _r(2.0 * s), radius=_r(0.5 * s), fill=WHITE))
        shapes.append(fenn.rect(_r(bx_i + 1.3 * s), _r(by_i + 1.2 * s), _r(2.0 * s), _r(2.0 * s), radius=_r(0.6 * s), fill=WHITE))

    elif st == "eat":
        eat_p = pose.get("eat_prog", 0.0)
        ek = pose.get("eat_kind", "plain")
        if ek != "full":
            if 0.35 <= eat_p < 0.85:
                for i in range(3):
                    dx = (6.0 + i * 2.5) * s
                    dy = ((phase * 8.0 + i) % 3.5) * s
                    shapes.append(fenn.circle(_r(hx + dx), _r(hy + 2.0 * s + dy), _r(1.0 * s), fill=WHITE))
            if ek == "fish" and eat_p >= 0.78:
                add_vector_heart(shapes, hx + hr + 4.0 * s, hy - hr * 0.4, 4.0 * s)

    elif st in ("wake", "net_reconnect"):
        ex_x = hx + hr + 4.5 * s
        ex_y = hy - 5.5 * s
        shapes.append(fenn.line([[_r(ex_x), _r(ex_y - 3.2 * s)], [_r(ex_x), _r(ex_y + 1.2 * s)]], color=WHITE, width=_r(max(1.2, 1.6 * s))))
        shapes.append(fenn.circle(_r(ex_x), _r(ex_y + 3.2 * s), _r(0.95 * s), fill=WHITE))

    elif st == "charging":
        glow = 0.6 + 0.4 * abs(math.sin(phase * 5.0))
        add_lightning_bolt(shapes, hx + hr + 4.5 * s, hy - 3.5 * s, s, alpha=glow)

    elif st == "net_drop":
        bubble_txt = "..." if pose.get("state_age", 0.0) >= 10.0 else "?"
        add_speech_bubble(shapes, hx + hr + 5.2 * s, hy - 5.2 * s, bubble_txt, s)

    elif st == "sad":
        shapes.append(fenn.label(_r(hx + hr + 4.5 * s), _r(hy - 4.0 * s), "?", size=max(9, int(round(10 * s))), color=WHITE, anchor="center", bold=True))

    if st != "meeting" and (pose.get("behavior") == "reunion_joy" or st == "battery_full"):
        add_vector_heart(shapes, hx + hr + 4.5 * s, hy - hr * 0.5, 3.8 * s)


def render_compact_cat(w, h, pose, muted=False, equipped_hat=None,
                       name_tag=None, name_tag_alpha=0.0, canvas_id="tile_pet", tooltip=None):
    """Simplified smooth white cat head (head + ears + oval eyes + whiskers) for small sizes."""
    s = min(w, h) / 34.0
    hr = 9.0 * s
    hx = w * 0.5 + pose["head_x"] * 0.45 * s
    hy = h * 0.60 + pose["head_y"] * 0.35 * s + pose["breath"] * 0.35 * s

    shapes = []
    add_head_and_ears(shapes, hx, hy, hr, s, pose["ear_droop"], pose["ear_twitch"], pose["ear_twitch_side"])
    add_face_cutouts(shapes, hx, hy, hr, s, pose)
    _add_headpiece(shapes, hx, hy, hr, s, pose, equipped_hat=equipped_hat)

    if not muted and pose["state"] == "love":
        add_vector_heart(shapes, hx + hr * 0.85, hy - hr * 0.85, 3.8 * s)
    elif not muted and pose["state"] == "sleep":
        shapes.append(fenn.label(_r(hx + hr * 0.9), _r(hy - hr * 0.8), "z", size=max(8, int(round(8 * s))), color=WHITE, anchor="center", bold=True))

    if name_tag and name_tag_alpha > 0.02:
        add_name_tag(shapes, w, name_tag, s=s, alpha=name_tag_alpha)

    return fenn.canvas(h, shapes, width=w, id=canvas_id, tooltip=tooltip)


def render_pet_canvas(width, height, stage, pose, compact=False, muted=False,
                      equipped_hat=None, name_tag=None, name_tag_alpha=0.0,
                      keys=None, canvas_id="pet_canvas", tooltip=None):
    """Renders the smooth pure-white normal cat onto a Fenn Canvas."""
    w = max(32, int(width or 104))
    h = max(32, int(height or 36))

    if compact:
        return render_compact_cat(
            w, h, pose, muted=muted, equipped_hat=equipped_hat,
            name_tag=name_tag, name_tag_alpha=name_tag_alpha,
            canvas_id=canvas_id, tooltip=tooltip,
        )

    head_mult, body_mult = _STAGE_SCALE.get(stage, (0.98, 0.96))

    # Leave clean top headroom for ears/santa cap and bottom clearance for paws
    s = min(w / 50.0, h / 42.0)

    cx = w * 0.44
    cy = h * 0.56

    curl = pose["curl"]
    bx = cx + pose["body_x"] * s
    by = cy + (4.2 + pose["body_y"]) * s

    hx = cx + pose["head_x"] * s - curl * 1.4 * s
    hy = cy + (-5.2 + pose["head_y"]) * s
    hr = 7.4 * s * head_mult
    bottom_y = by + 9.2 * s * body_mult

    shapes = []
    stretch_env = pose["beh_env"] if pose.get("behavior") == "stretch" else (0.75 if pose.get("state") == "battery_full" else 0.0)
    ear_tilt = 1.0 if pose.get("state") == "net_drop" else 0.0

    # 1. Long curved tail rising from the back and curling at the tip
    add_curled_tail(
        shapes,
        bx + 5.6 * s * body_mult,
        by + 4.4 * s,
        s,
        pose["tail_phase"],
        pose["tail_amp"] * (1.25 if stretch_env > 0.2 else 1.0),
        curl,
    )

    # 2. Solid white pear-shaped body (no belly cut-outs)
    add_pear_body(shapes, bx, by, s, body_mult, pose["breath"], curl, stretch_env=stretch_env)

    # 3. Back paws & tucked front paws (with groom/stretch/knock arcs)
    add_paws(shapes, bx, bottom_y, s, curl, pose=pose, hx=hx, hy=hy)

    # 4. Wide round head + clean pointed triangular ears
    add_head_and_ears(shapes, hx, hy, hr, s, pose["ear_droop"], pose["ear_twitch"], pose["ear_twitch_side"], ear_tilt=ear_tilt)

    # 5. Cut-out black facial features (#000000) — hidden when sulking facing away
    add_face_cutouts(shapes, hx, hy, hr, s, pose)

    # 6. Single optional headpiece (white santa cap on sleep; beanie on focus)
    _add_headpiece(shapes, hx, hy, hr, s, pose, equipped_hat=equipped_hat)

    # 7. Purr vibration lines & system reaction props
    add_purr_lines(shapes, bx, by, s, pose["phase"], pose.get("purr_intensity", 0.0))
    if pose.get("state") == "charging":
        add_charging_plug(shapes, bx, bottom_y, s)
    elif pose.get("state") == "download_done":
        add_download_package(shapes, bx, bottom_y, s, pose.get("sys_prog", 0.0))

    # 8. Food/treat before pounce catch during 'eat'
    if pose.get("state") == "eat" and pose.get("eat_prog", 0.0) < 0.36:
        ek = pose.get("eat_kind", "plain")
        tx = min(w - 6.0 * s, bx + 11.5 * s)
        ty = bottom_y - 1.4 * s
        if ek == "fish":
            add_fish_treat(shapes, tx, ty, s)
        elif ek == "plain":
            shapes.append(fenn.circle(_r(tx), _r(ty), _r(1.7 * s), fill=WHITE, stroke=BLACK, width=_thin(s)))

    # 9. Knock object, yarn ball physics, & laser dot
    add_knock_object(shapes, bx, bottom_y, w, s, pose)
    add_yarn_ball(shapes, w, h, s, pose.get("play"))
    add_laser_dot(shapes, w, h, s, pose["phase"], pose.get("play"))

    # 10. Floating mood overlays
    _add_state_overlays(shapes, hx, hy, hr, s, pose, muted)

    # 11. Optional transient hover name tag (top-left, fades after ~3s)
    if name_tag and name_tag_alpha > 0.02:
        add_name_tag(shapes, w, name_tag, s=s, alpha=name_tag_alpha)

    return fenn.canvas(h, shapes, width=w, id=canvas_id, keys=keys, tooltip=tooltip)
