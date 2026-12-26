"""Species catalog, milestone unlocks, and smooth monochrome vector shapes."""

import math
import fenn
from pet.shapes import (
    BLACK,
    WHITE,
    _r,
    _thin,
    add_curled_tail,
    add_face_cutouts,
    add_head_and_ears,
    add_paws,
    add_pear_body,
)

SPECIES_ORDER = ("cat", "dog", "bunny", "penguin", "ghost", "rock")

# Milestone configuration (all checked locally against state.json fields)
SPECIES_CATALOG = {
    "cat": {
        "label": "Cat",
        "unlock_key": None,
        "unlock_target": 0,
        "unlock_text": "Starter pet",
        "default_name": "Cat",
        "ability_label": "Purr",
        "ability_icon": "cat",
    },
    "dog": {
        "label": "Dog",
        "unlock_key": "longest_streak",
        "unlock_target": 3,
        "unlock_text": "3-day streak",
        "default_name": "Dog",
        "ability_label": "Wag",
        "ability_icon": "sparkle",
    },
    "bunny": {
        "label": "Bunny",
        "unlock_key": "total_focus_minutes",
        "unlock_target": 120,
        "unlock_text": "2h focus time",
        "default_name": "Bunny",
        "ability_label": "Hop",
        "ability_icon": "sparkle",
    },
    "penguin": {
        "label": "Penguin",
        "unlock_key": "treats_fed",
        "unlock_target": 15,
        "unlock_text": "15 treats fed",
        "default_name": "Penguin",
        "ability_label": "Slide",
        "ability_icon": "drop",
    },
    "ghost": {
        "label": "Ghost",
        "unlock_key": "xp",
        "unlock_target": 300,
        "unlock_text": "300 XP",
        "default_name": "Ghost",
        "ability_label": "Spook",
        "ability_icon": "moon",
    },
    "rock": {
        "label": "Rock",
        "unlock_key": "total_pets",
        "unlock_target": 10,
        "unlock_text": "10 pets given",
        "default_name": "Rock",
        "ability_label": "Exist",
        "ability_icon": "sparkle",
    },
}


def _milestone_value(pet_data, key):
    """Computes combined milestone progress across all animal profiles."""
    profiles = pet_data.get("pet_profiles")
    if isinstance(profiles, dict) and profiles:
        cur_sp = pet_data.get("species", "cat")
        vals = [
            float(prof.get(key, 0) or 0)
            for sp_id, prof in profiles.items()
            if sp_id != cur_sp and isinstance(prof, dict)
        ]
        vals.append(float(pet_data.get(key, 0) or 0))
        return max(vals) if key == "longest_streak" else sum(vals)
    return float(pet_data.get(key, 0) or 0)


_STAGE_LABELS = {
    "cat": {"kitten": "Kitten", "young": "Young", "adult": "Adult"},
    "dog": {"kitten": "Puppy", "young": "Young", "adult": "Adult"},
    "bunny": {"kitten": "Kit", "young": "Young", "adult": "Adult"},
    "penguin": {"kitten": "Chick", "young": "Young", "adult": "Adult"},
    "ghost": {"kitten": "Wisp", "young": "Young", "adult": "Adult"},
    "rock": {"kitten": "Pebble", "young": "Stone", "adult": "Boulder"},
}


def stage_label(stage, species="cat"):
    """Human-readable species-aware growth stage label."""
    sp_map = _STAGE_LABELS.get(species, _STAGE_LABELS["cat"])
    return sp_map.get(stage, str(stage).title())


def check_species_unlocks(pet_data):
    """Unlocks any species whose milestone has been reached. Returns newly unlocked IDs."""
    unlocked = list(pet_data.get("unlocked_species") or ["cat"])
    if "cat" not in unlocked:
        unlocked.insert(0, "cat")

    newly_unlocked = []
    for sid in SPECIES_ORDER:
        if sid in unlocked:
            continue
        meta = SPECIES_CATALOG[sid]
        key = meta["unlock_key"]
        target = meta["unlock_target"]
        if key is None or _milestone_value(pet_data, key) >= target:
            unlocked.append(sid)
            newly_unlocked.append(sid)

    pet_data["unlocked_species"] = unlocked
    cur = pet_data.get("species", "cat")
    if cur not in unlocked:
        pet_data["species"] = "cat"
    return newly_unlocked


