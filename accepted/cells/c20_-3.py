"""c20_-3: the three fountains of the plaza at the metro, the fence of the building
site between Милчо Левиев and the offices, benches and bike racks at the metro mouth."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng
from ks import roads as R

BOX = (2200.0, -2200.0, 2400.0, -2000.0)
GRANITE = "#8f8b86"
WATER = "#4d7c94"
FENCE = "#7d8a92"
FENCE_D = "#5d666d"


def _cellpoly():
    x0, y0, x1, y1 = BOX
    return Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def _fountain(m, x, y, r, lod):
    """Octagonal stone basin with water and a small spout, like the plaza fountains."""
    z = ground(x, y)
    ring = [(x + r * math.cos(a), y + r * math.sin(a))
            for a in [2 * math.pi * k / 8 + math.pi / 8 for k in range(8)]]
    if lod >= 1:
        m.prism("stone", ring, z, z + .5, color=GRANITE)
        return
    m.prism("stone", ring, z, z + .5, color=GRANITE, top=False)
    m.prism("stone", [(x + (r - .18) * math.cos(a), y + (r - .18) * math.sin(a))
                      for a in [2 * math.pi * k / 8 + math.pi / 8 for k in range(8)]],
            z + .5, z + .62, color=GRANITE)                      # rim step, no top: water shows through
    m.polygon("water", [(x + (r - .2) * math.cos(a), y + (r - .2) * math.sin(a))
                        for a in [2 * math.pi * k / 8 + math.pi / 8 for k in range(8)]], z + .42, color=WATER)
    m.revolve("stone", [(0.15, 0.0), (0.12, .25), (0.11, .45)], (x, y, z + .5), 8, GRANITE)
    m.revolve("stone", [(0.4, .45), (0.38, .52), (0.12, .6), (0.04, .62)], (x, y, z + .5), 10, GRANITE)
    m.tube("water", [(x, y, z + 1.1), (x, y, z + 1.35)], .03, 5, color=WATER)


def _fence(m, pts, gate_at=None, gate_w=3.5, skip=None):
    """Construction fence: posts every 3 m, a sheet panel between them; one gap for the gate.
    skip(point) True drops a bay (traffic lane, building footprint)."""
    ring = list(pts) + [pts[0]]
    for i in range(len(ring) - 1):
        a, b = ring[i], ring[i + 1]
        L = math.dist(a, b)
        if L < 2.5:
            continue
        n = max(1, int(L // 3.0))
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            p, q = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0), \
                   (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            if gate_at and math.dist(mid, gate_at) < gate_w / 2:
                continue
            if skip and any(skip(pt) for pt in (p, mid, q)):
                continue
            zp, zq = ground(*p), ground(*q)
            m.box("metal", (p[0], p[1], zp + 1.05), (.07, .07, 2.1), 0, color=FENCE_D)
            m.quad("metal", (p[0], p[1], zp + .35), (q[0], q[1], zq + .35),
                   (q[0], q[1], zq + 2.0), (p[0], p[1], zp + 2.0), color=FENCE)
            m.quad("metal", (q[0], q[1], zp + .35), (p[0], p[1], zp + .35),
                   (p[0], p[1], zp + 2.0), (q[0], q[1], zq + 2.0), color=FENCE)


def build(cell, m, lod):
    cellbox = _cellpoly()
    for a in D.in_cell("areas", cell):
        if a["kind"] == "amenity=fountain":
            g = Polygon(a["ring"], a["holes"])
            c = g.centroid
            if cellbox.intersects(g):
                _fountain(m, c.x, c.y, math.sqrt(a["area"] / math.pi) * .78, lod)
    for a in D.in_cell("areas", cell):
        if a["kind"] == "landuse=construction":
            g = Polygon(a["ring"], a["holes"]).intersection(cellbox)
            if g.is_empty:
                continue
            for part in (g.geoms if hasattr(g, "geoms") else [g]):
                if part.geom_type != "Polygon" or part.area < 200:
                    continue
                bp = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
                _fence(m, list(part.exterior.coords), gate_at=(2302.5, -2089.0),
                       skip=lambda pt: R.in_lane(pt[0], pt[1], .6) or any(g.contains(Point(*pt)) for g in bp))


def place(cell):
    out = []
    for x, y, rot in ((2268, -2072, 250), (2268, -2084, 250), (2258, -2064, 160)):
        if R.in_lane(x, y, .3):
            q = R.push_out(x, y, .6)
            if q is None:
                continue
            x, y = q
        out.append(("furniture/bench", x, y, ground(x, y) + .13, rot, 1.0))
    for x, y in ((2271, -2075), (2272, -2081)):
        out.append(("furniture/bike_rack", x, y, ground(x, y) + .13, 90, 1.0))
    out.append(("furniture/bin_steel", 2274, -2076, ground(2274, -2076) + .13, 0, 1.0))
    return out