"""Colorful vector costumes for every month's seasonal event."""

import math
import fenn
from pet.shapes import (
    _r,
    _thin,
    add_vector_heart,
)

# Crisp dark outline that stays consistent in both dark & light themes
OUTLINE = "#181818"
TRIM_WHITE = "#FFFFFF"
GOLD = "#FACC15"
AMBER = "#F59E0B"
RED = "#DC2626"
ROSE = "#F43F5E"
PINK = "#F9A8D4"
PINK_DEEP = "#F472B6"
GREEN = "#16A34A"
LEAF_GREEN = "#22C55E"
BLUE = "#3B82F6"
PURPLE = "#7E22CE"
LAVENDER = "#C084FC"
ORANGE = "#EA580C"
BROWN = "#78350F"
STRAW = "#FDE047"


def _add_neck_scarf(shapes, hx, hy, hr, s, fill_col=RED, stripe_col=TRIM_WHITE):
    """Cozy colored scarf wrapped cleanly at the neck below the chin."""
    thin = _thin(s)
    sy = hy + hr * 0.96
    sw = hr * 0.72
    # Hanging scarf tail on left shoulder
    shapes.append(fenn.polygon([
        [_r(hx - sw * 0.65), _r(sy)],
        [_r(hx - sw * 0.25), _r(sy)],
        [_r(hx - sw * 0.45), _r(sy + 4.0 * s)],
        [_r(hx - sw * 0.92), _r(sy + 3.6 * s)],
    ], fill=fill_col))
    shapes.append(fenn.line([
        [_r(hx - sw * 0.65), _r(sy)],
        [_r(hx - sw * 0.92), _r(sy + 3.6 * s)],
        [_r(hx - sw * 0.45), _r(sy + 4.0 * s)],
        [_r(hx - sw * 0.25), _r(sy)],
    ], color=OUTLINE, width=thin))
    # Horizontal neck wrap band
    bw = sw * 1.9
    bh = 2.1 * s
    shapes.append(fenn.rect(
        _r(hx - bw * 0.5), _r(sy - bh * 0.45), _r(bw), _r(bh),
        radius=_r(1.0 * s), fill=fill_col, stroke=OUTLINE, width=thin,
    ))
    shapes.append(fenn.line([
        [_r(hx - sw * 0.72), _r(sy + 2.8 * s)],
        [_r(hx - sw * 0.38), _r(sy + 2.95 * s)],
    ], color=stripe_col, width=_r(max(0.65, 0.75 * s))))


def _draw_christmas_santa_cap(shapes, hx, hy, hr, s, breath):
    """Christmas: festive red Santa cap with white fluffy brim & pom-pom."""
    thin = _thin(s)
    sway = breath * 0.55 * s
    brim_y = hy - hr * 0.74
    cone_w = hr * 0.44
    brim_half = cone_w * 1.18
    brim_r = 1.45 * s

    tip_x = hx + hr * 0.96 + sway
    tip_y = brim_y - 5.4 * s + sway * 0.35
    l_base = (hx - cone_w, brim_y - brim_r * 0.65)
    r_base = (hx + cone_w, brim_y - brim_r * 0.65)

    shapes.append(fenn.polygon([
        [_r(l_base[0]), _r(l_base[1])],
        [_r(r_base[0]), _r(r_base[1])],
        [_r(tip_x), _r(tip_y)],
    ], fill=RED))
    shapes.append(fenn.line([[_r(l_base[0]), _r(l_base[1])], [_r(tip_x), _r(tip_y)]], color=OUTLINE, width=thin))
    shapes.append(fenn.line([[_r(r_base[0]), _r(r_base[1])], [_r(tip_x), _r(tip_y)]], color=OUTLINE, width=thin))

    for frac in (-0.75, -0.25, 0.25, 0.75):
        shapes.append(fenn.circle(_r(hx + frac * brim_half), _r(brim_y), _r(brim_r), fill=TRIM_WHITE))
    shapes.append(fenn.line([
        [_r(hx - brim_half * 1.05), _r(brim_y + brim_r * 0.85)],
        [_r(hx + brim_half * 1.05), _r(brim_y + brim_r * 0.85)],
    ], color=OUTLINE, width=thin))
    shapes.append(fenn.line([
        [_r(hx - cone_w), _r(brim_y - brim_r * 0.75)],
        [_r(hx + cone_w), _r(brim_y - brim_r * 0.75)],
    ], color=OUTLINE, width=thin))
    shapes.append(fenn.circle(_r(tip_x), _r(tip_y), _r(1.45 * s), fill=TRIM_WHITE, stroke=OUTLINE, width=thin))


