"""Species-agnostic smooth vector Canvas renderer for Notch Pet."""

import math
import fenn
from pet.shapes import (
    BLACK,
    WHITE,
    _r,
    _thin,
    _white_alpha,
    add_charging_plug,
    add_download_package,
    add_fish_treat,
    add_knock_object,
    add_laser_dot,
    add_lightning_bolt,
    add_music_note,
    add_name_tag,
    add_purr_lines,
    add_speech_bubble,
    add_sweat_drop,
    add_vector_heart,
    add_yarn_ball,
)
from pet.species import get_species

_CONFETTI_ANGLES = (0.25, 0.95, 1.75, 2.55, 3.35, 4.15, 4.95, 5.70)


def add_confetti_burst(shapes, cx, cy, s, prog):
    """Pure-white vector confetti burst for one-time species unlock celebration."""
    if prog <= 0.01 or prog >= 0.99:
        return
    alpha = 1.0 if prog < 0.72 else max(0.0, (1.0 - prog) / 0.28)
    col = _white_alpha(alpha)
    dist_base = (4.0 + prog * 17.0) * s
    drop = (prog * prog) * 6.5 * s
    for idx, ang in enumerate(_CONFETTI_ANGLES):
        px = cx + math.cos(ang) * dist_base * (0.85 + (idx % 2) * 0.25)
        py = cy + math.sin(ang) * dist_base * 0.72 + drop - 4.0 * s
        r = (0.85 + (idx % 3) * 0.25) * s
        if idx % 2 == 0:
            shapes.append(fenn.circle(_r(px), _r(py), _r(r), fill=col))
        else:
            shapes.append(fenn.polygon([
                [_r(px), _r(py - r * 1.3)],
                [_r(px + r * 1.1), _r(py)],
                [_r(px), _r(py + r * 1.3)],
                [_r(px - r * 1.1), _r(py)],
            ], fill=col))


def _add_state_overlays(shapes, hx, hy, hr, s, pose, muted, unlock_banner=None, canvas_w=104):
    """Draws pure-white anti-aliased floating mood overlays (no belly/body clutter)."""
    if unlock_banner:
        prog = float(pose.get("unlock_prog", 0.5))
        alpha = 1.0 if prog < 0.75 else max(0.0, (1.0 - prog) / 0.25)
        bw_est = max(13.8, len(unlock_banner) * 3.1 + 3.0) * s
        bx_ub = min(canvas_w - bw_est * 0.5 - 1.5, hx + hr + 5.0 * s)
        add_speech_bubble(shapes, bx_ub, max(4.2 * s, hy - 6.0 * s), unlock_banner, s, alpha=alpha)
        return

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


def render_compact_pet(w, h, pose, species="cat", muted=False, equipped_hat=None,
                       name_tag=None, name_tag_alpha=0.0, canvas_id="tile_pet",
                       tooltip=None, silhouette_only=False):
    """Simplified head-only vector species for small/pill/picker views."""
    sp = get_species(species)
    rig = sp.compute_rig_layout(w, h, "young", pose, compact=True)
    alpha = sp.body_alpha(pose) if not silhouette_only else 1.0
    col = _white_alpha(alpha)

    shapes = []
    sp.draw_compact_head(shapes, rig, pose, col=col, silhouette_only=silhouette_only)
    if not silhouette_only:
        sp.draw_headpiece(shapes, rig, pose, equipped_hat=equipped_hat)

        hx, hy, hr, s = rig["hx"], rig["hy"], rig["hr"], rig["s"]
        if not muted and pose["state"] == "love":
            add_vector_heart(shapes, hx + hr * 0.85, hy - hr * 0.85, 3.8 * s)
        elif not muted and pose["state"] == "sleep":
            shapes.append(fenn.label(_r(hx + hr * 0.9), _r(hy - hr * 0.8), "z", size=max(8, int(round(8 * s))), color=WHITE, anchor="center", bold=True))

    if name_tag and name_tag_alpha > 0.02:
        add_name_tag(shapes, w, name_tag, s=rig["s"], alpha=name_tag_alpha)

    return fenn.canvas(h, shapes, width=w, id=canvas_id, tooltip=tooltip)


