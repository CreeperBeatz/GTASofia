"""c39_18 - the west end of Парк Железни врата: a mapped wood standing on a big
concrete / hard yard (depot of the rail works), with the rail line and the level
crossing along the north-east and the steps up from the south.

build(): dusty-grass patches with soil collars under the tree rows (the wood stands
on a concrete yard), extra soil tree pits, and a few worn soil patches where people
cross the yard.
place(): benches, bins, a park info board at the top of the steps, park lamps
along the walking line, and shrubs by the entrances.

Standalone: no imports from other gen/cells files.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

_CLS = ("building", "cut", "carriageway", "tram_bed", "pavement", "path_paved",
        "path_unpaved", "steps", "grass", "yard", "wood", "industrial", "bare")
SOIL_TINT = "#a6b9cb"
GRAVEL_TINT = "#d5d3cd"
GRASS_TINT = "#a9b298"


def blob(cx, cy, rad, rr, n=11, wob=.45, sq=1.0, ang=0.0):
    """Soft noisy ellipse polygon (copied from the shared ground code)."""
    a0 = rr.uniform(0, 2 * math.pi)
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        r = rad * (1 + wob * (rr.random() * 2 - 1))
        x, y = r * math.cos(a), r * math.sin(a) * sq
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return pts


def cls_at(sf, x, y):
    pt = Point(x, y)
    for k in _CLS:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return k
    return None


def in_cell(cell, x, y, margin=1.0):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return x0 + margin <= x <= x1 - margin and y0 + margin <= y <= y1 - margin


def grass_blobs(m, sf, r):
    """Irregular dusty-grass patches under the tree rows, so the wood does not
    read as an empty concrete plaza."""
    x0, y0, x1, y1 = D.cells["c39_18"]["bounds"]
    trees = [(p["x"], p["y"]) for p in D.points["tree"]
             if in_cell("c39_18", p["x"], p["y"], .5)]
    elig = []
    for (x, y) in trees:
        if cls_at(sf, x, y) not in ("industrial", "bare", "yard") or R.in_lane(x, y, .8):
            continue
        rad = 3.2 + 2.8 * r.random()
        # keep the whole blob (with wobble) inside the cell box
        reach = rad * 1.5 + .2
        if not (x0 + reach <= x <= x1 - reach and y0 + reach <= y <= y1 - reach):
            continue
        elig.append((x, y, rad))
    r.shuffle(elig)
    for (x, y, rad) in elig[:30]:
        pts = blob(x, y, rad, r, sq=.75 + .3 * r.random(), ang=r.uniform(0, math.pi))
        m.polygon("grass_dry", pts, z=lambda xs, ys: ground(xs, ys) + .065,
                  color=GRASS_TINT)
        # a soil ring right at the trunk, over the grass
        rad2 = 1.1 + .5 * r.random()
        ring = blob(x, y, rad2, r, n=9, wob=.3, sq=.85)
        m.polygon("soil", ring, z=lambda xs, ys: ground(xs, ys) + .095, color=SOIL_TINT)


def tree_pits(m, sf, r):
    """Soil circles under the trees that stand on the concrete yard."""
    trees = [(p["x"], p["y"]) for p in D.points["tree"]
             if in_cell("c39_18", p["x"], p["y"], .5)]
    elig = [(x, y) for (x, y) in trees
            if cls_at(sf, x, y) in ("industrial", "bare") and not R.in_lane(x, y, .8)]
    r.shuffle(elig)
    x0, y0, x1, y1 = D.cells["c39_18"]["bounds"]
    for (x, y) in elig[:18]:
        rad = 1.5 + .8 * r.random()
        if not (x0 + 3.0 <= x <= x1 - 3.0 and y0 + 3.0 <= y <= y1 - 3.0):
            continue
        ring = [(x + rad * math.cos(t), y + rad * math.sin(t) * .9) for t in [i * math.pi / 6 for i in range(12)]]
        m.polygon("soil", ring, z=lambda xs, ys: ground(xs, ys) + .07, color=SOIL_TINT)


def worn_patches(m, sf, r):
    """Small worn soil patches where the yard gets crossed outside the mapped path."""
    spots = [(6075.0, 2038.0), (6071.0, 2046.0), (6082.0, 2052.0), (6078.0, 2062.0),
             (6066.0, 2070.0), (6095.0, 2085.0), (6120.0, 2090.0)]
    for (x, y) in spots:
        c = cls_at(sf, x, y)
        if c not in ("yard", "industrial"):
            continue
        if R.in_lane(x, y, .6):
            continue
        rad = 1.0 + .8 * r.random()
        ring = [(x + rad * math.cos(t), y + rad * math.sin(t) * .8) for t in [i * math.pi / 7 for i in range(14)]]
        m.polygon("soil", ring, z=lambda xs, ys: ground(xs, ys) + .07, color=SOIL_TINT)


def build(cell, m, lod):
    sf = surfaces(cell)
    r = rng(cell, "detail")
    grass_blobs(m, sf, rng(cell, "blobs"))
    tree_pits(m, sf, rng(cell, "pits"))
    worn_patches(m, sf, r)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "place")

    def ok(x, y, kinds, lane=.8):
        return in_cell(cell, x, y, .5) and cls_at(sf, x, y) in kinds and not R.in_lane(x, y, lane)

    def dz(x, y):
        c = cls_at(sf, x, y)
        return ground(x, y) + (.13 if c in ("pavement", "path_paved", "steps") else .06)

    # info board at the top of the steps, facing south towards them
    if ok(6073.0, 2034.0, ("yard", "grass")):
        yield "furniture/info_board", 6073.0, 2034.0, dz(6073.0, 2034.0), 270.0, 1.0
    # benches along the walking line through the tree rows
    for (x, y, rot) in ((6070.0, 2100.0, 170.0), (6110.0, 2095.0, 190.0),
                        (6140.0, 2085.0, 210.0), (6055.0, 2090.0, 120.0)):
        if ok(x, y, ("industrial", "wood", "grass", "yard")):
            yield "furniture/bench_iron", x, y, dz(x, y), rot, 1.0
    # bins by the benches and the entrance
    for (x, y) in ((6085.0, 2103.0), (6152.0, 2097.0), (6068.0, 2040.0)):
        if ok(x, y, ("industrial", "wood", "grass", "yard", "pavement")):
            yield "furniture/bin_steel", x, y, dz(x, y), r.uniform(0, 360), 1.0
    # park lamps along the walking line
    for (x, y, rot) in ((6078.0, 2108.0, 0.0), (6120.0, 2120.0, 90.0), (6062.0, 2058.0, 180.0)):
        if ok(x, y, ("industrial", "wood", "grass", "yard")):
            yield "lights/lamp_park", x, y, dz(x, y), rot, 1.0
    # shrubs by the entrance and under a few trees
    for (x, y) in ((6076.0, 2037.0), (6070.5, 2036.5), (6085.5, 2101.0),
                   (6141.5, 2087.5), (6112.0, 2097.5), (6057.0, 2091.5)):
        if ok(x, y, ("industrial", "wood", "grass", "yard")) and r.random() < .8:
            yield "trees/shrub", x, y, ground(x, y) + .06, r.uniform(0, 360), .7 + .4 * r.random()