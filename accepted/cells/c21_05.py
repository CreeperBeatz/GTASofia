"""c21_05: the quiet Cherni Vrh-side streets of Lozenets centre - villas and 3-6 floor co-op
blocks on Chervena Stena and Gorski patnik, the 12-floor tower at Petar Stancev, the Marinela
complex at Bourchier. What the shared modules leave empty: worn dirt paths from every door to
the pavement, a couple of clothes lines in the side yards, shrubs and benches at the tower and
the kindergartens, a small paved forecourt in front of the tower.
"""
import math
from ks import D, ground, rng, surfaces
from ks import roads as R

STREETS = {"Горски пътник", "Червена стена", "Бунтовник", "Петър Станчев"}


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
    Blocks whose ring reaches into neighbouring cells (the Marinela complex) are clipped to this cell."""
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
            d0 = e.get("road_dist") or 8.0
            pts = []
            t = 1.0
            while t < min(d0, 10.0) - 1.6:
                pts.append((mx + nx * t, my + ny * t))
                t += 1.5
            if len(pts) > 1 and all(cellbox.contains(SPoint(*pt)) for pt in pts): _path(m, pts)


def _clothesline(m, p, q):
    """Two steel posts and two sagging wires - the yards of Gorski patnik have a few."""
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
    r = rng(cell, "lines")
    # clothes lines in open side yards (checked: not in a lane, not in a building)
    for p, q in (((2527.5, -470.5), (2531.0, -472.8)),
                 ((2463.0, -446.0), (2466.0, -444.6))):
        if not R.in_lane(*p) and not R.in_lane(*q):
            _clothesline(m, p, q)
    # worn shortcut through the wood south of Gorski patnik 9
    _path(m, [(2560, -408), (2566, -404), (2572, -401)], 1.0)


def place(cell):
    S = surfaces(cell)
    from shapely.geometry import Point

    def z(x, y):
        p = Point(x, y)
        for k, g in S.items():
            if g.contains(p):
                return ground(x, y) + (.13 if k in ("pavement", "path_paved", "steps") else .0)
        return ground(x, y)

    r = rng(cell, "place")
    # benches: the tower forecourt on Chervena Stena, the kindergarten corner, the boulevard walk
    for x, y, rot in ((2566.0, -479.6, 262), (2574.0, -478.9, 268),      # tower forecourt, facing the road
                      (2586.5, -477.6, 265),
                      (2406.0, -522.0, 265), (2409.0, -521.5, 280),      # DG Veselushka south yard
                      (2494.0, -473.0, 200)):                            # Cherni Vrh 22 by its gate
        yield "furniture/bench_iron", x, y, z(x, y), rot + r.uniform(-4, 4), 1.0
    # shrubs along the tower base and the kindergarten fences
    for x, y in ((2560.5, -480.5), (2569.0, -479.0), (2580.0, -477.8), (2591.0, -476.8),
                 (2398.0, -483.0), (2404.0, -480.5), (2431.0, -489.0), (2413.0, -524.0)):
        yield "trees/shrub", x, y, ground(x, y) + .02, r.uniform(0, 360), .8 + .4 * r.random()
    # bins by the tower entrances
    for x, y in ((2571.5, -480.0), (2589.0, -478.0)):
        yield "furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0