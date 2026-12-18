"""c-11_-4: the Knyazhevo-Momina Skala forest park on the slope above Prof. Nikolai Derzhavin:
trail junctions, guideposts, benches, the Aleko Konstantinov monument, the park restaurant and
the old 'Dedo Matsot' mehana with its tables outside. Fills what the generic modules leave
empty: worn earth at the junctions and doorways, a stone-ringed flower bed under the monument,
a few extra benches and bins, the tavern's outside tables."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box
from ks import D, ground, rng, surfaces
from ks import roads as R

ORDER = ("building", "cut", "carriageway", "tram_bed", "water", "steps", "cycleway",
         "pavement", "path_paved", "path_unpaved", "parking", "playground", "pitch",
         "flowerbed", "yard", "grass", "bare", "industrial", "wood")


def _cls_fn(sf):
    def cls(x, y):
        p = Point(x, y)
        for k in ORDER:
            g = sf.get(k)
            if g is not None and g.covers(p): return k
        return None
    return cls


def _strip(m, cls, a, b, width, mat, dz, keep, r, jitter=.3, step=1.6, color=None):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < 2: return
    u = d / L; n = np.array([-u[1], u[0]])
    k = max(2, int(L / step))
    run = []
    for t in np.linspace(0, 1, k + 1):
        p = a + d * t + n * r.uniform(-jitter, jitter)
        if cls(*p) in keep: run.append(tuple(p))
        else:
            if len(run) > 1: m.ribbon(mat, run, width * r.uniform(.85, 1.1), lambda xs, ys: ground(xs, ys) + dz, color=color)
            run = []
    if len(run) > 1: m.ribbon(mat, run, width, lambda xs, ys: ground(xs, ys) + dz, color=color)


def build(cell, m, lod):
    if lod > 1: return
    sf = surfaces(cell); cls = _cls_fn(sf)
    r = rng(cell, "details")

    # worn earth where people cut corners: junctions, doorways, the monument plaza
    for a, b, w in [((-3930, -2249), (-3923, -2240), 1.2),      # road crossing to the monument
                    ((-3923, -2240), (-3914, -2233), 1.0),
                    ((-3941, -2312), (-3942, -2344), 1.4),      # road bend to the restaurant door
                    ((-3942, -2344), (-3950, -2350), 1.0),
                    ((-3972, -2233), (-3972, -2242), 1.2),      # tavern to its parking
                    ((-3933, -2266), (-3939, -2266), 1.0),      # track junction by the map board
                    ((-3927, -2228), (-3923, -2240), 1.0)]:
        _strip(m, cls, a, b, w, "soil", .05, ("grass", "yard", "bare", "wood"), r, color="#8a7660")

    # stone-ringed flower bed under the monument
    mx, my = -3923, -2240
    zm = ground(mx, my)
    n = 16
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        x0, y0 = mx + 2.3 * math.cos(a0), my + 2.3 * math.sin(a0)
        x1, y1 = mx + 2.3 * math.cos(a1), my + 2.3 * math.sin(a1)
        z0, z1 = ground(x0, y0), ground(x1, y1)
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        m.box("stone", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 + .16), (math.dist((x0, y0), (x1, y1)) * 1.06, .28, .32), ang, "#a29b91")
    m.drape("soil", shapely.Point(mx, my).buffer(2.15, 10), .10)
    for k in range(22):                                          # a few flowers, not a confetti bed
        a, rr = r.uniform(0, 2 * math.pi), r.uniform(.4, 1.9)
        fx, fy = mx + rr * math.cos(a), my + rr * math.sin(a)
        fz = ground(fx, fy) + .10
        col = r.choice(["#a85a48", "#c09048", "#a86a8a", "#d8c8a0"])
        m.quad("leaf", (fx - .16, fy, fz), (fx + .16, fy, fz), (fx + .10, fy, fz + .36), (fx - .10, fy, fz + .36), col)
        m.quad("leaf", (fx, fy - .16, fz), (fx, fy + .16, fz), (fx, fy + .10, fz + .36), (fx, fy - .10, fz + .36), col)


def place(cell):
    sf = surfaces(cell); cls = _cls_fn(sf)
    r = rng(cell, "place")

    def z(x, y):
        c = cls(x, y)
        return ground(x, y) + (.13 if c in ("pavement", "path_paved", "steps") else .06)

    # extra benches where the mapped ones are thin: monument, restaurant, upper trail
    for x, y, rot in [(-3926, -2236, 60), (-3919, -2244, -120),      # around the monument
                      (-3959, -2341, 90),                            # restaurant door
                      (-3936, -2320, 150), (-3925, -2352, 30)]:      # upper trail
        if R.in_lane(x, y, 1.0): continue
        yield "furniture/bench", x, y, z(x, y), rot, 1.0
    # bins at the two busy spots
    for x, y in [(-3920, -2237), (-3958, -2343)]:
        yield "furniture/bin_steel", x, y, z(x, y), r.uniform(0, 180), 1.0
    # the Dedo Matsot note says the little tables stand outside
    for x, y, rot in [(-3970, -2236, 20), (-3974, -2235, 100), (-3969, -2239, 60)]:
        if not R.in_lane(x, y, 1.0):
            yield "furniture/picnic_table", x, y, z(x, y), rot, 1.0
    # and two by the restaurant, on the pavement strip and in the trees behind it
    for x, y, rot in [(-3957, -2346, 90), (-3944, -2336, 0)]:
        if not R.in_lane(x, y, 1.0):
            yield "furniture/picnic_table", x, y, z(x, y), rot, 1.0