def _draw_party_hat(shapes, hx, hy, hr, s):
    """New Year: royal blue cone party hat with gold stripe & gold pom tip."""
    thin = _thin(s)
    brim_y = hy - hr * 0.76
    hw = hr * 0.36
    tip_x = hx + hr * 0.06
    tip_y = brim_y - 5.6 * s
    pts = [[_r(hx - hw), _r(brim_y)], [_r(hx + hw), _r(brim_y)], [_r(tip_x), _r(tip_y)]]
    shapes.append(fenn.polygon(pts, fill=BLUE))
    shapes.append(fenn.line(pts, color=OUTLINE, width=thin, closed=True))
    shapes.append(fenn.line([
        [_r(hx - hw * 0.64), _r(brim_y - 2.0 * s)],
        [_r(hx + hw * 0.68), _r(brim_y - 2.0 * s)],
    ], color=GOLD, width=_r(max(0.9, 1.15 * s))))
    shapes.append(fenn.circle(_r(tip_x), _r(tip_y), _r(1.25 * s), fill=GOLD, stroke=OUTLINE, width=thin))


def _draw_heart_headband(shapes, hx, hy, hr, s):
    """Valentine's Day: sleek crown band with floating rose-red bopper heart."""
    shapes.append(fenn.arc(_r(hx), _r(hy), _r(hr * 0.96), -40, 40, color=OUTLINE, width=_r(max(1.2, 1.6 * s))))
    shapes.append(fenn.arc(_r(hx), _r(hy), _r(hr * 0.96), -38, 38, color=ROSE, width=_r(max(0.8, 1.0 * s))))
    top_y = hy - hr * 0.96
    hy_c = top_y - 2.5 * s
    shapes.append(fenn.line([[_r(hx), _r(top_y)], [_r(hx), _r(hy_c + 1.0 * s)]], color=ROSE, width=_r(max(0.9, 1.1 * s))))
    add_vector_heart(shapes, hx, hy_c, 4.4 * s)
    # Recolor the heart to vibrant rose-red with crisp dark lobe outline
    for idx in range(len(shapes) - 3, len(shapes)):
        shapes[idx]["fill"] = ROSE
    r = 4.4 * s * 0.34
    shapes.append(fenn.arc(_r(hx - r * 0.85), _r(hy_c - r * 0.25), _r(r), -140, 20, color=OUTLINE, width=_r(max(0.55, 0.65 * s))))
    shapes.append(fenn.arc(_r(hx + r * 0.85), _r(hy_c - r * 0.25), _r(r), -20, 140, color=OUTLINE, width=_r(max(0.55, 0.65 * s))))


def _draw_top_hat(shapes, hx, hy, hr, s):
    """St. Patrick's Day: emerald green top hat with dark belt & gold buckle."""
    thin = _thin(s)
    brim_y = hy - hr * 0.82
    cw = hr * 0.38
    ch = 4.3 * s
    bw = cw * 2.85
    shapes.append(fenn.rect(_r(hx - cw), _r(brim_y - ch), _r(cw * 2.0), _r(ch), radius=_r(0.7 * s), fill=GREEN, stroke=OUTLINE, width=thin))
    shapes.append(fenn.rect(_r(hx - cw * 0.95), _r(brim_y - 1.5 * s), _r(cw * 1.9), _r(1.1 * s), fill=OUTLINE))
    shapes.append(fenn.rect(_r(hx - 0.85 * s), _r(brim_y - 1.45 * s), _r(1.7 * s), _r(1.0 * s), fill=GOLD, stroke=OUTLINE, width=_r(max(0.5, 0.55 * s))))
    shapes.append(fenn.line([[_r(hx - bw * 0.5), _r(brim_y)], [_r(hx + bw * 0.5), _r(brim_y)]], color=OUTLINE, width=_r(max(1.2, 1.55 * s))))
    shapes.append(fenn.line([[_r(hx - bw * 0.46), _r(brim_y)], [_r(hx + bw * 0.46), _r(brim_y)]], color=GREEN, width=_r(max(0.7, 0.85 * s))))


