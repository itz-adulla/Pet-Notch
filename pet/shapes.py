"""Pure vector geometry primitives for a smooth normal white cat."""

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


def _black_alpha(alpha_01):
    """Returns pure black with alpha (#000000AA) for smooth fade-outs."""
    a = max(0, min(255, int(round(alpha_01 * 255))))
    if a >= 254:
        return BLACK
    return f"#000000{a:02X}"


def name_tag_bounds(canvas_w, name, s=1.0):
    """Returns (x, y, tag_w, tag_h, label_txt) for the hover name tag."""
    txt = (name or "Mochi").strip()[:10]
    font_sz = 8 if s < 1.5 else 10
    est_w = max(24.0, len(txt) * (font_sz * 0.56) + 8.0)
    tag_w = min(canvas_w - 4.0, est_w)
    tag_h = font_sz + 5.0
    return 2.0, 2.0, tag_w, tag_h, txt


def add_name_tag(shapes, canvas_w, name, s=1.0, alpha=1.0):
    """Small rounded white name tag with thin black text and thin black outline."""
    if alpha <= 0.02:
        return
    x, y, tw, th, txt = name_tag_bounds(canvas_w, name, s=s)
    font_sz = 8 if s < 1.5 else 10
    w_col = _white_alpha(alpha)
    b_col = _black_alpha(alpha)
    shapes.append(fenn.rect(_r(x), _r(y), _r(tw), _r(th), radius=4, fill=w_col, stroke=b_col, width=0.9))
    shapes.append(fenn.label(_r(x + tw * 0.5), _r(y + th * 0.5), txt, size=font_sz, color=b_col, anchor="center", bold=False))


def _r(val):
    """Quantizes coordinates to 0.05pt so idle frames deduplicate cleanly."""
    return round(val, 2)


def _thin(s):
    """Consistent thin black separation stroke weight."""
    return _r(max(0.75, 0.85 * s))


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
    """Long curved tail rising from the back and curling smoothly at the tip."""
    reach = (1.0 - 0.28 * curl) * s
    base_r = 2.4 * s
    tip_r = 0.95 * s

    for t in _TAIL_TS:
        rad = base_r + (tip_r - base_r) * (t ** 0.85)
        lag = t * 2.2
        wave = math.sin(tail_phase - lag) * tail_amp * (0.25 + 0.85 * t) * 2.2 * s
        curl_x = -math.sin(max(0.0, t - 0.60) * 3.8) * 2.8 * s * (1.0 + 0.3 * curl)
        px = base_x + (t * 10.6 * reach) + curl_x + wave * 0.45
        py = base_y + (math.sin(t * 2.5) * 1.4 * s) - (t ** 1.45) * 8.6 * reach + wave * 0.55
        shapes.append(fenn.circle(_r(px), _r(py), _r(rad), fill=WHITE))


def add_pear_body(shapes, bx, by, s, stage_scale, breath, curl, stretch_env=0.0):
    """Soft pear-shaped upright cat body: narrower shoulders, wider hips, solid white."""
    b_scale = stage_scale * (1.0 + 0.024 * breath)
    top_r = 5.2 * s * b_scale * (1.0 + 0.12 * curl - 0.06 * stretch_env)
    bot_r = 7.9 * s * b_scale * (1.0 + 0.08 * curl)

    # Stretch lowers shoulders & arches back cleanly
    top_y = by - 3.6 * s * (1.0 - 0.55 * curl) + 2.2 * s * stretch_env
    bot_y = by + 2.6 * s - 1.2 * s * stretch_env

    shapes.append(fenn.circle(_r(bx), _r(bot_y), _r(bot_r), fill=WHITE))
    shapes.append(fenn.circle(_r(bx), _r(top_y), _r(top_r), fill=WHITE))

    shapes.append(fenn.polygon([
        [_r(bx - top_r * 0.94), _r(top_y)],
        [_r(bx + top_r * 0.94), _r(top_y)],
        [_r(bx + bot_r * 0.96), _r(bot_y)],
        [_r(bx - bot_r * 0.96), _r(bot_y)],
    ], fill=WHITE))


