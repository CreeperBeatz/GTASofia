"""Hand-made details of cell c11_13 (ж.к. Лагера, the panels and the small park).

The park between бл.46 / бл.47 / бл.54 has playgrounds and benches in the data but no
path joining them: we drape a footpath ring inside the park plus spurs from the three
panel-block entrances, and stand a few benches on the ring looking at the green.
"""
import math
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks.roads import in_lane

PAV = 0.10        # just under the shared pavement level (0.13)
PARK = (441, 1032, 542, 1120)          # leisure=park area from the data
PANELS = ("w167325935", "w167325942", "w167326023")
CX, CY = 491.5, 1076.0                 # park centre
RX, RY = 33.0, 26.0                    # ring path ellipse


def _ent(b, e):
    R = b["ring"]; n = len(R)
    a, c = R[e["edge"] % n], R[(e["edge"] + 1) % n]
    L = math.hypot(c[0] - a[0], c[1] - a[1])
    if L < 1e-6:
        return None
    t = max(0.0, min(float(e.get("at", L / 2)), L)) / L
    x, y = a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t
    nx, ny = e.get("normal") or (0.0, 0.0)
    m = math.hypot(nx, ny)
    if m < 1e-6:
        return None
    return (x + nx / m * 1.4, y + ny / m * 1.4)


def _ring():
    pts = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        pts.append((CX + RX * math.cos(a), CY + RY * math.sin(a)))
    pts.append(pts[0])
    return LineString(pts)


def _clear(p0, p1, holes, step=1.0):
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    n = max(2, int(L / step))
    best, cur = [], []
    for i in range(n + 1):
        p = Point(p0[0] + (p1[0] - p0[0]) * i / n, p0[1] + (p1[1] - p0[1]) * i / n)
        if any(h.distance(p) < 0.4 for h in holes):
            if len(cur) > len(best):
                best = cur
            cur = []
        else:
            cur.append((p.x, p.y))
    if len(cur) > len(best):
        best = cur
    return LineString(best) if len(best) >= 2 else None


def build(cell, m, lod):
    if lod != 0:
        return
    bx = cell_box(cell)
    holes = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    ring = _ring()
    rp = ring.buffer(1.35, cap_style=1, join_style=1).intersection(bx)
    for h in holes:
        rp = rp.difference(h)
    m.drape("paving_slab", rp, PAV, step=4.0)
    for b in D.in_cell("buildings", cell):
        if b["id"] not in PANELS:
            continue
        for e in b.get("entrances") or []:
            p0 = _ent(b, e)
            if p0 is None or not bx.contains(Point(p0)):
                continue
            q = ring.interpolate(ring.project(Point(p0)))
            line = _clear(p0, (q.x, q.y), holes)
            if line is not None and line.length > 3:
                m.drape("path_paved", line.buffer(1.05, cap_style=1, join_style=1).intersection(bx), PAV, step=4.0)


_BENCHES = {}


def _bench_spots(cell):
    if cell not in _BENCHES:
        spots = []
        holes = [Polygon(b["ring"]).buffer(1.0) for b in D.in_cell("buildings", cell)]
        for deg in (35, 80, 125, 160, 215, 305):
            a = math.radians(deg)
            x, y = CX + (RX + 1.8) * math.cos(a), CY + (RY + 1.8) * math.sin(a)
            if in_lane(x, y) or any(h.contains(Point(x, y)) for h in holes):
                continue
            rot = math.degrees(math.atan2(CY - y, CX - x))
            spots.append((x, y, rot))
        _BENCHES[cell] = spots
    return _BENCHES[cell]


def place(cell):
    for x, y, rot in _bench_spots(cell):
        yield "furniture/bench", x, y, ground(x, y) + PAV, rot, 1.0