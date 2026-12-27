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
    txt = (name or "Cat").strip()[:10]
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


def add_pear_body(shapes, bx, by, s, stage_scale, breath, curl):
    """Soft pear-shaped upright cat body: narrower shoulders, wider hips, solid white."""
    b_scale = stage_scale * (1.0 + 0.024 * breath)
    top_r = 5.2 * s * b_scale * (1.0 + 0.12 * curl)
    bot_r = 7.9 * s * b_scale * (1.0 + 0.08 * curl)

    top_y = by - 3.6 * s * (1.0 - 0.55 * curl)
    bot_y = by + 2.6 * s

    shapes.append(fenn.circle(_r(bx), _r(bot_y), _r(bot_r), fill=WHITE))
    shapes.append(fenn.circle(_r(bx), _r(top_y), _r(top_r), fill=WHITE))

    # Convex hull bridging narrow shoulders to wider hips cleanly
    shapes.append(fenn.polygon([
        [_r(bx - top_r * 0.94), _r(top_y)],
        [_r(bx + top_r * 0.94), _r(top_y)],
        [_r(bx + bot_r * 0.96), _r(bot_y)],
        [_r(bx - bot_r * 0.96), _r(bot_y)],
    ], fill=WHITE))


def add_paws(shapes, bx, bottom_y, s, curl, pose=None, hx=0.0, hy=0.0):
    """Tucked front paws + small rounded back paws at the bottom with thin separation."""
    # Back paws: small rounded ovals at the bottom outer edges
    for side in (-1, 1):
        bpx = bx + side * 4.9 * s
        bpy = bottom_y - 0.8 * s
        shapes.append(fenn.circle(_r(bpx - side * 0.4 * s), _r(bpy), _r(1.9 * s), fill=WHITE))
        shapes.append(fenn.circle(_r(bpx + side * 0.5 * s), _r(bpy), _r(1.7 * s), fill=WHITE))

    if curl > 0.78:
        return

    # Front paws: soft white paws tucked upright in front, delicate thin separation lines
    paw_scale = 1.0 - curl * 0.45
    pw = 1.65 * s * paw_scale
    top_y = bottom_y - 3.9 * s * paw_scale
    paw_y = bottom_y - 0.3 * s
    sep_w = _r(max(0.6, 0.68 * s))
    for side in (-1, 1):
        fx = bx + side * 2.0 * s
        shapes.append(fenn.circle(_r(fx), _r(paw_y), _r(pw), fill=WHITE))
        shapes.append(fenn.line([
            [_r(fx + side * pw * 0.92), _r(top_y)],
            [_r(fx + side * pw * 0.92), _r(paw_y + pw * 0.3)],
        ], color=BLACK, width=sep_w))

    shapes.append(fenn.line([
        [_r(bx), _r(top_y + 0.4 * s)],
        [_r(bx), _r(paw_y + pw * 0.85)],
    ], color=BLACK, width=sep_w))


def add_head_and_ears(shapes, hx, hy, hr, s, ear_droop, ear_twitch, twitch_side):
    """Slightly wide round head with two pointed triangular ears (gently rounded tips)."""
    # Slightly wider-than-tall round cat head built from 2 slightly offset circles + central bridge
    dx = hr * 0.14
    shapes.append(fenn.circle(_r(hx - dx), _r(hy), _r(hr * 0.96), fill=WHITE))
    shapes.append(fenn.circle(_r(hx + dx), _r(hy), _r(hr * 0.96), fill=WHITE))
    shapes.append(fenn.circle(_r(hx), _r(hy), _r(hr * 0.98), fill=WHITE))

    # Two clearly pointed triangular ears with subtle rounded tip (NO knobs or bobbles)
    for side in (-1, 1):
        tw = ear_twitch * 1.0 * s if side == twitch_side else 0.0
        droop_x = side * ear_droop * 1.6 * s
        droop_y = ear_droop * 2.0 * s + tw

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


def add_santa_cap(shapes, hx, hy, hr, s, settle, breath):
    """White santa cap for sleep ONLY: fluffy brim, drooping cone, pom-pom, thin black lines."""
    if settle <= 0.02:
        return

    thin = _thin(s)
    # Smooth ease-in settle slides down gently by ~3*s on entry, plus gentle breathing sway
    drop_off = (1.0 - settle) * 3.0 * s
    sway = breath * 0.55 * s

    brim_y = hy - hr * 0.74 - drop_off
    cone_w = hr * 0.44
    brim_half = cone_w * 1.18
    brim_r = 1.45 * s

    # 1. Soft white cone drooping to the right side between the ears (sways slightly)
    tip_x = hx + hr * 0.96 + sway
    tip_y = brim_y - 5.4 * s + sway * 0.35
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
    shapes.append(fenn.circle(_r(tip_x), _r(tip_y), _r(1.45 * s), fill=WHITE, stroke=BLACK, width=thin))


