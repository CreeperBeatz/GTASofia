"""c40_02 - service yard behind the commercial strip: Kaufland box, the mirror-glass
Bernard Iztok Tower with its ground-floor cafe, a hospital wing, parking and footways.

Nothing in the shared modules puts anything here but fences and gates, so this
file adds: two EV charging posts at the corner of the service booth, a worn
footpath from the car park to the pharmacy door, bins and a bench in the yard
strip by the cafe door on the tower, and containers screened in the yard behind
Kaufland. The cafe door faces straight onto the service road, so no terrace can
stand there; the lift gates and the bike parking are already handled by shared
modules.
"""
import math

from shapely.geometry import Point, LineString

from ks import Mesh, Wall, D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- named sizes
PATH_W = 1.8
Z_WORN = 0.08                    # gravel footpath just above grass (0.06)
EV_H = 1.35


def _pts(cell, kind):
    return [p for p in D.points.get(kind, ()) if p["cell"] == cell]


def _class_at(sf, x, y):
    pt = Point(x, y)
    for cls, g in sf.items():
        if g.contains(pt):
            return cls
    return None


def _nearest(g, pt):
    """Nearest point on the boundary of a (Multi)Polygon geometry."""
    best, bd = None, 1e9
    for gm in (g.geoms if hasattr(g, "geoms") else [g]):
        if gm.geom_type != "Polygon":
            continue
        q = gm.exterior.interpolate(gm.exterior.project(pt))
        d = math.hypot(q.x - pt.x, q.y - pt.y)
        if d < bd:
            best, bd = q, d
    return best


_BAD = ("building", "cut", "carriageway", "tram_bed", "water", "steps")


def _edge_point(b, idx, t):
    ring = b["ring"]
    p, q = ring[idx], ring[(idx + 1) % len(ring)]
    lx, ly = q[0] - p[0], q[1] - p[1]
    n = math.hypot(lx, ly) or 1.0
    lx, ly = lx / n, ly / n
    return (p[0] + lx * t, p[1] + ly * t), (lx, ly), (ly, -lx)


def _ev_posts(m, cell, sf):
    """Two charging posts at the corner of the little service booth, off the wall."""
    b = D.by_id["w503537921"]
    ring = b["ring"]
    v = min(ring, key=lambda p: math.hypot(p[0] - 6372.7, p[1] + 1131.0))
    i = ring.index(v)
    gz = ground(v[0], v[1])
    for k in (0, -1):
        p, q = ring[(i + k) % len(ring)], ring[(i + k + 1) % len(ring)]
        lx, ly = q[0] - p[0], q[1] - p[1]
        n = math.hypot(lx, ly) or 1.0
        nx, ny = ly / n, -lx / n                  # outward for a ccw outline
        px, py = v[0] + nx * 2.2, v[1] + ny * 2.2
        if not _free(sf, px, py):
            continue
        ang = math.degrees(math.atan2(ly, lx))
        m.box("metal_dark", (px, py, gz + EV_H / 2 - 0.1), (0.35, 0.3, EV_H), ang, "#4a4e50")
        m.box("flat", (px - nx * 0.16, py - ny * 0.16, gz + 0.95), (0.24, 0.03, 0.34), ang, "#20242a")
        m.box("flat", (px - nx * 0.16, py - ny * 0.16, gz + 1.18), (0.24, 0.03, 0.06), ang, "#3f9b5f")


def _worn_path(m, cell, sf):
    """Gravel footpath from the nearest hard surface to the pharmacy door."""
    door = (6232.3, -1179.9)                       # pharmacy door, from the data
    best, bd = None, 1e9
    for cls in ("pavement", "path_paved", "parking", "path_unpaved"):
        g = sf.get(cls)
        if g is None or g.is_empty:
            continue
        q = _nearest(g, Point(door))
        if q is None:
            continue
        d = math.hypot(q.x - door[0], q.y - door[1])
        if d < bd:
            best, bd = q, d
    if best is None or bd > 60:
        return
    line = LineString([door, ((door[0] + best.x) / 2, (door[1] + best.y) / 2 + 1.2), (best.x, best.y)])
    poly = line.buffer(PATH_W / 2, cap_style=2)
    for cls in ("pavement", "path_paved", "path_unpaved", "parking", "building"):
        g = sf.get(cls)
        if g is not None and not g.is_empty:
            poly = poly.difference(g)
    if poly.is_empty:
        return
    m.drape("gravel", poly, Z_WORN, 2.0)


def _free(sf, x, y):
    c = _class_at(sf, x, y)
    return c is not None and c not in _BAD and not R.in_lane(x, y, 0.2)


def build(cell, m, lod):
    if lod:
        return                                   # yard furniture is invisible from far
    sf = surfaces(cell)
    _ev_posts(m, cell, sf)
    _worn_path(m, cell, sf)


def place(cell):
    """Containers screened in the yard behind Kaufland; bins by the cafe deck."""
    sf = surfaces(cell)
    out = []
    k = D.by_id["w1344531907"]
    xs = [p[0] for p in k["ring"]]
    ys = [p[1] for p in k["ring"]]
    cx = (min(xs) + max(xs)) / 2
    ymax = max(ys)
    r = rng(cell, "containers")
    for dx in (-7.0, -1.0, 5.0):
        x, y = cx + dx, ymax + 6.0 + r.uniform(-1.0, 1.0)
        cls = _class_at(sf, x, y)
        if cls in _BAD or cls not in ("yard", "industrial", "bare", "parking"):
            continue
        if R.in_lane(x, y, 0.0):
            continue
        name = "furniture/container" if r.random() < 0.6 else "furniture/container_green"
        out.append((name, round(x, 2), round(y, 2), round(ground(x, y), 2), round(r.uniform(0, 30), 1), 1.0))
    # bins and a bench in the narrow yard strip by the cafe door on the tower
    b = D.by_id["w225238742"]
    base, d, n = _edge_point(b, 6, 7.47)
    for name, su, sv in (("furniture/bin_steel", -1.2, 1.5), ("furniture/bin_steel", 1.2, 1.5),
                         ("furniture/bench", 0.0, 1.2)):
        x, y = base[0] + n[0] * sv + d[0] * su, base[1] + n[1] * sv + d[1] * su
        if not _free(sf, x, y):
            continue
        rot = math.degrees(math.atan2(-n[1], -n[0]))
        out.append((name, round(x, 2), round(y, 2), round(ground(x, y) + 0.13, 2), round(rot, 1), 1.0))
    return out