def species_progress_text(species_id, pet_data):
    """Returns concise milestone progress text for a locked species."""
    meta = SPECIES_CATALOG.get(species_id)
    if not meta or meta["unlock_key"] is None:
        return "Unlocked"
    key = meta["unlock_key"]
    target = meta["unlock_target"]
    cur = _milestone_value(pet_data, key)
    if key == "longest_streak":
        return f"Unlock: 3-day streak ({min(int(cur), target)}/{target}d)"
    if key == "total_focus_minutes":
        return f"Unlock: 2h focus ({min(int(cur), target)}/{target}m)"
    if key == "treats_fed":
        return f"Unlock: 15 treats ({min(int(cur), target)}/{target})"
    if key == "total_pets":
        return f"Unlock: 10 pets ({min(int(cur), target)}/{target})"
    return f"Unlock: {target} XP ({min(int(cur), target)}/{target})"


# Shared eye helper for Dog / Bunny / Penguin / Ghost ---------------------------

def _draw_eyes(shapes, hx, eye_y, sep, cur_x, s, pose, eye_r=1.05):
    """Draws expressive pure #000000 eyes matching all states."""
    eye_open = pose["eye_open"]
    st = pose["state"]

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
            er = eye_r * 0.95 * s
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
                shapes.append(fenn.line([[_r(ex - 1.5 * s), _r(eye_y)], [_r(ex + 1.5 * s), _r(eye_y)]], color=BLACK, width=_r(max(1.0, 1.25 * s))))
    else:
        er = eye_r * s * min(1.0, eye_open)
        ov = 0.30 * s * min(1.0, eye_open)
        for side in (-1, 1):
            ex = hx + side * sep + cur_x
            shapes.append(fenn.circle(_r(ex), _r(eye_y - ov), _r(max(0.6, er)), fill=BLACK))
            shapes.append(fenn.circle(_r(ex), _r(eye_y + ov), _r(max(0.6, er)), fill=BLACK))
            if eye_open < 0.72:
                lid_y = eye_y - er * (0.55 + (0.72 - eye_open) * 0.8)
                shapes.append(fenn.circle(_r(ex), _r(lid_y), _r(er * 1.2), fill=WHITE))


# -----------------------------------------------------------------------------
# 1. DOG: floppy ears, short snout, wagging tail, happy tongue
# -----------------------------------------------------------------------------