def add_paws(shapes, bx, bottom_y, s, curl, pose=None, hx=0.0, hy=0.0, silhouette_only=False):
    """Tucked front paws + back ovals + smooth behavior arcs (groom, stretch, knock)."""
    thin = _thin(s)
    pose = pose or {}
    beh = pose.get("behavior")
    env = pose.get("beh_env", 0.0)
    prog = pose.get("beh_prog", 0.0)

    stretch_env = env if beh == "stretch" else 0.0

    # Back paws: small rounded ovals at the bottom outer edges
    for side in (-1, 1):
        bpx = bx + side * 4.9 * s
        bpy = bottom_y - 0.8 * s
        shapes.append(fenn.circle(_r(bpx - side * 0.4 * s), _r(bpy), _r(1.9 * s), fill=WHITE))
        shapes.append(fenn.circle(_r(bpx + side * 0.5 * s), _r(bpy), _r(1.7 * s), fill=WHITE))

    if curl > 0.78:
        return

    # Front paws
    paw_scale = 1.0 - curl * 0.45
    pw = 1.65 * s * paw_scale
    top_y = bottom_y - 3.9 * s * paw_scale
    paw_y = bottom_y - 0.3 * s
    sep_w = _r(max(0.6, 0.68 * s))
    custom_right = False

    for side in (-1, 1):
        fx = bx + side * 2.0 * s
        py = paw_y
        if stretch_env > 0.02:
            # Slide front paws forward/outward smoothly on stretch
            fx = bx + side * (2.0 + 2.4 * stretch_env) * s
        elif beh == "groom" and side == 1 and env > 0.02:
            custom_right = True
            lick = math.sin(pose["phase"] * 6.5) * 1.1 * s
            gx = hx + 3.0 * s
            gy = hy + 3.0 * s + lick
            fx = fx + (gx - fx) * env
            py = py + (gy - py) * env
            # Smooth paw arc from shoulder up toward cheek
            shapes.append(fenn.line([
                [_r(bx + 2.6 * s), _r(top_y - 1.0 * s)],
                [_r(fx), _r(py)],
            ], color=WHITE, width=_r(pw * 1.35)))
        elif pose.get("state") == "eat" and pose.get("eat_kind") == "full" and side == 1:
            # Rubs belly gently when full
            custom_right = True
            rub = math.sin(pose["phase"] * 7.0) * 1.2 * s
            fx = bx + 0.6 * s + rub
            py = bottom_y - 3.6 * s
            shapes.append(fenn.line([
                [_r(bx + 3.0 * s), _r(top_y - 0.8 * s)],
                [_r(fx), _r(py)],
            ], color=WHITE, width=_r(pw * 1.2)))
            shapes.append(fenn.arc(_r(fx), _r(py), _r(pw * 1.05), -60, 120, color=BLACK, width=thin))
        elif pose.get("state") == "meeting" and pose.get("state_age", 9.9) < 3.0 and side == 1:
            # Tiny white "shhh" finger-to-mouth gesture once at meeting start
            custom_right = True
            age = float(pose.get("state_age", 0.0))
            if age < 0.35:
                shhh_env = age / 0.35
            elif age > 2.35:
                shhh_env = max(0.0, (3.0 - age) / 0.65)
            else:
                shhh_env = 1.0
            shhh_env = shhh_env * shhh_env * (3.0 - 2.0 * shhh_env)
            gx = hx + 0.8 * s
            gy = hy + 3.2 * s
            fx = fx + (gx - fx) * shhh_env
            py = py + (gy - py) * shhh_env
            if shhh_env > 0.08:
                shapes.append(fenn.line([
                    [_r(bx + 2.4 * s), _r(top_y - 0.8 * s)],
                    [_r(fx), _r(py)],
                ], color=BLACK, width=_r(pw * 1.15 + thin * 1.5)))
                shapes.append(fenn.line([
                    [_r(bx + 2.4 * s), _r(top_y - 0.8 * s)],
                    [_r(fx), _r(py)],
                ], color=WHITE, width=_r(pw * 1.1)))
                # Raised vertical finger tip in front of mouth
                f_top_y = py - 1.9 * s * shhh_env
                shapes.append(fenn.line([[_r(fx), _r(py)], [_r(fx), _r(f_top_y)]], color=BLACK, width=_r(1.35 * s + thin)))
                shapes.append(fenn.line([[_r(fx), _r(py)], [_r(fx), _r(f_top_y)]], color=WHITE, width=_r(1.15 * s)))
        elif beh == "knock" and side == 1 and 0.30 <= prog <= 0.68:
            custom_right = True
            swipe = math.sin(((prog - 0.30) / 0.38) * math.pi)
            fx += swipe * 6.5 * s
            py -= swipe * 1.4 * s
            shapes.append(fenn.line([
                [_r(bx + 2.2 * s), _r(paw_y - 1.2 * s)],
                [_r(fx), _r(py)],
            ], color=WHITE, width=_r(pw * 1.25)))

        shapes.append(fenn.circle(_r(fx), _r(py), _r(pw), fill=WHITE))
        if not silhouette_only and (not custom_right or side == -1):
            if stretch_env < 0.2:
                shapes.append(fenn.line([
                    [_r(fx + side * pw * 0.92), _r(top_y)],
                    [_r(fx + side * pw * 0.92), _r(paw_y + pw * 0.3)],
                ], color=BLACK, width=sep_w))

    if not silhouette_only and not custom_right and stretch_env < 0.2:
        shapes.append(fenn.line([
            [_r(bx), _r(top_y + 0.4 * s)],
            [_r(bx), _r(paw_y + pw * 0.85)],
        ], color=BLACK, width=sep_w))


