"""c-9_11 (zh-k Ovcha kupel 2, bl. 7-12): the paved court between the panel blocks,
the playground at its middle, worn dirt shortcuts to the staircase doors, a couple of
fenced flower beds the old-timers keep, benches and bins by the paths."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "playground": .06, "flowerbed": .06, "parking": 0.0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")

FLOWER = ["#b04a3c", "#c8a03c", "#c7c2b4", "#a05a78", "#c0703c"]      # geraniums, marigolds, alyssum
LEAF = ["#5a7a4a", "#66855a", "#4f6f45"]


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)

    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    free = U(("yard", "grass", "bare")).difference(U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "parking", "industrial"))).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _path(m, sf, pts, width, mat="soil", lift=.035, color=None):
    """A path strip laid over whatever surface it crosses, a few cm above it."""
    g = LineString(pts).buffer(width / 2, cap_style=2, join_style=2)
    for k in ("pavement", "path_paved", "playground", "yard", "grass", "bare", "path_unpaved"):
        gg = sf.get(k)
        if gg is None or gg.is_empty: continue
        piece = g.intersection(gg)
        if piece.is_empty or piece.area < 3: continue
        m.drape(mat, piece, _DZ.get(k, 0.0) + lift, 2.0, color=color)


def _bed(m, free, x, y, w, h, rot, r):
    """A kerbed flower bed: concrete edge, soil, rows of low flowers and leaves.
    Skipped when a corner would fall off the free ground or into a traffic lane."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    t = .12
    corners = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in
               [(-w / 2 - t, -h / 2 - t), (w / 2 + t, -h / 2 - t), (w / 2 + t, h / 2 + t), (-w / 2 - t, h / 2 + t)]]
    if not all(free.contains(Point(*c)) for c in corners): return False
    if any(R.in_lane(cx, cy, .3) for cx, cy in corners): return False
    z = float(ground(x, y)) + .06
    def P(u, v): return (x + u * ca - v * sa, y + u * sa + v * ca)
    for (u0, v0, u1, v1) in [(-w / 2 - t, -h / 2 - t, w / 2 + t, -h / 2), (-w / 2 - t, h / 2, w / 2 + t, h / 2 + t),
                             (-w / 2 - t, -h / 2, -w / 2, h / 2), (w / 2, -h / 2, w / 2 + t, h / 2)]:
        a, b = P(u0, v0), P(u1, v1)
        m.box("concrete", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + .09), (abs(b[0] - a[0]) + t, abs(b[1] - a[1]) + t, .18), rot=rot, color="#a9a294")
    m.box("soil", (x, y, z + .05), (w, h, .1), rot=rot, color="#6a5340")
    n = int(w * h * 1.4)
    for i in range(n):
        u, v = r.uniform(-w / 2 + .25, w / 2 - .25), r.uniform(-h / 2 + .25, h / 2 - .25)
        fx, fy = P(u, v)
        hgt = r.uniform(.14, .34)
        m.box("leaf", (fx, fy, z + .1 + hgt / 2), (.3, .3, hgt), rot=r.uniform(0, 90), color=r.choice(LEAF + [r.choice(FLOWER)]))
    return True


