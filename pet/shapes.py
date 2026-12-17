"""Pure vector geometry primitives and precomputed curve tables for the smooth cat."""

import math
import fenn

WHITE = "#FFFFFF"
BLACK = "#000000"

# Precomputed normalized curve samples [0..1] to avoid per-frame allocations in hot loops
_TAIL_STEPS = 14
_TAIL_TS = tuple(i / (_TAIL_STEPS - 1) for i in range(_TAIL_STEPS))


def _white_alpha(alpha_01):
    """Returns pure white with alpha (#FFFFFFAA) for smooth fade-outs."""
    a = max(0, min(255, int(round(alpha_01 * 255))))
    if a >= 254:
        return WHITE
    return f"#FFFFFF{a:02X}"


def _r(val):
    """Quantizes coordinates to 0.05pt so idle frames deduplicate cleanly."""
    return round(val, 2)


def add_vector_heart(shapes, cx, cy, size, alpha=1.0):
    """Draws a smooth pure-white vector heart from two circles and a convex triangle."""
    col = _white_alpha(alpha)
    r = size * 0.34
    shapes.append(fenn.circle(_r(cx - r * 0.85), _r(cy - r * 0.25), _r(r), fill=col))
    shapes.append(fenn.circle(_r(cx + r * 0.85), _r(cy - r * 0.25), _r(r), fill=col))
    shapes.append(fenn.polygon([
        [_r(cx - r * 1.75), _r(cy - r * 0.05)],
        [_r(cx + r * 1.75), _r(cy - r * 0.05)],
        [_r(cx), _r(cy + r * 1.95)],
    ], fill=col))


def add_sweat_drop(shapes, cx, cy, size, alpha=1.0):
    """Draws a smooth pure-white teardrop shape."""
    col = _white_alpha(alpha)
    r = size * 0.42
    shapes.append(fenn.circle(_r(cx), _r(cy + r * 0.35), _r(r), fill=col))
    shapes.append(fenn.polygon([
        [_r(cx - r * 0.92), _r(cy + r * 0.2)],
        [_r(cx + r * 0.92), _r(cy + r * 0.2)],
        [_r(cx), _r(cy - r * 3.9)],
    ], fill=col))


def add_music_note(shapes, cx, cy, size, alpha=1.0):
    """Draws a smooth pure-white eighth-note vector symbol."""
    col = _white_alpha(alpha)
    r = size * 0.28
    shapes.append(fenn.circle(_r(cx - r * 0.6), _r(cy + size * 0.35), _r(r), fill=col))
    stem_x = cx + r * 0.15
    top_y = cy - size * 0.55
    bot_y = cy + size * 0.32
    shapes.append(fenn.line([[_r(stem_x), _r(bot_y)], [_r(stem_x), _r(top_y)]], color=col, width=_r(max(1.2, size * 0.14))))
    shapes.append(fenn.line([
        [_r(stem_x), _r(top_y)],
        [_r(stem_x + size * 0.45), _r(top_y + size * 0.22)],
    ], color=col, width=_r(max(1.3, size * 0.16))))


def add_curled_tail(shapes, base_x, base_y, s, tail_phase, tail_amp, curl):
    """Smooth tapered tail built from overlapping circles along a lagged sine + curl curve."""
    reach = (1.0 - 0.35 * curl) * s
    base_r = 2.8 * s
    tip_r = 1.0 * s

    for t in _TAIL_TS:
        rad = base_r + (tip_r - base_r) * (t ** 0.85)
        lag = t * 2.2
        wave = math.sin(tail_phase - lag) * tail_amp * (0.25 + 0.85 * t) * 2.3 * s
        curl_x = -math.sin(max(0.0, t - 0.62) * 3.8) * 2.9 * s * (1.0 + 0.4 * curl)
        px = base_x + (t * 10.2 * reach) + curl_x + wave * 0.45
        py = base_y + (math.sin(t * 2.5) * 1.4 * s) - (t ** 1.45) * 8.0 * reach + wave * 0.55
        shapes.append(fenn.circle(_r(px), _r(py), _r(rad), fill=WHITE))