def add_knock_object(shapes, bx, bottom_y, max_w, s, pose):
    """Tiny white ball/cup with thin black outline pushed off the tile edge on 'knock'."""
    if pose.get("behavior") != "knock":
        return
    prog = pose.get("beh_prog", 0.0)
    thin = _thin(s)

    obj_r = 2.0 * s
    start_x = min(max_w - 4.0 * s, bx + 11.8 * s)
    ground_y = bottom_y - obj_r * 0.25

    if prog < 0.48:
        ox = start_x
        oy = ground_y
    else:
        fall_t = min(1.0, (prog - 0.48) / 0.48)
        ox = start_x + fall_t * 14.0 * s
        if fall_t < 0.45:
            b = math.sin((fall_t / 0.45) * math.pi)
            oy = ground_y - b * 2.5 * s
        else:
            drop_t = (fall_t - 0.45) / 0.55
            oy = ground_y + (drop_t * drop_t) * 14.0 * s

    if ox - obj_r > max_w or oy - obj_r > bottom_y + 12.0 * s:
        return

    r_vis = obj_r * (min(1.0, prog / 0.15) if prog < 0.15 else 1.0)
    if r_vis > 0.4:
        shapes.append(fenn.circle(_r(ox), _r(oy), _r(r_vis), fill=WHITE, stroke=BLACK, width=thin))


def add_fish_treat(shapes, fx, fy, s):
    """Small white fish treat with thin black outline and tiny cut-out eye."""
    thin = _thin(s)
    # Tail fin
    shapes.append(fenn.polygon([
        [_r(fx + 2.2 * s), _r(fy)],
        [_r(fx + 4.4 * s), _r(fy - 1.6 * s)],
        [_r(fx + 4.4 * s), _r(fy + 1.6 * s)],
    ], fill=WHITE))
    shapes.append(fenn.line([
        [_r(fx + 2.2 * s), _r(fy)],
        [_r(fx + 4.4 * s), _r(fy - 1.6 * s)],
        [_r(fx + 4.4 * s), _r(fy + 1.6 * s)],
        [_r(fx + 2.2 * s), _r(fy)],
    ], color=BLACK, width=thin))
    # Smooth oval body
    shapes.append(fenn.circle(_r(fx - 0.8 * s), _r(fy), _r(1.8 * s), fill=WHITE, stroke=BLACK, width=thin))
    shapes.append(fenn.circle(_r(fx + 0.8 * s), _r(fy), _r(1.65 * s), fill=WHITE, stroke=BLACK, width=thin))
    shapes.append(fenn.circle(_r(fx), _r(fy), _r(1.7 * s), fill=WHITE))
    # Tiny black eye
    shapes.append(fenn.circle(_r(fx - 1.3 * s), _r(fy - 0.35 * s), _r(max(0.45, 0.55 * s)), fill=BLACK))


def add_yarn_ball(shapes, w, h, s, play):
    """Tiny white yarn ball with thin black strand lines & squashy bounce."""
    if not play or not play.get("yarn_visible") or play.get("mode") != "yarn":
        return
    bx = play["bx"] * w
    by = play["by"] * h
    sq = play.get("squash", 0.0)
    r = 2.4 * s
    thin = _r(max(0.55, 0.65 * s))

    if sq > 0.04:
        # Slight squashy impact silhouette from 2 horizontally offset circles
        dx = r * sq * 0.6
        shapes.append(fenn.circle(_r(bx - dx), _r(by), _r(r * (1.0 - sq * 0.25)), fill=WHITE, stroke=BLACK, width=thin))
        shapes.append(fenn.circle(_r(bx + dx), _r(by), _r(r * (1.0 - sq * 0.25)), fill=WHITE, stroke=BLACK, width=thin))
        shapes.append(fenn.circle(_r(bx), _r(by), _r(r * (1.0 - sq * 0.25)), fill=WHITE))
    else:
        shapes.append(fenn.circle(_r(bx), _r(by), _r(r), fill=WHITE, stroke=BLACK, width=thin))

    # Thin curved yarn strand lines
    shapes.append(fenn.arc(_r(bx - 0.4 * s), _r(by + 0.2 * s), _r(r * 0.65), -40, 120, color=BLACK, width=thin))
    shapes.append(fenn.arc(_r(bx + 0.4 * s), _r(by - 0.2 * s), _r(r * 0.62), 140, 300, color=BLACK, width=thin))


