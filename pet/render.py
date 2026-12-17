"""Smooth vector Canvas renderer for Notch Pet (full cat & compact head-only cat)."""

import math
import fenn
from pet.shapes import (
    BLACK,
    WHITE,
    _r,
    _white_alpha,
    add_bean_body,
    add_curled_tail,
    add_face_cutouts,
    add_head_and_ears,
    add_music_note,
    add_paws,
    add_sweat_drop,
    add_vector_heart,
)

# Growth stage body proportions
_STAGE_SCALE = {
    "kitten": (0.94, 0.84),  # (head_mult, body_mult)
    "young": (0.98, 0.96),
    "adult": (1.02, 1.06),
}


def _add_state_overlays(shapes, hx, hy, hr, bx, by, s, pose, muted):
    """Draws pure-white smooth vector state props & floating overlays."""
    st = pose["state"]
    phase = pose["phase"]

    # State headwear / props (kept smooth, rounded, and monochrome)
    if st == "focus":
        # Cut-out black headband across forehead + smooth white minimalist desk
        shapes.append(fenn.arc(_r(hx), _r(hy + hr * 0.15), _r(hr * 0.95), -62, 62, color=BLACK, width=_r(max(1.2, 1.6 * s))))
        desk_y = by + 6.5 * s
        shapes.append(fenn.line([[_r(bx - 11 * s), _r(desk_y)], [_r(bx + 11 * s), _r(desk_y)]], color=WHITE, width=_r(max(1.4, 2.0 * s))))
        shapes.append(fenn.circle(_r(bx - 11 * s), _r(desk_y), _r(1.0 * s), fill=WHITE))
        shapes.append(fenn.circle(_r(bx + 11 * s), _r(desk_y), _r(1.0 * s), fill=WHITE))
        # Tiny rounded laptop screen silhouette
        shapes.append(fenn.rect(_r(bx - 4.2 * s), _r(desk_y - 5.2 * s), _r(8.4 * s), _r(5.0 * s), radius=_r(1.4 * s), fill=WHITE, stroke=BLACK, width=_r(max(0.8, 1.0 * s))))

    elif st == "night":
        # Smooth white nightcap + puff tip
        top_y = hy - hr * 0.72
        shapes.append(fenn.polygon([
            [_r(hx - hr * 0.72), _r(top_y + 1.2 * s)],
            [_r(hx + hr * 0.72), _r(top_y + 1.2 * s)],
            [_r(hx - hr * 1.15), _r(top_y - 6.8 * s)],
        ], fill=WHITE))
        shapes.append(fenn.circle(_r(hx - hr * 1.15), _r(top_y - 6.8 * s), _r(1.9 * s), fill=WHITE))
        shapes.append(fenn.line([
            [_r(hx - hr * 0.72), _r(top_y + 1.2 * s)],
            [_r(hx + hr * 0.72), _r(top_y + 1.2 * s)],
        ], color=BLACK, width=_r(max(0.9, 1.2 * s))))

    if muted:
        return

    # Floating pure-white anti-aliased bubbles / icons
    if st == "love":
        for i in range(2):
            prog = ((phase * 0.9 + i * 0.5) % 1.0)
            alpha = 1.0 - prog * 0.85
            fx = hx + (-9.5 + i * 19.0) * s + math.sin(phase * 3.0 + i) * 1.4 * s
            fy = hy - hr * 0.9 - prog * 10.5 * s
            add_vector_heart(shapes, fx, fy, 4.2 * s * (0.85 + 0.25 * (1.0 - prog)), alpha=alpha)

    elif st == "sleep":
        for i in range(2):
            prog = ((phase * 0.45 + i * 0.5) % 1.0)
            alpha = 1.0 - prog * 0.82
            zx = hx + 8.5 * s + prog * 3.5 * s
            zy = hy - 3.5 * s - prog * 9.5 * s
            shapes.append(fenn.label(
                _r(zx), _r(zy), "z" if i == 0 else "Z",
                size=max(8, int(round((8 + i * 2) * s))),
                color=_white_alpha(alpha), anchor="center", bold=True,
            ))

    elif st == "dance":
        bob = abs(math.sin(phase * 5.0)) * 3.2 * s
        add_music_note(shapes, hx + hr + 5.2 * s, hy - 4.5 * s - bob, 6.2 * s)

    elif st == "hot":
        prog = (phase * 1.4) % 1.0
        add_sweat_drop(shapes, hx + hr + 3.2 * s, hy - 3.0 * s + prog * 6.5 * s, 3.8 * s, alpha=1.0 - prog * 0.7)

    elif st == "tired":
        # Minimal pure-white low battery icon
        bx_i = hx + hr + 2.5 * s
        by_i = hy - 2.0 * s
        shapes.append(fenn.rect(_r(bx_i), _r(by_i), _r(7.5 * s), _r(4.4 * s), radius=_r(1.2 * s), stroke=WHITE, width=_r(max(1.0, 1.2 * s))))
        shapes.append(fenn.rect(_r(bx_i + 7.7 * s), _r(by_i + 1.2 * s), _r(1.2 * s), _r(2.0 * s), radius=_r(0.5 * s), fill=WHITE))
        shapes.append(fenn.rect(_r(bx_i + 1.3 * s), _r(by_i + 1.2 * s), _r(2.0 * s), _r(2.0 * s), radius=_r(0.6 * s), fill=WHITE))

    elif st == "eat":
        for i in range(3):
            dx = (5.0 + i * 2.5) * s
            dy = ((phase * 8.0 + i) % 3.5) * s
            shapes.append(fenn.circle(_r(hx + dx), _r(hy + 2.0 * s + dy), _r(1.0 * s), fill=WHITE))

    elif st == "wake":
        ex_x = hx + hr + 4.5 * s
        ex_y = hy - 5.5 * s
        shapes.append(fenn.line([[_r(ex_x), _r(ex_y - 3.2 * s)], [_r(ex_x), _r(ex_y + 1.2 * s)]], color=WHITE, width=_r(max(1.2, 1.6 * s))))
        shapes.append(fenn.circle(_r(ex_x), _r(ex_y + 3.2 * s), _r(0.95 * s), fill=WHITE))

    elif st == "sad":
        shapes.append(fenn.label(_r(hx + hr + 4.5 * s), _r(hy - 4.0 * s), "?", size=max(9, int(round(10 * s))), color=WHITE, anchor="center", bold=True))


