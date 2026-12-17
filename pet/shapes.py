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
        [_r(cx), _r(cy - r * 1.65)],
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
    # Shrink/tuck tail cleanly as cat curls into sleep ball
    reach = (1.0 - 0.35 * curl) * s
    base_r = 2.9 * s
    tip_r = 1.05 * s

    for t in _TAIL_TS:
        # Smooth taper from hip to tip
        rad = base_r + (tip_r - base_r) * (t ** 0.85)
        # Lag increases toward tip so motion ripples naturally
        lag = t * 2.2
        wave = math.sin(tail_phase - lag) * tail_amp * (0.25 + 0.85 * t) * 2.4 * s

        # Base curve sweeps right and curls gracefully upward at tip
        curl_x = -math.sin(max(0.0, t - 0.62) * 3.8) * 3.0 * s * (1.0 + 0.4 * curl)
        px = base_x + (t * 10.5 * reach) + curl_x + wave * 0.45
        py = base_y + (math.sin(t * 2.5) * 1.4 * s) - (t ** 1.45) * 8.2 * reach + wave * 0.55

        shapes.append(fenn.circle(_r(px), _r(py), _r(rad), fill=WHITE))


def add_bean_body(shapes, bx, by, s, stage_scale, breath, curl):
    """Plump rounded bean/teardrop body from overlapping circles + convex waist hull."""
    b_scale = stage_scale * (1.0 + 0.025 * breath)
    hip_r = 8.4 * s * b_scale * (1.0 + 0.12 * curl)
    chest_r = 6.2 * s * b_scale * (1.0 + 0.10 * curl)

    hip_y = by + 2.5 * s
    chest_y = by - 3.6 * s * (1.0 - 0.72 * curl)

    shapes.append(fenn.circle(_r(bx), _r(hip_y), _r(hip_r), fill=WHITE))
    shapes.append(fenn.circle(_r(bx), _r(chest_y), _r(chest_r), fill=WHITE))

    # Convex hull bridging chest and hip for a seamless teardrop bean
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
    pr = 2.6 * s * paw_scale
    py = bottom_y + 1.2 * s * curl
    shapes.append(fenn.circle(_r(bx - 4.0 * s), _r(py), _r(pr), fill=WHITE))
    shapes.append(fenn.circle(_r(bx + 4.0 * s), _r(py), _r(pr), fill=WHITE))


def add_head_and_ears(shapes, hx, hy, hr, s, ear_droop, ear_twitch, twitch_side):
    """Smooth round mascot head with plush cheeks and soft-tipped rounded ears."""
    # Main round head + soft lower cheek lobes
    shapes.append(fenn.circle(_r(hx), _r(hy), _r(hr), fill=WHITE))
    shapes.append(fenn.circle(_r(hx - hr * 0.24), _r(hy + hr * 0.16), _r(hr * 0.82), fill=WHITE))
    shapes.append(fenn.circle(_r(hx + hr * 0.24), _r(hy + hr * 0.16), _r(hr * 0.82), fill=WHITE))

    # Soft pointed ears (convex polygon + rounded tip circle)
    for side in (-1, 1):
        tw = ear_twitch * 1.4 * s if side == twitch_side else 0.0
        droop_x = side * ear_droop * 2.2 * s
        droop_y = ear_droop * 2.6 * s + tw

        in_x = hx + side * hr * 0.22
        out_x = hx + side * hr * 0.92
        base_y = hy - hr * 0.42
        tip_x = hx + side * hr * 0.78 + droop_x
        tip_y = hy - hr * 1.38 + droop_y

        shapes.append(fenn.polygon([
            [_r(in_x), _r(base_y - hr * 0.22)],
            [_r(out_x), _r(base_y + hr * 0.24)],
            [_r(tip_x), _r(tip_y)],
        ], fill=WHITE))
        shapes.append(fenn.circle(_r(tip_x), _r(tip_y + 0.55 * s), _r(1.35 * s), fill=WHITE))
        # Outer ear-base fillet so ear blends smoothly into head
        shapes.append(fenn.circle(_r(out_x - side * 0.6 * s), _r(base_y + 0.6 * s), _r(1.8 * s), fill=WHITE))


