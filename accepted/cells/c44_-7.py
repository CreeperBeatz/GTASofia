"""c44_-7 (Mladost 1, the big slabs): worn paths across the park grass between blk 66/65/45,
clotheslines in the courtyards, playground next to the hut at the south end."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, roads

WALK = ("yard", "grass", "wood", "bare", "path_unpaved", "path_paved", "pavement")
DZ = {"pavement": .13, "path_paved": .13, "parking": .13, "yard": .06, "grass": .06, "wood": .06,
      "path_unpaved": .02, "bare": .03, "playground": .03, "pitch": .05, "flowerbed": .1}

PATHS = [
    # park grass west of blk 66: from the service road to the south playground
    [(7030, -2880), (7028, -2900), (7026, -2920)],
    [(7030, -2920), (7045, -2908), (7060, -2896)],
    [(7045, -2908), (7040, -2925), (7035, -2940)],
    [(7060, -2896), (7070, -2918), (7080, -2944), (7086, -2962), (7096, -2970), (7096, -2980)],
]
LINES = [((7100, -2860), (7112, -2868)), ((7033, -2898), (7045, -2906))]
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
    for x, y in [(7042, -2912), (7058, -2900), (7072, -2922), (7084, -2950), (7032, -2886), (7094, -2976)]:
        if _free(x, y, S): spots.append(("furniture/bench", x, y, r.uniform(0, 360)))
    for x, y in [(7044, -2910), (7070, -2920), (7084, -2948), (7096, -2976), (7028, -2896), (7036, -2938)]:
        if _free(x, y, S): spots.append(("furniture/bin_steel", x, y, r.uniform(0, 360)))
    # playground on the grass beside the hut (the mapped point sits on its wall)
    if _free(7090, -2979, S, ("grass", "yard", "playground"), .8):
        spots.append(("furniture/swing", 7090, -2979, 135.0))
        spots.append(("furniture/slide", 7093, -2982, 225.0))
        spots.append(("furniture/seesaw", 7088, -2983, 20.0))
    # bike racks towards the staircases of blk 66 / blk 65
    for x, y in [(7062, -2898), (7082, -2946), (7034, -2916)]:
        if _free(x, y, S, ("pavement", "path_paved", "yard"), .8): spots.append(("furniture/bike_rack", x, y, r.uniform(0, 180)))
    # bollards closing the private parking entry from the service road
    for i in range(6):
        x, y = 7031 + i * 4.0, -2849 - .5 * i
        if _free(x, y, S, ("parking", "yard", "bare", "pavement"), 1.0): spots.append(("furniture/bollard", x, y, 12.0))
    for n, x, y, rot in spots:
        c = _cls(x, y, S[0]) or "grass"
        yield n, x, y, ground(x, y) + DZ.get(c, .06), rot, 1.0