def draw_dog_body(shapes, bx, by, bottom_y, hx, hy, hr, s, body_mult, pose, compact=False):
    thin = _thin(s)
    curl = pose["curl"]
    if not compact:
        # Perky short tail that wags briskly
        tx0 = bx + 5.6 * s * body_mult
        ty0 = by + 3.8 * s
        wag_mult = 1.6 if pose["state"] in ("love", "dance", "wake") else 1.0
        for i in range(8):
            t = i / 7.0
            rad = (2.1 - 1.0 * t) * s
            wag = math.sin(pose["tail_phase"] * 1.45 * wag_mult - t * 1.3) * pose["tail_amp"] * (0.3 + 0.9 * t) * 2.4 * s
            px = tx0 + t * 5.8 * s * (1.0 - 0.2 * curl) + wag * 0.55
            py = ty0 - (t ** 1.2) * 5.4 * s + wag * 0.35
            shapes.append(fenn.circle(_r(px), _r(py), _r(rad), fill=WHITE))

        add_pear_body(shapes, bx, by, s, body_mult, pose["breath"], curl)
        add_paws(shapes, bx, bottom_y, s, curl, pose=pose, hx=hx, hy=hy)

    # Round dog head
    dx = hr * 0.12
    shapes.append(fenn.circle(_r(hx - dx), _r(hy), _r(hr * 0.95), fill=WHITE))
    shapes.append(fenn.circle(_r(hx + dx), _r(hy), _r(hr * 0.95), fill=WHITE))
    shapes.append(fenn.circle(_r(hx), _r(hy), _r(hr * 0.98), fill=WHITE))

    # Soft floppy ears hanging beside the cheeks (swing gently with movement)
    dance_flop = math.sin(pose["phase"] * 5.5) * (0.7 if pose["state"] == "dance" else 0.12) * s
    for side in (-1, 1):
        tw = pose["ear_twitch"] * 1.1 * s if side == pose["ear_twitch_side"] else 0.0
        ex_top = hx + side * hr * 0.88
        ey_top = hy - hr * 0.25 - tw * 0.4
        ex_bot = hx + side * hr * (1.08 + pose["ear_droop"] * 0.15) + side * abs(dance_flop) * 0.4
        ey_bot = hy + hr * (0.68 + pose["ear_droop"] * 0.2) + dance_flop
        shapes.append(fenn.line([
            [_r(ex_top), _r(ey_top)],
            [_r(ex_bot), _r(ey_bot)],
        ], color=BLACK, width=_r(3.6 * s + thin * 1.5)))
        shapes.append(fenn.line([
            [_r(ex_top), _r(ey_top)],
            [_r(ex_bot), _r(ey_bot)],
        ], color=WHITE, width=_r(3.6 * s)))

    # Face cut-outs: eyes, snout outline, rounded dog nose, happy mouth / tongue
    cur_x = pose["cursor_x"] * 1.0 * s
    eye_y = hy - hr * 0.08
    sep = hr * 0.42
    _draw_eyes(shapes, hx, eye_y, sep, cur_x, s, pose, eye_r=1.05)

    nx = hx + cur_x * 0.78
    ny = eye_y + 2.1 * s
    # Rounded dog nose
    shapes.append(fenn.circle(_r(nx - 0.45 * s), _r(ny - 0.15 * s), _r(0.95 * s), fill=BLACK))
    shapes.append(fenn.circle(_r(nx + 0.45 * s), _r(ny - 0.15 * s), _r(0.95 * s), fill=BLACK))
    shapes.append(fenn.circle(_r(nx), _r(ny + 0.25 * s), _r(0.85 * s), fill=BLACK))

    st = pose["state"]
    wag_on = pose.get("purr_intensity", 0.0) > 0.35
    mw = max(0.85, 1.0 * s)
    if (st == "hot" or pose.get("play_tired")) and pose["pant"] > 0.25:
        shapes.append(fenn.circle(_r(nx), _r(ny + 1.8 * s), _r(1.2 * s * (0.65 + 0.35 * pose["pant"])), fill=BLACK))
        # Cute little white tongue with thin outline
        shapes.append(fenn.circle(_r(nx), _r(ny + 2.55 * s), _r(0.95 * s), fill=WHITE, stroke=BLACK, width=thin))
    elif st in ("eat", "watching") and pose.get("eat_prog", 0.5) < 0.82:
        shapes.append(fenn.circle(_r(nx), _r(ny + 1.7 * s), _r(1.25 * s * (0.35 + 0.65 * pose["chomp"])), fill=BLACK))
    elif st == "night" and pose["yawn"] > 0.45:
        shapes.append(fenn.circle(_r(nx), _r(ny + 1.7 * s), _r(1.2 * s * pose["yawn"]), fill=BLACK))
    elif st in ("tired", "sad"):
        shapes.append(fenn.arc(_r(nx), _r(ny + 2.5 * s), _r(1.4 * s), -55, 55, color=BLACK, width=_r(mw)))
    elif st != "sleep":
        shapes.append(fenn.arc(_r(nx - 0.95 * s), _r(ny + 0.7 * s), _r(1.05 * s), 105, 240, color=BLACK, width=_r(mw)))
        shapes.append(fenn.arc(_r(nx + 0.95 * s), _r(ny + 0.7 * s), _r(1.05 * s), 120, 255, color=BLACK, width=_r(mw)))
        if st in ("love", "dance", "wake") or wag_on:
            shapes.append(fenn.circle(_r(nx), _r(ny + 2.25 * s), _r(0.85 * s), fill=WHITE, stroke=BLACK, width=thin))


# -----------------------------------------------------------------------------
# 2. BUNNY: tall upright ears (spaced so hats fit cleanly), fluffy pom tail
# -----------------------------------------------------------------------------

