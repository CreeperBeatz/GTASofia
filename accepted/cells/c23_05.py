"""c23_05: the north-east corner of Lozenets centre - the 20-floor ЕНЕРГОПРОЕКТ office,
the 14-floor block 122 by the Bourchier boulevard, the low Кораб планина / Галичица /
Трепетлика quarter with its garage rows, and the east end of the park playground on the
cell line. What the shared modules leave empty: worn dirt paths from the doors and the
garage rows to their streets, the second half of the playground set with a worn path,
benches and shrubs in the 122's forecourt and along the office front.
"""
import math
from ks import D, ground, rng, surfaces
from ks import roads as R

STREETS = {"Кораб планина", "Галичица", "Трепетлика", "Свети Седмочисленици",
           "бул. Джеймс Баучер", "Резньовете", "Св. Теодосий Търновски", "service"}

PATH_MAX = 10.0                                        # nobody walks a longer worn line


def _path(m, pts, w=1.15):
    """A worn dirt path along pts; segments that would stand in a traffic lane are dropped."""
    runs, run = [], []
    for (x, y) in pts:
        if R.in_lane(x, y, .1):
            if len(run) > 1: runs.append(run)
            run = []
        else:
            run.append((x, y))
    if len(run) > 1: runs.append(run)
    for s in runs:
        m.ribbon("soil", s, w, lambda xs, ys: ground(xs, ys) + .02, color="#8d7c60")


def _door_paths(cell, m):
    """From the wall of every home block to the edge of its street, and short aprons
    in front of the garage doors - the rows on Трепетлика open straight onto the pavement.
    Blocks whose ring reaches into neighbouring cells are clipped to this cell."""
    from shapely.geometry import box as sbox, Point as SPoint
    bb = D.cells[cell]["bounds"]
    cellbox = sbox(bb[0] + .5, bb[1] + .5, bb[2] - .5, bb[3] - .5)
    for b in D.in_cell("buildings", cell):
        garage = b["kind"] in ("garage", "garages")
        if b["kind"] in ("shed", "service", "guardhouse", "construction"): continue
        ring = b["ring"]
        for e in b["edges"]:
            if e.get("road") not in STREETS or e["party"] > .5 or e["len"] < 4: continue
            p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            nx, ny = e["normal"]
            d0 = min(e.get("road_dist") or 8.0, 3.0 if garage else PATH_MAX)
            pts = []
            t, tmax = 0.6, (d0 - .4) if garage else (d0 - 1.6)
            while t < tmax:
                pts.append((mx + nx * t, my + ny * t))
                t += 1.5
            if garage and not pts: pts = [(mx + nx * .6, my + ny * .6), (mx + nx * 1.8, my + ny * 1.8)]
            if len(pts) > 1 and all(cellbox.contains(SPoint(*pt)) for pt in pts): _path(m, pts, .9 if garage else 1.15)


def build(cell, m, lod):
    if lod > 0: return
    _door_paths(cell, m)
    # worn path along the playground strip that lies inside this cell (the rest is c22_05)
    _path(m, [(2804.0, -515.0), (2804.0, -507.0), (2804.5, -500.0)], 1.0)


def place(cell):
    S = surfaces(cell)
    from shapely.geometry import Point

    DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
          "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
          "pitch": .06, "flowerbed": .06}

    def z(x, y):
        p = Point(x, y)
        for k, g in S.items():
            if g.contains(p):
                return ground(x, y) + DZ.get(k, .0)
        return ground(x, y)

    r = rng(cell, "place")
    # the east end of the park playground: a swing, a slide facing back along the strip,
    # a bench at the tree edge and a bin
    yield "furniture/swing", 2804.0, -512.0, z(2804, -512), 90 + r.uniform(-6, 6), .9
    yield "furniture/slide", 2804.0, -502.0, z(2804, -502), 270 + r.uniform(-6, 6), .9
    yield "furniture/bench_iron", 2806.0, -508.0, z(2806, -508), 180 + r.uniform(-5, 5), 1.0
    yield "furniture/bin_steel", 2802.0, -504.0, z(2802, -504), r.uniform(0, 360), 1.0
    # block 122 forecourt: two iron benches looking over the Галичица parking, shrubs at the base
    for x, y in ((2934.5, -521.5), (2937.0, -527.0)):
        yield "furniture/bench_iron", x, y, z(x, y), 293 + r.uniform(-6, 6), 1.0
    for x, y in ((2935.5, -524.0), (2933.5, -519.5), (2936.0, -526.0)):
        yield "trees/shrub", x, y, ground(x, y) + .02, r.uniform(0, 360), .8 + .4 * r.random()
    # the ЕНЕРГОПРОЕКТ office front on Кораб планина and its west wall by the ATM
    for x, y in ((2833.0, -583.2), (2836.0, -584.5), (2829.0, -582.0),
                 (2802.0, -573.0), (2802.5, -576.5)):
        yield "trees/shrub", x, y, ground(x, y) + .02, r.uniform(0, 360), .9 + .4 * r.random()
    yield "furniture/bin_steel", 2830.5, -581.0, z(2830.5, -581.0), r.uniform(0, 360), 1.0