def _draw_bunny_headband(shapes, hx, hy, hr, s):
    """Easter: pastel pink bunny ears on a sleek headband between the ears."""
    thin = _thin(s)
    shapes.append(fenn.arc(_r(hx), _r(hy), _r(hr * 0.96), -40, 40, color=OUTLINE, width=_r(max(1.1, 1.4 * s))))
    for side in (-1, 1):
        bx = hx + side * hr * 0.24
        by = hy - hr * 0.92
        mx = hx + side * hr * 0.34
        my = by - 2.6 * s
        tx = hx + side * hr * 0.42
        ty = by - 4.7 * s
        shapes.append(fenn.line([[_r(bx), _r(by)], [_r(mx), _r(my)], [_r(tx), _r(ty)]], color=OUTLINE, width=_r(2.0 * s + thin * 1.6)))
        shapes.append(fenn.line([[_r(bx), _r(by)], [_r(mx), _r(my)], [_r(tx), _r(ty)]], color=PINK, width=_r(2.0 * s)))


def _draw_leaf_sprout(shapes, hx, hy, hr, s):
    """Earth Day: fresh green sprout stem & two angled teardrop leaves."""
    thin = _thin(s)
    base_y = hy - hr * 0.88
    top_y = base_y - 2.8 * s
    shapes.append(fenn.line([[_r(hx), _r(base_y)], [_r(hx), _r(top_y)]], color=OUTLINE, width=_r(max(1.1, 1.4 * s))))
    shapes.append(fenn.line([[_r(hx), _r(base_y)], [_r(hx), _r(top_y)]], color=LEAF_GREEN, width=_r(max(0.7, 0.9 * s))))
    for side in (-1, 1):
        pts = [
            [_r(hx), _r(top_y)],
            [_r(hx + side * 1.4 * s), _r(top_y - 1.9 * s)],
            [_r(hx + side * 3.1 * s), _r(top_y - 1.4 * s)],
            [_r(hx + side * 1.7 * s), _r(top_y - 0.1 * s)],
        ]
        shapes.append(fenn.polygon(pts, fill=LEAF_GREEN))
        shapes.append(fenn.line(pts, color=OUTLINE, width=thin, closed=True))


def _draw_blossom_crown(shapes, hx, hy, hr, s):
    """May Day: three colorful floral rosettes across crown between ears."""
    thin = _thin(s)
    cy = hy - hr * 0.88
    for frac, r_mult, petal_col in ((-0.36, 0.85, PINK_DEEP), (0.0, 1.05, ROSE), (0.36, 0.85, PINK_DEEP)):
        fx = hx + frac * hr
        fy = cy + abs(frac) * 1.4 * s
        r = 1.55 * s * r_mult
        shapes.append(fenn.circle(_r(fx), _r(fy), _r(r), fill=petal_col, stroke=OUTLINE, width=thin))
        shapes.append(fenn.circle(_r(fx), _r(fy), _r(r * 0.38), fill=GOLD))