def draw_bunny_body(shapes, bx, by, bottom_y, hx, hy, hr, s, body_mult, pose, compact=False):
    thin = _thin(s)
    curl = pose["curl"]
    if not compact:
        # Fluffy round pom-pom tail on right hip
        tx = bx + 7.2 * s * body_mult
        ty = by + 4.4 * s
        wag = math.sin(pose["tail_phase"]) * pose["tail_amp"] * 0.7 * s
        shapes.append(fenn.circle(_r(tx + wag * 0.4), _r(ty + wag * 0.3), _r(2.3 * s), fill=WHITE, stroke=BLACK, width=thin))

        add_pear_body(shapes, bx, by, s, body_mult, pose["breath"], curl)
        add_paws(shapes, bx, bottom_y, s, curl, pose=pose, hx=hx, hy=hy)

    # Tall upright bunny ears spaced slightly wider so hats sit cleanly between them
    for side in (-1, 1):
        tw = pose["ear_twitch"] * 1.4 * s if side == pose["ear_twitch_side"] else 0.0
        droop = pose["ear_droop"]
        bx0 = hx + side * hr * 0.56
        by0 = hy - hr * 0.72
        mx0 = hx + side * hr * (0.76 + droop * 0.32)
        my0 = by0 - (3.4 - droop * 1.5) * s + tw * 0.5
        tx0 = hx + side * hr * (0.86 + droop * 0.65)
        ty0 = by0 - (6.8 - droop * 3.0) * s + tw
        shapes.append(fenn.line([[_r(bx0), _r(by0)], [_r(mx0), _r(my0)], [_r(tx0), _r(ty0)]], color=BLACK, width=_r(2.6 * s + thin * 1.4)))
        shapes.append(fenn.line([[_r(bx0), _r(by0)], [_r(mx0), _r(my0)], [_r(tx0), _r(ty0)]], color=WHITE, width=_r(2.6 * s)))

    # Soft round bunny head
    dx = hr * 0.14
    shapes.append(fenn.circle(_r(hx - dx), _r(hy + 0.2 * s), _r(hr * 0.94), fill=WHITE))
    shapes.append(fenn.circle(_r(hx + dx), _r(hy + 0.2 * s), _r(hr * 0.94), fill=WHITE))
    shapes.append(fenn.circle(_r(hx), _r(hy), _r(hr * 0.98), fill=WHITE))

    cur_x = pose["cursor_x"] * 1.0 * s
    eye_y = hy - hr * 0.04
    sep = hr * 0.44
    _draw_eyes(shapes, hx, eye_y, sep, cur_x, s, pose, eye_r=1.05)

    # Tiny twitching bunny nose + mouth
    twitch_y = math.sin(pose["phase"] * 7.0) * 0.18 * s if pose["state"] in ("idle", "love", "wake") else 0.0
    nx = hx + cur_x * 0.78
    ny = eye_y + 1.9 * s + twitch_y
    shapes.append(fenn.circle(_r(nx), _r(ny), _r(0.75 * s), fill=BLACK))

    st = pose["state"]
    mw = max(0.85, 1.0 * s)
    if (st == "hot" or pose.get("play_tired")) and pose["pant"] > 0.25:
        shapes.append(fenn.circle(_r(nx), _r(ny + 1.5 * s), _r(1.1 * s * (0.65 + 0.35 * pose["pant"])), fill=BLACK))
    elif st in ("eat", "watching") and pose.get("eat_prog", 0.5) < 0.82:
        shapes.append(fenn.circle(_r(nx), _r(ny + 1.45 * s), _r(1.2 * s * (0.35 + 0.65 * pose["chomp"])), fill=BLACK))
    elif st == "night" and pose["yawn"] > 0.45:
        shapes.append(fenn.circle(_r(nx), _r(ny + 1.5 * s), _r(1.15 * s * pose["yawn"]), fill=BLACK))
    elif st in ("tired", "sad"):
        shapes.append(fenn.arc(_r(nx), _r(ny + 2.2 * s), _r(1.3 * s), -55, 55, color=BLACK, width=_r(mw)))
    elif st != "sleep":
        shapes.append(fenn.arc(_r(nx - 0.9 * s), _r(ny + 0.6 * s), _r(1.0 * s), 105, 240, color=BLACK, width=_r(mw)))
        shapes.append(fenn.arc(_r(nx + 0.9 * s), _r(ny + 0.6 * s), _r(1.0 * s), 120, 255, color=BLACK, width=_r(mw)))


# -----------------------------------------------------------------------------
# 3. PENGUIN: oval body, flapping flippers, short feet, thin-outlined belly & beak
# -----------------------------------------------------------------------------