def add_laser_dot(shapes, w, h, s, phase, play):
    """Small pure-white laser dot while key held / laser mode active."""
    if not play or not play.get("laser_active"):
        return
    lx = play["lx"] * w
    ly = play["ly"] * h
    pulse = 1.0 + 0.2 * math.sin(phase * 14.0)
    shapes.append(fenn.circle(_r(lx), _r(ly), _r(2.1 * s * pulse), stroke=WHITE, width=_r(max(0.6, 0.7 * s))))
    shapes.append(fenn.circle(_r(lx), _r(ly), _r(1.15 * s), fill=WHITE))


def add_purr_lines(shapes, bx, by, s, phase, purr_intensity):
    """Soft thin white vibration lines hugging the body while purring."""
    if purr_intensity <= 0.05:
        return
    col = _white_alpha(purr_intensity * (0.75 + 0.25 * math.sin(phase * 18.0)))
    lw = _r(max(0.65, 0.75 * s))
    vib = math.sin(phase * 28.0) * 0.35 * s * purr_intensity
    for side in (-1, 1):
        shapes.append(fenn.arc(
            _r(bx + side * 7.8 * s + vib), _r(by - 0.8 * s),
            _r(4.5 * s),
            45 if side == 1 else 235,
            135 if side == 1 else 315,
            color=col, width=lw,
        ))


def add_charging_plug(shapes, bx, bottom_y, s):
    """Tiny pure-white power plug with thin black outline and cord hugged by the cat."""
    thin = _thin(s)
    px = bx - 5.2 * s
    py = bottom_y - 3.6 * s
    # Thin curving cord down to bottom
    shapes.append(fenn.line([
        [_r(px), _r(py + 1.8 * s)],
        [_r(px - 2.4 * s), _r(py + 3.6 * s)],
        [_r(px - 4.8 * s), _r(bottom_y)],
    ], color=WHITE, width=_r(max(0.8, 0.9 * s))))
    # Tiny prongs
    shapes.append(fenn.line([[_r(px - 0.8 * s), _r(py - 1.8 * s)], [_r(px - 0.8 * s), _r(py - 3.2 * s)]], color=WHITE, width=thin))
    shapes.append(fenn.line([[_r(px + 0.8 * s), _r(py - 1.8 * s)], [_r(px + 0.8 * s), _r(py - 3.2 * s)]], color=WHITE, width=thin))
    # Plug body
    shapes.append(fenn.rect(_r(px - 2.1 * s), _r(py - 1.8 * s), _r(4.2 * s), _r(3.6 * s), radius=_r(1.1 * s), fill=WHITE, stroke=BLACK, width=thin))


def add_lightning_bolt(shapes, cx, cy, s, alpha=1.0):
    """Glowing pure-white lightning bolt for charging start."""
    col = _white_alpha(alpha)
    shapes.append(fenn.polygon([
        [_r(cx + 0.8 * s), _r(cy - 3.4 * s)],
        [_r(cx - 1.8 * s), _r(cy + 0.3 * s)],
        [_r(cx + 0.2 * s), _r(cy + 0.3 * s)],
    ], fill=col))
    shapes.append(fenn.polygon([
        [_r(cx - 0.2 * s), _r(cy - 0.3 * s)],
        [_r(cx + 1.8 * s), _r(cy - 0.3 * s)],
        [_r(cx - 0.8 * s), _r(cy + 3.4 * s)],
    ], fill=col))


def add_speech_bubble(shapes, bx, by, label_txt, s, alpha=1.0):
    """Small white speech bubble with thin black outline and text ('?', '...', or 'quiet')."""
    if alpha <= 0.03:
        return
    w_col = _white_alpha(alpha)
    b_col = _black_alpha(alpha)
    thin = _thin(s)
    if len(label_txt) > 3:
        bw = max(13.8, len(label_txt) * 3.1 + 3.0) * s
    elif label_txt == "...":
        bw = 8.4 * s
    else:
        bw = 6.6 * s
    bh = 6.2 * s
    f_sz = max(7, int(round((6.0 if len(label_txt) > 5 else 7.5) * s)))
    shapes.append(fenn.rect(_r(bx - bw * 0.5), _r(by - bh * 0.5), _r(bw), _r(bh), radius=_r(2.4 * s), fill=w_col, stroke=b_col, width=thin))
    shapes.append(fenn.label(_r(bx), _r(by), label_txt, size=f_sz, color=b_col, anchor="center", bold=True))


