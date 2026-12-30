"""Smooth vector Canvas renderer for Notch Pet (multi-species & compact head-only)."""

import math
import fenn
from pet.costumes import add_event_costume
from pet.shapes import (
    BLACK,
    WHITE,
    _r,
    _thin,
    _white_alpha,
    add_charging_plug,
    add_dramatic_sparkle,
    add_firefly,
    add_fish_treat,
    add_gaming_headset,
    add_groom_paw,
    add_hard_hat,
    add_lightning_bolt,
    add_mug_knock,
    add_music_note,
    add_name_tag,
    add_popcorn_bucket,
    add_purr_lines,
    add_reading_glasses,
    add_santa_cap,
    add_speech_bubble,
    add_stop_sign,
    add_sweat_drop,
    add_tab_stack,
    add_vector_heart,
    add_yarn_ball,
)
from pet.species import draw_species_body

# Growth stage body proportions
_STAGE_SCALE = {
    "kitten": (0.94, 0.85),  # (head_mult, body_mult)
    "young": (0.98, 0.96),
    "adult": (1.02, 1.05),
}


def _add_headpiece(shapes, hx, hy, hr, s, pose, equipped_hat=None, compact=False, species="cat"):
    """Draws at most ONE headpiece (sleep santa cap > seasonal costume)."""
    if equipped_hat == "santa":
        add_santa_cap(shapes, hx, hy, hr, s, 1.0, pose["breath"])
        return

    santa_settle = pose.get("santa", 0.0)
    if santa_settle > 0.02:
        add_santa_cap(shapes, hx, hy, hr, s, santa_settle, pose["breath"])
        return

    if pose.get("state") == "gaming":
        add_gaming_headset(shapes, hx, hy, hr, s)
        return

    costume_id = pose.get("costume")
    if costume_id:
        s0 = len(shapes)
        add_event_costume(shapes, costume_id, hx, hy, hr, s, breath=pose["breath"], compact=compact, species=species)
        return (s0, len(shapes))
    return None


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

    elif st == "hot":
        prog = (phase * 1.4) % 1.0
        add_sweat_drop(shapes, hx + hr + 3.2 * s, hy - 3.0 * s + prog * 6.5 * s, 3.8 * s, alpha=1.0 - prog * 0.7)

    elif st == "gaming" and pose.get("gaming_hot"):
        prog = (phase * 1.3) % 1.0
        add_sweat_drop(shapes, hx + hr + 3.2 * s, hy - 3.0 * s + prog * 6.5 * s, 3.4 * s, alpha=1.0 - prog * 0.7)

    elif st == "tired":
        bx_i = hx + hr + 2.5 * s
        by_i = hy - 2.0 * s
        shapes.append(fenn.rect(_r(bx_i), _r(by_i), _r(7.5 * s), _r(4.4 * s), radius=_r(1.2 * s), stroke=WHITE, width=_r(max(1.0, 1.2 * s))))
        shapes.append(fenn.rect(_r(bx_i + 7.7 * s), _r(by_i + 1.2 * s), _r(1.2 * s), _r(2.0 * s), radius=_r(0.5 * s), fill=WHITE))
        shapes.append(fenn.rect(_r(bx_i + 1.3 * s), _r(by_i + 1.2 * s), _r(2.0 * s), _r(2.0 * s), radius=_r(0.6 * s), fill=WHITE))

    elif st == "charging":
        glow = 0.6 + 0.4 * abs(math.sin(phase * 5.0))
        add_lightning_bolt(shapes, hx + hr + 4.5 * s, hy - 3.5 * s, s, alpha=glow)

    elif st == "battery_full":
        add_vector_heart(shapes, hx + hr + 4.5 * s, hy - hr * 0.5, 3.8 * s)

    elif st == "hydrate":
        bw = max(8.2, 3 * 2.5 + 3.0) * s
        add_speech_bubble(shapes, hx + hr + bw * 0.5 + 2.8 * s, hy - 5.2 * s, "sip", s)

    elif st == "eye_rest":
        bw = max(8.2, 3 * 2.5 + 3.0) * s
        add_speech_bubble(shapes, hx + hr + bw * 0.5 + 2.8 * s, hy - 5.2 * s, "20s", s)

    elif st == "meeting":
        age = float(pose.get("state_age", 9.9))
        if age < 2.8:
            alpha = 1.0 if age < 2.1 else max(0.0, (2.8 - age) / 0.7)
            bw = max(8.2, 5 * 2.5 + 3.0) * s
            add_speech_bubble(shapes, hx + hr + bw * 0.5 + 2.8 * s, hy - 5.2 * s, "quiet", s, alpha=alpha)

    elif st == "eat":
        for i in range(3):
            dx = (6.0 + i * 2.5) * s
            dy = ((phase * 8.0 + i) % 3.5) * s
            shapes.append(fenn.circle(_r(hx + dx), _r(hy + 2.0 * s + dy), _r(1.0 * s), fill=WHITE))
        if pose.get("eat_kind") == "fish" and pose.get("eat_prog", 0.0) >= 0.72:
            add_vector_heart(shapes, hx + hr + 4.0 * s, hy - hr * 0.4, 3.8 * s)

    elif st == "wake":
        ex_x = hx + hr + 4.5 * s
        ex_y = hy - 5.5 * s
        shapes.append(fenn.line([[_r(ex_x), _r(ex_y - 3.2 * s)], [_r(ex_x), _r(ex_y + 1.2 * s)]], color=WHITE, width=_r(max(1.2, 1.6 * s))))
        shapes.append(fenn.circle(_r(ex_x), _r(ex_y + 3.2 * s), _r(0.95 * s), fill=WHITE))

    elif st == "sad":
        shapes.append(fenn.label(_r(hx + hr + 4.5 * s), _r(hy - 4.0 * s), "?", size=max(9, int(round(10 * s))), color=WHITE, anchor="center", bold=True))