def draw_penguin_body(shapes, bx, by, bottom_y, hx, hy, hr, s, body_mult, pose, compact=False):
    thin = _thin(s)
    curl = pose["curl"]
    st = pose["state"]

    if not compact:
        b_scale = body_mult * (1.0 + 0.024 * pose["breath"])
        sliding = pose.get("purr_intensity", 0.0)
        flap = math.sin(pose["phase"] * 7.5) * (2.2 if st in ("dance", "love", "wake") else (1.5 if sliding > 0.2 else 0.35)) * s
        # Side flippers
        for side in (-1, 1):
            fx0 = bx + side * 6.2 * s * b_scale
            fy0 = by - 1.4 * s
            fx1 = bx + side * (8.8 * s * b_scale + abs(flap) * 0.4 + sliding * 1.4 * s)
            fy1 = by + 3.4 * s - flap * (1.0 if side == 1 else -0.6 if st == "dance" else 1.0) - sliding * 1.8 * s
            shapes.append(fenn.line([[_r(fx0), _r(fy0)], [_r(fx1), _r(fy1)]], color=BLACK, width=_r(2.7 * s + thin * 1.4)))
            shapes.append(fenn.line([[_r(fx0), _r(fy0)], [_r(fx1), _r(fy1)]], color=WHITE, width=_r(2.7 * s)))

        # Oval body (smooth white)
        add_pear_body(shapes, bx, by, s, body_mult, pose["breath"], curl)

        # Thin black outline-only belly patch (no gray, no black fill!)
        belly_r = 4.9 * s * b_scale
        shapes.append(fenn.circle(_r(bx), _r(by + 2.2 * s), _r(belly_r), fill=WHITE, stroke=BLACK, width=thin))

        # Short webbed feet at bottom
        for side in (-1, 1):
            px = bx + side * 3.4 * s
            py = bottom_y - 0.5 * s
            shapes.append(fenn.circle(_r(px), _r(py), _r(1.65 * s), fill=WHITE, stroke=BLACK, width=thin))

    # Round penguin head
    shapes.append(fenn.circle(_r(hx), _r(hy), _r(hr * 0.98), fill=WHITE))

    cur_x = pose["cursor_x"] * 1.0 * s
    eye_y = hy - hr * 0.08
    sep = hr * 0.44
    _draw_eyes(shapes, hx, eye_y, sep, cur_x, s, pose, eye_r=1.05)

    # Small white triangle beak with thin black outline
    nx = hx + cur_x * 0.8
    ny = eye_y + 1.9 * s
    beak_open = 0.0
    if (st == "hot" or pose.get("play_tired")) and pose["pant"] > 0.25:
        beak_open = 0.9 * s * pose["pant"]
    elif st in ("eat", "watching") and pose.get("eat_prog", 0.5) < 0.82:
        beak_open = 1.0 * s * pose["chomp"]
    elif st == "night" and pose["yawn"] > 0.45:
        beak_open = 1.0 * s * pose["yawn"]

    top_beak = [[_r(nx - 1.5 * s), _r(ny)], [_r(nx + 1.5 * s), _r(ny)], [_r(nx), _r(ny + 1.45 * s)]]
    shapes.append(fenn.polygon(top_beak, fill=WHITE))
    shapes.append(fenn.line(top_beak, color=BLACK, width=thin, closed=True))
    if beak_open > 0.2:
        shapes.append(fenn.circle(_r(nx), _r(ny + 1.4 * s + beak_open * 0.4), _r(0.65 * s), fill=BLACK))


# -----------------------------------------------------------------------------
# 4. GHOST: floating rounded sheet, wavy bottom hem, stub arms, big eyes
# -----------------------------------------------------------------------------

