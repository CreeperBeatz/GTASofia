"""c02_36 - the village edge of Moderno predgradie: a flat meadow with scrub where the
city has not been built yet, a row of old houses along Vitkova livada, two workshops by
the dirt road, scattered sheds along 366-ta and the wide new Baba street with its crossing.

What this file adds on top of the shared ground:
  - worn dirt paths people really take: houses -> crossing at Baba, the crossing into the
    open country, and the field-edge track between the eastern houses;
  - small fenced vegetable plots (dyne) beside four houses, with tilled soil;
  - a clothes line in the lane between the two middle houses;
  - yard clutter by the workshops: firewood, drums, tyres, scrap boards, trash bags.
Scrub, garden fruit trees and a few parked cars come through place() as props."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c02_36"
X0, Y0, X1, Y1 = -1400.0, 5600.0, -1200.0, 5800.0

# ---- worn paths (centre lines in metres, width) ------------------------------------
PATHS = [
    ([(-1317, 5611), (-1332, 5620), (-1353, 5631), (-1374, 5644), (-1391, 5652.5)], 1.7),   # houses -> crossing at Baba
    ([(-1393, 5655), (-1397, 5663), (-1399.5, 5669)], 1.4),                                 # crossing -> country track
    ([(-1216.5, 5614.5), (-1214, 5622), (-1212, 5635), (-1210, 5650), (-1208, 5658)], 1.4),  # eastern houses along the field
]
PATH_DZ, PATH_STEP = .03, 2.0

# ---- fenced vegetable plots: (soil rect x0,y0,x1,y1, fence sides) ------------------
# fence sides: "n" "s" "w" "e" along the plot border, gate left open where two meet
GARDENS = [
    ((-1356.0, 5615.0, -1348.5, 5623.0), ("w", "s")),    # west of w519161535
    ((-1375.5, 5621.5, -1369.2, 5629.5), ("w", "s")),    # west of w519161508 (road bends overhead at y~5634)
    ((-1289.4, 5615.0, -1282.2, 5622.5), ("e", "s")),    # gap between w519161523 and w519161473
    ((-1222.0, 5605.0, -1215.5, 5613.0), ("w", "s")),    # west of the old villa
]
SOIL_DZ = .07

FENCE_H, POST_STEP, WIRE_R = 1.1, 2.6, .014

def _posts(m, a, b, r):
    """Wooden fence posts + two barbed wires from a to b (2D), on the ground."""
    (ax, ay), (bx, by) = a, b
    L = ((bx - ax) ** 2 + (by - ay) ** 2) ** .5
    if L < .8: return
    n = max(2, int(round(L / POST_STEP)))
    pts = [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(n + 1)]
    for i, (x, y) in enumerate(pts):
        z = ground(x, y)
        h = FENCE_H + r.uniform(-.06, .06)
        m.box("wood", (x, y, z + h / 2 - .05), (.075, .075, h), r.uniform(0, 90),
              r.choice(["#8a7355", "#7d6a4f", "#94805f", "#6f5f47"]))
    for h in (.5, .95):
        wire = [(x, y, ground(x, y) + h + r.uniform(-.03, .03)) for x, y in pts]
        m.tube("metal_dark", wire, WIRE_R, 4, "#5f5c56")

def _fence(m, rect, sides, r):
    x0, y0, x1, y1 = rect
    for s in sides:
        if s == "w": _posts(m, (x0, y0), (x0, y1), r)
        elif s == "e": _posts(m, (x1, y0), (x1, y1), r)
        elif s == "n": _posts(m, (x0, y1), (x1, y1), r)
        elif s == "s": _posts(m, (x0, y0), (x1, y0), r)

def _soil(m, rect):
    m.drape("soil", sbox(*rect), SOIL_DZ, PATH_STEP, "#e8e2d4")

def _woodpile(m, x, y, rot, r):
    """A stack of sawn boards / firewood on the ground."""
    z = ground(x, y)
    for layer, (nx, ny) in enumerate(((4, 2), (3, 1))):
        for i in range(nx):
            for j in range(ny):
                ln = r.uniform(1.9, 2.7); th = r.uniform(.09, .14)
                ox = (i - (nx - 1) / 2) * .3 + r.uniform(-.04, .04)
                oy = (j - (ny - 1) / 2) * .5 + r.uniform(-.05, .05)
                zz = z + .08 + layer * .26
                m.box("wood", (x + ox * math.cos(math.radians(rot)) - oy * math.sin(math.radians(rot)),
                               y + ox * math.sin(math.radians(rot)) + oy * math.cos(math.radians(rot)), zz),
                      (ln, th, .2), rot + r.uniform(-4, 4),
                      r.choice(["#8a7355", "#9a8262", "#77644a", "#a58c68", "#6e5b43"]))

def _drums(m, pts, r):
    for x, y in pts:
        z = ground(x, y)
        h = r.uniform(.82, .92)
        m.tube("metal", [(x, y, z), (x, y, z + h)], .29, 10, r.choice(["#5a6a72", "#7a5a44", "#4f6a5a", "#8a8f8c"]), caps=True)

def _tyres(m, pts, r):
    for x, y in pts:
        z = ground(x, y)
        n = r.randint(1, 2)
        for k in range(n):
            m.revolve("rubber", [(.14, .02 + k * .19), (.36, .0 + k * .19), (.38, .09 + k * .19), (.36, .19 + k * .19), (.14, .19 + k * .19), (.14, .02 + k * .19)],
                      (x + r.uniform(-.05, .05), y + r.uniform(-.05, .05), z), 9, r.choice(["#3a3a38", "#45443f", "#33342f"]), smooth=False)

def _boards(m, x, y, rot, r):
    z = ground(x, y)
    for k in range(r.randint(2, 4)):
        m.box("wood", (x + r.uniform(-.5, .5), y + r.uniform(-.5, .5), z + .03 + k * .05),
              (r.uniform(.9, 1.8), r.uniform(.12, .2), .045), rot + r.uniform(-25, 25),
              r.choice(["#9a8a68", "#8a7a5c", "#a89672"]))


def build(cell, m, lod):
    if lod >= 1: return                                    # nothing at distance: the meadow is bare ground anyway
    r = rng(cell, "details")
    cb = cell_box(cell)

    # worn paths
    for pts, w in PATHS:
        g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).intersection(cb)
        m.drape("soil", g, PATH_DZ, PATH_STEP, "#ded6c6")

    # vegetable plots and their fences
    for rect, sides in GARDENS:
        _soil(m, rect)
        _fence(m, rect, sides, r)

    # clothes line in the lane between w519161535 and w519161470
    za, zb = ground(-1335.2, 5617.6), ground(-1330.6, 5616.4)
    for (x, y, z) in ((-1335.2, 5617.6, za), (-1330.6, 5616.4, zb)):
        m.tube("metal", [(x, y, z), (x, y, z + 1.9)], .02, 5, "#77787a")
    m.tube("pvc", [(-1335.2, 5617.6, za + 1.82), (-1333, 5617, (za + zb) / 2 + 1.74), (-1330.6, 5616.4, zb + 1.82)], .006, 4, "#d8d4c6")

    # yard clutter by the two workshops and the east sheds
    _woodpile(m, -1344.5, 5609.9, 4, r)
    _drums(m, [(-1339.3, 5609.3), (-1338.4, 5610.0)], r)
    _tyres(m, [(-1347.6, 5609.4)], r)
    _boards(m, -1341.0, 5610.6, 20, r)
    _woodpile(m, -1296.5, 5634.0, -8, r)
    _drums(m, [(-1291.0, 5634.2)], r)
    _tyres(m, [(-1286.5, 5633.6)], r)
    _tyres(m, [(-1203.2, 5662.2)], r)
    _drums(m, [(-1202.6, 5663.4)], r)


# ------------------------------------------------------------------ props
def _exclusions():
    """Everything the props must stay out of: lanes, buildings, the worn paths, the plots."""
    near = sbox(X0 - 30, Y0 - 30, X1 + 30, Y1 + 30)
    lane = shapely.union_all([LineString(rd["pts"]).buffer(rd["width"] / 2 + 1.0, cap_style=2)
                              for rd in R.drivable() if not rd.get("tunnel") and not rd.get("bridge")
                              and LineString(rd["pts"]).intersects(near)] or [Point(1e9, 1e9)])
    bld = shapely.union_all([b.poly().buffer(1.6) for b in D.buildings if b.poly().intersects(near)] or [Point(1e9, 1e9)])
    walk = shapely.union_all([LineString(p).buffer(2.2) for p, _ in PATHS] + [sbox(*g).buffer(2.2) for g, _ in GARDENS])
    shapely.prepare(lane); shapely.prepare(bld); shapely.prepare(walk)
    return lane, bld, walk


def place(cell):
    r = rng(cell, "scrub")
    lane, bld, walk = _exclusions()
    sf = surfaces(cell)
    wood = sf.get("wood")
    if wood is not None and not wood.is_empty: shapely.prepare(wood)
    cb = cell_box(cell).buffer(-2)

    def free(x, y, g=None):
        p = Point(x, y)
        if not cb.contains(p) or lane.contains(p) or bld.contains(p) or walk.contains(p): return False
        if wood is not None and not wood.contains(p): return False
        return True

    # scrub clumps over the meadow (natural=scrub): thorny bushes, dry olive colour.
    # jittered grid so no part of the field stays bare
    for gx in range(int(X0) + 18, int(X1) - 44, 27):
        for gy in range(int(Y0) + 24, int(Y1) - 6, 30):
            if r.random() > .78: continue
            cx, cy = gx + r.uniform(-9, 9), gy + r.uniform(-11, 11)
            if not free(cx, cy): continue
            # keep clear of Baba: its carriageway runs through the north-west corner
            if shapely.LineString([(-1262.06, 5800.9), (-1471.91, 5535.82)]).distance(Point(cx, cy)) < 12: continue
            rad = r.uniform(4.0, 8.0)
            for _ in range(r.randint(9, 16)):
                a, d = r.uniform(0, 2 * math.pi), rad * math.sqrt(r.random())
                x, y = cx + d * math.cos(a), cy + d * math.sin(a)
                if not free(x, y): continue
                name = "trees/shrub" if r.random() < .72 else "trees/shrub_b"
                yield name, x, y, ground(x, y), r.uniform(0, 360), r.uniform(.55, 1.05) if name.endswith("shrub") else r.uniform(.45, .85)

    # fruit trees in the fenced plots and by the houses
    for x, y, s in [(-1352.2, 5618.6, .95), (-1368.5, 5633.2, .9), (-1285.0, 5617.8, 1.0),
                    (-1219.0, 5609.2, 1.05), (-1360.5, 5627.5, .85), (-1210.0, 5657.3, .8)]:
        p = Point(x, y)
        if cb.contains(p) and not lane.contains(p) and not bld.contains(p):
            yield "trees/fruit", x, y, ground(x, y), r.uniform(0, 360), s

    # a few cars where people actually leave them: by the workshops, at the crossing
    for name, x, y, rot in [("vehicles/logan", -1281.5, 5626.5, 5), ("vehicles/vaz", -1281.0, 5631.0, -3),
                            ("vehicles/ducato", -1288.5, 5635.5, 80), ("vehicles/hatch", -1345.5, 5600.9, 55),
                            ("vehicles/saloon", -1390.0, 5649.0, -128)]:
        p = Point(x, y)
        if cb.contains(p) and not bld.contains(p):
            yield name, x, y, ground(x, y), rot, 1.0

    # trash bags by the workshops
    for x, y in [(-1342.2, 5610.4), (-1341.4, 5610.8), (-1293.5, 5634.6)]:
        p = Point(x, y)
        if cb.contains(p) and not bld.contains(p) and not lane.contains(p):
            yield "furniture/trashbag", x, y, ground(x, y), r.uniform(0, 360), r.uniform(.9, 1.15)