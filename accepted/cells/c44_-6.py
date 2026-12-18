"""c44_-6 (Mladost 1, blk 46/52): worn paths through the courtyard wood, clotheslines
in the side courtyard, a playground by the north grass, containers at ProMarket."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, roads

WALK = ("yard", "grass", "wood", "bare", "path_unpaved", "path_paved", "pavement")
DZ = {"pavement": .13, "path_paved": .13, "parking": .13, "yard": .06, "grass": .06, "wood": .06,
      "path_unpaved": .02, "bare": .03, "playground": .03, "pitch": .05, "flowerbed": .1}

PATHS = [
    # through the wood south-west of blk 46, from the market side towards the slabs
    [(7042, -2678), (7060, -2672), (7076, -2664)],
    # ProMarket service yard round to the wood
    [(7048, -2700), (7052, -2685), (7055, -2672)],
    # south of blk 52, grass to the wood edge
    [(7158, -2776), (7170, -2774), (7182, -2772)],
]
# clotheslines in the open courtyard between the east slabs (lod0 only)
LINES = [((7160, -2680), (7172, -2688)), ((7146, -2672), (7158, -2680))]
CLOTH = ["#b5b0a4", "#8f9aa5", "#a89c8c", "#6e7d84", "#b0a48c", "#9c8f7f", "#7d8a94"]

_SOIL = "#c2b79d"


def _site(cell):
    sf = surfaces(cell)
    pre = {n: shapely.prepared.PreparedGeometry(g) for n, g in sf.items() if g is not None and not g.is_empty}
    bx = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    lane = shapely.union_all([roads.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in roads.drivable() if not r["tunnel"] and not r["bridge"] and roads.line(r).intersects(bx)]
                             or [Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(bx)] or [Point(1e7, 1e7)])
    mapped = [p for k in ("bench", "waste_basket", "waste_disposal", "recycling", "bollard", "postbox",
                          "hydrant", "bicycle_parking", "street_cabinet", "shelter")
              for p in D.points.get(k, ()) if p["cell"] == cell]
    return pre, lane, hs, mapped


def _cls(x, y, pre):
    for n in ("building", "carriageway", "steps", "water", "cycleway", "flowerbed", "cut", "tram_bed",
              "playground", "pitch", "parking", "path_paved", "path_unpaved", "pavement", "wood",
              "bare", "yard", "grass"):
        g = pre.get(n)
        if g is not None and g.contains(Point(x, y)): return n
    return None


def _free(x, y, S, want=WALK, near=4.0):
    pre, lane, hs, mapped = S
    c = _cls(x, y, pre)
    if c not in want: return False
    if roads.in_lane(x, y, .25) or hs.contains(Point(x, y)): return False
    return all(math.dist((x, y), (p["x"], p["y"])) > near for p in mapped)


def _path(m, pts, width, dz, color=_SOIL):
    m.ribbon("soil", pts, width, lambda xs, ys: ground(xs, ys) + dz, color=color)


def _clothesline(m, a, b, r, lod):
    """two steel poles, two wires, hanging cloth: the ordinary yard of a panelka"""
    za, zb = ground(*a), ground(*b)
    for (x, y), z in ((a, za), (b, zb)):
        m.tube("metal", [(x, y, z), (x, y, z + 2.1)], .05, sides=6, color="#8b8f8c")
    for h in (2.0, 1.55):
        m.tube("metal_dark", [(a[0], a[1], za + h), (b[0], b[1], zb + h)], .012, sides=4, color="#5c5f5c")
    n = max(2, int(math.dist(a, b) / 1.1))
    for i in range(n):
        if r.random() < .35: continue
        t0, t1 = i / n + .1 / n, (i + 1) / n - .1 / n
        x0, y0 = a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0
        x1, y1 = a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1
        z0 = za + (zb - za) * t0 + 2.0
        z1 = za + (zb - za) * t1 + 2.0
        h = r.uniform(.7, 1.25)
        col = CLOTH[r.randrange(len(CLOTH))]
        for s in (0, 1):                                  # two-sided: one quad, one flipped
            q = ((x0, y0, z0), (x1, y1, z1), (x1, y1, z1 - h), (x0, y0, z0 - h))
            if s: q = q[::-1]
            m.quad("fabric", *q, color=col)


def build(cell, m, lod):
    for pts in PATHS:
        _path(m, pts, 1.6, .15)
    if lod == 0:
        r = rng(cell, "lines")
        for a, b in LINES:
            _clothesline(m, a, b, r, lod)


def place(cell):
    S = _site(cell)
    r = rng(cell, "a8")
    spots = []
    for x, y in [(7050, -2676), (7062, -2670), (7054, -2692), (7160, -2772), (7166, -2676)]:
        if _free(x, y, S): spots.append(("furniture/bench", x, y, r.uniform(0, 360)))
    for x, y in [(7046, -2676), (7156, -2772), (7004, -2624), (7048, -2706), (7164, -2672)]:
        if _free(x, y, S): spots.append(("furniture/bin_steel", x, y, r.uniform(0, 360)))
    # playground on the north grass (the mapped point sits on the lane side)
    if _free(7004, -2622, S, ("grass", "yard", "playground"), .8):
        spots.append(("furniture/swing", 7004, -2622, 115.0))
        spots.append(("furniture/slide", 7007, -2620, 200.0))
    # containers + bags at the ProMarket service corner
    for x, y in [(7048, -2712), (7050, -2706)]:
        if _free(x, y, S, ("yard", "bare", "parking", "industrial"), .8): spots.append(("furniture/container", x, y, 30.0 + r.uniform(-8, 8)))
    if _free(7052, -2709, S, ("yard", "bare"), .5): spots.append(("furniture/trashbag", 7052, -2709, r.uniform(0, 360)))
    # bike racks towards the blk 46 staircases
    for x, y in [(7140, -2708), (7076, -2646)]:
        if _free(x, y, S, ("pavement", "path_paved", "yard"), .8): spots.append(("furniture/bike_rack", x, y, r.uniform(0, 180)))
    for n, x, y, rot in spots:
        c = _cls(x, y, S[0]) or "grass"
        yield n, x, y, ground(x, y) + DZ.get(c, .06), rot, 1.0