def _draw_sun_hat(shapes, hx, hy, hr, s):
    """Summer Solstice: warm straw-gold hat with red ribbon band."""
    thin = _thin(s)
    brim_y = hy - hr * 0.78
    cw = hr * 0.44
    bw = hr * 1.30
    shapes.append(fenn.circle(_r(hx), _r(brim_y - 1.1 * s), _r(cw), fill=STRAW, stroke=OUTLINE, width=thin))
    shapes.append(fenn.line([[_r(hx - bw * 0.5), _r(brim_y)], [_r(hx + bw * 0.5), _r(brim_y)]], color=OUTLINE, width=_r(max(1.3, 1.75 * s))))
    shapes.append(fenn.line([[_r(hx - bw * 0.46), _r(brim_y)], [_r(hx + bw * 0.46), _r(brim_y)]], color=STRAW, width=_r(max(0.8, 1.05 * s))))
    shapes.append(fenn.line([[_r(hx - cw * 0.85), _r(brim_y - 0.85 * s)], [_r(hx + cw * 0.85), _r(brim_y - 0.85 * s)]], color=RED, width=_r(max(0.85, 1.05 * s))))


def _draw_star_crown(shapes, hx, hy, hr, s):
    """Mid-Summer: bright golden five-point star crest on a slender crown arc."""
    shapes.append(fenn.arc(_r(hx), _r(hy), _r(hr * 0.96), -40, 40, color=OUTLINE, width=_r(max(1.0, 1.3 * s))))
    cx = hx
    cy = hy - hr * 0.96 - 2.3 * s
    r_out = 2.4 * s
    r_in = 1.05 * s
    pts = []
    for i in range(10):
        ang = -math.pi * 0.5 + i * (math.pi / 5.0)
        r = r_out if i % 2 == 0 else r_in
        pts.append([_r(cx + math.cos(ang) * r), _r(cy + math.sin(ang) * r)])
    for i in range(5):
        a0 = -math.pi * 0.5 + i * (2 * math.pi / 5.0)
        a_l = a0 - math.pi / 5.0
        a_r = a0 + math.pi / 5.0
        tri = [
            [_r(cx), _r(cy)],
            [_r(cx + math.cos(a_l) * r_in), _r(cy + math.sin(a_l) * r_in)],
            [_r(cx + math.cos(a0) * r_out), _r(cy + math.sin(a0) * r_out)],
            [_r(cx + math.cos(a_r) * r_in), _r(cy + math.sin(a_r) * r_in)],
        ]
        shapes.append(fenn.polygon(tri, fill=GOLD))
    shapes.append(fenn.line(pts, color=OUTLINE, width=_r(max(0.55, 0.65 * s)), closed=True))


def _draw_royal_crown(shapes, hx, hy, hr, s):
    """Int'l Cat Day: golden three-pointed royal crown with ruby jewel tips."""
    thin = _thin(s)
    by = hy - hr * 0.78
    w = hr * 0.44
    h = 3.6 * s
    for px, py in ((hx - w * 0.9, by - h * 0.8), (hx, by - h), (hx + w * 0.9, by - h * 0.8)):
        shapes.append(fenn.polygon([[_r(hx - w * 0.45), _r(by)], [_r(hx + w * 0.45), _r(by)], [_r(px), _r(py)]], fill=GOLD))
    shapes.append(fenn.polygon([
        [_r(hx - w), _r(by)],
        [_r(hx + w), _r(by)],
        [_r(hx + w * 0.85), _r(by - h * 0.45)],
        [_r(hx - w * 0.85), _r(by - h * 0.45)],
    ], fill=GOLD))
    outline = [
        [_r(hx - w), _r(by)],
        [_r(hx - w * 0.9), _r(by - h * 0.8)],
        [_r(hx - w * 0.42), _r(by - h * 0.4)],
        [_r(hx), _r(by - h)],
        [_r(hx + w * 0.42), _r(by - h * 0.4)],
        [_r(hx + w * 0.9), _r(by - h * 0.8)],
        [_r(hx + w), _r(by)],
    ]
    shapes.append(fenn.line(outline, color=OUTLINE, width=thin, closed=True))
    for px, py in ((hx - w * 0.9, by - h * 0.8), (hx, by - h), (hx + w * 0.9, by - h * 0.8)):
        shapes.append(fenn.circle(_r(px), _r(py), _r(0.75 * s), fill=RED, stroke=OUTLINE, width=_r(max(0.55, 0.6 * s))))


