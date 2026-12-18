"""Cell c27_19 - Sredets North: the Dondukov boulevard rows, the faculty library court,
the kindergarten yard with its playground, the embassy garden, worn courtyard paths and
clotheslines.

Standalone file: the small ground helpers (dbl, clump, kerb sweep, flower recipe) are
copied from gen/ground/areas.py so nothing is imported from other cell files.
"""
import math
import numpy as np
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c27_19"

# ---- heights above the terrain (metres)
PAVE_DZ = .13                # pavement level
YARD_DZ = .06                # yard / grass drape
PATH_DZ = .09                # worn gravel path over the yard
PLAY_DZ = .06                # playground bed
KERB_H = .18                 # low kerb around beds and the playground
BED_DZ_PAVE = .15            # a flowerbed set into the pavement
BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
PAVE = ("pavement", "path_paved", "cycleway")

# flower clump colours: muted, sun-faded versions of the areas.py palette
FLOWERS = ["#a85a52", "#b8955a", "#8a7a9a", "#b07a52", "#96506a", "#a89a5a", "#6a7a5a"]
SAND_TINTS = ("#e4e7e6", "#dae0df", "#d1d8d7")
CLOTH = ["#c8c2b4", "#8a97a3", "#b0654f", "#d8d3c8", "#6a7a8c", "#a3937b", "#7d8a6a"]

# ---- the boulevard centre line, for probing pavement beside the road
ROAD_PTS = [(3582, 2332), (3663, 2343), (3704, 2349), (3781, 2358)]


# ======================= small helpers (copied from ground/areas.py) =======================

def dbl(m, mat, A, B, C, D, color=None):
    """Double-sided quad: A, B, C, D counter-clockwise from one side."""
    m.tri(mat, [A, B, C, A, C, D, C, B, A, D, C, A], None, color)


