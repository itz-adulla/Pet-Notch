"""1-bit black-and-white 32x32 pixel-art cat renderer for Fenn Canvas.

Strictly uses only #000000 (pure black) and #FFFFFF (pure white) with integer
nearest-neighbor pixel scaling and automatic 1px black perimeter outline.
"""

import fenn

BLACK = "#000000"
WHITE = "#FFFFFF"

# 1-bit 5x5 / 6x6 pixel mood icons ('.' transparent, '#' white, 'B' black)
MOOD_ICONS = {
    "Z": [
        "#####",
        "...#.",
        "..#..",
        ".#...",
        "#####",
    ],
    "heart": [
        ".#.#.",
        "#####",
        "#####",
        ".###.",
        "..#..",
    ],
    "!": [
        "..#..",
        "..#..",
        "..#..",
        ".....",
        "..#..",
    ],
    "?": [
        ".###.",
        "#...#",
        "..##.",
        ".....",
        "..#..",
    ],
    "note": [
        "..###",
        "..#.#",
        "..#..",
        "###..",
        "###..",
    ],
    "sweat": [
        "..#..",
        ".###.",
        "#####",
        "#####",
        ".###.",
    ],
    "battery": [
        "#####.",
        "#...##",
        "#.#.##",
        "#...##",
        "######",
    ],
}


def _new_grid():
    """Creates a 32x32 grid: None=transparent, 'W'=white, 'K'=black."""
    return [[None for _ in range(32)] for _ in range(32)]


def _set_px(g, x, y, val):
    if 0 <= x < 32 and 0 <= y < 32:
        g[y][x] = val


def _fill_rect(g, x, y, w, h, val="W"):
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            _set_px(g, xx, yy, val)


def _fill_ellipse(g, cx, cy, rx, ry, val="W"):
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            dx = (x - cx) / max(0.5, rx)
            dy = (y - cy) / max(0.5, ry)
            if dx * dx + dy * dy <= 1.0:
                _set_px(g, x, y, val)


def _draw_triangle_ear(g, tip_x, tip_y, base_y, half_w, val="W"):
    height = max(1, base_y - tip_y)
    for dy in range(height + 1):
        span = int(round((dy / height) * half_w))
        for dx in range(-span, span + 1):
            _set_px(g, tip_x + dx, tip_y + dy, val)


def _add_black_outline(g):
    """Adds a crisp 1px black border around every white pixel on transparent cells."""
    out = [row[:] for row in g]
    for y in range(32):
        for x in range(32):
            if g[y][x] is not None:
                continue
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < 32 and 0 <= ny < 32 and g[ny][nx] == "W":
                    out[y][x] = "K"
                    break
    return out


def _build_sleep_grid(stage, frame):
    g = _new_grid()
    # Curled-up round sleeping cat silhouette
    ry = 5 if stage == "kitten" else 6
    rx = 8 if stage == "kitten" else 9
    cy = 23 + (frame % 2)  # gentle breathing
    _fill_ellipse(g, 16, cy, rx, ry, "W")
    # Small tucked ears
    _draw_triangle_ear(g, 10, cy - ry - 2, cy - ry + 1, 2, "W")
    _draw_triangle_ear(g, 16, cy - ry - 2, cy - ry + 1, 2, "W")
    # Closed eye arcs (black)
    _fill_rect(g, 10, cy - 1, 3, 1, "K")
    _fill_rect(g, 15, cy - 1, 3, 1, "K")
    # Tail curled around front
    _fill_rect(g, 13, cy + ry - 1, 8, 2, "W")
    _fill_rect(g, 12, cy + ry - 2, 7, 1, "K")
    return _add_black_outline(g)


