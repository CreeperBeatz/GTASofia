"""c15_15 details: the МО-2 ring block gets a paved courtyard with lawn, benches and young trees;
the parking apron by the former station gets park lamps and bins; street trees line the service
roads. The military wood is already planted from D.points - here only human-scale furniture.

Ground levels: terrace at about -14...-17 m. Everything deterministic via rng."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as RO

# МО-2 courtyard hole (from the building record, frozen so the paving always matches)
COURT = [[1288, 1435], [1292, 1441], [1321, 1462], [1328, 1461], [1348, 1434], [1346, 1428],
         [1340, 1424], [1332, 1433], [1316, 1421], [1321, 1411], [1315, 1407], [1309, 1407]]

CELL = "c15_15"


def _ctx():
    bx = D.cells[CELL]["bounds"]
    box = shapely.box(bx[0] + 2, bx[1] + 2, bx[2] - 2, bx[3] - 2)
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b.cell == CELL and b.poly().intersects(box.buffer(30))])
    shapely.prepare(hs)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in RO.drivable()
                              if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(box.buffer(30))]
                             or [Point(1e7, 1e7)])
    shapely.prepare(lane)
    return surfaces(CELL), box, hs, lane


def build(cell, m, lod):
    if cell != CELL:
        return
    court = shapely.Polygon(COURT)
    if lod < 2:
        # paved yard of the ring block: slabs round the edges, lawn kept in the middle
        m.drape("paving_slab", court, dz=.12, step=4)
        mid = court.buffer(-4.0)
        if not mid.is_empty and mid.area > 25:
            m.drape("grass", mid, dz=.18, step=4)
        # a few worn patches and a gravel strip where the bins stand
        r = rng(CELL, "court")
        for _ in range(4):
            p = court.representative_point()
            q = court.buffer(-r.uniform(1.5, 3.0)).boundary
            pt = q.interpolate(r.random() * q.length)
            g = pt.buffer(r.uniform(1.2, 2.2), resolution=4)
            m.drape("gravel", g.intersection(court), dz=.15, step=2)


def place(cell):
    if cell != CELL:
        return
    sf, box, hs, lane = _ctx()
    r = rng(CELL, "place")
    out = []

    def ok(x, y):
        p = Point(x, y)
        return box.contains(p) and not lane.contains(p) and not hs.contains(p)

    def put(name, x, y, dz=0.0, rot=None, sc=1.0):
        if not ok(x, y):
            return
        z = ground(x, y) + dz
        out.append((name, round(x, 2), round(y, 2), round(z, 2),
                    r.uniform(0, 360) if rot is None else round(rot, 1), round(sc, 3)))

    def surf(x, y):
        for k, g in sf.items():
            if g is not None and not g.is_empty and g.contains(Point(x, y)):
                return k
        return None

    court = shapely.Polygon(COURT)
    ccentre = court.centroid

    # ---- courtyard of the ring block: benches towards the middle, bins by the walls, young trees
    pts = []
    for i in range(6):
        q = court.buffer(-2.0).boundary
        p = q.interpolate(q.length * (i / 6.0 + .03))
        ang = math.degrees(math.atan2(ccentre.y - p.y, ccentre.x - p.x))
        pts.append((p.x, p.y, ang))
    for k, (x, y, ang) in enumerate(pts):
        if k % 2 == 0:
            put("furniture/bench", x, y, .12, rot=ang)
        else:
            put("furniture/bin_steel", x + 1.1, y + .7, 0.0, rot=ang)
    for i in range(4):
        p = court.buffer(-5.5).representative_point() if i == 0 else court.buffer(-5.5).boundary.interpolate(court.length * (.12 + .24 * i))
        put("trees/maple" if i % 2 else "trees/fruit", p.x, p.y, .12, sc=r.uniform(.45, .6))
    for i in range(5):
        p = court.buffer(-1.2).boundary.interpolate(court.length * (.08 + .19 * i))
        put("trees/shrub", p.x, p.y, .06, sc=r.uniform(.7, 1.0))

    # ---- parking apron: park lamps along the long axis, bins at both ends
    pk = [a for a in D.areas if a["id"] == "w210351254"]
    if pk:
        g = shapely.Polygon(pk[0]["ring"])
        hull = list(g.convex_hull.exterior.coords)          # longest diameter of the strip
        far = max(((a, b) for i, a in enumerate(hull) for b in hull[i:]), key=lambda ab: math.dist(*ab))
        ln = shapely.LineString(far)
        L = ln.length
        for i in range(1, 8):
            s = L * i / 8.0
            a = ln.interpolate(s)
            b = ln.interpolate(min(L, s + 6))
            ang = math.atan2(b.y - a.y, b.x - a.x)
            for side in (-1, 1):
                x, y = a.x - math.sin(ang) * 3.2 * side, a.y + math.cos(ang) * 3.2 * side
                if surf(x, y) in ("parking", "carriageway", "yard"):
                    put("lights/lamp_park", x, y, 0.0, rot=math.degrees(ang) + (90 if side > 0 else -90))
        for s in (.06, .94):
            a = ln.interpolate(L * s)
            put("furniture/bin_steel", a.x + r.uniform(-2, 2), a.y + r.uniform(-2, 2))

    # ---- shop row and garage row (south-west corner): bins, a container, shrubs
    for (x, y) in [(1210.5, 1401.5), (1233.5, 1429.0)]:
        put("furniture/bin_steel", x, y)
    put("furniture/container", 1226.0, 1424.0, rot=r.uniform(0, 180))
    for i in range(3):
        put("trees/shrub", 1212.0 + i * 6.5, 1418.0 - i * 2.0, .06, sc=r.uniform(.6, .9))

    # ---- house m182: a fruit tree and shrubs in its little yard
    for (x, y, s) in [(1391.5, 1546.0, .8), (1396.0, 1566.0, .65), (1386.0, 1561.0, .6)]:
        put("trees/fruit" if s > .7 else "trees/shrub", x, y, .06, sc=s)

    # ---- former station: a bench where the waiting room used to look out
    put("furniture/bench", 1232.0, 1578.0, rot=200)
    put("furniture/bin_steel", 1237.0, 1580.0)

    # ---- street trees along the service roads (outside the lanes, on grass or by the wood)
    for road in D.in_cell("roads", CELL):
        ln = RO.line(road)
        L = ln.length
        if L < 30:
            continue
        rr = rng(road["id"], "streettrees")
        for i in range(max(2, int(L / 14))):
            s = L * (i + .5) / max(2, int(L / 14))
            a = ln.interpolate(s)
            b = ln.interpolate(min(L, s + 3))
            ang = math.atan2(b.y - a.y, b.x - a.x) + math.pi / 2
            for side in (-1, 1):
                if rr.random() < .35:
                    continue
                x, y = a.x + math.cos(ang) * 4.6 * side, a.y + math.sin(ang) * 4.6 * side
                if not ok(x, y):
                    continue
                c = surf(x, y)
                if c in ("carriageway", "parking", "building", "industrial"):
                    continue
                put(rr.choice(["trees/lime", "trees/maple", "trees/ash"]), x, y, 0.0, sc=rr.uniform(.5, .72))

    return out