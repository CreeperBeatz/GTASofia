"""c43_-6 (Mladost 1, market cell): worn-earth shortcuts through the courtyard,
street furniture around the metro exits and the Пазар Младост 1 plaza."""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, roads

# ---- where a worn path may run (surface classes) and how high the surfaces sit
WALK = ("yard", "grass", "wood", "bare", "path_unpaved", "path_paved", "pavement")
DZ = {"pavement": .13, "path_paved": .13, "parking": .13, "yard": .06, "grass": .06, "wood": .06,
      "path_unpaved": .02, "bare": .03, "playground": .03, "pitch": .05, "flowerbed": .1}

# worn-earth footpaths, checked against buildings and lanes (see work notes)
PATHS = [
    # metro "Йерусалим" across the yard to the blk 74 courtyard trees
    [(6878, -2626), (6872, -2640), (6868, -2656), (6866, -2672)],
    # blk 74 courtyard: from the pavement past the trees towards the market row
    [(6878, -2732), (6880, -2742), (6884, -2752), (6888, -2764)],
]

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
    """worn-earth strip: ribbon draped on the ground, 4 cm above the grass, under the paving"""
    m.ribbon("soil", pts, width, lambda xs, ys: ground(xs, ys) + dz, color=color)


def build(cell, m, lod):
    for pts in PATHS:
        _path(m, pts, 1.6, .15)


def place(cell):
    S = _site(cell)
    r = rng(cell, "a8")
    spots = []
    # benches looking over the courtyard paths and the plaza
    for x, y in [(6881, -2746), (6886, -2758), (6874, -2648), (6870, -2664), (6946, -2762), (6936, -2768)]:
        if _free(x, y, S): spots.append(("furniture/bench_iron", x, y, 90.0 + r.uniform(-8, 8)))
    # bins and racks at the two metro groups
    for x, y in [(6976, -2756), (6979, -2722), (6944, -2766), (6928, -2770), (6962, -2782)]:
        if _free(x, y, S): spots.append(("furniture/bin_steel", x, y, r.uniform(0, 360)))
    for x, y in [(6972, -2752), (6978, -2721)]:
        if _free(x, y, S): spots.append(("furniture/bike_rack", x, y, r.uniform(0, 180)))
    if _free(6970, -2755, S): spots.append(("furniture/info_board", 6970, -2755, 205.0))
    # bollard line keeping the plaza clear of delivery vans
    for i in range(8):
        x, y = 6940 + i * 2.6, -2757 - .35 * i
        if _free(x, y, S, ("path_paved", "pavement", "yard"), 1.2): spots.append(("furniture/bollard", x, y, 0.0))
    # waste containers in the market service yard behind the Алко row
    for x, y in [(6966, -2790), (6968, -2786)]:
        if _free(x, y, S, ("yard", "bare", "parking", "industrial"), 1.0): spots.append(("furniture/container", x, y, 20.0 + r.uniform(-6, 6)))
    for n, x, y, rot in spots:
        c = _cls(x, y, S[0]) or "grass"
        yield n, x, y, ground(x, y) + DZ.get(c, .06), rot, 1.0