def add_speech_bubble(shapes, bx, by, label_txt, s, alpha=1.0):
    """Small white speech bubble with thin black outline."""
    if alpha <= 0.03:
        return
    w_col = _white_alpha(alpha)
    b_col = _black_alpha(alpha)
    thin = _thin(s)
    bw = max(8.2, len(label_txt) * 2.5 + 3.0) * s
    bh = 5.8 * s
    f_sz = max(7, int(round((6.6 if len(label_txt) > 2 else 7.5) * s)))
    shapes.append(fenn.rect(_r(bx - bw * 0.5), _r(by - bh * 0.5), _r(bw), _r(bh), radius=_r(2.2 * s), fill=w_col, stroke=b_col, width=thin))
    shapes.append(fenn.label(_r(bx), _r(by), label_txt, size=f_sz, color=b_col, anchor="center", bold=True))
    return bw


def add_fish_treat(shapes, fx, fy, s):
    """Small pure-white fish treat with thin black outline & cut-out eye."""
    thin = _thin(s)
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
    shapes.append(fenn.circle(_r(fx - 0.8 * s), _r(fy), _r(1.8 * s), fill=WHITE, stroke=BLACK, width=thin))
    shapes.append(fenn.circle(_r(fx + 0.8 * s), _r(fy), _r(1.65 * s), fill=WHITE, stroke=BLACK, width=thin))
    shapes.append(fenn.circle(_r(fx), _r(fy), _r(1.7 * s), fill=WHITE))
    shapes.append(fenn.circle(_r(fx - 1.3 * s), _r(fy - 0.35 * s), _r(max(0.45, 0.55 * s)), fill=BLACK))


def add_purr_lines(shapes, hx, hy, hr, s, phase, purr_intensity):
    """Soft symmetrical thin white vibration lines beside head/shoulders while purring."""
    if purr_intensity <= 0.05:
        return
    col = _white_alpha(purr_intensity * (0.75 + 0.25 * math.sin(phase * 18.0)))
    lw = _r(max(0.65, 0.75 * s))
    vib = math.sin(phase * 28.0) * 0.35 * s * purr_intensity
    for side in (-1, 1):
        shapes.append(fenn.arc(
            _r(hx + side * (hr + 1.6 * s) + vib), _r(hy + 1.2 * s),
            _r(4.2 * s),
            45 if side == 1 else 235,
            135 if side == 1 else 315,
            color=col, width=lw,
        ))


def add_charging_plug(shapes, bx, bottom_y, s):
    """Tiny pure-white power plug with thin black outline and cord."""
    thin = _thin(s)
    px = bx - 5.2 * s
    py = bottom_y - 3.6 * s
    shapes.append(fenn.line([
        [_r(px), _r(py + 1.8 * s)],
        [_r(px - 2.4 * s), _r(py + 3.6 * s)],
        [_r(px - 4.8 * s), _r(bottom_y)],
    ], color=WHITE, width=_r(max(0.8, 0.9 * s))))
    shapes.append(fenn.line([[_r(px - 0.8 * s), _r(py - 1.8 * s)], [_r(px - 0.8 * s), _r(py - 3.2 * s)]], color=WHITE, width=thin))
    shapes.append(fenn.line([[_r(px + 0.8 * s), _r(py - 1.8 * s)], [_r(px + 0.8 * s), _r(py - 3.2 * s)]], color=WHITE, width=thin))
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


def add_reading_glasses(shapes, hx, hy, hr, s, cur_x=0.0):
    """Tiny crisp reading glasses for VS Code / Terminal / Coding focus."""
    thin = _thin(s)
    eye_y = hy - hr * 0.02
    sep = hr * 0.44
    r = 1.95 * s
    for side in (-1, 1):
        ex = hx + side * sep + cur_x * 0.6
        shapes.append(fenn.circle(_r(ex), _r(eye_y), _r(r), stroke=BLACK, width=thin))
    # Bridge connecting the two lenses
    shapes.append(fenn.line([
        [_r(hx - sep + r + cur_x * 0.6), _r(eye_y - 0.15 * s)],
        [_r(hx + sep - r + cur_x * 0.6), _r(eye_y - 0.15 * s)],
    ], color=BLACK, width=thin))


