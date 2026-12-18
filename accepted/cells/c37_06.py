"""c37_06 - Tsarigradsko shose front, Radoy Ralin square, the courts of bl.154 / Billa.

The ground already paves the square strip and the pavements; what this file adds:
  - the square: a paved plaza disc around the Radoy Ralin memorial, planter rings
    with shrubs along the strip, worn resurfacing patches on the slabs
  - worn slab paths through the courts of bl.154 / bl.154B / Gagarin 18 and
    between Billa and bl.10, clothes lines strung in the bl.154 court
  - place(): extra benches and bins along the square, a bike rack by Billa
Nothing stands in a traffic lane or inside a building; heights come from ground().
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c37_06"

DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
      "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
      "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06, "parking": 0.0, "carriageway": 0.0}

SQUARE = Polygon([(5668.2, -211.2), (5752.4, -290.2), (5767.5, -274.1), (5735.7, -243.6),
                  (5740.7, -238.4), (5693.5, -186.4), (5668.2, -211.2)])
MEMORIAL = (5698.12, -209.6)
AXIS = LineString([(5668.2, -211.2), (5767.5, -274.1)])          # main axis of the strip

PATCH_DARK = ("#a8a49a", "#9d998f", "#b2aea4")
PATCH_LIGHT = ("#b5ada0", "#aca497")
SHRUB = ("#5d7a4a", "#6b8455", "#556e46")


def _site():
    sf = surfaces(CELL)

    def cls(x, y):
        p = Point(x, y)
        for k, g in sf.items():
            if g is not None and shapely.covers(g, p):
                return k
        return None

    def z(x, y, c=None):
        return float(ground(x, y)) + DZ.get(c or cls(x, y), 0.06)

    def free(x, y, ok=None, lane=0.3):
        c = cls(x, y)
        if c in ("building", "carriageway", "cut"):
            return False
        if ok is not None and c not in ok:
            return False
        return not R.in_lane(x, y, lane)

    return sf, cls, z, free


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, cell_clip):
    """Worn path ribbon + a few darker / lighter pours on top (skipped outside cell_clip)."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1).intersection(cell_clip)
    if g.is_empty:
        return
    m.drape(mat, g, dz, step, tint)
    n = max(2, int(line.length / 14))
    for _ in range(n):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patches))


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        pts.append((x, y, g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    fab = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(fab)
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def _planter(m, x, y, rad, r, fine):
    """Low concrete planter ring with shrubs inside."""
    if not fine:
        return
    g0 = float(ground(x, y))
    ring = Point(x, y).buffer(rad, 16).exterior.coords
    m.prism("concrete", ring, g0, g0 + 0.42, color="#b7b3a8")
    inner = Point(x, y).buffer(rad - 0.18, 16)
    m.drape("grass", inner, 0.44, 2, "#6f8a52")
    for _ in range(3):
        a = r.uniform(0, 2 * math.pi)
        rr = r.uniform(0, rad - 0.5)
        sx, sy = x + rr * math.cos(a), y + rr * math.sin(a)
        m.tri("leaf", [(sx - 0.5, sy - 0.5, g0 + 0.44), (sx + 0.5, sy - 0.5, g0 + 0.44), (sx, sy + 0.5, g0 + 1.1)],
              color=r.choice(SHRUB))


# --------------------------------------------------------------- court paths
COURT_PATHS = [
    # the open court south of the bl.154 / bl.154B row, along their south sides
    ([(5662, -362), (5676, -360), (5690, -358), (5702, -356)], 2.0),
    # bl.9 / bl.38 court: from the grass down to the pavement by Gagarin
    ([(5610, -272), (5616, -266), (5622, -260)], 1.6),
]
CLOTHESLINES = [
    ((5666.0, -364.0), (5671.0, -361.0)),     # bl.154 court, by the tree
    ((5633.0, -232.0), (5638.0, -228.0)),     # bl.9 court
]


def build(cell, m, lod):
    if lod:
        return
    r = rng(cell, "c37_06")
    sf, cls, z, free = _site()
    bx = shapely.box(*D.cells[cell]["bounds"])
    shapely.prepare(SQUARE)

    # ---- the square: plaza disc around the memorial + resurfacing patches
    disc = Point(*MEMORIAL).buffer(4.2, 24)
    m.drape("paving_slab", disc, 0.16, 3, "#b9b5ab")
    disc2 = Point(*MEMORIAL).buffer(2.6, 20)
    m.drape("paving_slab", disc2, 0.18, 3, "#c8c4ba")
    g = SQUARE.intersection(bx)
    for _ in range(9):
        p = g.representative_point()
        # random point inside the strip
        x0, y0, x1, y1 = g.bounds
        for _try in range(8):
            cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
            if g.contains(Point(cx, cy)):
                break
        else:
            continue
        s = r.uniform(1.5, 4.0)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(cx + s * (dx * ca - dy * sa), cy + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.6, -0.4), (0.6, -0.5), (0.6, 0.45), (-0.5, 0.6))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 1.0:
            continue
        m.drape("paving_slab", poly, 0.16, 2, r.choice(PATCH_DARK + PATCH_LIGHT))

    # ---- planters along the strip axis (checked against the strip and lanes)
    for t in (14, 42, 72, 102):
        p = AXIS.interpolate(t)
        if SQUARE.contains(p) and free(p.x, p.y, lane=0.5):
            _planter(m, p.x, p.y, 1.1, r, True)

    # ---- court paths
    for pts, w in COURT_PATHS:
        _ribbon(m, pts, w, "paving_slab", "#c6c2b8", 0.15, 4, r, PATCH_DARK + PATCH_LIGHT, bx)
    for p0, p1 in CLOTHESLINES:
        _clothesline(m, p0, p1, r)


def place(cell):
    r = rng(cell, "place")
    sf, cls, z, free = _site()

    def ok(x, y, kinds):
        c = cls(x, y)
        return c in kinds and not R.in_lane(x, y, 0.4)

    # benches + bins along the square strip
    for t, side in ((30, 1), (56, -1), (88, 1)):
        p = AXIS.interpolate(t)
        n = np.array([0.535, 0.844]) * side
        x, y = p.x + n[0] * 3.0, p.y + n[1] * 3.0
        if ok(x, y, ("path_paved", "pavement")):
            ang = math.degrees(math.atan2(-n[1], -n[0]))
            yield "furniture/bench", x, y, z(x, y), ang + r.uniform(-8, 8), 1.0
    for (x, y) in ((5672, -206), (5762, -270)):
        if ok(x, y, ("path_paved", "pavement")):
            yield "furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0
    # bike rack by the Billa entrance (in the yard south-west of the shop)
    x, y = 5656.0, -268.0
    if ok(x, y, ("path_paved", "pavement", "yard")):
        yield "furniture/bike_rack", x, y, z(x, y), 35, 1.0