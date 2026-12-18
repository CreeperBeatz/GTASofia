"""c-16_08: houses on 749-та / 646-та with the tennis court in the middle of the plots,
a construction site on the north edge and the old garages. The court gets its chain-link
fence with a gate, a net and a paved walk to the street; the site a sheet fence and
material piles; worn earth paths to the doors and gravel aprons at the outbuildings.
Heights from ground(); nothing raised inside a lane or a building."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

COURT = "w441533565"
SITE = "w1208034671"
COURT_ROAD = "w725952550"

SOIL = "#c9b795"
GRAVEL = "#cfc8ba"
PAVING = "#c8c4bc"
NET = "#e6e2da"
METAL = "#77857b"
SHEET = ["#6e7d84", "#8d8578", "#9aa0a4", "#7c8286", "#8a8f8c"]


def _line(r):
    return LineString([p[:2] for p in r["pts"]])


def _roads(cell):
    near = cell_box(cell).buffer(30)
    return [(r, _line(r)) for r in R.drivable() if _line(r).intersects(near)]


def _nearest(pt, roads):
    best = None
    for r, L in roads:
        d = pt.distance(L)
        if best is None or d < best[0]:
            best = (d, L)
    return best


def _door_point(b):
    ed = b.get("entrances") or []
    ring = b.ring
    if ed:
        i = ed[0]["edge"]
        at = ed[0].get("at", 0)
        p0, p1 = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p0, p1) or 1.0
        return Point(p0[0] + (p1[0] - p0[0]) / L * at, p0[1] + (p1[1] - p0[1]) / L * at)
    me = b.main_edge()
    if me:
        i = me["i"]
        p0, p1 = ring[i], ring[(i + 1) % len(ring)]
        return Point((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    return None


def _resample(L, step):
    n = max(2, int(L.length / step) + 1)
    return [L.interpolate(L.length * i / (n - 1)) for i in range(n)]


def build(cell, m, lod):
    import ks.build as KB
    sf = surfaces(cell)
    bx = cell_box(cell)
    box = bx.buffer(1.5)
    roads = _roads(cell)
    car = sf.get("carriageway")
    pav = sf.get("pavement")
    bs = list(D.in_cell("buildings", cell))
    bpolys = [Polygon(b.ring) for b in bs]
    bunion = shapely.union_all(bpolys)

    # ---- tennis court: chain-link fence, gate towards the street, net, paved walk
    areas = {a["id"]: a for a in D.areas}
    c = areas.get(COURT)
    ring = c["ring"] if c else None
    if ring:
        poly = Polygon(ring)
        fence = poly.buffer(2.5, join_style=2).exterior
        Lf = LineString(list(fence.coords))
        rec = next((r for r in roads if r[0]["id"] == COURT_ROAD), None)
        gate = None
        if rec is not None:
            gate = rec[1].interpolate(rec[1].project(Point(poly.centroid)))
            gate = min(_resample(Lf, 1.0), key=lambda p: p.distance(gate))
        P = _resample(Lf, 2.8)
        for i in range(len(P) - 1):
            a, b = P[i], P[i + 1]
            if a.distance(b) < .3:
                continue
            if gate is not None and min(a.distance(gate), b.distance(gate)) < 1.6:
                continue                                     # the gate
            za, zb = ground(a.x, a.y), ground(b.x, b.y)
            if lod:
                m.quad("flat", (a.x, a.y, za), (b.x, b.y, za), (b.x, b.y, za + 1.9), (a.x, a.y, za + 1.9), METAL)
                continue
            ang = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
            L = a.distance(b)
            for hgt in (.45, 1.0, 1.85):
                m.box("metal", ((a.x + b.x) / 2, (a.y + b.y) / 2, (za + zb) / 2 + hgt), (L + .04, .04, .07), ang, METAL)
            m.box("metal", (a.x, a.y, za + .98), (.07, .07, 1.96), 0, "#5d666c")
        # the net across the middle, white band and top cord
        p0, p1, p2, p3 = [Point(*q) for q in ring]
        n1 = Point((p0.x + p3.x) / 2, (p0.y + p3.y) / 2)
        n2 = Point((p1.x + p2.x) / 2, (p1.y + p2.y) / 2)
        z1, z2 = ground(n1.x, n1.y), ground(n2.x, n2.y)
        m.quad("fabric", (n1.x, n1.y, z1 + .05), (n2.x, n2.y, z2 + .05), (n2.x, n2.y, z2 + .95), (n1.x, n1.y, z1 + .95), NET)
        m.tube("metal", [[n1.x, n1.y, z1 + .96], [n2.x, n2.y, z2 + .96]], .02, 4)
        for p, z in ((n1, z1), (n2, z2)):
            m.box("metal", (p.x, p.y, z + .55), (.08, .08, 1.1), 0, "#5d666c")
        # paved walk from the gate to the street
        if rec is not None and gate is not None:
            q = rec[1].interpolate(rec[1].project(gate))
            g = LineString([gate, q]).buffer(.7, cap_style=2)
            g = g.difference(car.buffer(.1) if car is not None else shapely.Point(1e7, 1e7)).intersection(box)
            if not g.is_empty:
                m.drape("paving", g, .13, 6 if lod else 3, PAVING)

    # ---- construction site on the north edge: sheet fence and material piles
    s = areas.get(SITE)
    if s is not None:
        ring = s["ring"]
        poly = Polygon(ring).intersection(box)
        if not poly.is_empty and poly.area > 20:
            r = rng(SITE, "site")
            Lf = LineString(list(poly.exterior.coords))
            P = _resample(Lf, 2.6)
            south = Point(poly.centroid.x, poly.bounds[1])
            for i in range(len(P) - 1):
                a, b = P[i], P[i + 1]
                if a.distance(b) < .3:
                    continue
                if min(a.distance(south), b.distance(south)) < 2.0:
                    continue                                  # gate gap to the south
                za, zb = ground(a.x, a.y), ground(b.x, b.y)
                ang = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
                L = a.distance(b)
                if lod:
                    m.quad("flat", (a.x, a.y, za), (b.x, b.y, za), (b.x, b.y, za + 1.9), (a.x, a.y, za + 1.9), r.choice(SHEET))
                    continue
                m.box("metal", ((a.x + b.x) / 2, (a.y + b.y) / 2, (za + zb) / 2 + .98), (L + .05, .04, 1.95), ang, r.choice(SHEET))
            if not lod:
                # piles of material inside the site, on the cell side
                for k, (px, py, kind) in enumerate(((-4866.5, 193.0, "brick"), (-4874.0, 191.5, "gravel"), (-4861.0, 196.0, "pipe"))):
                    if not poly.contains(Point(px, py)):
                        continue
                    zg = ground(px, py)
                    if kind == "brick":
                        for h in range(3):
                            m.box("brick", (px, py, zg + .12 + .24 * h), (1.6 - .12 * h, 1.0 - .08 * h, .24), 12 * k, "#9e755c")
                    elif kind == "gravel":
                        m.prism("gravel", [(px - 1.2, py - .9), (px + 1.2, py - .9), (px + .8, py + .9), (px - .8, py + .9)],
                                zg - .05, zg + .8, [], color="#b8b4ac")
                    else:
                        for h in range(2):
                            m.tube("metal_dark", [(px - 1.0, py - .2 + .3 * h, zg + .15 + .3 * h), (px + 1.0, py - .2 + .3 * h, zg + .15 + .3 * h)], .13, 6)

    # ---- worn earth paths door -> street
    if not lod:
        for b in bs:
            dp = _door_point(b)
            if dp is None:
                continue
            d, L = _nearest(dp, roads)
            if d < 5 or d > 48:
                continue
            q = L.interpolate(L.project(dp))
            u = np.array([q.x - dp.x, q.y - dp.y])
            n = np.linalg.norm(u)
            if n < 1e-6:
                continue
            u /= n
            r = rng(b.id, "path")
            mid = Point((dp.x + q.x) / 2 - u[1] * r.uniform(-1.5, 1.5), (dp.y + q.y) / 2 + u[0] * r.uniform(-1.5, 1.5))
            line = LineString([dp, mid, q]).buffer(.55, cap_style=2, join_style=1)
            g = line.difference(Polygon(b.ring).buffer(.3)).difference(bunion.buffer(.2))
            if car is not None:
                g = g.difference(car.buffer(.15))
            g = g.intersection(box)
            if not g.is_empty and g.area > 3:
                m.drape("soil", g, .02, 8 if lod else 4, SOIL)

    # ---- gravel aprons before the outbuildings
    for b in bs:
        if KB.arch_of(b) != "utility":
            continue
        g = Polygon(b.ring).buffer(2.4, join_style=2).difference(Polygon(b.ring).buffer(.1))
        if car is not None:
            g = g.difference(car.buffer(.1))
        if pav is not None:
            g = g.difference(pav.buffer(.1))
        g = g.difference(bunion).intersection(box)
        if not g.is_empty and g.area > 4:
            m.drape("gravel", g, .02, 8 if lod else 4, GRAVEL)