def add_gaming_headset(shapes, hx, hy, hr, s):
    """Sleek gaming headset (band + ear cup + mic boom) for Games."""
    thin = _thin(s)
    # Headband arc just above the head
    shapes.append(fenn.arc(_r(hx), _r(hy), _r(hr * 1.04), -48, 48, color=BLACK, width=_r(max(1.3, 1.7 * s))))
    shapes.append(fenn.arc(_r(hx), _r(hy), _r(hr * 1.04), -46, 46, color=WHITE, width=_r(max(0.8, 1.05 * s))))
    # Single side ear cup + mic boom on right side
    cup_x = hx + hr * 1.02
    cup_y = hy + 0.2 * s
    shapes.append(fenn.circle(_r(cup_x), _r(cup_y), _r(2.05 * s), fill=WHITE, stroke=BLACK, width=thin))
    shapes.append(fenn.line([
        [_r(cup_x), _r(cup_y + 1.5 * s)],
        [_r(cup_x - 1.2 * s), _r(cup_y + 3.2 * s)],
        [_r(hx + hr * 0.35), _r(cup_y + 3.4 * s)],
    ], color=BLACK, width=_r(max(0.9, 1.1 * s))))


def add_popcorn_bucket(shapes, bx, bottom_y, s, phase):
    """Tiny striped popcorn bucket with fluffy popcorn puffs for watching videos."""
    thin = _thin(s)
    px = bx + 8.8 * s
    py = bottom_y - 2.6 * s
    bw_top = 2.6 * s
    bw_bot = 1.9 * s
    bh = 4.2 * s
    # Fluffy popcorn puffs on top
    bob = math.sin(phase * 6.0) * 0.25 * s
    for dx, dy, pr in ((-1.2, -0.4, 1.05), (0.0, -0.9, 1.15), (1.2, -0.35, 1.0)):
        shapes.append(fenn.circle(_r(px + dx * s), _r(py - bh * 0.5 + dy * s + bob), _r(pr * s), fill=WHITE, stroke=BLACK, width=thin))
    # Striped bucket trapezoid
    pts = [
        [_r(px - bw_top), _r(py - bh * 0.5)],
        [_r(px + bw_top), _r(py - bh * 0.5)],
        [_r(px + bw_bot), _r(py + bh * 0.5)],
        [_r(px - bw_bot), _r(py + bh * 0.5)],
    ]
    shapes.append(fenn.polygon(pts, fill=WHITE))
    shapes.append(fenn.line(pts, color=BLACK, width=thin, closed=True))
    # Two vertical stripes on bucket
    for sf in (-0.42, 0.42):
        shapes.append(fenn.line([
            [_r(px + sf * bw_top), _r(py - bh * 0.46)],
            [_r(px + sf * bw_bot), _r(py + bh * 0.46)],
        ], color=BLACK, width=_r(max(0.65, 0.75 * s))))


def add_hard_hat(shapes, hx, hy, hr, s):
    """Tiny safety hard hat for .zip / .exe snack drops."""
    thin = _thin(s)
    brim_y = hy - hr * 0.78
    cw = hr * 0.48
    shapes.append(fenn.circle(_r(hx), _r(brim_y - 0.6 * s), _r(cw), fill=WHITE, stroke=BLACK, width=thin))
    shapes.append(fenn.line([[_r(hx), _r(brim_y - cw - 0.5 * s)], [_r(hx), _r(brim_y - 0.6 * s)]], color=BLACK, width=thin))
    bw = hr * 1.18
    shapes.append(fenn.line([[_r(hx - bw * 0.5), _r(brim_y)], [_r(hx + bw * 0.5), _r(brim_y)]], color=BLACK, width=_r(max(1.2, 1.55 * s))))
    shapes.append(fenn.line([[_r(hx - bw * 0.46), _r(brim_y)], [_r(hx + bw * 0.46), _r(brim_y)]], color=WHITE, width=_r(max(0.7, 0.9 * s))))