def add_download_package(shapes, bx, bottom_y, s, prog):
    """Tiny white package with thin black outline & ribbon; fades after ~4 seconds."""
    if prog >= 0.99:
        return
    alpha = 1.0 if prog < 0.80 else max(0.0, 1.0 - (prog - 0.80) / 0.20)
    if alpha <= 0.03:
        return
    w_col = _white_alpha(alpha)
    b_col = _black_alpha(alpha)
    thin = _thin(s)

    if prog < 0.25:
        px = bx + 4.8 * s
        py = bottom_y - 4.4 * s
    else:
        px = bx + 9.2 * s
        py = bottom_y - 2.2 * s

    pw = 5.4 * s
    ph = 4.4 * s
    shapes.append(fenn.rect(_r(px - pw * 0.5), _r(py - ph * 0.5), _r(pw), _r(ph), radius=_r(0.9 * s), fill=w_col, stroke=b_col, width=thin))
    # Ribbon cross
    shapes.append(fenn.line([[_r(px), _r(py - ph * 0.5)], [_r(px), _r(py + ph * 0.5)]], color=b_col, width=thin))
    shapes.append(fenn.line([[_r(px - pw * 0.5), _r(py)], [_r(px + pw * 0.5), _r(py)]], color=b_col, width=thin))
    # Tiny bow loops
    shapes.append(fenn.circle(_r(px - 0.9 * s), _r(py - ph * 0.5 - 0.5 * s), _r(0.75 * s), stroke=b_col, width=thin))
    shapes.append(fenn.circle(_r(px + 0.9 * s), _r(py - ph * 0.5 - 0.5 * s), _r(0.75 * s), stroke=b_col, width=thin))


def add_head_and_ears(shapes, hx, hy, hr, s, ear_droop, ear_twitch, twitch_side, ear_tilt=0.0):
    """Slightly wide round head with two pointed triangular ears (gently rounded tips)."""
    dx = hr * 0.14
    shapes.append(fenn.circle(_r(hx - dx), _r(hy), _r(hr * 0.96), fill=WHITE))
    shapes.append(fenn.circle(_r(hx + dx), _r(hy), _r(hr * 0.96), fill=WHITE))
    shapes.append(fenn.circle(_r(hx), _r(hy), _r(hr * 0.98), fill=WHITE))

    for side in (-1, 1):
        tw = ear_twitch * 1.0 * s if side == twitch_side else 0.0
        tilt_dy = ear_tilt * side * 1.4 * s
        droop_x = side * ear_droop * 1.6 * s + ear_tilt * 0.8 * s
        droop_y = ear_droop * 2.0 * s + tw + tilt_dy

        in_x = hx + side * hr * 0.34
        out_x = hx + side * hr * 0.98
        in_y = hy - hr * 0.72
        out_y = hy - hr * 0.14
        tip_x = hx + side * hr * 0.88 + droop_x
        tip_y = hy - hr * 1.38 + droop_y

        # Subtle rounded tip via narrow 4-point convex quad at tip (tip width ~0.6*s, zero bobble)
        shapes.append(fenn.polygon([
            [_r(in_x), _r(in_y)],
            [_r(out_x), _r(out_y)],
            [_r(tip_x + side * 0.35 * s), _r(tip_y + 0.35 * s)],
            [_r(tip_x - side * 0.25 * s), _r(tip_y)],
        ], fill=WHITE))


def add_santa_cap(shapes, hx, hy, hr, s, settle, breath, brim_mult=0.74, cap_scale=1.0):
    """White santa cap for sleep ONLY: fluffy brim, drooping cone, pom-pom, thin black lines."""
    if settle <= 0.02:
        return

    thin = _thin(s)
    # Smooth ease-in settle slides down gently by ~3*s on entry, plus gentle breathing sway
    drop_off = (1.0 - settle) * 3.0 * s
    sway = breath * 0.55 * s * cap_scale

    brim_y = hy - hr * brim_mult - drop_off
    cone_w = hr * 0.44 * cap_scale
    brim_half = cone_w * 1.18
    brim_r = 1.45 * s * (0.75 + 0.25 * cap_scale)

    # 1. Soft white cone drooping to the right side between the ears (sways slightly)
    tip_x = hx + hr * 0.96 * cap_scale + sway
    tip_y = brim_y - 5.4 * s * (0.8 + 0.2 * cap_scale) + sway * 0.35
    l_base = (hx - cone_w, brim_y - brim_r * 0.65)
    r_base = (hx + cone_w, brim_y - brim_r * 0.65)

    shapes.append(fenn.polygon([
        [_r(l_base[0]), _r(l_base[1])],
        [_r(r_base[0]), _r(r_base[1])],
        [_r(tip_x), _r(tip_y)],
    ], fill=WHITE))
    shapes.append(fenn.line([[_r(l_base[0]), _r(l_base[1])], [_r(tip_x), _r(tip_y)]], color=BLACK, width=thin))
    shapes.append(fenn.line([[_r(r_base[0]), _r(r_base[1])], [_r(tip_x), _r(tip_y)]], color=BLACK, width=thin))

    # 2. Thicker white fluffy brim band slightly wider than cone
    for frac in (-0.75, -0.25, 0.25, 0.75):
        shapes.append(fenn.circle(_r(hx + frac * brim_half), _r(brim_y), _r(brim_r), fill=WHITE))
    # Thin black line along bottom brim edge (drawn ON TOP so it reads clearly against head)
    shapes.append(fenn.line([
        [_r(hx - brim_half * 1.05), _r(brim_y + brim_r * 0.85)],
        [_r(hx + brim_half * 1.05), _r(brim_y + brim_r * 0.85)],
    ], color=BLACK, width=thin))
    # Thin black line where cone meets brim (drawn ON TOP so cone & brim separate cleanly)
    shapes.append(fenn.line([
        [_r(hx - cone_w), _r(brim_y - brim_r * 0.75)],
        [_r(hx + cone_w), _r(brim_y - brim_r * 0.75)],
    ], color=BLACK, width=thin))

    # 3. Round white pom-pom at tip with thin black outline
    shapes.append(fenn.circle(_r(tip_x), _r(tip_y), _r(1.45 * s * (0.75 + 0.25 * cap_scale)), fill=WHITE, stroke=BLACK, width=thin))