def add_bean_body(shapes, bx, by, s, stage_scale, breath, curl):
    """Plump rounded bean/teardrop body from overlapping circles + convex waist hull."""
    b_scale = stage_scale * (1.0 + 0.025 * breath)
    hip_r = 8.2 * s * b_scale * (1.0 + 0.12 * curl)
    chest_r = 6.0 * s * b_scale * (1.0 + 0.10 * curl)

    hip_y = by + 2.4 * s
    chest_y = by - 3.5 * s * (1.0 - 0.72 * curl)

    shapes.append(fenn.circle(_r(bx), _r(hip_y), _r(hip_r), fill=WHITE))
    shapes.append(fenn.circle(_r(bx), _r(chest_y), _r(chest_r), fill=WHITE))

    if curl < 0.85:
        shapes.append(fenn.polygon([
            [_r(bx - chest_r * 0.94), _r(chest_y)],
            [_r(bx + chest_r * 0.94), _r(chest_y)],
            [_r(bx + hip_r * 0.96), _r(hip_y)],
            [_r(bx - hip_r * 0.96), _r(hip_y)],
        ], fill=WHITE))


def add_paws(shapes, bx, bottom_y, s, curl):
    """Stubby rounded white paws tucked smoothly on sleep."""
    if curl > 0.85:
        return
    paw_scale = 1.0 - curl * 0.65
    pr = 2.4 * s * paw_scale
    py = bottom_y + 1.1 * s * curl
    shapes.append(fenn.circle(_r(bx - 3.8 * s), _r(py), _r(pr), fill=WHITE))
    shapes.append(fenn.circle(_r(bx + 3.8 * s), _r(py), _r(pr), fill=WHITE))


def add_head_and_ears(shapes, hx, hy, hr, s, ear_droop, ear_twitch, twitch_side):
    """Smooth round mascot head with plain, clean, pointed cat ears (no tip knobs)."""
    shapes.append(fenn.circle(_r(hx), _r(hy), _r(hr), fill=WHITE))

    # Clean, smooth pointed ears with zero tip bobbles or side knobs
    for side in (-1, 1):
        tw = ear_twitch * 1.1 * s if side == twitch_side else 0.0
        droop_x = side * ear_droop * 1.9 * s
        droop_y = ear_droop * 2.2 * s + tw

        in_x = hx + side * hr * 0.28
        out_x = hx + side * hr * 0.92
        in_y = hy - hr * 0.72
        out_y = hy - hr * 0.22
        tip_x = hx + side * hr * 0.76 + droop_x
        tip_y = hy - hr * 1.38 + droop_y

        shapes.append(fenn.polygon([
            [_r(in_x), _r(in_y)],
            [_r(out_x), _r(out_y)],
            [_r(tip_x), _r(tip_y)],
        ], fill=WHITE))


def add_hat(shapes, hat_kind, hx, hy, hr, s):
    """Draws at most ONE compact hat sitting cleanly between the ears."""
    if not hat_kind:
        return

    if hat_kind == "beanie":
        # Small low-profile beanie sitting flush on top of the head BETWEEN the ears
        brim_y = hy - hr * 0.78
        dome_r = hr * 0.44
        # Smooth white dome (no dark interior gap)
        shapes.append(fenn.circle(_r(hx), _r(brim_y - dome_r * 0.18), _r(dome_r), fill=WHITE))
        # Crisp black folded-brim band separating the beanie from the white head
        brim_w = dome_r * 2.05
        shapes.append(fenn.line([
            [_r(hx - brim_w * 0.5), _r(brim_y + 0.35 * s)],
            [_r(hx + brim_w * 0.5), _r(brim_y + 0.35 * s)],
        ], color=BLACK, width=_r(max(1.2, 1.5 * s))))
        # White folded cuff above the black band
        shapes.append(fenn.line([
            [_r(hx - brim_w * 0.48), _r(brim_y - 0.75 * s)],
            [_r(hx + brim_w * 0.48), _r(brim_y - 0.75 * s)],
        ], color=WHITE, width=_r(max(1.2, 1.5 * s))))
        # One tiny pom-pom seated right on top of the dome
        shapes.append(fenn.circle(_r(hx), _r(brim_y - dome_r * 1.18), _r(1.15 * s), fill=WHITE))

    elif hat_kind == "nightcap":
        # Single soft cone between the ears drooping to one side, flush on the crown
        brim_y = hy - hr * 0.76
        bw = hr * 0.44
        tip_x = hx - hr * 0.92
        tip_y = brim_y - 5.0 * s
        shapes.append(fenn.line([
            [_r(hx - bw), _r(brim_y + 0.4 * s)],
            [_r(hx + bw), _r(brim_y + 0.4 * s)],
        ], color=BLACK, width=_r(max(1.1, 1.4 * s))))
        shapes.append(fenn.polygon([
            [_r(hx - bw), _r(brim_y - 0.1 * s)],
            [_r(hx + bw), _r(brim_y - 0.1 * s)],
            [_r(tip_x), _r(tip_y)],
        ], fill=WHITE))
        shapes.append(fenn.circle(_r(tip_x), _r(tip_y), _r(1.3 * s), fill=WHITE))