def _garden(m, sf, free, x, y, r):
    """A retired resident's plot: low wire-and-wood fence, soil, a few raised rows."""
    w, h = 6.0, 4.2
    corners = [(x + u, y + v) for u, v in [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]]
    if not all(free.contains(Point(*c)) for c in corners): return False
    col = r.choice(["#8a6a48", "#7d8a92", "#a89f8d"])
    pts = corners + [corners[0]]
    for i in range(4):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        L = math.hypot(x1 - x0, y1 - y0); n = max(2, round(L / 2.2))
        for k in range(n + 1):
            px, py = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
            m.box("wood", (px, py, float(ground(px, py)) + .55), (.09, .09, 1.1), color=col)
        for zz in (.45, .85):
            m.tube("metal_dark", [(x0, y0, float(ground(x0, y0)) + zz), (x1, y1, float(ground(x1, y1)) + zz)], .012, 4, "#77787a")
    z = float(ground(x, y)) + .06
    m.box("soil", (x, y, z + .04), (w - .5, h - .5, .08), color="#6d5741")
    for k in (-1.2, 0, 1.2):
        m.box("leaf", (x + k, y, z + .22), (.7, h - 1.2, .3), color=r.choice(LEAF))
    for i in range(6):
        fx, fy = x + r.uniform(-w / 2 + .8, w / 2 - .8), y + r.uniform(-h / 2 + .6, h / 2 - .6)
        m.box("leaf", (fx, fy, z + .3), (.28, .28, .34), color=r.choice(FLOWER))
    return True


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    r = rng(cell, "court")

    # ---- worn dirt shortcuts from the playground to the staircase doors (bl. 9, 12, 12A)
    _path(m, sf, [(-3492, 700), (-3500, 690), (-3506, 676), (-3507, 673)], 1.3, "soil")
    _path(m, sf, [(-3480, 706), (-3470, 696), (-3463, 682), (-3462, 670)], 1.3, "soil")
    _path(m, sf, [(-3490, 710), (-3500, 718), (-3510, 723), (-3515, 724)], 1.2, "soil")
    # ---- the official slab paths the court keeps: court edge -> playground, and east to bl. 7
    _path(m, sf, [(-3496, 703), (-3510, 700), (-3524, 694), (-3531, 690)], 2.2, "paving", lift=.04)
    _path(m, sf, [(-3477, 706), (-3462, 702), (-3448, 697), (-3438, 694)], 2.2, "paving", lift=.04)

    # ---- flower beds by the two busiest doors (the bl. 12A staircase, the bl. 9 east door)
    _bed(m, free, -3519.3, 726.8, 5.0, 1.4, 55, r)
    _bed(m, free, -3478.0, 692.0, 5.0, 1.4, 0, r)

    # ---- small fenced plots, only where there is real free ground
    for (gx, gy) in [(-3527, 707), (-3452, 714), (-3444, 686), (-3521, 668)]:
        if _garden(m, sf, free, gx, gy, r): break
    if _garden(m, sf, free, -3470, 716, r): pass


def place(cell):
    sf, free = _site(cell)

    def ok(x, y, wants=("yard", "grass", "pavement", "path_paved", "playground")):
        c = _cls(sf, x, y)
        return c in wants and not R.in_lane(x, y, .3)

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", .06)

    def face(x, y, tx, ty):
        return math.degrees(math.atan2(ty - y, tx - x))

    out = []
    # benches around the playground, turned to it
    for (bx, by) in [(-3494, 699), (-3477, 711), (-3493, 712), (-3455, 692)]:
        if ok(bx, by):
            out.append(("furniture/bench", bx, by, z(bx, by), face(bx, by, -3486, 704) + rng(bx, by, "br").uniform(-6, 6), 1.0))
    # bins at the path nodes
    for (bx, by) in [(-3489, 697), (-3465, 694), (-3509, 720)]:
        if ok(bx, by):
            out.append(("furniture/bin_steel", bx, by, z(bx, by), rng(bx, by, "bn").uniform(0, 360), 1.0))
    # a pair of grey containers where the court meets the bl. 12 access
    cx, cy = -3512, 668
    if ok(cx, cy, ("yard", "grass", "bare")) and not R.prop_blocks_lane("furniture/container", cx, cy, 20, 1):
        out.append(("furniture/container", cx, cy, z(cx, cy), 20, 1.0))
        out.append(("furniture/container", cx - 1.7, cy + .6, z(cx - 1.7, cy + .6), 24, 1.0))
    # bike racks by the bl. 12A door
    for (bx, by, rot) in [(-3517.5, 722.5, 8), (-3516, 725, 8)]:
        if ok(bx, by):
            out.append(("furniture/bike_rack", bx, by, z(bx, by), rot, 1.0))
    return out