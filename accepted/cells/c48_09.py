"""c48_09 - the south gate of the wholesale base: shop pavilion and the old three-storey
workshop block, with the yard, the car park and the foot of the wood behind. Worn paths
where the workers and the footballers walk, bins, benches by the yard, lamps on the road."""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c48_09"
BOX = (7800, 200, 8000, 400)
PAV = "w166203909"
BRICK = "w166204046"


def _free(cell):
    """Walking ground: yard / grass / industrial, minus buildings and car parks."""
    s = surfaces(cell)
    parts = [s[k] for k in ("yard", "grass", "industrial") if k in s]
    if not parts:
        return None
    g = unary_union(parts).intersection(sbox(*BOX))
    hs = [b.poly() for b in D.buildings if b.poly().intersects(g)]
    return g.difference(unary_union(hs).buffer(0.4)) if hs else g


def _z(x, y):
    return float(ground(x, y))


def _surf(x, y, cell):
    s = surfaces(cell)
    p = Point(x, y)
    for k in ("yard", "grass", "industrial", "parking", "pavement", "path_unpaved", "path_paved"):
        if k in s and s[k].contains(p):
            return k
    return None


def build(cell, m, lod):
    free = _free(cell)
    if free is None or free.is_empty:
        return
    # worn paths: pavilion door to the yard, workshop block to the yard / park,
    # and the desire line across the grass between car park and wood
    lines = [
        (LineString([(7808, 247), (7810, 258), (7822, 268)]), 1.8),
        (LineString([(7897, 221), (7905, 235), (7922, 246), (7938, 256)]), 2.0),
        (LineString([(7876, 266), (7895, 280), (7918, 300), (7940, 310)]), 1.6),
        (LineString([(7822, 268), (7850, 272), (7876, 266)]), 1.6),
    ]
    rj = rng(cell, "paths")
    for line, w in lines:
        c = list(line.coords)                                # worn paths wander: jitter the
        mid = [(x + rj.uniform(-1.2, 1.2), y + rj.uniform(-1.2, 1.2)) for x, y in c[1:-1]]
        g = free.intersection(LineString([c[0], *mid, c[-1]]).buffer(w / 2, cap_style=2, join_style=2))
        if not g.is_empty:
            m.drape("soil", g, .07, step=2.0)
    # a few worn patches / bare spots by the workshop door and the pavilion
    r = rng(cell, "wear")
    for (cx, cy) in ((7897, 220), (7808, 247), (7930, 252)):
        for _ in range(3):
            x = cx + r.uniform(-3, 3); y = cy + r.uniform(-3, 3)
            rr = r.uniform(.8, 1.8)
            ring = [(x + rr * math.cos(a) * r.uniform(.6, 1.4), y + rr * math.sin(a) * r.uniform(.6, 1.4))
                    for a in np.linspace(0, 2 * math.pi, 7, endpoint=False)]
            g = free.intersection(Polygon(ring))
            if not g.is_empty:
                m.drape("gravel", g, .05, step=2.0, color="#7d7a72")


def _ok(x, y, cell):
    if R.in_lane(x, y, margin=.4):
        p = R.push_out(x, y, gap=.8)
        if p is None:
            return None
        x, y = p
    for b in D.buildings:
        if b.cell == CELL and b.poly().buffer(-.3).contains(Point(x, y)):
            return None
    return x, y


def place(cell):
    # lamps: by the pavilion door, by the workshop door, by the car park, on the path across
    for x, y in ((7810, 262), (7897, 215), (7925, 255), (7848, 270)):
        p = _ok(x, y, cell)
        if p:
            yield "lights/lamp_steel", p[0], p[1], _z(*p), 0.0, 1.0
    # bins: pavilion door, workshop door, by the car park
    for x, y in ((7814, 260), (7899, 218), (7876, 264), (7936, 254)):
        p = _ok(x, y, cell)
        if p and _surf(p[0], p[1], cell) not in (None, "carriageway"):
            yield "furniture/bin_steel", p[0], p[1], _z(*p), 0.0, 1.0
    # benches: one by the yard facing the pitch, one by the car park
    for x, y, rot in ((7874, 262, 300), (7918, 313, 120)):
        p = _ok(x, y, cell)
        if p:
            yield "furniture/bench_iron", p[0], p[1], _z(*p), rot, 1.0