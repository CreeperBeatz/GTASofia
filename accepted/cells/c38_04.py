"""c38_04 - Iztok south-east: the old village part along Todor Stoyanov / Taras Shevchenko
(3-floor lime-wash houses with gardens and clothes lines), the 4-floor co-op blocks and the
14-floor towers 215/216/218, plus the school yard with the pitch at the south edge.

build(): worn dirt paths from the stair doors to the pavement, school-yard paths, clothes
 lines, one small fenced garden.  place(): benches, containers, shrubs.
"""
import math
import numpy as np
import shapely
import shapely.ops
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, surfaces, cell_box, rng
from ks import roads as R
from ks.mesh import Mesh, Wall

CELL = "c38_04"

PATH_DZ = 0.10          # worn soil paths sit over the yard/grass (0.06) and under pavement (0.13)
PATH_W = 1.25

SF = {}
BLD = None
BOX = None

def _init(cell):
    global SF, BLD, BOX
    SF = surfaces(cell)
    BOX = cell_box(cell)
    parts = [SF[k] for k in ("building",) if SF.get(k) is not None and not SF[k].is_empty]
    BLD = shapely.union_all(parts) if parts else Polygon()


def _ok(x, y, margin=.2):
    """True where nothing of mine may stand: not in a building, not in a traffic lane."""
    if BLD.contains(Point(x, y)):
        return False
    if R.in_lane(x, y, margin):
        return False
    return True


def _entrance_pts(b):
    """World (x, y) of every mapped entrance, shifted 0.5 m out of the wall."""
    pts = []
    ring = b["ring"]
    for e in b.get("entrances", []):
        i = e.get("edge", 0)
        p, q = ring[i], ring[(i + 1) % len(ring)]
        t = e.get("at", 0) / max(1e-6, math.dist(p, q))
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        n = b["edges"][i].get("normal") or (0, 0)
        pts.append((x + n[0] * .5, y + n[1] * .5))
    if not pts:
        e = b.main_edge()
        p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        x, y = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        n = e.get("normal") or (0, 0)
        pts.append((x + n[0] * .5, y + n[1] * .5))
    return pts


def _worn_path(m, e, t, w=PATH_W):
    line = LineString([e, t])
    q = line.buffer(w / 2, cap_style=1)
    car = SF.get("carriageway")
    if car is not None and not car.is_empty:
        q = q.difference(car.buffer(0.25))
    q = q.difference(BLD.buffer(0.05)).intersection(BOX)
    if q.is_empty:
        return
    parts = [g for g in (q.geoms if hasattr(q, "geoms") else [q]) if g.area > 1.0]
    for g in parts:
        m.drape("soil", g, PATH_DZ, 2.0, "#b3a184")


def _target(e):
    """Nearest open-space point: courtyard green first, then the pavement side."""
    p = Point(*e)
    for keys in (("yard", "grass", "playground", "pitch"), ("pavement", "path_paved", "parking")):
        g = [SF[k] for k in keys if SF.get(k) is not None and not SF[k].is_empty]
        if not g:
            continue
        u = shapely.union_all(g)
        q = shapely.ops.nearest_points(p, u)[1]
        d = math.dist(e, (q.x, q.y))
        if keys[0] in ("yard", "grass") and d < 45:
            return (q.x, q.y)
        if d < 60:
            return (q.x, q.y)
    return None


def worn_paths(m, bids):
    for bid in bids:
        for e in _entrance_pts(D.by_id[bid]):
            t = _target(e)
            if t:
                _worn_path(m, e, t)


# ---------------------------------------------------------------- courtyard bits
def clothes_line(m, a, b, n_cloth=3, seed="cl"):
    """Two steel poles and a wire with a few muted cloths: the yard staple."""
    if not (_ok(*a) and _ok(*b)):
        return
    za, zb = ground(*a), ground(*b)
    for (x, y), z in ((a, za), (b, zb)):
        m.tube("metal_dark", [(x, y, z), (x, y, z + 2.0)], 0.03, 5, color="#6e6b66")
    r = rng(CELL, seed)
    m.tube("metal_dark", [(a[0], a[1], za + 1.85), (b[0], b[1], zb + 1.85)], 0.012, 4, color="#55524d")
    cols = ["#d8d4cc", "#8fa3b8", "#b8574d", "#e0d8c0", "#7d8fa0"]
    for i in range(n_cloth):
        t = (i + 1) / (n_cloth + 1) + r.uniform(-0.06, 0.06)
        if not (0.12 < t < 0.88):
            continue
        x = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t + 1.85
        w, h = r.uniform(0.7, 1.1), r.uniform(0.8, 1.2)
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        dx, dy = math.cos(ang) * w / 2, math.sin(ang) * w / 2
        sag = r.uniform(0.05, 0.15)
        m.quad("fabric", (x - dx, y - dy, z), (x + dx, y + dy, z),
               (x + dx * 0.9, y + dy * 0.9, z - h + sag), (x - dx * 0.9, y - dy * 0.9, z - h + sag),
               color=r.choice(cols))