def draw_ghost_body(shapes, bx, by, bottom_y, hx, hy, hr, s, body_mult, pose, compact=False):
    thin = _thin(s)
    curl = pose["curl"]
    st = pose["state"]
    float_y = math.sin(pose["phase"] * 2.4) * (0.9 * s if st != "meeting" else 0.2 * s)
    hy_f = hy + float_y * 0.55
    by_f = by + float_y * 0.65

    if not compact:
        # Stub arms waving gently (raised high during Spook ability!)
        spook = pose.get("purr_intensity", 0.0)
        arm_wave = math.sin(pose["phase"] * 4.5) * (1.2 * s if st in ("dance", "love", "wake") else 0.35 * s)
        for side in (-1, 1):
            ax0 = bx + side * 6.0 * s * body_mult
            ay0 = by_f - 1.2 * s
            ax1 = bx + side * 9.0 * s * body_mult
            ay1 = by_f + 0.6 * s - arm_wave * side - spook * 4.2 * s
            shapes.append(fenn.line([[_r(ax0), _r(ay0)], [_r(ax1), _r(ay1)]], color=WHITE, width=_r(2.5 * s)))

        # Smooth sheet body connecting head width to wavy bottom hem
        top_w = hr * 0.96
        bot_w = 8.4 * s * body_mult * (1.0 + 0.02 * pose["breath"])
        hem_y = bottom_y - 2.0 * s + float_y * 0.65 - curl * 1.0 * s
        shapes.append(fenn.polygon([
            [_r(hx - top_w), _r(hy_f)],
            [_r(hx + top_w), _r(hy_f)],
            [_r(bx + bot_w), _r(hem_y)],
            [_r(bx - bot_w), _r(hem_y)],
        ], fill=WHITE))

        # 3-lobe wavy bottom hem with trailing phase lag
        lobe_r = bot_w * 0.36
        for idx, frac in enumerate((-0.66, 0.0, 0.66)):
            lag_y = math.sin(pose["tail_phase"] * 0.85 - idx * 1.1) * pose["tail_amp"] * 0.95 * s
            lx = bx + frac * bot_w
            ly = hem_y + lag_y * 0.45
            shapes.append(fenn.circle(_r(lx), _r(ly), _r(lobe_r), fill=WHITE))
    else:
        # Compact ghost: rounded dome + 3 mini wavy bottom lobes
        hem_y = hy_f + hr * 0.65
        shapes.append(fenn.rect(_r(hx - hr * 0.96), _r(hy_f), _r(hr * 1.92), _r(hr * 0.68), fill=WHITE))
        for idx, frac in enumerate((-0.62, 0.0, 0.62)):
            shapes.append(fenn.circle(_r(hx + frac * hr * 0.96), _r(hem_y), _r(hr * 0.36), fill=WHITE))

    # Rounded ghost dome head
    shapes.append(fenn.circle(_r(hx), _r(hy_f), _r(hr * 0.98), fill=WHITE))

    # Big expressive round eyes + small mouth (no nose/whiskers)
    cur_x = pose["cursor_x"] * 1.05 * s
    eye_y = hy_f - hr * 0.04
    sep = hr * 0.42
    _draw_eyes(shapes, hx, eye_y, sep, cur_x, s, pose, eye_r=1.32)

    nx = hx + cur_x * 0.78
    my = eye_y + 2.5 * s
    if (st == "hot" or pose.get("play_tired")) and pose["pant"] > 0.25:
        shapes.append(fenn.circle(_r(nx), _r(my), _r(1.25 * s * (0.65 + 0.35 * pose["pant"])), fill=BLACK))
    elif st in ("eat", "watching") and pose.get("eat_prog", 0.5) < 0.82:
        shapes.append(fenn.circle(_r(nx), _r(my), _r(1.3 * s * (0.35 + 0.65 * pose["chomp"])), fill=BLACK))
    elif st == "night" and pose["yawn"] > 0.45:
        shapes.append(fenn.circle(_r(nx), _r(my), _r(1.25 * s * pose["yawn"]), fill=BLACK))
    elif st in ("tired", "sad"):
        shapes.append(fenn.arc(_r(nx), _r(my + 0.7 * s), _r(1.3 * s), -55, 55, color=BLACK, width=_r(max(0.85, 1.0 * s))))
    elif st != "sleep":
        shapes.append(fenn.circle(_r(nx), _r(my), _r(0.82 * s), fill=BLACK))


# -----------------------------------------------------------------------------
# 5. ROCK: smooth river stone with googly eyes (no limbs, wears hats cleanly)
# -----------------------------------------------------------------------------

