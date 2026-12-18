"""c58_-17 Gorublyane centre: the old village core.
Garage co-op court between the two long sheds with worn tracks and a transformer
hut, village yards with clothes lines, tyre planters, a sandbox, side fences,
worn paths from door to street, two flower beds by the streets, benches / bins /
containers / parked cars. Every anchor was checked against the building rings,
lanes and surfaces; free() guards drop anything that does not fit at runtime."""
import math
import functools
from shapely.geometry import Polygon, Point, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c58_-17"
X0, Y0, X1, Y1 = 9800, -5000, 10000, -4800

# muted laundry and tyre colours
LAUNDRY = ["#b0562e", "#4a6a8a", "#c9c2b2", "#7c3f62", "#8a8f8c", "#d3b49c"]
TYRES = ["#3a3a38", "#6a655c", "#4a5a6a", "#5a4a3a"]


@functools.lru_cache(maxsize=1)
def _near_blds():
    out = []
    for b in D.buildings:
        cx, cy = b["centre"]
        if X0 - 30 <= cx <= X1 + 30 and Y0 - 30 <= cy <= Y1 + 30:
            out.append(Polygon(b["ring"]))
    return out


def _bld_hit(x, y, pad=0.15):
    p = Point(x, y)
    return any(q.buffer(pad).contains(p) for q in _near_blds())


def free(x, y, pad=0.35):
    """True where nothing is built and no car drives (small objects, people, laundry)."""
    if not (X0 + .5 <= x <= X1 - .5 and Y0 + .5 <= y <= Y1 - .5):
        return False
    if R.in_lane(x, y, .2):
        return False
    return not _bld_hit(x, y, pad)


def _g(x, y):
    return ground(x, y)


def _seg_clear(pts, half, pad=.12):
    """True when a ribbon of width 2*half along the polyline touches no building
    and stays off the drivable lanes (samples every ~.5 m across its width)."""
    for k in range(len(pts) - 1):
        ax, ay = pts[k]; bx, by = pts[k + 1]
        L = math.dist(pts[k], pts[k + 1]) or 1.0
        n = max(2, int(L * 2))
        nx, ny = -(by - ay) / L * half, (bx - ax) / L * half
        for j in range(n + 1):
            t = j / n
            x, y = ax + (bx - ax) * t, ay + (by - ay) * t
            if not (free(x, y, pad) and free(x + nx, y + ny, pad) and free(x - nx, y - ny, pad)):
                return False
    return True


def path(m, pts, w, mat, dz=.03):
    """Worn strip along a polyline, laid on the terrain; skipped when it would
    run into a wall or onto the carriageway."""
    if not _seg_clear(pts, w / 2):
        return
    m.ribbon(mat, pts, w, lambda xs, ys: ground(xs, ys) + dz)


def clothline(m, a, b, r):
    """Two wooden posts with a sagging wire and a couple of hung cloths."""
    za, zb = _g(*a), _g(*b)
    for (x, y), z in ((a, za), (b, zb)):
        m.tube("wood", [(x, y, z - .05), (x, y, z + 2.05)], .045, 6, "#7a6a52")
    n = 4
    pts = []
    for k in range(n + 1):
        t = k / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t + 1.95 - .18 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, .006, 4, "#4a4a48")
    for t in (.3, .62):
        k = int(t * n)
        x, y, z = pts[k]
        m.box("fabric", (x, y, z - .38), (.55, .03, .72), rot=r.uniform(-6, 6), color=r.choice(LAUNDRY))


def wire_fence(m, a, b):
    """Low farm fence: concrete posts, three wires."""
    L = math.dist(a, b)
    n = max(2, round(L / 2.5))
    za, zb = _g(*a), _g(*b)
    top = []
    for k in range(n + 1):
        t = k / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t
        m.box("concrete", (x, y, z + .5), (.08, .08, 1.0), color="#a8a49a")
        top.append((x, y, z))
    for h in (.45, .7, .95):
        m.tube("metal_dark", [(x, y, z + h) for x, y, z in top], .006, 4, "#5a5a56")