def add_tab_stack(shapes, hx, hy, hr, s, phase):
    """Stack of 3 browser tabs squishing the pet during High-RAM panic."""
    thin = _thin(s)
    wob = math.sin(phase * 11.0) * 0.4 * s
    base_y = hy - hr * 0.95
    for idx in range(3):
        ty = base_y - idx * 2.1 * s
        tx = hx - 5.2 * s + wob * (0.4 + idx * 0.3)
        shapes.append(fenn.rect(_r(tx), _r(ty), _r(10.4 * s), _r(2.0 * s), radius=_r(0.6 * s), fill=WHITE, stroke=BLACK, width=thin))
        shapes.append(fenn.line([[_r(tx + 8.2 * s), _r(ty + 0.6 * s)], [_r(tx + 9.4 * s), _r(ty + 1.4 * s)]], color=BLACK, width=_r(max(0.6, 0.7 * s))))


def add_stop_sign(shapes, bx, bottom_y, s):
    """Tiny octagonal STOP sign held up in Bossy break-reminder mode."""
    thin = _thin(s)
    sx = bx - 9.2 * s
    sy = bottom_y - 7.8 * s
    shapes.append(fenn.line([[_r(sx), _r(sy + 2.8 * s)], [_r(sx), _r(bottom_y)]], color=WHITE, width=_r(max(0.9, 1.1 * s))))
    shapes.append(fenn.circle(_r(sx), _r(sy), _r(4.1 * s), fill=WHITE, stroke=BLACK, width=thin))
    shapes.append(fenn.label(_r(sx), _r(sy), "STOP", size=max(6, int(round(4.0 * s))), color=BLACK, anchor="center", bold=True))


def add_mug_knock(shapes, bx, bottom_y, s, prog):
    """Tiny mug at tile edge that tips over and falls off."""
    thin = _thin(s)
    if prog < 0.45:
        mx = bx + 11.4 * s
        my = bottom_y - 2.0 * s
        shapes.append(fenn.arc(_r(mx + 1.6 * s), _r(my), _r(1.0 * s), 15, 165, color=WHITE, width=_r(max(0.8, 0.9 * s))))
        shapes.append(fenn.rect(_r(mx - 1.6 * s), _r(my - 1.8 * s), _r(3.2 * s), _r(3.6 * s), radius=_r(0.5 * s), fill=WHITE, stroke=BLACK, width=thin))
    else:
        fall = (prog - 0.45) / 0.55
        mx = bx + (11.4 + fall * 4.5) * s
        my = bottom_y - 2.0 * s + (fall * fall) * 12.0 * s
        alpha = max(0.0, 1.0 - fall)
        if alpha > 0.05:
            shapes.append(fenn.rect(_r(mx - 1.6 * s), _r(my - 1.8 * s), _r(3.2 * s), _r(3.6 * s), radius=_r(0.5 * s), fill=_white_alpha(alpha), stroke=_black_alpha(alpha), width=thin))


def add_dramatic_sparkle(shapes, cx, cy, s, phase, alpha=1.0):
    """Single dramatic 4-point sparkle for Pet Rock's Exist ability."""
    if alpha <= 0.04:
        return
    col = _white_alpha(alpha)
    pulse = 1.0 + 0.22 * math.sin(phase * 10.0)
    r_out = 3.2 * s * pulse
    r_in = 0.75 * s * pulse
    for ang in (0.0, math.pi * 0.5):
        c, sn = math.cos(ang), math.sin(ang)
        c2, sn2 = math.cos(ang + math.pi * 0.5), math.sin(ang + math.pi * 0.5)
        shapes.append(fenn.polygon([
            [_r(cx + c * r_out), _r(cy + sn * r_out)],
            [_r(cx + c2 * r_in), _r(cy + sn2 * r_in)],
            [_r(cx - c * r_out), _r(cy - sn * r_out)],
            [_r(cx - c2 * r_in), _r(cy - sn2 * r_in)],
        ], fill=col))


def add_groom_paw(shapes, hx, hy, hr, s, phase, species="cat"):
    """Smooth grooming paw/flipper arching gently near the cheek."""
    if species == "rock":
        add_dramatic_sparkle(shapes, hx + hr * 0.95, hy - hr * 0.6, s * 0.75, phase, alpha=0.95)
        return
    thin = _thin(s)
    lick = math.sin(phase * 11.0) * 0.65 * s
    px = hx + hr * 0.56
    py = hy + 1.2 * s + lick
    shapes.append(fenn.circle(_r(px), _r(py), _r(1.55 * s), fill=WHITE, stroke=BLACK, width=thin))