def draw_rock_body(shapes, bx, by, bottom_y, hx, hy, hr, s, body_mult, pose, compact=False):
    thin = _thin(s)
    st = pose["state"]
    if compact:
        rx, ry, rr = hx, hy + 0.8 * s, hr * 0.94
        shapes.append(fenn.circle(_r(rx - rr * 0.25), _r(ry + 0.3 * s), _r(rr * 0.86), fill=WHITE))
        shapes.append(fenn.circle(_r(rx + rr * 0.25), _r(ry + 0.3 * s), _r(rr * 0.86), fill=WHITE))
        shapes.append(fenn.circle(_r(rx), _r(ry), _r(rr * 0.92), fill=WHITE))
        eye_y = ry - rr * 0.05
        sep = rr * 0.42
        er = 1.65 * s
    else:
        # Smooth, plump river-stone silhouette resting near the bottom
        ry = by + 1.2 * s
        rr = 8.4 * s * body_mult
        shapes.append(fenn.circle(_r(bx - rr * 0.34), _r(ry + 1.2 * s), _r(rr * 0.80), fill=WHITE))
        shapes.append(fenn.circle(_r(bx + rr * 0.34), _r(ry + 1.2 * s), _r(rr * 0.80), fill=WHITE))
        shapes.append(fenn.circle(_r(bx), _r(ry - 0.6 * s), _r(rr * 0.86), fill=WHITE))
        eye_y = ry - 1.4 * s
        sep = 3.2 * s
        er = 1.85 * s

    cur_x = pose["cursor_x"] * 0.7 * s
    if st in ("sleep", "tired", "night") or pose["eye_open"] <= 0.26:
        for side in (-1, 1):
            ex = (hx if compact else bx) + side * sep
            shapes.append(fenn.line([[_r(ex - 1.5 * s), _r(eye_y)], [_r(ex + 1.5 * s), _r(eye_y)]], color=BLACK, width=_r(max(1.0, 1.25 * s))))
    else:
        # Googly eyes: white outer rim with thin black outline + comically offset pupils
        cx_base = hx if compact else bx
        for side in (-1, 1):
            ex = cx_base + side * sep
            shapes.append(fenn.circle(_r(ex), _r(eye_y), _r(er), fill=WHITE, stroke=BLACK, width=thin))
            # Left pupil looks slightly up-left, right pupil looks slightly down-right (classic googly look)
            px = ex + cur_x * 0.5 + (-0.35 if side == -1 else 0.40) * s
            py = eye_y + (-0.35 if side == -1 else 0.35) * s
            shapes.append(fenn.circle(_r(px), _r(py), _r(max(0.65, er * 0.48)), fill=BLACK))

    if st not in ("sleep",):
        cx_base = hx if compact else bx
        my = eye_y + 2.6 * s
        if st in ("eat", "watching") and pose.get("eat_prog", 0.5) < 0.82:
            shapes.append(fenn.circle(_r(cx_base), _r(my), _r(1.1 * s * (0.35 + 0.65 * pose["chomp"])), fill=BLACK))
        elif st != "sad":
            shapes.append(fenn.arc(_r(cx_base), _r(my - 0.5 * s), _r(1.25 * s), 120, 240, color=BLACK, width=_r(max(0.75, 0.9 * s))))


def draw_species_body(shapes, species_id, bx, by, bottom_y, hx, hy, hr, s, body_mult, pose, compact=False):
    """Dispatches drawing for cat, dog, bunny, penguin, ghost, or rock."""
    if species_id == "dog":
        draw_dog_body(shapes, bx, by, bottom_y, hx, hy, hr, s, body_mult, pose, compact=compact)
        return
    if species_id == "bunny":
        draw_bunny_body(shapes, bx, by, bottom_y, hx, hy, hr, s, body_mult, pose, compact=compact)
        return
    if species_id == "penguin":
        draw_penguin_body(shapes, bx, by, bottom_y, hx, hy, hr, s, body_mult, pose, compact=compact)
        return
    if species_id == "ghost":
        draw_ghost_body(shapes, bx, by, bottom_y, hx, hy, hr, s, body_mult, pose, compact=compact)
        return
    if species_id == "rock":
        draw_rock_body(shapes, bx, by, bottom_y, hx, hy, hr, s, body_mult, pose, compact=compact)
        return

    # Default: original smooth white cat (unchanged)
    if not compact:
        curl = pose["curl"]
        add_curled_tail(
            shapes,
            bx + 5.6 * s * body_mult,
            by + 4.4 * s,
            s,
            pose["tail_phase"],
            pose["tail_amp"],
            curl,
        )
        add_pear_body(shapes, bx, by, s, body_mult, pose["breath"], curl)
        add_paws(shapes, bx, bottom_y, s, curl, pose=pose, hx=hx, hy=hy)

    add_head_and_ears(shapes, hx, hy, hr, s, pose["ear_droop"], pose["ear_twitch"], pose["ear_twitch_side"])
    add_face_cutouts(shapes, hx, hy, hr, s, pose)