def _build_cat_grid(stage, state, frame, glance):
    """Builds a 32x32 1-bit cat pixel grid for the given stage, state, and frame."""
    if state == "sleep":
        return _build_sleep_grid(stage, frame)

    g = _new_grid()

    # Stage geometry
    if stage == "kitten":
        head_cy, head_rx, head_ry = 14, 6, 5
        body_cy, body_rx, body_ry = 23, 5, 4
        ear_h, ear_w = 4, 2
    elif stage == "young":
        head_cy, head_rx, head_ry = 13, 6, 5
        body_cy, body_rx, body_ry = 22, 6, 5
        ear_h, ear_w = 5, 2
    else:  # adult
        head_cy, head_rx, head_ry = 12, 7, 5
        body_cy, body_rx, body_ry = 22, 6, 6
        ear_h, ear_w = 5, 3

    # Animation vertical/horizontal offsets
    bob = 0
    head_dx = 0
    if state == "idle":
        bob = 1 if (frame % 8) >= 4 else 0
    elif state == "wake":
        bob = -2 if (frame % 4) < 2 else 0
    elif state == "dance":
        bob = -1 if (frame % 4) < 2 else 1
        head_dx = -1 if (frame % 8) < 4 else 1
    elif state == "love":
        bob = -1 if (frame % 4) < 2 else 0
    elif state == "eat":
        bob = 1 if (frame % 4) < 2 else 0
    elif state in ("tired", "sad"):
        bob = 1

    hx = 15 + head_dx
    hy = head_cy + bob
    by = body_cy + (1 if state == "idle" and bob else 0)

    # Curled tail (swishes smoothly in 2-3 positions)
    tail_phase = frame % 6
    tail_lift = -1 if tail_phase in (1, 2) else (1 if tail_phase in (4, 5) else 0)
    if stage == "adult":
        # Plush adult curled tail
        _fill_rect(g, 21, by + 2, 4, 2, "W")
        _fill_rect(g, 24, by - 2 + tail_lift, 3, 5, "W")
        _fill_rect(g, 22, by - 4 + tail_lift, 4, 2, "W")
    else:
        _fill_rect(g, 20, by + 2, 4, 2, "W")
        _fill_rect(g, 23, by - 1 + tail_lift, 2, 4, "W")
        _fill_rect(g, 22, by - 2 + tail_lift, 2, 2, "W")

    # Round body + little paws
    _fill_ellipse(g, 15, by, body_rx, body_ry, "W")
    _fill_rect(g, 11, by + body_ry, 2, 2, "W")
    _fill_rect(g, 17, by + body_ry, 2, 2, "W")

    # Chest / collar detail for young/adult
    if stage == "adult":
        _fill_rect(g, 13, by - 3, 5, 1, "K")
        _set_px(g, 15, by - 2, "K")

    # Head + Ears
    _fill_ellipse(g, hx, hy, head_rx, head_ry, "W")
    ear_droop = 1 if state in ("tired", "sad") else 0
    _draw_triangle_ear(g, hx - 4, hy - head_ry - ear_h + 1 + ear_droop, hy - head_ry + 1, ear_w, "W")
    _draw_triangle_ear(g, hx + 4, hy - head_ry - ear_h + 1 + ear_droop, hy - head_ry + 1, ear_w, "W")
    # Inner ear black pixel
    _set_px(g, hx - 4, hy - head_ry - 1 + ear_droop, "K")
    _set_px(g, hx + 4, hy - head_ry - 1 + ear_droop, "K")

    # Nightcap for night state
    if state == "night":
        _fill_rect(g, hx - 5, hy - head_ry - 1, 11, 2, "W")
        _fill_rect(g, hx - 3, hy - head_ry - 4, 5, 3, "W")
        _fill_rect(g, hx - 5, hy - head_ry - 5, 2, 2, "W")
        _fill_rect(g, hx - 4, hy - head_ry, 9, 1, "K")

    # Headband for focus state
    if state == "focus":
        _fill_rect(g, hx - head_rx, hy - 3, head_rx * 2 + 1, 2, "K")
        _fill_rect(g, hx + head_rx + 1, hy - 3, 2, 1, "K")

    # Eyes (pure black on white face)
    eye_y = hy
    lx = hx - 3
    rx = hx + 3
    blink = state == "idle" and (frame % 24) >= 22

    if blink:
        _fill_rect(g, lx - 1, eye_y, 3, 1, "K")
        _fill_rect(g, rx - 1, eye_y, 3, 1, "K")
    elif state in ("love", "wake"):
        # Happy ^ ^ eyes
        _set_px(g, lx - 1, eye_y + 1, "K")
        _set_px(g, lx, eye_y, "K")
        _set_px(g, lx + 1, eye_y + 1, "K")
        _set_px(g, rx - 1, eye_y + 1, "K")
        _set_px(g, rx, eye_y, "K")
        _set_px(g, rx + 1, eye_y + 1, "K")
    elif state in ("tired", "night", "sad"):
        # Droopy half-lidded eyes
        _fill_rect(g, lx - 1, eye_y, 3, 1, "K")
        _set_px(g, lx, eye_y + 1, "K")
        _fill_rect(g, rx - 1, eye_y, 3, 1, "K")
        _set_px(g, rx, eye_y + 1, "K")
    else:
        # Big expressive 2x2 eyes with cursor glance shift
        gx = 1 if glance > 0 else (-1 if glance < 0 else 0)
        _fill_rect(g, lx - 1 + gx, eye_y - 1, 2, 2, "K")
        _fill_rect(g, rx - 1 + gx, eye_y - 1, 2, 2, "K")

    # Nose & mouth
    _set_px(g, hx, eye_y + 2, "K")
    if state in ("hot", "night", "eat") and (frame % 4 < 2 or state != "eat"):
        # Open mouth (pant / yawn / nom)
        _fill_rect(g, hx - 1, eye_y + 3, 3, 2, "K")
    elif state in ("tired", "sad"):
        _set_px(g, hx - 1, eye_y + 4, "K")
        _set_px(g, hx + 1, eye_y + 4, "K")
    else:
        _set_px(g, hx - 1, eye_y + 3, "K")
        _set_px(g, hx + 1, eye_y + 3, "K")

    # Whiskers on adult
    if stage == "adult":
        _set_px(g, hx - head_rx + 1, eye_y + 1, "K")
        _set_px(g, hx + head_rx - 1, eye_y + 1, "K")

    # Tiny pixel desk + laptop for focus state
    if state == "focus":
        _fill_rect(g, 9, 25, 13, 3, "W")
        _fill_rect(g, 10, 26, 11, 1, "K")
        _fill_rect(g, 13, 21, 5, 4, "W")
        _fill_rect(g, 14, 22, 3, 2, "K")

    # Crumbs for eat state
    if state == "eat":
        c_off = frame % 3
        _set_px(g, hx + 6, eye_y + 2 + c_off, "W")
        _set_px(g, hx - 6, eye_y + 1 + c_off, "W")

    return _add_black_outline(g)