def _draw_beret(shapes, hx, hy, hr, s):
    """Autumn Equinox: warm burnt-orange French beret with dark stem."""
    thin = _thin(s)
    cy = hy - hr * 0.82
    r = hr * 0.44
    shapes.append(fenn.circle(_r(hx - r * 0.45), _r(cy - 0.5 * s), _r(r * 0.85), fill=ORANGE, stroke=OUTLINE, width=thin))
    shapes.append(fenn.circle(_r(hx + r * 0.35), _r(cy - 0.8 * s), _r(r * 0.85), fill=ORANGE, stroke=OUTLINE, width=thin))
    shapes.append(fenn.circle(_r(hx - 0.1 * r), _r(cy - 0.7 * s), _r(r * 0.86), fill=ORANGE))
    shapes.append(fenn.line([[_r(hx - r * 1.15), _r(cy + 0.3 * s)], [_r(hx + r * 1.05), _r(cy + 0.1 * s)]], color=OUTLINE, width=thin))
    shapes.append(fenn.line([[_r(hx), _r(cy - r * 1.45)], [_r(hx + 0.5 * s), _r(cy - r * 1.85)]], color=OUTLINE, width=thin))


def _draw_witch_hat(shapes, hx, hy, hr, s):
    """Halloween: deep purple curved-brim witch hat with bent spire & gold buckle."""
    thin = _thin(s)
    brim_y = hy - hr * 0.76
    cw = hr * 0.42
    bend_x = hx - hr * 0.04
    bend_y = brim_y - 3.6 * s
    tip_x = hx + hr * 0.58
    tip_y = brim_y - 5.2 * s

    low_pts = [
        [_r(hx - cw), _r(brim_y)],
        [_r(hx + cw), _r(brim_y)],
        [_r(bend_x + cw * 0.38), _r(bend_y)],
        [_r(bend_x - cw * 0.38), _r(bend_y)],
    ]
    top_pts = [
        [_r(bend_x - cw * 0.36), _r(bend_y)],
        [_r(bend_x + cw * 0.38), _r(bend_y + 0.25 * s)],
        [_r(tip_x), _r(tip_y)],
    ]
    shapes.append(fenn.polygon(low_pts, fill=PURPLE))
    shapes.append(fenn.polygon(top_pts, fill=PURPLE))

    shapes.append(fenn.line([
        [_r(hx - cw), _r(brim_y)],
        [_r(bend_x - cw * 0.38), _r(bend_y)],
        [_r(tip_x), _r(tip_y)],
        [_r(bend_x + cw * 0.38), _r(bend_y + 0.25 * s)],
        [_r(hx + cw), _r(brim_y)],
    ], color=OUTLINE, width=thin))

    shapes.append(fenn.rect(_r(hx - cw * 0.88), _r(brim_y - 1.25 * s), _r(cw * 1.76), _r(1.0 * s), fill=OUTLINE))
    shapes.append(fenn.rect(_r(hx - 0.8 * s), _r(brim_y - 1.2 * s), _r(1.6 * s), _r(0.95 * s), fill=AMBER, stroke=OUTLINE, width=_r(max(0.5, 0.55 * s))))

    bw = hr * 1.48
    brim_pts = [
        [_r(hx - bw * 0.5), _r(brim_y - 0.4 * s)],
        [_r(hx), _r(brim_y + 0.45 * s)],
        [_r(hx + bw * 0.5), _r(brim_y - 0.4 * s)],
    ]
    shapes.append(fenn.line(brim_pts, color=OUTLINE, width=_r(max(1.3, 1.85 * s))))
    shapes.append(fenn.line(brim_pts, color=PURPLE, width=_r(max(0.75, 1.05 * s))))