def yard_fence(m, ring, gate=None, h=0.9, seed="f"):
    """Low wire fence: steel posts every 2.4 m and two thin rails; gate = gap centre."""
    r = rng(CELL, seed)
    pts = list(ring)
    for i in range(len(pts)):
        p, q = pts[i], pts[(i + 1) % len(pts)]
        L = math.dist(p, q)
        if L < 0.4:
            continue
        n = max(1, int(L / 2.4))
        for k in range(n + 1):
            t = k / n
            x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            if gate and math.dist((x, y), gate) < 1.1:
                continue
            if not _ok(x, y, .1):
                continue
            m.box("metal_dark", (x, y, ground(x, y) + h / 2), (0.05, 0.05, h), 0, color="#7c7973")
        segs = [(0.0, 1.0)]
        if gate:
            tp = ((gate[0] - p[0]) * (q[0] - p[0]) + (gate[1] - p[1]) * (q[1] - p[1])) / (L * L)
            if 0 < tp < 1:
                segs = [(0.0, max(0.0, tp - 0.9 / L)), (min(1.0, tp + 0.9 / L), 1.0)]
        for u0, u1 in segs:
            if u1 - u0 < 0.05:
                continue
            x0, y0 = p[0] + (q[0] - p[0]) * u0, p[1] + (q[1] - p[1]) * u0
            x1, y1 = p[0] + (q[0] - p[0]) * u1, p[1] + (q[1] - p[1]) * u1
            if not (_ok(x0, y0, .1) and _ok(x1, y1, .1)):
                continue
            for zz in (0.45, h - 0.08):
                m.tube("metal_dark", [(x0, y0, ground(x0, y0) + zz), (x1, y1, ground(x1, y1) + zz)], 0.012, 4, color="#8a8781")


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 0:
        return
    _init(cell)
    worn_paths(m, [
        "w166205174", "w166205170", "w166205169",          # towers 218/216/215
        "w166205439", "w166205416", "w166204051", "w166204033",
        "w207086229", "w207086226", "w166204341", "w166205278",
        "w207905452", "w207905445", "w207087952", "w207961304", "w207086237", "w211898350",
        "w166205233", "w166205454",
    ])
    # school yard: paths from the school block to the pitch and to the west playground
    for a, b in [((5962, -772), (5936, -777)), ((5936, -777), (5917, -786)), ((5917, -786), (5898, -782)),
                 ((5962, -782), (5930, -795)), ((5930, -795), (5880, -796)), ((5880, -796), (5862, -790))]:
        _worn_path(m, a, b, 1.6)
    # kindergarten yard path
    _worn_path(m, (5874, -752), (5856, -764), 1.4)
    # clothes lines in the old houses' yards (Todor Stoyanov side)
    clothes_line(m, (5818, -756), (5825, -756), 3, "cl1")
    clothes_line(m, (5806, -719), (5811, -718), 2, "cl2")
    clothes_line(m, (5932, -696), (5927, -695), 3, "cl3")
    # small fenced garden, low wire, gate on the house side
    yard_fence(m, [(5806, -672), (5816, -672), (5816, -665), (5806, -665)], gate=(5811, -672), seed="g1")


def place(cell):
    _init(cell)
    z = lambda x, y: float(ground(x, y))
    r = rng(CELL, "place")
    # benches: school yard, kindergartens, block courtyards
    for x, y, rot in [(5944, -772, 90), (5930, -780, 200), (5860, -786, 90), (5877, -757, 0),
                      (5902, -708, 90), (5946, -662, 0), (5852, -741, 90)]:
        if not _ok(x, y):
            continue
        yield "furniture/bench_iron" if r.random() < .5 else "furniture/bench", x, y, z(x, y) + .13, rot + r.uniform(-6, 6), 1.0
    # containers at the block groups
    for x, y, rot in [(5879, -702, 90), (5948, -757, 90), (5851, -660, 0)]:
        if _ok(x, y):
            yield "furniture/container", x, y, z(x, y), rot, 1.0
    # shrubs in the fenced garden and by the houses
    for x, y in [(5808, -670), (5813, -668), (5809, -667), (5808, -738), (5814, -740), (5810, -736)]:
        if _ok(x, y):
            yield "trees/shrub", x, y, z(x, y), r.uniform(0, 360), r.uniform(.8, 1.2)