def render_compact_cat(w, h, pose, muted=False, canvas_id="tile_pet", tooltip=None):
    """Simplified smooth white cat head (head + ears + cut-out eyes) for small/pill sizes."""
    s = min(w, h) / 30.0
    hr = 10.2 * s
    hx = w * 0.5 + pose["head_x"] * 0.45 * s
    hy = h * 0.56 + pose["head_y"] * 0.35 * s + pose["breath"] * 0.35 * s

    shapes = []
    add_head_and_ears(shapes, hx, hy, hr, s, pose["ear_droop"], pose["ear_twitch"], pose["ear_twitch_side"])
    add_face_cutouts(shapes, hx, hy, hr, s, pose)

    if not muted and pose["state"] == "love":
        add_vector_heart(shapes, hx + hr * 0.85, hy - hr * 0.85, 3.8 * s)
    elif not muted and pose["state"] == "sleep":
        shapes.append(fenn.label(_r(hx + hr * 0.9), _r(hy - hr * 0.8), "z", size=max(8, int(round(8 * s))), color=WHITE, anchor="center", bold=True))

    return fenn.canvas(h, shapes, width=w, id=canvas_id, tooltip=tooltip)


def render_pet_canvas(width, height, stage, pose, compact=False, muted=False,
                      canvas_id="pet_canvas", tooltip=None):
    """Renders the smooth pure-white vector cat onto a Fenn Canvas."""
    w = max(32, int(width or 104))
    h = max(32, int(height or 36))

    if compact:
        return render_compact_cat(w, h, pose, muted=muted, canvas_id=canvas_id, tooltip=tooltip)

    head_mult, body_mult = _STAGE_SCALE.get(stage, (0.98, 0.96))

    # Scale smoothly to fit wide tiles (even adult stage inside 36pt height) and tall room habitats
    s = min(w / 48.0, h / 38.0)

    cx = w * 0.46
    cy = h * 0.53

    curl = pose["curl"]
    bx = cx + pose["body_x"] * s
    by = cy + (4.2 + pose["body_y"]) * s

    hx = cx + pose["head_x"] * s - curl * 2.4 * s
    hy = cy + (-5.6 + pose["head_y"]) * s
    hr = 8.0 * s * head_mult

    shapes = []

    # 1. Flowing curved tail behind body
    add_curled_tail(
        shapes,
        bx + 5.8 * s * body_mult,
        by + 4.8 * s,
        s,
        pose["tail_phase"],
        pose["tail_amp"],
        curl,
    )

    # 2. Plump rounded bean/teardrop body
    add_bean_body(shapes, bx, by, s, body_mult, pose["breath"], curl)

    # 3. Stubby rounded paws
    add_paws(shapes, bx, by + 9.2 * s * body_mult, s, curl)

    # 4. Round head + soft pointed ears
    add_head_and_ears(shapes, hx, hy, hr, s, pose["ear_droop"], pose["ear_twitch"], pose["ear_twitch_side"])

    # 5. Cut-out black facial features (#000000)
    add_face_cutouts(shapes, hx, hy, hr, s, pose)

    # 6. Pure-white anti-aliased overlays
    _add_state_overlays(shapes, hx, hy, hr, bx, by, s, pose, muted)

    return fenn.canvas(h, shapes, width=w, id=canvas_id, tooltip=tooltip)
