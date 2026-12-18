"""c15_16 details: the fenced basketball court gets a small concrete stand, bins and a bench;
young limes and maples line the residential streets on the east side; the industrial rows get
bins, containers and scrubs between the sheds. Ground of the valley: about -29...-30 m."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as RO

CELL = "c15_16"
COURT = [[1357.8, 1795.5], [1354.3, 1778.2], [1382.6, 1772.4], [1386.2, 1789.8]]   # fenced pitch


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
    r = rng(CELL, "stand")
    # ---- concrete stand inside the basketball court, along the south-west sideline
    B, C = Point(*COURT[1]), Point(*COURT[2])
    d = shapely.LineString([COURT[1], COURT[2]])
    ang = math.atan2(C.y - B.y, C.x - B.x)
    n = (-math.sin(ang), math.cos(ang))                       # towards the court centre
    length = 20.0
    s0 = 6.0                                                  # start along the edge
    for i in range(4):                                        # i = 0 is the back row
        tn = 1.5 + (3 - i) * 0.95                             # distance of the row from the fence
        h = 0.35 * (i + 1)
        cx = B.x + math.cos(ang) * (s0 + length / 2) + n[0] * tn
        cy = B.y + math.sin(ang) * (s0 + length / 2) + n[1] * tn
        m.box("concrete", (cx, cy, ground(cx, cy) + h / 2 - .05), (length, .95, h + .1),
              rot=math.degrees(ang), color="#b0aca0")
    # end posts of the stand, a little rusty
    for s in (s0 - .3, s0 + length + .3):
        px, py = B.x + math.cos(ang) * s + n[0] * 2.4, B.y + math.sin(ang) * s + n[1] * 2.4
        m.box("metal_dark", (px, py, ground(px, py) + 1.3), (.12, .12, 2.6), rot=0, color="#6e7d84")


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
        out.append((name, round(x, 2), round(y, 2), round(ground(x, y) + dz, 2),
                    r.uniform(0, 360) if rot is None else round(rot, 1), round(sc, 3)))

    def surf(x, y):
        for k, g in sf.items():
            if g is not None and not g.is_empty and g.contains(Point(x, y)):
                return k
        return None

    # ---- basketball court: bench and bin by the stand, a ball rack corner
    B, C, Dp = Point(*COURT[1]), Point(*COURT[2]), Point(*COURT[3])
    edge = shapely.LineString([COURT[1], COURT[2]])
    ang = math.atan2(C.y - B.y, C.x - B.x)
    n = (-math.sin(ang), math.cos(ang))
    for s, off, name in ((10.0, 5.6, "furniture/bench"), (24.0, 5.6, "furniture/bench"), (17.0, 6.8, "furniture/bin_steel")):
        x = B.x + math.cos(ang) * s + n[0] * off
        y = B.y + math.sin(ang) * s + n[1] * off
        put(name, x, y, .06, rot=math.degrees(ang) + 180)
    put("furniture/bike_rack", Dp.x - 2.0, Dp.y - 1.5)

    # ---- street trees along the residential streets (east side of the cell)
    for road in D.in_cell("roads", CELL):
        if road.get("kind") not in ("residential", "service"):
            continue
        ln = RO.line(road)
        L = ln.length
        if L < 25:
            continue
        rr = rng(road["id"], "streettrees")
        n_t = max(2, int(L / 13))
        for i in range(n_t):
            s = L * (i + .5) / n_t
            a = ln.interpolate(s)
            b = ln.interpolate(min(L, s + 3))
            ang2 = math.atan2(b.y - a.y, b.x - a.x) + math.pi / 2
            for side in (-1, 1):
                if rr.random() < .4:
                    continue
                x, y = a.x + math.cos(ang2) * 4.7 * side, a.y + math.sin(ang2) * 4.7 * side
                if not ok(x, y):
                    continue
                c = surf(x, y)
                if c in ("carriageway", "building", "industrial", "pitch"):
                    continue
                put(rr.choice(["trees/lime", "trees/maple", "trees/ash_b"]), x, y, 0.0, sc=rr.uniform(.5, .72))

    # ---- industrial rows (west): bins by the sheds, containers by the warehouse, scrubs
    for (x, y) in [(1240.0, 1663.0), (1262.0, 1672.0), (1284.0, 1683.0)]:
        put("furniture/bin_steel", x, y)
    put("furniture/container", 1330.0, 1692.0, rot=r.uniform(0, 180))
    put("furniture/container", 1336.0, 1700.0, rot=r.uniform(0, 180))
    for (x, y) in [(1256.0, 1740.0), (1244.0, 1752.0), (1263.0, 1758.0)]:
        put("trees/shrub", x, y, .06, sc=r.uniform(.6, .95))

    # ---- shops and the two-storey warehouse front: benches, bins
    put("furniture/bench", 1346.0, 1708.5, rot=150)
    put("furniture/bin_steel", 1338.0, 1706.0)
    put("furniture/bench", 1288.0, 1700.0, rot=20)
    put("furniture/bin_steel", 1310.0, 1704.0)

    # ---- house yards: fruit trees and scrubs
    for (x, y, s) in [(1383.0, 1680.0, .8), (1398.0, 1695.0, .6), (1390.0, 1697.0, .55)]:
        put("trees/fruit" if s > .7 else "trees/shrub_b", x, y, .06, sc=s)
    for (x, y, s) in [(1248.0, 1770.0, .75), (1270.0, 1790.0, .6), (1258.0, 1790.0, .55)]:
        put("trees/fruit" if s > .7 else "trees/shrub", x, y, .06, sc=s)

    # ---- sports centre corner: two trees and a bin where the gate is
    put("trees/maple", 1333.0, 1782.0, sc=.6)
    put("trees/lime", 1332.0, 1795.0, sc=.62)
    put("furniture/bin_steel", 1334.5, 1788.0)

    return out