def add_face_cutouts(shapes, hx, hy, hr, s, pose):
    """Draws pure #000000 cut-out eyes, nose, and curved mouth."""
    cur_x = pose["cursor_x"] * 1.2 * s
    eye_y = hy + hr * 0.04
    sep = hr * 0.44
    eye_open = pose["eye_open"]
    st = pose["state"]

    # Eyes
    if st in ("love", "wake"):
        # Happy curved eyes ^ ^
        for side in (-1, 1):
            ex = hx + side * sep + cur_x * 0.35
            shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.8 * s), _r(2.1 * s), -65, 65, color=BLACK, width=_r(max(1.2, 1.55 * s))))
    elif eye_open <= 0.26:
        # Smooth closed sleeping / blinking eyelids
        for side in (-1, 1):
            ex = hx + side * sep + cur_x * 0.5
            if st in ("sleep", "tired", "night"):
                shapes.append(fenn.arc(_r(ex), _r(eye_y - 0.6 * s), _r(2.1 * s), 120, 240, color=BLACK, width=_r(max(1.1, 1.45 * s))))
            else:
                shapes.append(fenn.line([
                    [_r(ex - 1.9 * s), _r(eye_y)],
                    [_r(ex + 1.9 * s), _r(eye_y)],
                ], color=BLACK, width=_r(max(1.1, 1.45 * s))))
    else:
        # Big round expressive eyes (scale smoothly on blink or tired/night droop)
        er = 2.05 * s * min(1.0, eye_open)
        for side in (-1, 1):
            ex = hx + side * sep + cur_x
            shapes.append(fenn.circle(_r(ex), _r(eye_y), _r(max(0.8, er)), fill=BLACK))
            # Soft upper eyelid cut when half-lidded (tired/night/sad)
            if eye_open < 0.72:
                lid_y = eye_y - er * (0.5 + (0.72 - eye_open) * 0.8)
                shapes.append(fenn.circle(_r(ex), _r(lid_y), _r(er * 1.1), fill=WHITE))

    # Tiny cut-out nose
    nx = hx + cur_x * 0.75
    ny = eye_y + 2.15 * s
    shapes.append(fenn.circle(_r(nx), _r(ny), _r(max(0.65, 0.88 * s)), fill=BLACK))

    # Mouth
    mw = max(1.0, 1.2 * s)
    if st == "hot" and pose["pant"] > 0.25:
        shapes.append(fenn.circle(_r(nx), _r(ny + 1.75 * s), _r(1.35 * s * (0.65 + 0.35 * pose["pant"])), fill=BLACK))
    elif st == "eat":
        shapes.append(fenn.circle(_r(nx), _r(ny + 1.65 * s), _r(1.5 * s * (0.35 + 0.65 * pose["chomp"])), fill=BLACK))
    elif st == "night" and pose["yawn"] > 0.45:
        shapes.append(fenn.circle(_r(nx), _r(ny + 1.75 * s), _r(1.45 * s * pose["yawn"]), fill=BLACK))
    elif st in ("tired", "sad"):
        shapes.append(fenn.arc(_r(nx), _r(ny + 2.7 * s), _r(1.6 * s), -55, 55, color=BLACK, width=_r(mw)))
    elif st != "sleep":
        # Small curved kitty smile
        shapes.append(fenn.arc(_r(nx - 1.1 * s), _r(ny + 0.65 * s), _r(1.25 * s), 110, 235, color=BLACK, width=_r(mw)))
        shapes.append(fenn.arc(_r(nx + 1.1 * s), _r(ny + 0.65 * s), _r(1.25 * s), 125, 250, color=BLACK, width=_r(mw)))