def add_focus_laptop(shapes, bx, bottom_y, s):
    """Draws a recognizable tiny open laptop sitting cleanly to the left front (away from tail)."""
    lx = bx - 13.5 * s
    base_y = bottom_y - 0.2 * s
    w_base = 7.0 * s
    # Thin horizontal keyboard base
    shapes.append(fenn.line([
        [_r(lx - w_base * 0.5), _r(base_y)],
        [_r(lx + w_base * 0.5), _r(base_y)],
    ], color=WHITE, width=_r(max(1.2, 1.5 * s))))
    # Thin angled open screen rising on the left edge facing the cat
    sx0 = lx - w_base * 0.46
    sx1 = sx0 - 2.3 * s
    sy1 = base_y - 5.2 * s
    shapes.append(fenn.line([
        [_r(sx0), _r(base_y)],
        [_r(sx1), _r(sy1)],
    ], color=WHITE, width=_r(max(1.2, 1.5 * s))))


def add_face_cutouts(shapes, hx, hy, hr, s, pose):
    """Draws pure #000000 cut-out eyes, nose, and curved mouth."""
    cur_x = pose["cursor_x"] * 1.15 * s
    eye_y = hy + hr * 0.04
    sep = hr * 0.42
    eye_open = pose["eye_open"]
    st = pose["state"]

    # Eyes
    if st in ("love", "wake"):
        for side in (-1, 1):
            ex = hx + side * sep + cur_x * 0.35
            shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.8 * s), _r(2.0 * s), -65, 65, color=BLACK, width=_r(max(1.2, 1.5 * s))))
    elif eye_open <= 0.26:
        for side in (-1, 1):
            ex = hx + side * sep + cur_x * 0.5
            if st in ("sleep", "tired", "night"):
                shapes.append(fenn.arc(_r(ex), _r(eye_y - 0.6 * s), _r(2.0 * s), 120, 240, color=BLACK, width=_r(max(1.1, 1.4 * s))))
            else:
                shapes.append(fenn.line([
                    [_r(ex - 1.8 * s), _r(eye_y)],
                    [_r(ex + 1.8 * s), _r(eye_y)],
                ], color=BLACK, width=_r(max(1.1, 1.4 * s))))
    else:
        er = 1.95 * s * min(1.0, eye_open)
        for side in (-1, 1):
            ex = hx + side * sep + cur_x
            shapes.append(fenn.circle(_r(ex), _r(eye_y), _r(max(0.8, er)), fill=BLACK))
            if eye_open < 0.72:
                lid_y = eye_y - er * (0.5 + (0.72 - eye_open) * 0.8)
                shapes.append(fenn.circle(_r(ex), _r(lid_y), _r(er * 1.1), fill=WHITE))

    # Tiny cut-out nose
    nx = hx + cur_x * 0.75
    ny = eye_y + 2.1 * s
    shapes.append(fenn.circle(_r(nx), _r(ny), _r(max(0.65, 0.85 * s)), fill=BLACK))

    # Mouth
    mw = max(1.0, 1.15 * s)
    if st == "hot" and pose["pant"] > 0.25:
        shapes.append(fenn.circle(_r(nx), _r(ny + 1.7 * s), _r(1.3 * s * (0.65 + 0.35 * pose["pant"])), fill=BLACK))
    elif st == "eat":
        shapes.append(fenn.circle(_r(nx), _r(ny + 1.6 * s), _r(1.45 * s * (0.35 + 0.65 * pose["chomp"])), fill=BLACK))
    elif st == "night" and pose["yawn"] > 0.45:
        shapes.append(fenn.circle(_r(nx), _r(ny + 1.7 * s), _r(1.4 * s * pose["yawn"]), fill=BLACK))
    elif st in ("tired", "sad"):
        shapes.append(fenn.arc(_r(nx), _r(ny + 2.6 * s), _r(1.5 * s), -55, 55, color=BLACK, width=_r(mw)))
    elif st != "sleep":
        shapes.append(fenn.arc(_r(nx - 1.05 * s), _r(ny + 0.65 * s), _r(1.2 * s), 110, 235, color=BLACK, width=_r(mw)))
        shapes.append(fenn.arc(_r(nx + 1.05 * s), _r(ny + 0.65 * s), _r(1.2 * s), 125, 250, color=BLACK, width=_r(mw)))
