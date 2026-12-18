"""c20_29 — Bauhaus DIY + Technopolis retail park, south of the railway.
Place details only: parked cars in the lot bays, street lights on the service roads,
bins by the entrances, a row of trees along the south road towards the wood."""
import math
import shapely
from ks import D, ground, rng, surfaces
from shapely.geometry import Point, box

CARS = ["compact", "hatch", "saloon", "wagon", "logan", "punto", "ducato", "minivan", "hatch5"]


def _guards(cell):
    """(building union, traffic lanes) exactly as the checker builds them."""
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


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def build(cell, m, lod):
    """Nothing extra: the ground modules already lay every surface of this cell."""
    return


def place(cell):
    hs, lanes = _guards(cell)
    bx = box(*D.cells[cell]["bounds"])
    sf = surfaces(cell)
    r = rng(cell, "a4")

    # ---- parked cars: 2.5 x 5 m bays off one or two lot edges, like ground/areas draws them
    park = sf.get("parking")
    if park is not None and not park.is_empty:
        for g in (list(park.geoms) if "Multi" in park.geom_type else [park]):
            g = g.intersection(bx)
            if g.is_empty or g.area < 60:
                continue
            ring = _ccw(list(g.exterior.coords))
            edges = [(ring[i], ring[(i + 1) % len(ring)]) for i in range(len(ring) - 1)]
            edges = [(p, q) for p, q in edges if math.dist(p, q) >= 5.3]
            if not edges:
                continue
            for p, q in r.sample(edges, 1 if len(edges) <= 3 else 2):
                dx, dy = q[0] - p[0], q[1] - p[1]
                L = math.hypot(dx, dy)
                dx, dy = dx / L, dy / L
                nx, ny = -dy, dx
                if not g.contains(Point(p[0] + dx * L / 2 + nx * 5.0, p[1] + dy * L / 2 + ny * 5.0)):
                    nx, ny = -nx, -ny
                for k in range(int(L // 2.5) + 1):
                    if r.random() < .3:
                        continue                                   # not every bay filled
                    t = 1.25 + k * 2.5
                    x, y = p[0] + dx * t + nx * 2.7, p[1] + dy * t + ny * 2.7
                    if not _free(hs, lanes, x, y):
                        continue
                    rot = math.degrees(math.atan2(ny, nx)) + (180 if r.random() < .4 else 0)
                    yield "vehicles/" + r.choice(CARS), x, y, ground(x, y), rot, r.uniform(.95, 1.05)

    # ---- street lights along the service roads
    from ks import roads as RO
    for rid in ("w689786771", "w1564122932", "w689786769", "w1046568025"):
        rd = next((x for x in RO.drivable() if x["id"] == rid), None)
        if rd is None:
            continue
        cs = list(RO.line(rd).coords)
        for i in range(len(cs) - 1):
            (x0, y0), (x1, y1) = cs[i], cs[i + 1]
            L = math.hypot(x1 - x0, y1 - y0)
            if L < 6:
                continue
            ux, uy = (x1 - x0) / L, (y1 - y0) / L
            for t in range(9, int(L) - 4, 27):
                x, y = x0 + ux * t + uy * 3.1, y0 + uy * t - ux * 3.1
                if not _free(hs, lanes, x, y):
                    continue
                yield "lights/street_%03d" % r.randrange(0, 160), x, y, ground(x, y), r.uniform(0, 360), 1.0

    # ---- bins and a drinking fountain by the three Bauhaus entrances (edge 0)
    b = D.by_id["w178971216"]
    e = next(e for e in b["edges"] if e["i"] == 0)
    p0, p1 = b["ring"][0], b["ring"][(0 + 1) % len(b["ring"])]
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    dx, dy = dx / L, dy / L
    nx, ny = e["normal"]
    for at in (40.79, 83.73, 101.25):
        x, y = p0[0] + dx * at + nx * 1.6, p0[1] + dy * at + ny * 1.6
        if _free(hs, lanes, x, y):
            yield "furniture/bin_steel", x, y, ground(x, y), r.uniform(0, 360), 1.0
    x, y = p0[0] + dx * 62 + nx * 2.2, p0[1] + dy * 62 + ny * 2.2
    if _free(hs, lanes, x, y):
        yield "furniture/drinking_fountain", x, y, ground(x, y), math.degrees(math.atan2(ny, nx)), 1.0

    # ---- trees in a loose row where the south road meets the wood,
    #      plus two at the Technopolis apron edge to break the open plane
    for k, (x, y) in enumerate([(2238, 4262), (2262, 4250), (2290, 4243), (2318, 4236), (2344, 4229),
                                (2352, 4306), (2370, 4299)]):
        if _free(hs, lanes, x, y):
            yield "trees/" + r.choice(["lime", "lime_b", "maple"]), x, y, ground(x, y), r.uniform(0, 360), r.uniform(.85, 1.1)