def _invert_hex(col):
    """Swaps pure white/black hex colors (preserving alpha) for light theme."""
    if not isinstance(col, str):
        return col
    u = col.upper()
    if u.startswith("#FFFFFF"):
        return "#000000" + u[7:]
    if u.startswith("#000000"):
        return "#FFFFFF" + u[7:]
    return col


def _apply_theme(shapes, dark=True, skip_range=None):
    if dark:
        return shapes
    s_lo, s_hi = skip_range if skip_range else (-1, -1)
    for idx, sh in enumerate(shapes):
        if s_lo <= idx < s_hi:
            continue
        for key in ("fill", "stroke", "color"):
            if key in sh:
                sh[key] = _invert_hex(sh[key])
    return shapes


def render_compact_cat(w, h, pose, muted=False, equipped_hat=None,
                       name_tag=None, name_tag_alpha=0.0, canvas_id="tile_pet", tooltip=None,
                       species="cat", dark=True):
    """Simplified smooth white pet head for small/compact notch sizes."""
    s = min(w, h) / 34.0
    hr = 9.0 * s
    hx = w * 0.5 + pose["head_x"] * 0.45 * s
    hy = h * 0.60 + pose["head_y"] * 0.35 * s + pose["breath"] * 0.35 * s
    hy_hat = hy + (math.sin(pose["phase"] * 2.4) * (0.9 * s if pose["state"] != "meeting" else 0.2 * s) * 0.55 if species == "ghost" else 0.0)

    shapes = []
    draw_species_body(shapes, species, w * 0.5, h * 0.6, h, hx, hy, hr, s, 1.0, pose, compact=True)
    c_hat_y = (hy + 0.8 * s) if species == "rock" else hy_hat
    c_hat_r = (hr * 0.86) if species == "rock" else hr
    skip_range = _add_headpiece(shapes, hx, c_hat_y, c_hat_r, s, pose, equipped_hat=equipped_hat, compact=True, species=species)

    if not muted and pose["state"] == "love":
        add_vector_heart(shapes, hx + hr * 0.85, hy - hr * 0.85, 3.8 * s)
    elif not muted and pose["state"] == "sleep":
        shapes.append(fenn.label(_r(hx + hr * 0.9), _r(hy - hr * 0.8), "z", size=max(8, int(round(8 * s))), color=WHITE, anchor="center", bold=True))

    if name_tag and name_tag_alpha > 0.02:
        add_name_tag(shapes, w, name_tag, s=s, alpha=name_tag_alpha)

    _apply_theme(shapes, dark=dark, skip_range=skip_range)
    return fenn.canvas(h, shapes, width=w, id=canvas_id, tooltip=tooltip)


