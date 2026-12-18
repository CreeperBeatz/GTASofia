"""Hand-made details of cell c10_13 (ж.к. Лагера, the four tower blocks).

What the renders showed missing: the courtyards between the towers are bare dirt and
there is no footpath tying the tower staircases to the parking court.  We lay a gravel
courtyard over every bare-dirt patch and paved footpaths from each tower entrance to
the nearest parking area, with a bench or two along them.
"""
import math
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks.roads import in_lane

PAV = 0.10        # our footpaths: just under the shared pavement level (0.13)
GRV = 0.085       # gravel courtyard over the bare dirt (grass / yard drape at 0.06)
TOWERS = ("w167325849", "w167325830", "w167325838", "w167325832")


def _ent(b, e):
    """xy of an entrance, stepped 1.4 m out of the wall along the edge normal"""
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


def _clear(p0, p1, holes, step=1.0):
    """longest straight sub-segment of p0->p1 that stays 0.4 m clear of the holes"""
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


def _paths(cell):
    """paved footpath lines: tower entrance -> nearest parking, kept out of buildings"""
    bx = cell_box(cell)
    sf = surfaces(cell)
    park = sf.get("parking")
    holes = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    out = []
    if park is None:
        return out
    for b in D.in_cell("buildings", cell):
        if b["id"] not in TOWERS:
            continue
        for e in b.get("entrances") or []:
            p0 = _ent(b, e)
            if p0 is None or not bx.contains(Point(p0)):
                continue
            q = nearest_points(Point(p0), park)[0]
            line = _clear(p0, (q.x, q.y), holes)
            if line is not None and line.length > 4:
                out.append(line)
    return out


def build(cell, m, lod):
    if lod != 0:
        return
    bx = cell_box(cell)
    sf = surfaces(cell)
    # 1. gravel courtyard over the yard's soil patches (terrain paints yard as bare dirt)
    g = sf.get("yard")
    if g is not None:
        g2 = g.intersection(bx)
        if not g2.is_empty:
            m.drape("gravel", g2, GRV, step=6.0)
            r = rng(cell, "yard")
            x0, yy0, x1, yy1 = g2.bounds
            for _ in range(int(g2.area / 260)):
                p = Point(r.uniform(x0, x1), r.uniform(yy0, yy1)).buffer(r.uniform(4.0, 9.0)).intersection(g2)
                if p.area > 6:
                    m.drape("grass_dry", p, GRV + 0.012, step=4.0, color="#c9c2ac")
    # 2. footpaths tower -> parking
    for line in _paths(cell):
        m.drape("paving_slab", line.buffer(1.15, cap_style=1, join_style=1).intersection(bx), PAV, step=4.0)


_BENCHES = {}


def _bench_spots(cell):
    if cell not in _BENCHES:
        spots = []
        for line in _paths(cell):
            p = line.interpolate(line.length * 0.65)
            q = line.interpolate(min(line.length * 0.65 + 1.0, line.length))
            ang = math.degrees(math.atan2(q.y - p.y, q.x - p.x))
            for side in (1, -1):
                a = math.radians(ang + 90 * side)
                x, y = p.x + math.cos(a) * 2.3, p.y + math.sin(a) * 2.3
                if in_lane(x, y):
                    continue
                spots.append((x, y, ang - 90 * side))
        _BENCHES[cell] = spots[:6]
    return _BENCHES[cell]


def place(cell):
    for x, y, rot in _bench_spots(cell):
        yield "furniture/bench", x, y, ground(x, y) + PAV, rot, 1.0