def add_gaming_headset(shapes, hx, hy, hr, s, arc_span=(-58, 42)):
    """Small white gaming headset: band between ears, one ear cup, and mic boom."""
    thin = _thin(s)
    band_w = max(1.4, 1.75 * s)
    outer_w = _r(band_w + thin * 1.8)
    inner_w = _r(band_w)

    # Headband arc over crown between ears, angled down slightly toward left ear cup
    arc_cy = hy + hr * 0.04
    arc_r = hr * 1.01
    a0, a1 = arc_span
    shapes.append(fenn.arc(_r(hx), _r(arc_cy), _r(arc_r), a0, a1, color=BLACK, width=outer_w))
    shapes.append(fenn.arc(_r(hx), _r(arc_cy), _r(arc_r), a0, a1, color=WHITE, width=inner_w))

    # Connect band down smoothly on left cheek to ear cup
    cup_x = hx - hr * 0.94
    cup_y = hy + hr * 0.08
    band_l_x = hx - arc_r * math.sin(math.radians(abs(a0)))
    band_l_y = arc_cy - arc_r * math.cos(math.radians(abs(a0)))
    shapes.append(fenn.line([[_r(band_l_x), _r(band_l_y)], [_r(cup_x), _r(cup_y)]], color=BLACK, width=outer_w))
    shapes.append(fenn.line([[_r(band_l_x), _r(band_l_y)], [_r(cup_x), _r(cup_y)]], color=WHITE, width=inner_w))

    # Mic boom curving from ear cup forward toward mouth
    mic_mid_x = cup_x + 1.9 * s
    mic_mid_y = cup_y + 2.8 * s
    mic_tip_x = hx - hr * 0.28
    mic_tip_y = hy + hr * 0.48
    boom_w = max(0.85, 0.95 * s)
    shapes.append(fenn.line(
        [[_r(cup_x), _r(cup_y + 0.6 * s)], [_r(mic_mid_x), _r(mic_mid_y)], [_r(mic_tip_x), _r(mic_tip_y)]],
        color=BLACK, width=_r(boom_w + thin * 1.4),
    ))
    shapes.append(fenn.line(
        [[_r(cup_x), _r(cup_y + 0.6 * s)], [_r(mic_mid_x), _r(mic_mid_y)], [_r(mic_tip_x), _r(mic_tip_y)]],
        color=WHITE, width=_r(boom_w),
    ))
    shapes.append(fenn.circle(_r(mic_tip_x), _r(mic_tip_y), _r(1.05 * s), fill=WHITE, stroke=BLACK, width=thin))

    # Single ear cup (pure white oval/circle with thin black outline & vertical detail line)
    cup_r = 2.25 * s
    shapes.append(fenn.circle(_r(cup_x), _r(cup_y - 0.35 * s), _r(cup_r * 0.88), fill=WHITE, stroke=BLACK, width=thin))
    shapes.append(fenn.circle(_r(cup_x), _r(cup_y + 0.35 * s), _r(cup_r * 0.88), fill=WHITE, stroke=BLACK, width=thin))
    shapes.append(fenn.circle(_r(cup_x), _r(cup_y), _r(cup_r * 0.86), fill=WHITE))
    shapes.append(fenn.line([[_r(cup_x - 0.4 * s), _r(cup_y - 0.85 * s)], [_r(cup_x - 0.4 * s), _r(cup_y + 0.85 * s)]], color=BLACK, width=thin))