def render_pet_canvas(width, height, stage, pose, compact=False, muted=False,
                      equipped_hat=None, name_tag=None, name_tag_alpha=0.0,
                      canvas_id="pet_canvas", tooltip=None, species="cat", dark=True):
    """Renders the smooth pure-white (or pure-black in light mode) pet onto a Fenn Canvas."""
    w = max(32, int(width or 104))
    h = max(32, int(height or 36))

    if compact:
        return render_compact_cat(
            w, h, pose, muted=muted, equipped_hat=equipped_hat,
            name_tag=name_tag, name_tag_alpha=name_tag_alpha,
            canvas_id=canvas_id, tooltip=tooltip, species=species, dark=dark,
        )

    head_mult, body_mult = _STAGE_SCALE.get(stage, (0.98, 0.96))
    body_mult *= (1.0 + 0.36 * pose.get("chonk", 0.0))

    # Leave clean top headroom for ears/santa cap and bottom clearance for paws
    s = min(w / 50.0, h / 42.0)

    cx = w * 0.44
    cy = h * 0.56

    curl = pose["curl"]
    w_scale = 1.0 if w >= 140 else 0.36
    wx = pose.get("wander_x", 0.0) * s * w_scale
    bx = cx + pose["body_x"] * s + wx
    by = cy + (4.2 + pose["body_y"]) * s

    hx = cx + pose["head_x"] * s - curl * 1.4 * s + wx
    hy = cy + (-5.2 + pose["head_y"]) * s
    hr = 7.4 * s * head_mult
    bottom_y = by + 9.2 * s * body_mult
    hy_hat = hy + (math.sin(pose["phase"] * 2.4) * (0.9 * s if pose["state"] != "meeting" else 0.2 * s) * 0.55 if species == "ghost" else 0.0)
    hat_x = bx if species == "rock" else hx
    hat_y = by if species == "rock" else hy_hat
    hat_r = (7.22 * s * body_mult) if species == "rock" else hr

    shapes = []

    # 1-5. Species body, limbs/tail, head/ears, and cut-out face
    draw_species_body(shapes, species, bx, by, bottom_y, hx, hy, hr, s, body_mult, pose, compact=False)

    # 6. Single optional headpiece (white santa cap on sleep > gaming headset > eat hard hat > seasonal costume)
    if pose.get("state") == "eat" and pose.get("eat_kind") == "archive":
        add_hard_hat(shapes, hat_x, hat_y, hat_r, s)
        skip_range = None
    else:
        skip_range = _add_headpiece(shapes, hat_x, hat_y, hat_r, s, pose, equipped_hat=equipped_hat, compact=False, species=species)
    if (pose.get("state") == "focus" and pose.get("coding_glasses")) or (pose.get("state") == "eat" and pose.get("eat_kind") == "doc"):
        add_reading_glasses(shapes, hat_x, hat_y, hat_r, s, cur_x=pose["cursor_x"] * 1.0 * s)
    if pose.get("state") == "watching":
        add_popcorn_bucket(shapes, bx, bottom_y, s, pose["phase"])
    if pose.get("state") == "ram_panic":
        add_tab_stack(shapes, hat_x, hat_y, hat_r, s, pose["phase"])
    if pose.get("state") == "bossy":
        add_stop_sign(shapes, bx, bottom_y, s)
    if pose.get("state") == "mug_knock":
        add_mug_knock(shapes, bx, bottom_y, s, pose.get("eat_prog", 0.0))
    if pose.get("grooming"):
        add_groom_paw(shapes, hat_x, hat_y, hat_r, s, pose["phase"], species=species)
    if pose.get("firefly"):
        f_scale = 1.25 if w >= 140 else 0.72
        add_firefly(shapes, cx + pose.get("fly_x", 0.0) * s * f_scale, cy + pose.get("fly_y", -6.0) * s, s, pose["phase"])

    # 7. Species special ability effects (Purr / Slide / Rock Exist), plug, treat & yarn
    ab = pose.get("purr_intensity", 0.0)
    if species == "cat":
        add_purr_lines(shapes, hx, hy, hr, s, pose["phase"], ab)
    elif ab > 0.25 and species == "rock":
        add_dramatic_sparkle(shapes, bx + 11.5 * s, by - 5.5 * s, s, pose["phase"], alpha=ab)
    elif ab > 0.25 and species == "penguin":
        # Crisp white snow/ice trail dots behind the belly-sliding penguin
        dir_x = -1.0 if math.cos(pose["phase"] * 4.5) >= 0 else 1.0
        for i in range(3):
            ix = bx + dir_x * (9.5 + i * 2.8) * s
            iy = bottom_y - (0.9 + (i % 2) * 0.8) * s
            shapes.append(fenn.circle(_r(ix), _r(iy), _r(max(0.55, (1.15 - i * 0.25) * s)), fill=_white_alpha(ab * (0.9 - i * 0.2))))
    if pose.get("state") == "charging":
        add_charging_plug(shapes, bx, bottom_y, s)
    if pose.get("state") == "eat" and pose.get("eat_prog", 0.0) < 0.35:
        tx = min(w - 6.0 * s, bx + 11.2 * s)
        ty = bottom_y - 1.4 * s
        if pose.get("eat_kind") == "fish":
            add_fish_treat(shapes, tx, ty, s)
        else:
            shapes.append(fenn.circle(_r(tx), _r(ty), _r(1.7 * s), fill=WHITE, stroke=BLACK, width=_thin(s)))
    add_yarn_ball(shapes, w, h, s, pose.get("play"))

    # 8. Floating mood overlays
    _add_state_overlays(shapes, hat_x, hat_y, hat_r, s, pose, muted)

    # 8. Optional transient hover name tag (top-left, fades after ~3s)
    if name_tag and name_tag_alpha > 0.02:
        add_name_tag(shapes, w, name_tag, s=s, alpha=name_tag_alpha)

    _apply_theme(shapes, dark=dark, skip_range=skip_range)
    return fenn.canvas(h, shapes, width=w, id=canvas_id, tooltip=tooltip)