def clump(m, x, y, z, w, h, color):
    """Two crossed double-sided quads: a coloured flower clump."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot)
        dx, dy = ca * w / 2, sa * w / 2
        dbl(m, "plastic", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


def ellipse(cx, cy, rx, ry, r, n=14, wob=.08):
    """Soft noisy ellipse polygon."""
    a0 = r.uniform(0, 2 * math.pi)
    pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        f = 1 + wob * (r.random() * 2 - 1)
        pts.append((cx + rx * f * math.cos(a), cy + ry * f * math.sin(a)))
    return Polygon(pts)


def flowerbed(m, g, r, dz):
    """Soil + kerb ring + flower clumps on one polygon (the areas.py recipe)."""
    m.drape("soil", g, dz, 4)
    m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, KERB_H), (-.06, KERB_H)], list(g.exterior.coords),
            closed=True, z=lambda xs, ys: ground(xs, ys) + 0.0, caps=False)
    inner = g.buffer(-.25)
    x0, y0, x1, y1 = inner.bounds
    for _ in range(max(10, min(26, int(g.area / 3)))):
        for _ in range(6):
            cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
            if inner.contains(Point(cx, cy)):
                break
        else:
            continue
        clump(m, cx, cy, ground(cx, cy) + dz, r.uniform(.45, .75), r.uniform(.2, .34), r.choice(FLOWERS))


# ======================= ground details =======================

def build(cell, m, lod):
    r = rng(cell, "details")

    # ---- the kindergarten playground: sand bed, kerb, worn patches
    pg = ellipse(3647.2, 2225.7, 6.2, 4.4, r)
    m.drape("sand", pg, PLAY_DZ, 4, r.choice(SAND_TINTS))
    m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, KERB_H), (-.05, KERB_H)], list(pg.exterior.coords),
            closed=True, z=lambda xs, ys: ground(xs, ys), caps=False)
    if not lod:
        for k in range(2):
            c = pg.representative_point()
            worn = ellipse(c.x + r.uniform(-2, 2), c.y + r.uniform(-1.5, 1.5),
                           r.uniform(2.5, 4.0), r.uniform(1.8, 3.0), r, wob=.25)
            worn = worn.intersection(pg)
            if worn.area > 8:
                m.drape("sand", worn, PLAY_DZ + .025, 8, SAND_TINTS[(k + 1) % 3])

    # ---- worn gravel paths: kindergarten gate to the playground, and a stub
    #      from the boulevard pavement down between the 1930s blocks
    zp = lambda xs, ys: ground(xs, ys) + PATH_DZ
    for pts, w in (
        ([(3661.5, 2240.5), (3656, 2234), (3650, 2229.5), (3647.5, 2227.5)], 1.8),   # gate -> playground
        ([(3663.5, 2241.5), (3666, 2244)], 1.6),                                      # gate stub north
        ([(3672, 2310.5), (3672.5, 2303), (3672, 2297)], 2.0),                        # boulevard -> courtyard
    ):
        m.ribbon("gravel", pts, w, zp, None)

    if lod:
        return

    # ---- flowerbeds: faculty library court (north of the service lane), the
    #      kindergarten gate and the embassy garden
    flowerbed(m, ellipse(3760, 2261.6, 2.8, .85, r), r, BED_DZ_PAVE)
    flowerbed(m, ellipse(3656.3, 2235.3, 1.8, 1.1, r), r, YARD_DZ + .02)
    flowerbed(m, ellipse(3608, 2212.6, 3.2, 1.1, r), r, YARD_DZ + .02)

    # ---- clotheslines in the west courtyard, between the 1920s-50s blocks
    for a, b in (
        ((3644, 2290), (3651, 2290.5)),
        ((3618, 2289), (3626, 2289.3)),
        ((3661, 2279), (3668, 2279.3)),
    ):
        _clothesline(m, a, b, r)


def _clothesline(m, a, b, r):
    """Two steel posts, a slightly sagging wire and a few hung cloths."""
    H = 1.85
    za, zb = ground(*a), ground(*b)
    for (x, y), z in ((a, za), (b, zb)):
        m.tube("metal_dark", [(x, y, z - .05), (x, y, z + H)], .035, 6, "#4a4d50")
    # wire: 3 points, the middle sags 12 cm
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (za + zb) / 2 + H - .12)
    m.tube("metal_dark", [(a[0], a[1], za + H), mid, (b[0], b[1], zb + H)], .012, 4, "#5a5d60")
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    t = r.uniform(.12, .2)
    while t < .88:                                   # cloths along the wire
        w = r.uniform(.55, .95)
        h = r.uniform(.7, 1.1)
        x0, y0 = a[0] + dx * t, a[1] + dy * t
        x1, y1 = x0 + ux * w, y0 + uy * w
        frac = t + w / (2 * L)
        zt = (za + H) * (1 - frac) + (zb + H) * frac - .12 * math.sin(math.pi * min(1, max(0, frac))) * .5
        dbl(m, "fabric", (x0, y0, zt), (x1, y1, zt), (x1, y1, zt - h), (x0, y0, zt - h),
            r.choice(CLOTH))
        t += (w + r.uniform(.5, 1.4)) / L


# ======================= props =======================

def _probe_pav(x, y, dx, dy, steps=(2, 3.5, 5, 6.5, 8)):
    """First pavement point along (dx, dy) that is out of the traffic lane."""
    for s in steps:
        xx, yy = x + dx * s, y + dy * s
        if _cls(xx, yy) in PAVE and not R.in_lane(xx, yy, .3):
            return xx, yy
    return None


_SF = {}


def _cls(x, y):
    sf = _SF.get(CELL)
    if sf is None:
        sf = _SF[CELL] = surfaces(CELL)
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and g.covers(pt):
            return k
    return None


def _z(x, y):
    c = _cls(x, y)
    if c in PAVE:
        return float(ground(x, y)) + PAVE_DZ
    if c in ("yard", "grass", "playground"):
        return float(ground(x, y)) + YARD_DZ
    return float(ground(x, y))


def _spot(x, y):
    """A standable spot: never in a lane or inside a building; pushed out if need be."""
    if _cls(x, y) in BLOCK or R.in_lane(x, y, .3):
        p = R.push_out(x, y, .6)
        if p is None:
            return None
        x, y = p
    if _cls(x, y) in BLOCK:
        return None
    return x, y


def _cy(x):
    xs = [p[0] for p in ROAD_PTS]
    ys = [p[1] for p in ROAD_PTS]
    return float(np.interp(x, xs, ys))


def place(cell):
    r = rng(cell, "props")

    # ---- benches on the boulevard pavements, facing the road
    for x in (3615, 3645, 3675, 3705, 3735, 3765):
        yc = _cy(x)
        for side in (-1, 1):
            if r.random() < .3:
                continue                              # not every spot gets a bench
            p = _probe_pav(x, yc, 0, side)
            if not p:
                continue
            xx, yy = p
            s = _spot(xx, yy)
            if not s:
                continue
            xx, yy = s
            rot = math.degrees(math.atan2(yc - yy, x - xx))
            nm = "bench_iron" if r.random() < .3 else "bench"
            yield "furniture/" + nm, xx, yy, _z(xx, yy), rot, 1.0
            if r.random() < .45:                      # a bin beside some benches
                bx, by = xx + 1.4 * math.cos(math.radians(rot)), yy + 1.4 * math.sin(math.radians(rot))
                b = _spot(bx, by)
                if b and _cls(b[0], b[1]) in PAVE:
                    yield "furniture/bin_steel", b[0], b[1], _z(*b), 0, 1.0

    # ---- bins by the shops of the north row and at the kindergarten
    for x, side in ((3622, 1), (3652, 1), (3700, 1), (3745, 1), (3688, -1), (3712, -1)):
        p = _probe_pav(x, _cy(x), 0, side, steps=(2, 3.5, 5, 6.5))
        if not p:
            continue
        s = _spot(*p)
        if s and _cls(s[0], s[1]) in PAVE:
            yield "furniture/bin_steel", s[0], s[1], _z(*s), 0, 1.0
    s = _spot(3657, 2236)                             # kindergarten gate
    if s:
        yield "furniture/bin_steel", s[0], s[1], _z(*s), 0, 1.0
    s = _spot(3752, 2261)                             # faculty library court
    if s:
        yield "furniture/bin_steel", s[0], s[1], _z(*s), 0, 1.0

    # ---- the faculty court: two iron benches and an info board by the entrance
    for bx, by, rot in ((3748, 2260.3, 90), (3753.2, 2260.6, 90)):
        s = _spot(bx, by)
        if s:
            yield "furniture/bench_iron", s[0], s[1], _z(*s), rot, 1.0
    s = _spot(3768, 2256.8)
    if s:
        yield "furniture/info_board", s[0], s[1], _z(*s), 90, 1.0

    # ---- waste containers in the courtyards
    for cx, cy in ((3670, 2311.6), (3641, 2289)):
        s = _spot(cx, cy)
        if not s:
            continue
        yield "furniture/container", s[0], s[1], _z(*s), r.uniform(0, 30), 1.0
        s2 = _spot(s[0] + 1.7, s[1] + .3)
        if s2:
            yield "furniture/container_green", s2[0], s2[1], _z(*s2), r.uniform(0, 30), 1.0
        s3 = _spot(s[0] + .8, s[1] - 1.1)
        if s3 and _cls(s3[0], s3[1]) not in PAVE:
            yield "furniture/trashbag", s3[0], s3[1], float(ground(*s3)) + .05, r.uniform(0, 360), r.uniform(.85, 1.1)

    # ---- the playground set (no leisure=playground record: placed by hand)
    zp = lambda x, y: float(ground(x, y)) + PLAY_DZ
    for nm, x, y in (("swing", 3644.5, 2225.5), ("slide", 3650.2, 2226.6),
                     ("climbing_frame", 3646.8, 2222.8), ("seesaw", 3649.2, 2228.6),
                     ("spring_rider", 3644.3, 2228.2)):
        s = _spot(x, y)
        if s:
            yield "furniture/" + nm, s[0], s[1], zp(*s), r.uniform(0, 360), .9