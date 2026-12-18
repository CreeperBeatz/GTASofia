"""c20_28 — 108Б / 110А (Millennia hotel) / 112А between the service road and the railway.
Place details only: a street-tree row and lights on the southwest service road, parked cars
and a bench row on the railway side, bins and bollards at the entrances."""
import math
import shapely
from ks import D, ground, rng, surfaces
from shapely.geometry import Point, box

CARS = ["compact", "hatch", "saloon", "wagon", "logan", "punto", "minivan"]


def _guards(cell):
    near = box(*D.cells[cell]["bounds"]).buffer(30)
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])
    from ks import roads as RO
    ls = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
          for r in RO.drivable() if not r.get("tunnel") and not r.get("bridge") and RO.line(r).intersects(near)]
    lanes = shapely.union_all(ls) if ls else Point(1e7, 1e7)
    shapely.prepare(hs)
    shapely.prepare(lanes)
    return hs, lanes


def _free(hs, lanes, x, y):
    p = Point(x, y)
    return not hs.contains(p) and not lanes.contains(p)


def _poly(ring):
    from shapely.geometry import Polygon
    return Polygon(ring)


def build(cell, m, lod):
    """Nothing extra: the ground modules already lay every surface of this cell."""
    return


def place(cell):
    hs, lanes = _guards(cell)
    bx = box(*D.cells[cell]["bounds"])
    sf = surfaces(cell)
    r = rng(cell, "a4")
    from ks import roads as RO

    def road(rid):
        rd = next((x for x in RO.drivable() if x["id"] == rid), None)
        return list(RO.line(rd).coords) if rd else None

    # ---- street trees + lights on the southwest service road (open side, towards the boulevard)
    cs = road("w205597681")
    if cs:
        for i in range(len(cs) - 1):
            (x0, y0), (x1, y1) = cs[i], cs[i + 1]
            L = math.hypot(x1 - x0, y1 - y0)
            if L < 8:
                continue
            ux, uy = (x1 - x0) / L, (y1 - y0) / L
            rx, ry = uy, -ux                                   # right of travel = south-west side
            for t in range(7, int(L) - 3, 13):
                x, y = x0 + ux * t + rx * 3.4, y0 + uy * t + ry * 3.4
                if _free(hs, lanes, x, y):
                    yield "trees/" + r.choice(["lime", "lime_b", "maple", "chestnut"]), x, y, ground(x, y), r.uniform(0, 360), r.uniform(.85, 1.1)
            for t in range(12, int(L) - 6, 26):
                x, y = x0 + ux * t + rx * 2.6, y0 + uy * t + ry * 2.6
                if _free(hs, lanes, x, y):
                    yield "lights/street_%03d" % r.randrange(0, 160), x, y, ground(x, y), r.uniform(0, 360), 1.0

    # ---- parked cars parallel to the north-east service road
    cs = road("w1575151099")
    if cs:
        (x0, y0), (x1, y1) = cs[0], cs[-1]
        L = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        rx, ry = uy, -ux
        rot = math.degrees(math.atan2(uy, ux))
        for k in range(int(L // 5.0)):
            if r.random() < .35:
                continue
            t = 2.5 + k * 5.0
            x, y = x0 + ux * t + rx * 2.4, y0 + uy * t + ry * 2.4
            if not _free(hs, lanes, x, y):
                continue
            yield "vehicles/" + r.choice(CARS), x, y, ground(x, y), rot + (180 if r.random() < .5 else 0), r.uniform(.95, 1.05)

    # ---- benches, bins and a light row on the paved strip north-east of the houses
    paths = sf.get("path_paved")
    if paths is not None and not paths.is_empty:
        for g in (list(paths.geoms) if "Multi" in paths.geom_type else [paths]):
            g = g.intersection(bx)
            if g.is_empty or g.area < 500:
                continue
            mrr = g.minimum_rotated_rectangle
            rc = list(mrr.exterior.coords)
            segs = [((rc[i][0], rc[i][1]), (rc[(i + 1) % 4][0], rc[(i + 1) % 4][1])) for i in range(4)]
            p, q = max(segs, key=lambda s: math.dist(*s))
            L = math.dist(p, q)
            ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            nx, ny = -uy, ux
            if not g.contains(Point(p[0] + ux * L / 2 + nx * 2.0, p[1] + uy * L / 2 + ny * 2.0)):
                nx, ny = -nx, -ny
            items = ["furniture/bench_iron", "furniture/bin_steel", "lights/lamp_conc", "furniture/bin_steel", "furniture/bench_iron"]
            n = 0
            for t in range(8, int(L) - 4, 17):
                x, y = p[0] + ux * t + nx * 1.6, p[1] + uy * t + ny * 1.6
                if not _free(hs, lanes, x, y):
                    continue
                name = items[n % len(items)]
                n += 1
                rot = math.degrees(math.atan2(ny, nx)) + 90
                yield name, x, y, ground(x, y) + .13, rot, 1.0

    # ---- hotel entrance: bollards either side, one bin; bike rack by 112А
    h = D.by_id["w166927753"]
    e = next(e for e in h["edges"] if e["i"] == 3)
    p0, p1 = h["ring"][3], h["ring"][(3 + 1) % len(h["ring"])]
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    dx, dy = dx / L, dy / L
    nx, ny = e["normal"]
    for s in (-2.2, 2.2):
        x, y = p0[0] + dx * 8.54 + dx * s + nx * 1.1, p0[1] + dy * 8.54 + dy * s + ny * 1.1
        if _free(hs, lanes, x, y):
            yield "furniture/bollard", x, y, ground(x, y), 0, 1.0
    x, y = p0[0] + dx * 12.5 + nx * 1.4, p0[1] + dy * 12.5 + ny * 1.4
    if _free(hs, lanes, x, y):
        yield "furniture/bin_steel", x, y, ground(x, y), r.uniform(0, 360), 1.0
    x, y = p0[0] + dx * 4.5 + nx * 1.4, p0[1] + dy * 4.5 + ny * 1.4
    if _free(hs, lanes, x, y):
        yield "furniture/bike_rack", x, y, ground(x, y) + .13, math.degrees(math.atan2(ny, nx)), 1.0

    # ---- bins at the south-east end by 108Б
    a = D.by_id["w166927679"]
    ring = a["ring"]
    x, y = ring[0][0] - 1.5, ring[0][1] - 1.2
    if _free(hs, lanes, x, y):
        yield "furniture/bin_steel", x, y, ground(x, y), r.uniform(0, 360), 1.0