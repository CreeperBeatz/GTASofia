"""c37_-24: villa quarter off Арх. Никола Лазаров / Арх. Георги Духтев. Old and new houses
with deep gardens; the thing the generic modules leave empty is the worn path from every
front door to the pavement, a car or two on the drive, and a bench under the trees where
the street bends by the wood."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as RO


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _front(b, roads):
    """(road_dist, mid, outward unit normal, angle deg, length) of the street facade: the longest
    free wall among those within 8 m of the closest wall-to-road distance."""
    R = b["ring"]                                                   # rings are stored ccw, edge i matches
    E = {e["i"]: e for e in b.get("edges") or []}
    cand = []
    for i in range(len(R)):
        e = E.get(i)
        if e and e.get("party", 0) > .5:
            continue
        p, q = np.asarray(R[i], float), np.asarray(R[(i + 1) % len(R)], float)
        L = float(np.hypot(*(q - p)))
        if L < 2.0:
            continue
        mid = (p + q) / 2
        rd = min((ln.distance(Point(mid)) for _, ln in roads), default=99.0)
        d = (q - p) / L
        n = np.array([d[1], -d[0]])
        cand.append((rd, mid, n, math.degrees(math.atan2(d[1], d[0])), L))
    if not cand:
        return None
    mn = min(c[0] for c in cand)
    return max((c for c in cand if c[0] <= mn + 8.0), key=lambda c: c[4])


def _roads():
    return [(r, LineString([p[:2] for p in r["pts"]])) for r in D.roads if r["kind"] in RO.DRIVE and len(r["pts"]) > 1]


def _nearest(mid, roads):
    best = None
    for r, ln in roads:
        d = ln.distance(Point(mid))
        if best is None or d < best[0]:
            best = (d, ln.interpolate(ln.project(Point(mid))))
    return best


def build(cell, m, lod):
    sf = surfaces(cell)
    bs = D.in_cell("buildings", cell)
    bu = shapely.union_all([b.poly().buffer(.3) for b in bs]) if bs else Polygon()
    roads = _roads()
    box = shapely.box(*D.cells[cell]["bounds"])               # nothing may leave the cell (+2 m)
    step = 2.0 if lod == 0 else 4.0
    for b in bs:
        lv = b.get("levels") or 1
        if (b.get("area") or 0) > 400 or lv > 3:
            continue                                    # the big boxes are not villas with a door path
        f = _front(b, roads)
        if not f:
            continue
        rd, mid, n, ang, L = f
        if rd > 35:
            continue
        t = _nearest(mid, roads)
        if not t or t[0] > 35:
            continue
        g = LineString([tuple(mid + n * .4), t[1]]).buffer(.42, cap_style=2, join_style=2)   # a worn footpath, ~0.85 m
        if sf.get("carriageway") is not None:
            g = g.difference(sf["carriageway"])
        g = g.difference(bu).intersection(box)
        if not g.is_empty:
            m.drape("gravel", g, .09, step)


CAR = ["hatch", "logan", "compact", "saloon", "hatch5", "punto", "wagon", "suzuki", "merc", "q7", "tucson"]


def place(cell):
    sf = surfaces(cell)
    bs = D.in_cell("buildings", cell)
    bu = shapely.union_all([b.poly().buffer(-.3) for b in bs]) if bs else Polygon()
    roads = _roads()
    r = rng(cell, "place")
    out = []

    def free(x, y):
        return not bu.contains(Point(x, y)) and not RO.in_lane(x, y, .3)

    # a car on the drive of some houses, facing the street
    n_cars = 0
    for b in bs:
        if (b.get("area") or 0) > 400:
            continue
        f = _front(b, roads)
        if not f:
            continue
        rd, mid, n, ang, L = f
        if rd > 30 or n_cars >= 6 or r.random() < .35:
            continue
        x, y = mid[0] + n[0] * 6.5, mid[1] + n[1] * 6.5
        if free(x, y):
            out.append((f"vehicles/{r.choice(CAR)}", x, y, ground(x, y), ang + r.uniform(-10, 10), 1.0))
            n_cars += 1

    # benches under the trees by the wood where the street bends
    for x, y, a in ((5621, -6344, 100), (5632, -6327, 100)):
        if free(x, y):
            out.append(("furniture/bench_iron", x, y, ground(x, y), a, 1.0))
    # one bin and one container at the mouth of the Сити лайф complex
    for x, y, a, nm in ((5612, -6276, 20, "furniture/bin_steel"), (5606, -6270, 20, "furniture/container")):
        if free(x, y):
            out.append((nm, x, y, ground(x, y), a, 1.0))
    # waste containers at the west end of the residential street
    for i in range(2):
        x, y = 5560 + 1.6 * i, -6297 + 1.6 * i * .3
        if free(x, y):
            out.append(("furniture/container" if r.random() < .7 else "furniture/container_green", x, y, ground(x, y), 8, 1.0))
    return out