def tyre_stack(m, x, y, n, r):
    z = _g(x, y)
    for k in range(n):
        m.revolve("rubber", [(.19, 0), (.33, .03), (.36, .1), (.33, .17), (.19, .2), (.19, 0)],
                  (x + r.uniform(-.03, .03), y + r.uniform(-.03, .03), z + .02 + k * .17), 10,
                  r.choice(TYRES))


def flowerbed(m, cx, cy, sx, sy, r):
    """Brick-edged bed with soil, on the pavement / yard."""
    z = _g(cx, cy)
    t = .12
    for (ex, ey, w, h) in ((cx, cy - sy / 2, sx, t), (cx, cy + sy / 2, sx, t),
                           (cx - sx / 2, cy, t, sy), (cx + sx / 2, cy, t, sy)):
        m.box("brick", (ex, ey, z + .12), (w, h, .24), color="#9a5a44")
    m.polygon("soil", sbox(cx - sx / 2 + t, cy - sy / 2 + t, cx + sx / 2 - t, cy + sy / 2 - t).exterior.coords, z + .1)
    for k in range(6):                                   # a few dry grass tufts
        x, y = cx + r.uniform(-sx / 2 + .3, sx / 2 - .3), cy + r.uniform(-sy / 2 + .3, sy / 2 - .3)
        m.tube("grass_dry", [(x, y, z + .1), (x + r.uniform(-.06, .06), y + r.uniform(-.06, .06), z + r.uniform(.3, .5))], .012, 4, "#b0a878")


def substation(m, x, y, r):
    """Small concrete transformer hut on a gravel pad."""
    z = _g(x, y)
    m.drape("gravel", sbox(x - 1.4, y - 1.1, x + 1.4, y + 1.1), .07, 2)
    m.box("concrete", (x, y, z + .95), (1.6, 1.2, 1.9), color="#b3aea2")
    m.box("metal_dark", (x, y - .61, z + .85), (.7, .04, 1.5), color="#5d6360")   # door
    m.box("concrete", (x, y, z + 1.95), (1.7, 1.3, .1), color="#9d9a92")          # cap


def build(cell, m, lod):
    if lod != 0:
        return
    r = rng(CELL, "details")

    # ---- garage co-op court (NW): gravel yard in the gap between the two long
    # sheds (w175962885 / w175962888), worn tracks, transformer hut at the west end
    m.drape("gravel", sbox(9844.5, -4857.4, 9865.2, -4851.6), .07, 2)
    path(m, [(9848, -4854.6), (9856, -4854.2), (9862, -4854.6)], 2.4, "gravel", .12)
    path(m, [(9864, -4850.5), (9864.1, -4844), (9863.7, -4833)], 1.7, "soil", .07)
    if free(9846, -4854.5, 1.5) and free(9844.6, -4855.6, .2) and free(9847.4, -4853.4, .2):
        substation(m, 9846, -4854.5, r)

    # ---- village (SW): worn paths through the gaps between the old houses
    for pts in ([(9837.2, -4977), (9837, -4981), (9836.8, -4984.5)],
                [(9836, -4956.6), (9845, -4956.6), (9853, -4956.7), (9857.5, -4956.9)]):
        path(m, pts, 1.4, "soil", .07)

    # ---- clothes lines in side yards (checked free)
    for a, b in (((9838.6, -4958.3), (9841.8, -4957.3)),
                 ((9850.5, -4932.5), (9854, -4930.5)),
                 ((9849, -4870), (9854, -4869.5))):
        if free(*a) and free(*b):
            clothline(m, a, b, r)

    # ---- low wire side fences between the village plots (the two free gaps)
    for a, b in (((9827.35, -4937.8), (9827.35, -4923.8)),
                 ((9812.1, -4935.8), (9812.1, -4924.2))):
        L = math.dist(a, b)
        n = max(2, round(L / 2.5))
        if all(free(a[0], a[1] + (b[1] - a[1]) * k / n, .3) for k in range(n + 1)):
            wire_fence(m, a, b)

    # ---- courtyard of the long house at Самоковско шосе: sandbox, tyres, picnic spot
    if free(9848, -4871):
        z = _g(9848, -4871)
        for (ex, ey, w, h) in ((9848, -4872, 2.0, .1), (9848, -4870, 2.0, .1),
                               (9847, -4871, .1, 2.0), (9849, -4871, .1, 2.0)):
            m.box("wood", (ex, ey, z + .14), (w, h, .28), color="#8a7458")
        m.polygon("sand", sbox(9847.05, -4871.95, 9848.95, -4870.05).exterior.coords, z + .2)
    tyre_stack(m, 9851.2, -4870.5, 2, r)
    tyre_stack(m, 9835.5, -4955.0, 3, r)
    tyre_stack(m, 9826.6, -4940.5, 2, r)

    # ---- flower beds by the streets
    for cx, cy, sx, sy in ((9966.5, -4916.8, 4.0, 1.6), (9882, -4962, 3.2, 1.6)):
        if free(cx, cy, .5):
            flowerbed(m, cx, cy, sx, sy, r)