def _emit_grid_rects(shapes, grid, ox, oy, px_size):
    """Row-merges grid pixels into horizontal rect runs (pure #000000 and #FFFFFF)."""
    for y in range(32):
        row = grid[y]
        x = 0
        while x < 32:
            val = row[x]
            if val is None:
                x += 1
                continue
            run_start = x
            while x < 32 and row[x] == val:
                x += 1
            col = WHITE if val == "W" else BLACK
            shapes.append(
                fenn.rect(
                    ox + run_start * px_size,
                    oy + y * px_size,
                    (x - run_start) * px_size,
                    px_size,
                    fill=col,
                )
            )


def _emit_pixel_icon(shapes, icon_name, ox, oy, px_size):
    """Draws a crisp 1-bit pixel icon inside a pure black/white speech pill."""
    pattern = MOOD_ICONS.get(icon_name)
    if not pattern:
        return
    ih = len(pattern)
    iw = len(pattern[0])
    pad = px_size
    bw = iw * px_size + pad * 2
    bh = ih * px_size + pad * 2
    shapes.append(fenn.rect(ox, oy, bw, bh, fill=BLACK, stroke=WHITE, width=1))
    for ry, line in enumerate(pattern):
        for rx, ch in enumerate(line):
            if ch == "#":
                shapes.append(
                    fenn.rect(
                        ox + pad + rx * px_size,
                        oy + pad + ry * px_size,
                        px_size,
                        px_size,
                        fill=WHITE,
                    )
                )


def _state_bubble_icon(state, sad_ignored=False):
    if state == "sleep":
        return "Z"
    if state == "love":
        return "heart"
    if state == "dance":
        return "note"
    if state == "hot":
        return "sweat"
    if state == "tired":
        return "battery"
    if state in ("wake", "eat"):
        return "!"
    if state == "night":
        return "Z"
    if sad_ignored or state == "sad":
        return "?"
    return None


def render_pet_canvas(width, height, stage, state, frame, glance=0, muted=False,
                      sad_ignored=False, canvas_id="pet_canvas", tooltip=None):
    """Renders the 32x32 1-bit cat scaled by integer nearest-neighbor into Fenn Canvas."""
    w = max(32, int(width or 104))
    h = max(32, int(height or 36))

    # Strict integer nearest-neighbor pixel scale
    px_size = max(1, min(w // 32, h // 32))
    sprite_px = 32 * px_size
    ox = (w - sprite_px) // 2
    oy = (h - sprite_px) // 2

    shapes = []
    grid = _build_cat_grid(stage, state, frame, glance)
    _emit_grid_rects(shapes, grid, ox, oy, px_size)

    if not muted:
        bubble = _state_bubble_icon(state, sad_ignored=sad_ignored)
        if bubble:
            icon_px = max(1, min(3, px_size))
            float_dy = -(frame % 3) * icon_px if state in ("sleep", "love", "dance") else 0
            bx = min(w - 9 * icon_px, ox + sprite_px - 2 * px_size)
            by = max(1, oy + 2 * px_size + float_dy)
            _emit_pixel_icon(shapes, bubble, bx, by, icon_px)

    return fenn.canvas(h, shapes, width=w, id=canvas_id, tooltip=tooltip)
