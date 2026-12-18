"""Hand-made details of cell c10_14 (the ravine below ж.к. Лагера).

Bottom of the slope: old garage rows on the rim, the former railway station, a hostel
in an old industrial hall and an office block on the valley floor.  The renders showed
garage doors opening straight onto dirt and entrances without any apron: we lay gravel
aprons along the garage road-walls and gravel paths from the three entrances to the
nearest carriageway, plus a bench or two where people would stand and look at the ravine.
"""
import math
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks.roads import in_lane

GRV = 0.085       # gravel aprons over grass / yard (0.06)
GARAGES = ("w167324124", "w167323893")
ENTRIES = ("w167324304", "w854140261", "w312224799")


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


def _road_edge(b):
    """the edge with the smallest road_dist: where utility doors go"""
    best, bd = None, 1e18
    for e in b.get("edges") or []:
        d = e.get("road_dist")
        if d is not None and d < bd:
            best, bd = e, d
    return best


def build(cell, m, lod):
    if lod != 0:
        return
    bx = cell_box(cell)
    sf = surfaces(cell)
    road = sf.get("carriageway")
    holes = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    for b in D.in_cell("buildings", cell):
        if b["id"] in GARAGES:
            e = _road_edge(b)
            if e is None:
                continue
            R = b["ring"]; n = len(R)
            a, c = R[e["i"] % n], R[(e["i"] + 1) % n]
            nx, ny = e["normal"]; mm = math.hypot(nx, ny) or 1.0
            p0 = (a[0] + nx / mm * 0.3, a[1] + ny / mm * 0.3)
            p1 = (c[0] + nx / mm * 0.3, c[1] + ny / mm * 0.3)
            line = LineString([p0, p1])
            g = line.buffer(2.2, cap_style=1, join_style=1).intersection(bx)
            if not g.is_empty:
                m.drape("gravel", g, GRV, step=4.0)
        elif b["id"] == "w854140261":
            # small paved plaza in front of the office vestibule
            for ent in b.get("entrances") or []:
                p0 = _ent(b, ent)
                if p0 is None or in_lane(p0[0], p0[1]):
                    continue
                g = Point(p0).buffer(2.6).intersection(bx)
                if not g.is_empty:
                    m.drape("paving_slab", g, 0.10, step=4.0)
        elif b["id"] in ENTRIES and road is not None:
            for ent in b.get("entrances") or []:
                p0 = _ent(b, ent)
                if p0 is None or not bx.contains(Point(p0)):
                    continue
                q = nearest_points(Point(p0), road)[0]
                L = math.hypot(q.x - p0[0], q.y - p0[1])
                if L < 2 or L > 60:
                    continue
                npts = max(2, int(L))
                best, cur = [], []
                for i in range(npts + 1):
                    p = Point(p0[0] + (q.x - p0[0]) * i / npts, p0[1] + (q.y - p0[1]) * i / npts)
                    if any(h.distance(p) < 0.4 for h in holes):
                        if len(cur) > len(best):
                            best = cur
                        cur = []
                    else:
                        cur.append((p.x, p.y))
                if len(cur) > len(best):
                    best = cur
                if len(best) >= 2:
                    line = LineString(best)
                    g = line.buffer(0.9, cap_style=1, join_style=1).intersection(bx)
                    if not g.is_empty:
                        m.drape("gravel", g, GRV, step=4.0)


_BENCHES = {}


def _bench_spots(cell):
    if cell not in _BENCHES:
        spots = []
        for b in D.in_cell("buildings", cell):
            if b["id"] not in ("w312224799", "w854140261"):
                continue
            for ent in b.get("entrances") or []:
                p = _ent(b, ent)
                if p is None:
                    continue
                cx, cy = b["centre"]
                dx, dy = p[0] - cx, p[1] - cy
                mlen = math.hypot(dx, dy) or 1.0
                x, y = p[0] + dx / mlen * 3.2, p[1] + dy / mlen * 3.2
                if in_lane(x, y):
                    continue
                rot = math.degrees(math.atan2(y - cy, x - cx))   # +x faces away from the building
                spots.append((x, y, rot))
        _BENCHES[cell] = spots[:3]
    return _BENCHES[cell]


def place(cell):
    for x, y, rot in _bench_spots(cell):
        yield "furniture/bench", x, y, ground(x, y) + GRV, rot, 1.0