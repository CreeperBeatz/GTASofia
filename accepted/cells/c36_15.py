"""c36_15: courtyards of kv. Подуяне — the green strip between the 1960s brick rows, the houses of
Петър Богдан / Георги Пеячевич. What the generic modules leave empty: worn dirt paths the residents
actually walk across the grass, clothes lines in the courtyard gaps, benches under the mapped trees
beside the paths, a couple of bins. Everything sits on ground(x, y), nothing in a lane or in a building."""
import math
import shapely
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

BX = None

def _box(cell):
    return D.cells[cell]["bounds"]

# ------------------------------------------------------------------ worn paths (the grass gets cut across)
PATHS = [                                        # [x, y] rows: short cuts between the mapped path pieces
    [(5443, 1531), (5451, 1530), (5459, 1527)],
    [(5515, 1524), (5518, 1531), (5522, 1539)],
    [(5478, 1584), (5494, 1580), (5511, 1577)],
    [(5532, 1499), (5540, 1500), (5548, 1499)],
    [(5476, 1451), (5487, 1458), (5497, 1464)],
]

def _paths(m, cell, lod):
    for row in PATHS:
        g = shapely.LineString(row).buffer(.65, cap_style=2, join_style=2)
        m.drape("soil", g, .035, 4 if lod == 0 else 8, color="#c8bba2")

# ------------------------------------------------------------------ clothes lines in the courtyard gaps
LINES = [                                        # x, y, angle of the wire
    (5467, 1507, 100),
    (5540, 1556, 15),
    (5509, 1578, 25),
    (5522, 1459, 20),
]
CLOTH = ["#e9e7e1", "#b9c6d2", "#c99a8e", "#e0d8c2", "#9db3c9", "#d8d3c4", "#aebfae"]

def _clothes_line(m, x, y, ang, r):
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    z = ground(x, y); L, H = 7.0, 2.3
    for s in (-1, 1):
        m.box("metal", (x + ca * L / 2 * s, y + sa * L / 2 * s, z + H / 2), (.07, .07, H), ang, "#8f9294")
    n = 6; top = []
    for i in range(n + 1):
        t = i / n
        top.append((x + ca * L * (t - .5), y + sa * L * (t - .5), z + H - .22 * math.sin(math.pi * t)))
    m.tube("metal_dark", top, .012, 4, "#5a5c5e")
    for _ in range(r.randint(4, 6)):
        t = r.uniform(.08, .92); wd, ht = r.uniform(.7, 1.35), r.uniform(.65, 1.15)
        px, py = x + ca * L * (t - .5), y + sa * L * (t - .5)
        pz = z + H - .22 * math.sin(math.pi * t) - .04
        ax, ay, bx2, by2 = px - ca * wd / 2, py - sa * wd / 2, px + ca * wd / 2, py + sa * wd / 2
        m.quad("fabric", (ax, ay, pz), (bx2, by2, pz), (bx2, by2, pz - ht), (ax, ay, pz - ht), color=r.choice(CLOTH))

# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod > 1: return
    _paths(m, cell, lod)
    if lod: return
    for x, y, a in LINES:
        _clothes_line(m, x, y, a, rng(x, y, "line"))

# ------------------------------------------------------------------ place: benches under the trees beside the paths
def place(cell):
    S = surfaces(cell)
    paths = S.get("path_paved")
    if paths is None or paths.is_empty: return
    trees = sorted([p for p in D.points["tree"] if p.get("cell") == cell], key=lambda p: (p["y"], p["x"]))
    taken = []
    for p in trees:
        x, y = p["x"], p["y"]
        d = paths.distance(shapely.Point(x, y))
        if not (1.0 < d < 8.0): continue
        if len(taken) >= 30: break
        q = nearest_points(paths, shapely.Point(x, y))[1]
        ang = math.degrees(math.atan2(q.y - y, q.x - x))
        bx, by = x + 2.0 * math.cos(math.radians(ang)), y + 2.0 * math.sin(math.radians(ang))
        if R.in_lane(bx, by, .45): continue
        if any(math.dist((bx, by), t) < 8 for t in taken): continue
        taken.append((bx, by))
        z = ground(bx, by)
        paved = any(g is not None and g.contains(shapely.Point(bx, by)) for g in (paths, S.get("pavement"), S.get("steps")))
        r = rng(bx, by, "seat")
        out = ("furniture/bench_iron" if r.random() < .5 else "furniture/bench", bx, by, z + (.13 if paved else .06), ang + r.uniform(-6, 6), 1.0)
        yield out
        if r.random() < .55:                       # a bin within reach of the bench
            ox, oy = bx - 1.3 * math.sin(math.radians(ang)), by + 1.3 * math.cos(math.radians(ang))
            if not R.in_lane(ox, oy, .45):
                yield ("furniture/bin_steel", ox, oy, ground(ox, oy) + (.13 if paved else .06), r.uniform(0, 360), 1.0)