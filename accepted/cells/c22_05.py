"""c22_05: the middle of Lozenets centre - the Hill Hotel block, the Червена стена /
Горски пътник co-ops, the Cherni Vrh corner shops and the big park playground on the
eastern edge (it continues into c23_05 across the cell line). What the shared modules
leave empty: worn dirt paths from the doors to their streets, three clothes lines in
the side yards of the Червена стена blocks, and the playground set with its worn
cross-path, benches and bin.
"""
import math
from ks import D, ground, rng, surfaces
from ks import roads as R

STREETS = {"Горски пътник", "Червена стена", "бул. Джеймс Баучер", "бул. Черни връх", "Петър Станчев"}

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
    """From the wall of every home block to the edge of its street: the path people actually walk.
    Blocks whose ring reaches into neighbouring cells are clipped to this cell."""
    from shapely.geometry import box as sbox, Point as SPoint
    bb = D.cells[cell]["bounds"]
    cellbox = sbox(bb[0] + .5, bb[1] + .5, bb[2] - .5, bb[3] - .5)
    for b in D.in_cell("buildings", cell):
        if b["kind"] in ("garage", "garages", "shed", "service", "guardhouse", "construction"): continue
        ring = b["ring"]
        for e in b["edges"]:
            if e.get("road") not in STREETS or e["party"] > .5 or e["len"] < 4: continue
            p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            nx, ny = e["normal"]
            d0 = min(e.get("road_dist") or 8.0, PATH_MAX)
            pts = []
            t = 1.0
            while t < d0 - 1.6:
                pts.append((mx + nx * t, my + ny * t))
                t += 1.5
            if len(pts) > 1 and all(cellbox.contains(SPoint(*pt)) for pt in pts): _path(m, pts)


def _clothesline(m, p, q):
    """Two steel posts and two sagging wires - the side yards of the Червена стена blocks have a few."""
    zp, zq = ground(*p), ground(*q)
    for (x, y), z in ((p, zp), (q, zq)):
        m.tube("metal_dark", [(x, y, z - .05), (x, y, z + 1.9)], .035, 5)
    for h in (1.78, 1.42):
        pts = [(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t,
                zp + (zq - zp) * t + h - .16 * math.sin(math.pi * t)) for t in (0, .25, .5, .75, 1)]
        m.tube("metal", pts, .006, 4)


def build(cell, m, lod):
    if lod > 0: return
    _door_paths(cell, m)
    # clothes lines in open side yards (checked: posts in yard, out of lanes and buildings)
    for p, q in (((2657.3, -484.6), (2660.9, -487.0)),     # behind w263608379 (11 fl, Червена стена)
                 ((2663.4, -433.2), (2666.6, -435.8)),     # behind w835774545 (8 fl)
                 ((2631.2, -453.6), (2634.2, -456.2))):    # behind w302058178 (5 fl)
        if not R.in_lane(*p) and not R.in_lane(*q):
            _clothesline(m, p, q)
    # worn cross-paths through the park playground (it runs into c23_05 past x = 2800)
    _path(m, [(2768, -509), (2774, -508), (2780, -510), (2786, -514), (2792, -516), (2799, -517)], 1.0)
    _path(m, [(2772, -521), (2778, -519), (2784, -520), (2790, -522), (2797, -523)], .9)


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
    # the park playground on the eastern edge: one set, spread out like the real one
    yield "furniture/climbing_frame", 2780.0, -520.0, z(2780, -520), 20 + r.uniform(-6, 6), 1.0
    yield "furniture/swing", 2776.0, -508.0, z(2776, -508), 105 + r.uniform(-6, 6), 1.0
    yield "furniture/slide", 2788.0, -504.0, z(2788, -504), 180 + r.uniform(-6, 6), 1.0   # chute back into the set
    yield "furniture/seesaw", 2792.0, -514.0, z(2792, -514), 90 + r.uniform(-6, 6), 1.0
    # benches at the west entry and a bin by the swing
    yield "furniture/bench_iron", 2774.0, -516.0, z(2774, -516), 20 + r.uniform(-5, 5), 1.0
    yield "furniture/bin_steel", 2776.0, -506.0, z(2776, -506), r.uniform(0, 360), 1.0
    # a few shrubs edging the playground where the grass meets the trees
    for x, y in ((2771.5, -524.5), (2773.5, -525.0), (2796.5, -495.5), (2794.0, -494.8),
                 (2767.0, -507.0), (2768.5, -505.5)):
        yield "trees/shrub", x, y, ground(x, y) + .02, r.uniform(0, 360), .8 + .4 * r.random()