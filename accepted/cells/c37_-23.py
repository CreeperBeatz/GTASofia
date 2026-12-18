"""c37_-23: the Bistritsko shose end of Simeonovo - garage co-ops, warehouse and a row of
small shops, villa houses to the south. Yards get worn gravel paths people actually take,
aprons in front of the garage shutters, parked cars in the private yards, bins by the shops
and the outdoor fitness corner at the east edge."""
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


def _to_road(mid, roads):
    """nearest point on the nearest drivable road line"""
    best = None
    for r, ln in roads:
        d = ln.distance(Point(mid))
        if best is None or d < best[0]:
            best = (d, ln.interpolate(ln.project(Point(mid))))
    return best


def _clip(g, sf, bu):
    if sf.get("carriageway") is not None:
        g = g.difference(sf["carriageway"])
    if bu is not None:
        g = g.difference(bu)
    return g


def build(cell, m, lod):
    sf = surfaces(cell)
    bs = D.in_cell("buildings", cell)
    bu = shapely.union_all([b.poly().buffer(.3) for b in bs]) if bs else Polygon()
    roads = _roads()
    box = shapely.box(*D.cells[cell]["bounds"])               # nothing may leave the cell (+2 m)
    step = 2.0 if lod == 0 else 4.0
    r = rng(cell, "yards")
    for b in bs:
        kind = (b.get("kind") or "").lower()
        f = _front(b, roads)
        if not f:
            continue
        rd, mid, n, ang, L = f
        if kind in ("garages", "garage"):
            apron = _clip(Polygon(_ccw(b["ring"])).buffer(2.6), sf, None).intersection(box)
            m.drape("gravel", apron, .09, step)
            if rd < 60:
                t = _to_road(mid, roads)
                if t and t[0] < 40:
                    g = LineString([tuple(mid + n * .4), t[1]]).buffer(.7, cap_style=2)
                    m.drape("gravel", _clip(g, sf, bu).intersection(box), .09, step)
        elif kind in ("warehouse", "industrial") or b["id"] in RETAIL:
            apron = _clip(Polygon(_ccw(b["ring"])).buffer(3.2 if kind == "warehouse" else 2.0), sf, None).intersection(box)
            m.drape("gravel", apron, .09, step)
            if rd < 80:
                t = _to_road(mid, roads)
                if t and t[0] < 60:
                    g = LineString([tuple(mid + n * .4), t[1]]).buffer(.8, cap_style=2)
                    m.drape("gravel", _clip(g, sf, bu).intersection(box), .09, step)


CAR = ["hatch", "logan", "compact", "saloon", "hatch5", "punto", "wagon", "suzuki", "merc", "q7", "vaz", "ducato", "tucson"]
RETAIL = {"w171857202"}   # the shop row under Bistritsko shose; 'kind' is a map tag ('yes'), the shop is known by id


def place(cell):
    sf = surfaces(cell)
    bs = D.in_cell("buildings", cell)
    bu = shapely.union_all([b.poly().buffer(-.3) for b in bs]) if bs else Polygon()
    roads = _roads()
    r = rng(cell, "place")
    out = []
    z_pave = lambda x, y: ground(x, y) + (.13 if (sf.get("pavement") and sf["pavement"].contains(Point(x, y))) or (sf.get("path_paved") and sf["path_paved"].contains(Point(x, y))) else 0.)

    def free(x, y):
        return not bu.contains(Point(x, y)) and not RO.in_lane(x, y, .3)

    for b in bs:
        kind = (b.get("kind") or "").lower()
        f = _front(b, roads)
        if not f:
            continue
        rd, mid, n, ang, L = f
        if kind in ("garages", "garage"):
            d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
            n_c = int(min(4, max(2, L // 3.4)))
            for k in range(n_c):
                u = (k - (n_c - 1) / 2) * 3.2
                x, y = mid[0] + d[0] * u + n[0] * 3.1, mid[1] + d[1] * u + n[1] * 3.1
                if not free(x, y):
                    continue
                out.append((f"vehicles/{r.choice(CAR)}", x, y, ground(x, y), ang + r.uniform(-6, 6), 1.0))
        elif kind == "warehouse":
            d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
            for k in range(3):
                u = (k - 1) * 3.4
                x, y = mid[0] + d[0] * u + n[0] * 4.0, mid[1] + d[1] * u + n[1] * 4.0
                if free(x, y):
                    out.append((f"vehicles/{r.choice(CAR)}", x, y, ground(x, y), ang + r.uniform(-8, 8), 1.0))
        elif b["id"] in RETAIL:
            d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
            x, y = mid[0] + d[0] * 3.5 + n[0] * 1.6, mid[1] + d[1] * 3.5 + n[1] * 1.6   # bin beside a door, clear of the blocks
            if free(x, y):
                out.append(("furniture/bin_steel", x, y, z_pave(x, y), ang, 1.0))
            for u in (-7, 0, 7):                      # concrete blocks keep cars off the shop front
                x, y = mid[0] + d[0] * u + n[0] * 2.4, mid[1] + d[1] * u + n[1] * 2.4
                if free(x, y):
                    out.append(("furniture/block", x, y, ground(x, y), ang, 1.0))

    # waste containers by the shop row and the warehouse yard, along the service road
    for (cx, cy, ang) in ((5744, -6019, 33), (5762, -6102, 33), (5704, -6062, 8)):
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for i in range(2):
            x, y = cx + ca * 1.6 * i, cy + sa * 1.6 * i
            if free(x, y):
                out.append(("furniture/container" if r.random() < .7 else "furniture/container_green", x, y, ground(x, y), ang + r.uniform(-4, 4), 1.0))
        for i in range(r.choice((0, 1, 2))):
            x, y = cx + r.uniform(-1, 2), cy + r.choice((-1, 1)) * r.uniform(.8, 1.1)
            if free(x, y):
                out.append(("furniture/trashbag", x, y, ground(x, y), r.uniform(0, 360), r.uniform(.8, 1.1)))

    # outdoor fitness corner at the east edge (the area record names it, nothing else builds it)
    for x, y, a in ((5782, -6003, 90), (5786, -6006, 90), (5789, -6002, 90)):
        if free(x, y):
            out.append(("furniture/fitness", x, y, ground(x, y), a, 1.0))

    # a bench by the footway at the crossing
    if free(5714.5, -6104.5):
        out.append(("furniture/bench_iron", 5714.5, -6104.5, z_pave(5714.5, -6104.5), 115, 1.0))
    return out