def render_pet_canvas(width, height, stage, pose, species="cat", compact=False, muted=False,
                      equipped_hat=None, name_tag=None, name_tag_alpha=0.0,
                      keys=None, canvas_id="pet_canvas", tooltip=None,
                      silhouette_only=False, unlock_banner=None):
    """Renders any registered pet species through the shared rig onto a Fenn Canvas."""
    w = max(32, int(width or 104))
    h = max(32, int(height or 36))

    if compact:
        return render_compact_pet(
            w, h, pose, species=species, muted=muted, equipped_hat=equipped_hat,
            name_tag=name_tag, name_tag_alpha=name_tag_alpha,
            canvas_id=canvas_id, tooltip=tooltip, silhouette_only=silhouette_only,
        )

    sp = get_species(species)
    rig = sp.compute_rig_layout(w, h, stage, pose, compact=False)
    s = rig["s"]
    bx, by, bottom_y = rig["bx"], rig["by"], rig["bottom_y"]
    hx, hy, hr = rig["hx"], rig["hy"], rig["hr"]
    col = _white_alpha(sp.body_alpha(pose)) if not silhouette_only else WHITE

    shapes = []
    # Shared ordered rig pipeline
    sp.draw_tail(shapes, rig, pose, col=col, silhouette_only=silhouette_only)
    sp.draw_body(shapes, rig, pose, col=col, silhouette_only=silhouette_only)
    sp.draw_limbs(shapes, rig, pose, col=col, silhouette_only=silhouette_only)
    sp.draw_head(shapes, rig, pose, col=col, silhouette_only=silhouette_only)
    sp.draw_ears(shapes, rig, pose, col=col, silhouette_only=silhouette_only)

    if silhouette_only:
        return fenn.canvas(h, shapes, width=w, id=canvas_id, keys=keys, tooltip=tooltip)

    sp.draw_face(shapes, rig, pose)
    sp.draw_headpiece(shapes, rig, pose, equipped_hat=equipped_hat)

    # Shared props & interactions
    add_purr_lines(shapes, bx, by, s, pose["phase"], pose.get("purr_intensity", 0.0))
    if pose.get("state") == "charging":
        add_charging_plug(shapes, bx, bottom_y, s)
    elif pose.get("state") == "download_done":
        add_download_package(shapes, bx, bottom_y, s, pose.get("sys_prog", 0.0))

    if pose.get("state") == "eat" and pose.get("eat_prog", 0.0) < 0.36:
        ek = pose.get("eat_kind", "plain")
        tx = min(w - 6.0 * s, bx + 11.5 * s)
        ty = bottom_y - 1.4 * s
        if ek == "fish":
            add_fish_treat(shapes, tx, ty, s)
        elif ek == "plain":
            shapes.append(fenn.circle(_r(tx), _r(ty), _r(1.7 * s), fill=WHITE, stroke=BLACK, width=_thin(s)))

    add_knock_object(shapes, bx, bottom_y, w, s, pose)
    add_yarn_ball(shapes, w, h, s, pose.get("play"))
    add_laser_dot(shapes, w, h, s, pose["phase"], pose.get("play"))

    if unlock_banner:
        add_confetti_burst(shapes, hx, hy, s, pose.get("unlock_prog", 0.5))

    _add_state_overlays(shapes, hx, hy, hr, s, pose, muted, unlock_banner=unlock_banner, canvas_w=w)

    if name_tag and name_tag_alpha > 0.02:
        add_name_tag(shapes, w, name_tag, s=s, alpha=name_tag_alpha)

    return fenn.canvas(h, shapes, width=w, id=canvas_id, keys=keys, tooltip=tooltip)
