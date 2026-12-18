"""c36_-25: the quiet end of the service road by the wood - two warehouse sheds, a shop on
the corner and a few houses. Yards get gravel aprons and worn paths to the road, a couple
of working cars, bins, and benches on the green where the road passes the trees."""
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
        kind = (b.get("kind") or "").lower()
        f = _front(b, roads)
        if not f:
            continue
        rd, mid, n, ang, L = f
        if kind in ("warehouse", "industrial") or b["id"] in RETAIL:
            apron = Polygon(b["ring"]).buffer(3.0 if kind == "warehouse" else 2.0)
            if sf.get("carriageway") is not None:
                apron = apron.difference(sf["carriageway"])
            m.drape("soil" if kind == "warehouse" else "gravel", apron.intersection(box), .09, step)
            t = _nearest(mid, roads)
            if t and t[0] < 50:
                g = LineString([tuple(mid + n * .4), t[1]]).buffer(.8, cap_style=2)
                if sf.get("carriageway") is not None:
                    g = g.difference(sf["carriageway"])
                g = g.difference(bu).intersection(box)
                if not g.is_empty:
                    m.drape("gravel", g, .09, step)
        elif (b.get("area") or 0) < 200:
            t = _nearest(mid, roads)
            if t and t[0] < 30:
                g = LineString([tuple(mid + n * .4), t[1]]).buffer(.42, cap_style=2)
                if sf.get("carriageway") is not None:
                    g = g.difference(sf["carriageway"])
                g = g.difference(bu).intersection(box)
                if not g.is_empty:
                    m.drape("gravel", g, .09, step)


CAR = ["hatch", "logan", "compact", "saloon", "hatch5", "wagon", "ducato", "tucson"]
RETAIL = {"w395444709"}   # the shop on the corner (Бистришко шосе 26); 'kind' is a map tag ('yes'), the shop is known by id


def place(cell):
    sf = surfaces(cell)
    bs = D.in_cell("buildings", cell)
    bu = shapely.union_all([b.poly().buffer(-.3) for b in bs]) if bs else Polygon()
    roads = _roads()
    r = rng(cell, "place")
    out = []

    def free(x, y):
        return not bu.contains(Point(x, y)) and not RO.in_lane(x, y, .3)

    for b in bs:
        kind = (b.get("kind") or "").lower()
        f = _front(b, roads)
        if not f:
            continue
        rd, mid, n, ang, L = f
        d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
        if kind in ("warehouse", "industrial"):
            for k in range(3):
                u = (k - 1) * 3.6
                x, y = mid[0] + d[0] * u + n[0] * 4.5, mid[1] + d[1] * u + n[1] * 4.5
                if free(x, y):
                    out.append((f"vehicles/{r.choice(CAR)}", x, y, ground(x, y), ang + r.uniform(-8, 8), 1.0))
        elif b["id"] in RETAIL:
            x, y = mid[0] + n[0] * 1.8, mid[1] + n[1] * 1.8
            if free(x, y):
                out.append(("furniture/bin_steel", x, y, ground(x, y), ang, 1.0))

    # waste container by the warehouse yard
    for i in range(2):
        x, y = 5541 + 1.6 * i, -6560 + .5 * i
        if free(x, y):
            out.append(("furniture/container" if r.random() < .7 else "furniture/container_green", x, y, ground(x, y), 65, 1.0))

    # benches and a bin on the green where the road passes the trees
    for x, y, a, nm in ((5497, -6432, 115, "furniture/bench_iron"), (5506, -6428, 115, "furniture/bin_steel"),
                        (5472, -6414, 60, "furniture/bench_iron")):
        if free(x, y):
            out.append((nm, x, y, ground(x, y), a, 1.0))
    return out