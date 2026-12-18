"""c-2_06 (Ovcha kupel south, streets Боряна / Бойчо Огнянов / Любляна):
a low quarter of 1-3 floor houses with big planted yards, a few 4-6 floor blocks on the
streets, garages and sheds behind. What the generic modules leave empty:
  - worn dirt paths from the house gates across the yard to the pavement,
  - concrete slabs at the gates,
  - benches on the pavement by the bus stops and under the street trees,
  - two clothes lines with laundry in the yards.
lod 0: paths + lines + slabs.  lod 1: paths only (cheap).  place(): benches.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes ---------------------------------------------------------------------
PATH_W = 1.0          # worn path width, m
PATH_DZ = 0.045       # above ground (under the 0.2 m check threshold)
PATH_STEP = 1.2
SLAB = (1.1, 0.7)     # concrete slab at the gate: along, across
POLE_H = 2.3          # clothes line poles
CLOTHES = 3           # pieces of laundry per line

SOFT = ("grass", "yard", "bare", "wood")            # surfaces a worn path may cross
HARD = ("pavement", "path_paved", "carriageway", "path_unpaved", "cycleway", "steps")


def _sf(cell):
    return surfaces(cell)


def _cls(sf, x, y):
    """Surface class at a point, or None."""
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p):
            return k
    return None


def _road_target(b):
    """Nearest point on a drivable carriageway to a building, plus its angle."""
    best, bd = None, 1e18
    for r in R.drivable():
        g = R.line(r)
        q = nearest_points(Point(*b["centre"]), g)[1]
        d = (q.x - b["centre"][0]) ** 2 + (q.y - b["centre"][1]) ** 2
        if d < bd:
            bd, best = d, (q.x, q.y)
    return best


def _gate(b, toward):
    """Point just outside the building outline in the direction `toward` (2-tuple)."""
    cx, cy = b["centre"]
    dx, dy = toward[0] - cx, toward[1] - cy
    L = math.hypot(dx, dy) or 1.0
    dx, dy = dx / L, dy / L
    poly = Polygon(b["ring"])
    # walk out from the centre until outside the footprint, then a little more
    for t in np.arange(0.5, 60, 0.25):
        x, y = cx + dx * t, cy + dy * t
        if not poly.contains(Point(x, y)):
            return (cx + dx * (t - 0.4), cy + dy * (t - 0.4)), (dx, dy)
    return (cx + dx * 8, cy + dy * 8), (dx, dy)


def _worn_path(m, sf, gate, toward, r):
    """A worn dirt ribbon from the gate to the first hard surface; returns True if drawn."""
    x, y = gate
    tx, ty = toward
    L = math.hypot(tx - x, ty - y)
    if L < 1.5 or L > 45:
        return False
    ux, uy = (tx - x) / L, (ty - y) / L
    pts = [(x, y)]
    bend = r.uniform(-0.25, 0.25)
    for s in np.arange(PATH_STEP, L, PATH_STEP):
        k = s / L
        # slight bow, more jitter near the middle where people shortcut
        off = bend * math.sin(math.pi * k) + r.uniform(-0.10, 0.10)
        px, py = x + ux * s - uy * off, y + uy * s + ux * off
        c = _cls(sf, px, py)
        if c in HARD or c is None:
            break
        pts.append((px, py))
    if len(pts) < 2:
        return False
    # only the part over soft ground, 4 cm above the terrain
    seg = [(a, b2) for a, b2 in zip(pts, pts[1:]) if _cls(sf, (a[0] + b2[0]) / 2, (a[1] + b2[1]) / 2) in SOFT]
    if not seg:
        return False
    for a, b2 in seg:
        za = ground(*a) + PATH_DZ
        zb = ground(*b2) + PATH_DZ
        dx, dy = b2[0] - a[0], b2[1] - a[1]
        l = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / l * PATH_W / 2, dx / l * PATH_W / 2
        m.quad("soil", (a[0] + nx, a[1] + ny, za), (b2[0] + nx, b2[1] + ny, zb),
               (b2[0] - nx, b2[1] - ny, zb), (a[0] - nx, a[1] - ny, za))
    return True


def _clothes_line(m, sf, x, y, ang, r):
    """Two wooden poles with a line and a few pieces of laundry between them."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    z = ground(x, y)
    half = 2.2
    ax, ay = x - ca * half, y - sa * half
    bx, by = x + ca * half, y + sa * half
    for px, py in ((ax, ay), (bx, by)):
        gz = ground(px, py)
        m.tube("wood", [(px, py, gz - 0.05), (px, py, gz + POLE_H)], 0.045, 5)
    za, zb = ground(ax, ay) + POLE_H, ground(bx, by) + POLE_H
    m.tube("metal_dark", [(ax, ay, za), ((ax + bx) / 2, (ay + by) / 2, (za + zb) / 2 - 0.12), (bx, by, zb)], 0.012, 4)
    cols = ["#c8c2b4", "#7a8894", "#b0562e", "#d9d2c0", "#5c6a72"]
    for i in range(CLOTHES):
        t = 0.2 + 0.6 * i / max(1, CLOTHES - 1) + r.uniform(-0.05, 0.05)
        px = ax + (bx - ax) * t
        py = ay + (by - ay) * t
        pz = za + (zb - za) * t - 0.12 * math.sin(math.pi * t)
        w, h = r.uniform(0.5, 0.8), r.uniform(0.6, 0.9)
        nx, ny = -sa * 0.02, ca * 0.02
        m.quad("fabric", (px - ca * w / 2 + nx, py - sa * w / 2 + ny, pz), (px + ca * w / 2 + nx, py + sa * w / 2 + ny, pz),
               (px + ca * w / 2 - nx, py + sa * w / 2 - ny, pz - h), (px - ca * w / 2 - nx, py - sa * w / 2 - ny, pz - h),
               r.choice(cols))