def add_focus_beanie(shapes, hx, hy, hr, s, brim_mult=0.76, cap_scale=1.0):
    """Simple small beanie sitting cleanly between the ears for focus state."""
    thin = _thin(s)
    brim_y = hy - hr * brim_mult
    dome_r = hr * 0.42 * cap_scale
    shapes.append(fenn.circle(_r(hx), _r(brim_y - dome_r * 0.15), _r(dome_r), fill=WHITE, stroke=BLACK, width=thin))
    brim_w = dome_r * 2.05
    shapes.append(fenn.line([
        [_r(hx - brim_w * 0.5), _r(brim_y + 0.35 * s)],
        [_r(hx + brim_w * 0.5), _r(brim_y + 0.35 * s)],
    ], color=BLACK, width=_r(max(1.0, 1.3 * s))))
    shapes.append(fenn.line([
        [_r(hx - brim_w * 0.48), _r(brim_y - 0.65 * s)],
        [_r(hx + brim_w * 0.48), _r(brim_y - 0.65 * s)],
    ], color=WHITE, width=_r(max(1.0, 1.3 * s))))


def add_face_cutouts(shapes, hx, hy, hr, s, pose):
    """Draws pure #000000 facial features (hidden smoothly when sulking facing away)."""
    if pose.get("facing_away", 0.0) >= 0.5:
        return

    cur_x = pose["cursor_x"] * 1.1 * s
    eye_y = hy - hr * 0.02
    sep = hr * 0.44
    eye_open = pose["eye_open"]
    st = pose["state"]
    beh = pose.get("behavior")
    beh_prog = pose.get("beh_prog", 0.0)
    happy_b = pose.get("happy_blend", 0.0)

    # Eyes
    if st in ("love", "wake", "battery_full", "net_reconnect") or beh == "reunion_joy":
        for side in (-1, 1):
            ex = hx + side * sep + cur_x * 0.35
            shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.6 * s), _r(1.65 * s), -65, 65, color=BLACK, width=_r(max(1.1, 1.35 * s))))
    elif pose.get("purr_intensity", 0.0) > 0.45 or st == "charging":
        for side in (-1, 1):
            ex = hx + side * sep + cur_x * 0.25
            shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.35 * s), _r(1.65 * s), -58, 58, color=BLACK, width=_r(max(1.0, 1.3 * s))))
    elif beh == "tail_chase" and beh_prog >= 0.72:
        # Dizzy squint eyes after spinning
        for side in (-1, 1):
            ex = hx + side * sep
            shapes.append(fenn.arc(_r(ex), _r(eye_y), _r(1.5 * s), 0, 270, color=BLACK, width=_r(max(1.0, 1.25 * s))))
    elif st == "meeting":
        if eye_open <= 0.26:
            for side in (-1, 1):
                ex = hx + side * sep
                shapes.append(fenn.line([[_r(ex - 1.5 * s), _r(eye_y)], [_r(ex + 1.5 * s), _r(eye_y)]], color=BLACK, width=_r(max(1.0, 1.2 * s))))
        else:
            # Calm half-closed eyes for meeting mode
            er = 1.0 * s
            for side in (-1, 1):
                ex = hx + side * sep
                shapes.append(fenn.circle(_r(ex), _r(eye_y + 0.22 * s), _r(max(0.55, er)), fill=BLACK))
                shapes.append(fenn.circle(_r(ex), _r(eye_y - 0.52 * s), _r(er * 1.15), fill=WHITE))
                shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.1 * s), _r(1.55 * s), -60, 60, color=BLACK, width=_r(max(0.95, 1.15 * s))))
    elif (st == "idle" and happy_b > 0.55) or beh in ("groom", "reunion_nudge"):
        # Happy / purring half-closed eyes
        for side in (-1, 1):
            ex = hx + side * sep + cur_x * 0.3
            shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.35 * s), _r(1.6 * s), -55, 55, color=BLACK, width=_r(max(1.0, 1.25 * s))))
    elif eye_open <= 0.26:
        for side in (-1, 1):
            ex = hx + side * sep + cur_x * 0.5
            if st in ("sleep", "tired", "night"):
                shapes.append(fenn.arc(_r(ex), _r(eye_y - 0.5 * s), _r(1.65 * s), 120, 240, color=BLACK, width=_r(max(1.0, 1.25 * s))))
            else:
                shapes.append(fenn.line([
                    [_r(ex - 1.5 * s), _r(eye_y)],
                    [_r(ex + 1.5 * s), _r(eye_y)],
                ], color=BLACK, width=_r(max(1.0, 1.25 * s))))
    else:
        # Small vertical oval eyes constructed from two tight overlapping circles
        er = 1.05 * s * min(1.0, eye_open)
        ov = 0.35 * s * min(1.0, eye_open)
        for side in (-1, 1):
            ex = hx + side * sep + cur_x
            shapes.append(fenn.circle(_r(ex), _r(eye_y - ov), _r(max(0.6, er)), fill=BLACK))
            shapes.append(fenn.circle(_r(ex), _r(eye_y + ov), _r(max(0.6, er)), fill=BLACK))
            if eye_open < 0.72:
                lid_y = eye_y - er * (0.55 + (0.72 - eye_open) * 0.8)
                shapes.append(fenn.circle(_r(ex), _r(lid_y), _r(er * 1.2), fill=WHITE))

    # Tiny triangle nose
    nx = hx + cur_x * 0.75
    ny = eye_y + 2.0 * s
    shapes.append(fenn.polygon([
        [_r(nx - 0.9 * s), _r(ny - 0.45 * s)],
        [_r(nx + 0.9 * s), _r(ny - 0.45 * s)],
        [_r(nx), _r(ny + 0.65 * s)],
    ], fill=BLACK))

    # Small "w"-shaped mouth (or open mouth when panting/eating/yawning)
    mw = max(0.85, 1.0 * s)
    if (st == "hot" or pose.get("play_tired")) and pose["pant"] > 0.25:
        shapes.append(fenn.circle(_r(nx), _r(ny + 1.7 * s), _r(1.15 * s * (0.65 + 0.35 * pose["pant"])), fill=BLACK))
    elif st == "eat":
        eat_p = pose.get("eat_prog", 0.0)
        if pose.get("eat_kind") == "full":
            shapes.append(fenn.arc(_r(nx), _r(ny + 2.4 * s), _r(1.4 * s), -55, 55, color=BLACK, width=_r(mw)))
        elif 0.38 <= eat_p < 0.82:
            # Chewing "nom nom" jaw movement
            shapes.append(fenn.circle(_r(nx), _r(ny + 1.6 * s), _r(1.25 * s * (0.35 + 0.65 * pose["chomp"])), fill=BLACK))
        elif eat_p >= 0.82:
            # Licks lips at the end
            lick_x = nx + math.sin(pose["phase"] * 10.0) * 0.9 * s
            shapes.append(fenn.arc(_r(nx - 1.0 * s), _r(ny + 0.65 * s), _r(1.1 * s), 105, 240, color=BLACK, width=_r(mw)))
            shapes.append(fenn.arc(_r(nx + 1.0 * s), _r(ny + 0.65 * s), _r(1.1 * s), 120, 255, color=BLACK, width=_r(mw)))
            shapes.append(fenn.circle(_r(lick_x), _r(ny + 1.45 * s), _r(0.65 * s), fill=BLACK))
        else:
            shapes.append(fenn.arc(_r(nx - 1.0 * s), _r(ny + 0.65 * s), _r(1.1 * s), 105, 240, color=BLACK, width=_r(mw)))
            shapes.append(fenn.arc(_r(nx + 1.0 * s), _r(ny + 0.65 * s), _r(1.1 * s), 120, 255, color=BLACK, width=_r(mw)))
    elif st == "night" and pose["yawn"] > 0.45:
        shapes.append(fenn.circle(_r(nx), _r(ny + 1.7 * s), _r(1.2 * s * pose["yawn"]), fill=BLACK))
    elif st in ("tired", "sad"):
        shapes.append(fenn.arc(_r(nx), _r(ny + 2.4 * s), _r(1.4 * s), -55, 55, color=BLACK, width=_r(mw)))
    elif st != "sleep":
        shapes.append(fenn.arc(_r(nx - 1.0 * s), _r(ny + 0.65 * s), _r(1.1 * s), 105, 240, color=BLACK, width=_r(mw)))
        shapes.append(fenn.arc(_r(nx + 1.0 * s), _r(ny + 0.65 * s), _r(1.1 * s), 120, 255, color=BLACK, width=_r(mw)))

    # Whiskers: three thin black lines per side on the cheeks
    wh_w = _r(max(0.65, 0.72 * s))
    for side in (-1, 1):
        wx0 = hx + side * hr * 0.62
        wx1 = hx + side * hr * 1.18
        for idx, dy in enumerate((-0.7, 0.3, 1.3)):
            wy0 = ny + dy * 0.6 * s
            wy1 = ny + (dy * 1.25 - 0.15) * s
            shapes.append(fenn.line([[_r(wx0), _r(wy0)], [_r(wx1), _r(wy1)]], color=BLACK, width=wh_w))
