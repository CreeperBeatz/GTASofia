"""c46_17 - village fringe of Hristo Botev northwest: single-storey lime-washed houses
with big dusty yards, a garage co-op, two small workshops and a broad grass common
crossed by the dirt tracks people actually walk. Nothing invented: only worn paths,
firewood, a transformer hut and a few parked cars in the yard.

lod 0: paths, woodpiles, transformer.   lod 1: paths only.   place(): cars.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c46_17"

# worn footpaths: [(points, width m)].  All verified clear of buildings, lanes and
# the old industrial compound fence (paths stay on one side of that fence line).
PATHS = [
    ([(7520, 1952), (7502, 1949), (7486, 1951), (7472, 1950)], 1.3),   # 528-ма houses -> garage yard, over the dusty strip
    ([(7532, 1918), (7518, 1898), (7508, 1872), (7502, 1846), (7499, 1820), (7498, 1803)], 1.5),  # main track over the common
    ([(7545, 1832), (7531, 1818), (7517, 1806), (7512, 1802)], 1.2),   # south houses -> south exit
]

# transformer hut near the garage cluster (x, y, rot deg)
TRANSFORMER = [(7444.5, 1943.0, 15.0)]


def _jitter(pts, r, amp=1.6):
    """Small deterministic bends so tracks do not look ruled."""
    out = [pts[0]]
    for p in pts[1:-1]:
        out.append((p[0] + r.uniform(-amp, amp), p[1] + r.uniform(-amp, amp)))
    out.append(pts[-1])
    return out


def build(cell, m, lod):
    r = rng(cell, "detail")
    # --- worn dirt paths (soil on grass/yard, a few cm above it)
    for i, (pts, w) in enumerate(PATHS):
        line = LineString(_jitter(list(pts), rng(cell, "path", i)))
        g = line.buffer(w / 2, cap_style=2, join_style=1)
        m.drape("soil", g, dz=0.09 if lod == 0 else 0.08, step=2 if lod == 0 else 4)
    if lod > 0:
        return
    _woodpiles(m, rng(cell, "wood"))
    _transformers(m)


def _woodpiles(m, r):
    """Firewood: two courses of logs under a few boards, by three houses."""
    spots = [(7546.5, 1937.0, 20.0), (7586.0, 1951.0, -70.0), (7448.0, 1944.0, 60.0)]
    for x, y, rot in spots:
        z = ground(x, y)
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        for course in range(2):
            n = 5 - course
            for k in range(n):
                off = (k - (n - 1) / 2) * 0.26
                px, py = x + ca * off, y + sa * off
                pz = z + 0.13 + course * 0.24
                m.tube("bark", [(px - ca * 0.62, py - sa * 0.62, pz), (px + ca * 0.62, py + sa * 0.62, pz)], 0.125, 6)
        # two stakes at the ends
        for s in (-1, 1):
            px, py = x + ca * s * 0.85, y + sa * s * 0.85
            m.tube("wood", [(px, py, z), (px, py, z + 0.75)], 0.045, 5)


def _transformers(m):
    """Small grey concrete hut with a lid overhang, like the ones on Sofia's lot edges."""
    for x, y, rot in TRANSFORMER:
        z = ground(x, y)
        m.box("concrete", (x, y, z + 0.95), (1.5, 1.1, 1.9), rot=rot, color="#b2aea5")
        m.box("concrete", (x, y, z + 1.94), (1.66, 1.26, 0.08), rot=rot, color="#9d9a92")
        # ventilation louvre strip
        a = math.radians(rot)
        vx, vy = x + math.cos(a) * 0.76, y + math.sin(a) * 0.76
        m.box("metal_dark", (vx, vy, z + 1.35), (0.06, 0.7, 0.5), rot=rot, color="#666c72")


# ---------------------------------------------------------------- props
def place(cell):
    """A few cars standing in the garage yard (not on any lane) and one by the workshop."""
    r = rng(cell, "cars")
    names = ["punto", "hatch", "logan", "wagon", "compact", "saloon", "hatch5", "suzuki", "vaz", "minivan"]
    # along the garage's SE long side, offset into the yard
    a = np.array([7453.0, 1948.4]); b = np.array([7471.7, 1987.1])
    d = b - a; L = float(np.hypot(*d)); u = d / L; perp = np.array([u[1], -u[0]])
    rot = math.degrees(math.atan2(u[1], u[0]))
    taken = []
    for t in (7.0, 12.5, 18.0, 24.0, 29.0):
        if r.random() < 0.18:
            continue
        p = a + u * t + perp * (4.6 + r.uniform(-0.3, 0.5))
        x, y = float(p[0]), float(p[1])
        if R.in_lane(x, y, 1.0):
            continue
        q = Point(x, y).buffer(1.4)
        if any(q.distance(t2) < 2.0 for t2 in taken):
            continue
        if not _clear(x, y, 2.4):
            continue
        taken.append(q)
        yield "vehicles/" + r.choice(names), x, y, ground(x, y), rot + r.uniform(-4, 4), 1.0
    # one van by the workshop on 528-ма
    x, y = 7492.5, 1976.0
    if not R.in_lane(x, y, 1.0) and _clear(x, y, 2.6):
        yield "vehicles/ducato", x, y, ground(x, y), 214.0, 1.0


_B = None
def _clear(x, y, rad):
    """No building, no fence line, no tree within rad."""
    global _B
    if _B is None:
        polys = [Polygon(b["ring"]) for b in D.in_cell("buildings", CELL)]
        lines = [LineString(l["pts"]) for l in D.in_cell("lines", CELL)]
        trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == CELL]
        _B = (polys, lines, trees)
    polys, lines, trees = _B
    p = Point(x, y)
    if any(q.distance(p) < rad for q in polys):
        return False
    if any(l.distance(p) < rad * 0.6 for l in lines):
        return False
    if any(math.hypot(tx - x, ty - y) < rad for tx, ty in trees):
        return False
    return True