def build(cell, m, lod):
    sf = _sf(cell)
    bx = D.cells[cell]["bounds"]
    inside = box(bx[0] - 2, bx[1] - 2, bx[2] + 2, bx[3] + 2)

    # ---- worn paths from the house gates to the street
    if lod <= 1:
        for b in D.in_cell("buildings", cell):
            if b["kind"] not in ("house", "detached", "semidetached_house", "apartments", "yes", "residential"):
                continue
            if b["levels"] > 3:
                continue
            r = rng(b["id"], "path")
            toward = _road_target(b)
            if toward is None:
                continue
            gate, d = _gate(b, toward)
            if not inside.contains(Point(*gate)):
                continue
            _worn_path(m, sf, gate, toward, r)
            if lod == 0:                                   # concrete slab at the gate
                gz = ground(*gate)
                nx, ny = -d[1], d[0]
                a, w2 = SLAB
                m.quad("concrete", (gate[0] - d[0] * a / 2 - nx * w2 / 2, gate[1] - d[1] * a / 2 - ny * w2 / 2, gz + 0.06),
                       (gate[0] + d[0] * a / 2 - nx * w2 / 2, gate[1] + d[1] * a / 2 - ny * w2 / 2, gz + 0.06),
                       (gate[0] + d[0] * a / 2 + nx * w2 / 2, gate[1] + d[1] * a / 2 + ny * w2 / 2, gz + 0.06),
                       (gate[0] - d[0] * a / 2 + nx * w2 / 2, gate[1] - d[1] * a / 2 + ny * w2 / 2, gz + 0.06), "#b5b1a8")

    # ---- clothes lines in a few yards (lod 0 only)
    if lod == 0:
        spots = _yard_spots(sf, cell, 3)
        for i, (x, y, ang) in enumerate(spots):
            _clothes_line(m, sf, x, y, ang, rng(round(x * 10), round(y * 10), "line"))


def _yard_spots(sf, cell, n):
    """Free spots inside yards: far from buildings, out of the lanes, near a tree."""
    hs = shapely.union_all([Polygon(b["ring"]).buffer(3.0) for b in D.in_cell("buildings", cell)])
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 + 0.8, cap_style=2) for r in R.drivable()])
    yard = sf.get("yard")
    if yard is None or yard.is_empty:
        return []
    trees = [Point(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]
    cand = []
    x0, y0, x1, y1 = yard.bounds
    for x in np.arange(x0 + 3, x1, 3.0):
        for y in np.arange(y0 + 3, y1, 3.0):
            p = Point(x, y)
            if not yard.contains(p) or hs.contains(p) or lane.contains(p):
                continue
            if R.in_lane(x, y, 1.0):
                continue
            near = min((math.dist((x, y), (t.x, t.y)) for t in trees), default=1e9)
            if near > 12:
                continue
            road = nearest_points(p, shapely.union_all([R.line(r) for r in R.drivable()]))[1]
            ang = math.degrees(math.atan2(road.y - y, road.x - x)) + 90
            cand.append((x, y, ang, near))
    cand.sort(key=lambda c: c[3])
    out = []
    for c in cand:
        if all(math.dist((c[0], c[1]), (o[0], o[1])) > 25 for o in out):
            out.append(c)
        if len(out) == n:
            break
    return [(c[0], c[1], c[2]) for c in out]


def place(cell):
    """Benches: by the two bus stops on Любляна and under the street trees on Боряна."""
    sf = _sf(cell)
    pave = sf.get("pavement")
    if pave is None or pave.is_empty:
        return
    roads_g = shapely.union_all([R.line(r) for r in R.drivable() if r["kind"] in
                                 ("tertiary", "residential", "service", "unclassified")])
    used = []

    def bench_at(x, y):
        p = Point(x, y)
        if not pave.contains(p) or R.in_lane(x, y, 0.4):
            return None
        if any(math.dist((x, y), u) < 6 for u in used):
            return None
        q = nearest_points(p, roads_g)[1]
        if q is None:
            return None
        rot = math.degrees(math.atan2(q.y - y, q.x - x))
        used.append((x, y))
        return "furniture/bench_iron", x, y, ground(x, y) + 0.13, rot, 1.0

    # by the bus stops
    for p in D.points.get("bus_stop", []):
        if p["cell"] != cell:
            continue
        q = nearest_points(Point(p["x"], p["y"]), pave)[1]
        b = bench_at(q.x, q.y)
        if b:
            yield b
    # under the trees along Боряна (west half of the cell, south side of the street)
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell and p["x"] < -2060]
    for t in trees:
        if len(used) >= 7:
            break
        q = nearest_points(Point(t["x"], t["y"]), pave)[1]
        if q.distance(Point(t["x"], t["y"])) > 6:
            continue
        b = bench_at(q.x, q.y)
        if b:
            yield b