"""c15_17 details: the Sports Sofia complex gets a small concrete stand at the north-west pitch,
bins, benches and lamps on its pedestrian street; the old houses along Камен Андреев keep fruit
trees and scrubs; bins and scrubs between the garages by the complex.
Ground of the plain: about -31...-33 m."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as RO

CELL = "c15_17"
PITCH_NW = [[1362.0, 1929.0], [1340.7, 1933.5], [1331.7, 1891.7], [1353.0, 1887.1]]   # fenced mini pitch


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
    if cell != CELL or lod > 1:
        return
    # ---- concrete stand inside the fenced mini pitch, along its south edge (spectators look north)
    A, Bq = Point(*PITCH_NW[3]), Point(*PITCH_NW[2])                    # (1353.0,1887.1) -> (1331.7,1891.7)
    ang = math.atan2(Bq.y - A.y, Bq.x - A.x)
    n = (-math.sin(ang), math.cos(ang))                                 # towards the pitch
    s0, length = 2.5, 17.0
    for i in range(4):
        tn = 1.6 + (3 - i) * 0.95
        h = 0.35 * (i + 1)
        cx = A.x + math.cos(ang) * (s0 + length / 2) + n[0] * tn
        cy = A.y + math.sin(ang) * (s0 + length / 2) + n[1] * tn
        m.box("concrete", (cx, cy, ground(cx, cy) + h / 2 - .05), (length, .95, h + .1),
              rot=math.degrees(ang), color="#ada89c")


def place(cell):
    if cell != CELL:
        return
    sf, box, hs, lane = _ctx()
    r = rng(CELL, "place")
    out = []

    def surf(x, y):
        for k, g in sf.items():
            if g is not None and not g.is_empty and g.contains(Point(x, y)):
                return k
        return None

    def ok(x, y):
        p = Point(x, y)
        return box.contains(p) and not lane.contains(p) and not hs.contains(p)

    def put(name, x, y, dz=None, rot=None, sc=1.0):
        if not ok(x, y):
            return
        if dz is None:
            dz = .13 if surf(x, y) in ("pavement", "path_paved", "steps") else 0.0
        out.append((name, round(x, 2), round(y, 2), round(ground(x, y) + dz, 2),
                    r.uniform(0, 360) if rot is None else round(rot, 1), round(sc, 3)))

    # ---- pedestrian street of the sports complex: benches, bins, lamps, young trees
    ped = [a for a in D.areas if a["id"] == "r19808623"]
    if ped:
        g = shapely.Polygon(ped[0]["ring"])
        inner = g.buffer(-2.2)
        cent = g.centroid
        bnd = inner.boundary if not inner.is_empty else g.boundary
        Lb = bnd.length
        rr = rng(CELL, "ped")
        for i in range(int(Lb / 26)):
            p = bnd.interpolate(Lb * (i + .4) / max(1, int(Lb / 26)))
            ang = math.degrees(math.atan2(cent.y - p.y, cent.x - p.x))
            put("furniture/bench", p.x, p.y, rot=ang)
            put("furniture/bin_steel", p.x + 2.2, p.y + 1.2)
        for i in range(int(Lb / 34)):
            p = bnd.interpolate(Lb * (i + .15) / max(1, int(Lb / 34)))
            put("lights/lamp_park", p.x, p.y, rot=math.degrees(math.atan2(cent.y - p.y, cent.x - p.x)))
        for i in range(int(Lb / 30)):
            p = bnd.interpolate(Lb * (i + .7) / max(1, int(Lb / 30)))
            put(rr.choice(["trees/maple", "trees/lime", "trees/ash"]), p.x, p.y, 0.0, sc=rr.uniform(.5, .7))

    # ---- sports hall and canteen front: benches, bins, trees by the canopy
    for (x, y) in [(1318.0, 1852.0), (1317.0, 1868.0)]:
        put("furniture/bench", x, y, rot=90)
    put("furniture/bin_steel", 1316.0, 1860.0)
    put("furniture/bin_steel", 1308.0, 1838.0)
    for (x, y, s) in [(1315.0, 1845.0, .6), (1314.0, 1875.0, .62), (1310.0, 1836.0, .55)]:
        put("trees/maple" if s > .58 else "trees/fruit", x, y, 0.0, sc=s)
    put("furniture/bench", 1289.0, 1837.0, rot=170)                      # canteen terrace

    # ---- old houses along Камен Андреев: fruit trees and scrubs in the gardens
    for (x, y, s) in [(1230.0, 1888.0, .8), (1246.0, 1902.0, .6), (1236.0, 1904.0, .55),
                      (1196.0, 1962.0, .8), (1214.0, 1982.0, .6), (1206.0, 1984.0, .55),
                      (1192.0, 1930.0, .78), (1220.0, 1948.0, .6), (1210.0, 1918.0, .55), (1227.0, 1912.0, .5)]:
        put("trees/fruit" if s > .7 else "trees/shrub_b" if s > .58 else "trees/shrub", x, y, .06, sc=s)

    # ---- garage row by the sports complex: bins and scrubs between the sheds
    for (x, y) in [(1272.0, 1816.0), (1259.0, 1828.0), (1240.0, 1842.0)]:
        put("furniture/bin_steel", x, y)
    for (x, y) in [(1281.0, 1800.0), (1266.0, 1806.0), (1250.0, 1816.0)]:
        put("trees/shrub", x, y, .06, sc=r.uniform(.6, .9))

    # ---- КЕТ block and retail: a couple of bins by the doors
    put("furniture/bin_steel", 1249.0, 1956.0)
    put("furniture/bench", 1253.0, 1954.0, rot=250)
    put("furniture/bin_steel", 1357.0, 1960.0)
    put("furniture/bench", 1361.0, 1957.0, rot=70)

    return out