def _draw_harvest_hat(shapes, hx, hy, hr, s):
    """Thanksgiving: classic brown flat-top Pilgrim harvest hat with gold buckle."""
    thin = _thin(s)
    brim_y = hy - hr * 0.76
    cw_bot = hr * 0.38
    cw_top = hr * 0.44
    ch = 4.3 * s
    crown_pts = [
        [_r(hx - cw_bot), _r(brim_y)],
        [_r(hx + cw_bot), _r(brim_y)],
        [_r(hx + cw_top), _r(brim_y - ch)],
        [_r(hx - cw_top), _r(brim_y - ch)],
    ]
    shapes.append(fenn.polygon(crown_pts, fill=BROWN))
    shapes.append(fenn.line(crown_pts, color=OUTLINE, width=thin, closed=True))

    shapes.append(fenn.rect(_r(hx - cw_bot * 0.94), _r(brim_y - 1.35 * s), _r(cw_bot * 1.88), _r(1.1 * s), fill=OUTLINE))
    shapes.append(fenn.rect(_r(hx - 0.85 * s), _r(brim_y - 1.3 * s), _r(1.7 * s), _r(1.0 * s), fill=GOLD, stroke=OUTLINE, width=_r(max(0.5, 0.55 * s))))

    bw = hr * 1.44
    brim_pts = [
        [_r(hx - bw * 0.5), _r(brim_y - 0.25 * s)],
        [_r(hx), _r(brim_y + 0.3 * s)],
        [_r(hx + bw * 0.5), _r(brim_y - 0.25 * s)],
    ]
    shapes.append(fenn.line(brim_pts, color=OUTLINE, width=_r(max(1.3, 1.8 * s))))
    shapes.append(fenn.line(brim_pts, color=BROWN, width=_r(max(0.75, 1.0 * s))))


_COSTUME_DRAWERS = {
    "new_year": _draw_party_hat,
    "valentine": _draw_heart_headband,
    "st_patrick": _draw_top_hat,
    "easter": _draw_bunny_headband,
    "earth_day": _draw_leaf_sprout,
    "may_day": _draw_blossom_crown,
    "summer": _draw_sun_hat,
    "midsummer": _draw_star_crown,
    "cat_day": _draw_royal_crown,
    "autumn": _draw_beret,
    "halloween": _draw_witch_hat,
    "thanksgiving": _draw_harvest_hat,
}


def _draw_easter_egg_crown(shapes, hx, hy, hr, s):
    """Easter for Bunny: pastel lavender Easter egg crest with golden stripe."""
    thin = _thin(s)
    shapes.append(fenn.arc(_r(hx), _r(hy), _r(hr * 0.96), -40, 40, color=OUTLINE, width=_r(max(1.1, 1.4 * s))))
    ey = hy - hr * 0.96 - 1.9 * s
    shapes.append(fenn.circle(_r(hx), _r(ey - 0.55 * s), _r(1.55 * s), fill=LAVENDER, stroke=OUTLINE, width=thin))
    shapes.append(fenn.circle(_r(hx), _r(ey + 0.45 * s), _r(1.85 * s), fill=LAVENDER, stroke=OUTLINE, width=thin))
    shapes.append(fenn.circle(_r(hx), _r(ey - 0.25 * s), _r(1.45 * s), fill=LAVENDER))
    shapes.append(fenn.line([[_r(hx - 1.4 * s), _r(ey + 0.1 * s)], [_r(hx + 1.4 * s), _r(ey + 0.1 * s)]], color=GOLD, width=_r(max(0.85, 1.0 * s))))


def add_event_costume(shapes, costume_id, hx, hy, hr, s, breath=0.0, compact=False, species="cat"):
    """Draws the seasonal colored costume cleanly (max 1 headpiece)."""
    if not costume_id:
        return
    if costume_id == "christmas":
        _draw_christmas_santa_cap(shapes, hx, hy, hr, s, breath)
        if not compact and species != "rock":
            _add_neck_scarf(shapes, hx, hy, hr, s, fill_col=RED, stripe_col=GREEN)
        return

    if costume_id == "easter" and species == "bunny":
        _draw_easter_egg_crown(shapes, hx, hy, hr, s)
        return

    drawer = _COSTUME_DRAWERS.get(costume_id)
    if drawer is not None:
        drawer(shapes, hx, hy, hr, s)
        if costume_id == "autumn" and not compact and species != "rock":
            _add_neck_scarf(shapes, hx, hy, hr, s, fill_col=ORANGE, stripe_col=AMBER)