def place(cell):
    """Benches, bins, containers and parked cars the map data does not name."""
    z = lambda x, y: ground(x, y)

    def ok(x, y, pad=.8):
        return not R.in_lane(x, y, .3) and not _bld_hit(x, y, pad)

    # benches: one by the crossing, one in the village, one at the second bus stop
    if ok(9881, -4915.5, 1.0):
        yield "furniture/bench_iron", 9881, -4915.5, z(9881, -4915.5) + .13, 94, 1.0
    if ok(9830, -4950, 1.0):
        yield "furniture/bench", 9830, -4950, z(9830, -4950) + .02, 15, 1.0
    if ok(9881, -4957, 1.0):
        yield "furniture/bench_iron", 9881, -4957, z(9881, -4957) + .13, 5, 1.0
    # bins by the restaurant corner (east of its wall, clear of the terrace),
    # the bus stop and the garage court
    if ok(9884.8, -4894.5, .6):
        yield "furniture/bin_steel", 9884.8, -4894.5, z(9884.8, -4894.5) + .13, 270, 1.0
    if ok(9882.8, -4959.5, .6):
        yield "furniture/bin_steel", 9882.8, -4959.5, z(9882.8, -4959.5) + .13, 0, 1.0
    if ok(9861.2, -4852.6, .6):
        yield "furniture/bin_steel", 9861.2, -4852.6, z(9861.2, -4852.6) + .09, 0, 1.0
    # grey container group at the village entrance on Музейна
    if ok(9815, -4981, .8):
        yield "furniture/container", 9815, -4981, z(9815, -4981) + .02, 16, 1.0
    if ok(9816.6, -4980.6, .8):
        yield "furniture/container", 9816.6, -4980.6, z(9816.6, -4980.6) + .02, 14, 1.0
    if ok(9813.8, -4981.8, .8):
        yield "furniture/trashbag", 9813.8, -4981.8, z(9813.8, -4981.8) + .02, 40, 1.0
    # cars in the garage court, facing the sheds (on the gravel pad)
    for n, x, y, rot in (("hatch", 9852, -4856.1, 2), ("wagon", 9856.5, -4852.8, 181),
                         ("hatch5", 9860.5, -4856.0, 358), ("suzuki", 9864, -4846.5, 88)):
        if ok(x, y, 1.0):
            yield "vehicles/" + n, x, y, z(x, y) + (.07 if y > -4858 else 0), rot, 1.0
    # cars on the village verge along Музейна
    for n, x, y, rot in (("vaz", 9835, -4984, 16), ("punto", 9844, -4983.5, 14),
                         ("compact", 9852, -4982.5, 12)):
        if ok(x, y, 1.0):
            yield "vehicles/" + n, x, y, z(x, y), rot, 1.0