def add_firefly(shapes, fx, fy, s, phase):
    """Tiny pure-white fluttering butterfly / firefly with flapping wing arcs."""
    thin = _thin(s)
    flap = 0.6 + 0.4 * abs(math.sin(phase * 18.0))
    for side in (-1, 1):
        wx = fx + side * 1.4 * s * flap
        shapes.append(fenn.circle(_r(wx), _r(fy - 0.5 * s), _r(1.15 * s * flap), fill=WHITE, stroke=BLACK, width=_r(max(0.5, 0.55 * s))))
    shapes.append(fenn.circle(_r(fx), _r(fy), _r(0.75 * s), fill=WHITE, stroke=BLACK, width=thin))


def add_yarn_ball(shapes, w, h, s, play):
    """Tiny pure-white yarn ball with thin black rotating strand lines & squash bounce."""
    if not play:
        return
    bx = play["bx"] * w
    by = play["by"] * h
    sq = play.get("squash", 0.0)
    spin_deg = math.degrees(play.get("spin", 0.0)) % 360.0
    r = 2.35 * s
    thin = _r(max(0.55, 0.65 * s))

    if sq > 0.04:
        dx = r * sq * 0.55
        r_sq = r * (1.0 - sq * 0.22)
        shapes.append(fenn.circle(_r(bx - dx), _r(by), _r(r_sq), fill=WHITE, stroke=BLACK, width=thin))
        shapes.append(fenn.circle(_r(bx + dx), _r(by), _r(r_sq), fill=WHITE, stroke=BLACK, width=thin))
        shapes.append(fenn.circle(_r(bx), _r(by), _r(r_sq), fill=WHITE))
    else:
        shapes.append(fenn.circle(_r(bx), _r(by), _r(r), fill=WHITE, stroke=BLACK, width=thin))

    # Thin curved yarn strand lines rotating with spin
    a1 = -40 + spin_deg
    a2 = 140 + spin_deg
    shapes.append(fenn.arc(_r(bx - 0.35 * s), _r(by + 0.2 * s), _r(r * 0.64), a1, a1 + 150, color=BLACK, width=thin))
    shapes.append(fenn.arc(_r(bx + 0.35 * s), _r(by - 0.2 * s), _r(r * 0.60), a2, a2 + 150, color=BLACK, width=thin))


def add_face_cutouts(shapes, hx, hy, hr, s, pose):
    """Draws pure #000000 facial features: small oval eyes, triangle nose, w-mouth, whiskers."""
    cur_x = pose["cursor_x"] * 1.1 * s
    eye_y = hy - hr * 0.02
    sep = hr * 0.44
    eye_open = pose["eye_open"]
    st = pose["state"]
    thin = _thin(s)

    # Eyes
    if st in ("love", "wake", "battery_full", "hydrate"):
        for side in (-1, 1):
            ex = hx + side * sep + cur_x * 0.35
            shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.6 * s), _r(1.65 * s), -65, 65, color=BLACK, width=_r(max(1.1, 1.35 * s))))
    elif pose.get("purr_intensity", 0.0) > 0.45 or st == "charging":
        for side in (-1, 1):
            ex = hx + side * sep + cur_x * 0.25
            shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.35 * s), _r(1.65 * s), -58, 58, color=BLACK, width=_r(max(1.0, 1.3 * s))))
    elif st == "meeting":
        if eye_open <= 0.26:
            for side in (-1, 1):
                ex = hx + side * sep
                shapes.append(fenn.line([[_r(ex - 1.5 * s), _r(eye_y)], [_r(ex + 1.5 * s), _r(eye_y)]], color=BLACK, width=_r(max(1.0, 1.25 * s))))
        else:
            er = 1.0 * s
            for side in (-1, 1):
                ex = hx + side * sep
                shapes.append(fenn.circle(_r(ex), _r(eye_y + 0.22 * s), _r(max(0.55, er)), fill=BLACK))
                shapes.append(fenn.circle(_r(ex), _r(eye_y - 0.52 * s), _r(er * 1.15), fill=WHITE))
                shapes.append(fenn.arc(_r(ex), _r(eye_y + 0.1 * s), _r(1.55 * s), -60, 60, color=BLACK, width=_r(max(0.95, 1.15 * s))))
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
    elif st in ("eat", "watching") and pose.get("eat_prog", 0.5) < 0.82:
        shapes.append(fenn.circle(_r(nx), _r(ny + 1.6 * s), _r(1.25 * s * (0.35 + 0.65 * pose["chomp"])), fill=BLACK))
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
