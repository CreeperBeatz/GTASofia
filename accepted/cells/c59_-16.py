"""c59_-16 Gorublyane Centre / "Селището": the old village half and the big field to the south.

What this file adds on top of the shared ground modules:
  * worn earth paths from every 1-2 floor house front door towards the lane,
  * low front-yard fences (wood boards or two rails) where the yard really has one,
  * the south field: a paved footway linking the two parking lots and the east footway,
    desire-line earth paths among the trees, wheel stops at the lots,
  * place(): benches under the field trees, bins, containers, bollards at the
    kindergarten and at the lots, picnic tables, bike racks.
Sizes are in metres, z from ground(x, y). Muted colours only.
"""
import math
from shapely.geometry import box, LineString, Point, Polygon

from ks import D, Wall, ground, rng, surfaces, Mesh
from ks import roads as R

CELL = "c59_-16"

PATH_W = 1.3          # worn earth path width
PATH_DZ = 0.09        # grass drapes at 0.06: stay 3 cm above it, never coplanar
FOOT_DZ = 0.16        # paved: pavement drapes at 0.13
FENCE_OFF = 2.3       # front fence stands this far out from the front wall
FENCE_H = 1.05        # board fence height
GATE_W = 1.7          # gap the worn path walks through
STOP_H = 0.12         # wheel-stop kerb at the parking lots

WOOD = "#8d7f6a"      # sun-bleached boards
WOOD_D = "#6f6455"    # posts
METAL = "#5d5a52"     # old railing
CONC = "#a9a49a"      # wheel stops


def _frame(b):
    """(mid, outward normal, length) of the edge a house faces the street with."""
    e = b.main_edge()
    ring = b.ring
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    n = list(e.get("normal") or (0.0, -1.0))
    n = [c / math.hypot(*n) for c in n]
    mid = ((p[0] + q[0]) / 2.0, (p[1] + q[1]) / 2.0)
    return mid, n, math.hypot(q[0] - p[0], q[1] - p[1])


def _free_t(mid, n, t_max, w=PATH_W / 2.0 + 0.2):
    """How far along n from mid a path may go before it stands in a traffic lane."""
    t = 0.0
    while t < t_max:
        t += 0.5
        for s in (0.0, w, -w):
            x = mid[0] + n[0] * t - n[1] * s
            y = mid[1] + n[1] * t + n[0] * s
            if R.in_lane(x, y):
                return max(0.0, t - 0.5)
    return t_max


def _strip(m, a, b, w, mat, dz, step=2.0, color=None):
    """A worn or paved strip from a to b (flat xy), draped on the terrain."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    if L < 0.4:
        return
    ux, uy = dx / L, dy / L
    px, py = -uy * w / 2.0, ux * w / 2.0
    ring = [(a[0] - px, a[1] - py), (b[0] - px, b[1] - py),
            (b[0] + px, b[1] + py), (a[0] + px, a[1] + py)]
    m.drape(mat, Polygon(ring), dz, step, color)


def _fence(m, b, r):
    """Low fence across the front yard with a gate gap where the path goes through."""
    mid, n, L = _frame(b)
    if L < 4.0:
        return
    ux, uy = n[1], -n[0]                       # along the wall
    half = L * 0.42
    a = (mid[0] + n[0] * FENCE_OFF - ux * half, mid[1] + n[1] * FENCE_OFF - uy * half)
    c = (mid[0] + n[0] * FENCE_OFF + ux * half, mid[1] + n[1] * FENCE_OFF + uy * half)
    for k in range(9):
        s = k / 8.0
        x, y = a[0] + (c[0] - a[0]) * s, a[1] + (c[1] - a[1]) * s
        if R.in_lane(x, y, margin=0.0) or Point(x, y).distance(Point(mid)) > L:
            return
    z0 = ground(mid[0], mid[1]) - 0.15
    boards = r.random() < 0.55
    if boards:
        # three board runs left and right of the gate, one low board each
        for s0, s1 in ((0.0, 0.5 - GATE_W / (2 * L)), (0.5 + GATE_W / (2 * L), 1.0)):
            p = (a[0] + (c[0] - a[0]) * s0, a[1] + (c[1] - a[1]) * s0)
            q = (a[0] + (c[0] - a[0]) * s1, a[1] + (c[1] - a[1]) * s1)
            if math.hypot(q[0] - p[0], q[1] - p[1]) < 0.6:
                continue
            m.wall("wood", Wall(p, q, z0 + 0.12, z0 + FENCE_H), color=WOOD)
        # posts at the ends and at the gate
        for s in (0.0, 0.5 - GATE_W / (2 * L), 0.5 + GATE_W / (2 * L), 1.0):
            x, y = a[0] + (c[0] - a[0]) * s, a[1] + (c[1] - a[1]) * s
            m.box("wood", (x, y, z0 + FENCE_H / 2), (0.1, 0.1, FENCE_H), rot=math.degrees(math.atan2(uy, ux)), color=WOOD_D)
    else:
        # two rails on posts, gate gap in the middle
        for s0, s1 in ((0.0, 0.5 - GATE_W / (2 * L)), (0.5 + GATE_W / (2 * L), 1.0)):
            p = (a[0] + (c[0] - a[0]) * s0, a[1] + (c[1] - a[1]) * s0)
            q = (a[0] + (c[0] - a[0]) * s1, a[1] + (c[1] - a[1]) * s1)
            for z in (z0 + 0.55, z0 + 0.92):
                m.tube("metal_dark", [(p[0], p[1], z), (q[0], q[1], z)], 0.03, 5)
        npost = max(3, int(2 * half / 2.2))
        for k in range(npost + 1):
            s = k / npost
            x, y = a[0] + (c[0] - a[0]) * s, a[1] + (c[1] - a[1]) * s
            if abs(s - 0.5) * L < GATE_W / 2:
                continue
            m.box("metal_dark", (x, y, z0 + 0.5), (0.07, 0.07, 1.0), rot=math.degrees(math.atan2(uy, ux)), color=METAL)


def build(cell, m, lod):
    r = rng(cell, "details")
    if cell != CELL:
        return
    # ---- village: worn paths from the house fronts -------------------------
    for b in D.in_cell("buildings", cell):
        if b.levels > 2:
            continue
        if b.ground_min > -4680:               # south field has no house fronts
            continue
        mid, n, L = _frame(b)
        t = _free_t(mid, n, 4.2)
        if t < 1.2:
            continue
        a = (mid[0] + n[0] * 0.2, mid[1] + n[1] * 0.2)
        e = (mid[0] + n[0] * t, mid[1] + n[1] * t)
        _strip(m, a, e, PATH_W, "soil", PATH_DZ, 2.0 if lod == 0 else 6.0)
        if lod == 0 and r.random() < 0.55:
            _fence(m, b, r)
    if lod:
        return

    # ---- south field: paved footway parking lot - parking lot - footway ----
    for a, c in (((10108.0, -4626.0), (10132.0, -4624.0)),
                 ((10165.0, -4630.0), (10183.0, -4641.0))):
        _strip(m, a, c, 2.0, "paving_slab", FOOT_DZ, 3.0)
    # desire lines among the trees
    for a, c in (((10183.0, -4662.0), (10130.0, -4660.0)),
                 ((10130.0, -4660.0), (10096.0, -4657.0)),
                 ((10130.0, -4660.0), (10127.0, -4642.0))):
        _strip(m, a, c, PATH_W, "soil", PATH_DZ, 3.0)
    # wheel stops at the two lots, on the field side
    for x0, x1, y in ((10076.0, 10107.0, -4646.5), (10133.0, 10164.0, -4623.0)):
        for k in range(int((x1 - x0) / 3.0) + 1):
            x = x0 + k * 3.0
            m.box("concrete", (x, y, ground(x, y) + STOP_H / 2), (1.4, 0.25, STOP_H), color=CONC)


def place(cell):
    """Benches, bins, containers, bollards ... all checked out of the lanes and out of the buildings."""
    if cell != CELL:
        return
    hs = [b.poly().buffer(-0.3) for b in D.in_cell("buildings", cell)]
    import shapely
    shapely.prepare(hs[0]) if hs else None
    inside = lambda x, y: any(p.contains(Point(x, y)) for p in hs)
    ok = lambda x, y: not R.in_lane(x, y, margin=0.0) and not inside(x, y)
    g = lambda x, y, dz=0.0: ground(x, y) + dz
    face = lambda x, y, tx, ty: math.degrees(math.atan2(ty - y, tx - x))

    # benches under the four field trees, looking at the desire-line path
    for (x, y), (tx, ty) in (((10095.1, -4661.9), (10100.0, -4660.0)),
                             ((10055.1, -4658.2), (10060.0, -4657.0)),
                             ((10084.2, -4653.9), (10090.0, -4656.0)),
                             ((10117.9, -4623.6), (10122.0, -4624.0))):
        bx, by = x + 2.2, y + 1.6
        if ok(bx, by):
            yield "furniture/bench", bx, by, g(bx, by), face(bx, by, tx, ty), 1.0
    # two picnic tables in the open grass
    for x, y, a in ((10121.0, -4657.0, 20.0), (10098.0, -4652.0, -35.0)):
        if ok(x, y):
            yield "furniture/picnic_table", x, y, g(x, y), a, 1.0
    # kindergarten entrance: iron benches, bins, bike rack, bollard row
    k = D.by_id.get("w175966868")
    if k:
        mid, n, L = _frame(k)
        ex, ey = mid[0] + n[0] * 2.6, mid[1] + n[1] * 2.6
        if ok(ex, ey):
            yield "furniture/bench_iron", ex, ey, g(ex, ey), face(ex, ey, mid[0], mid[1]), 1.0
            yield "furniture/bin_steel", ex + 1.6, ey + 0.4, g(ex + 1.6, ey + 0.4), 0.0, 1.0
            yield "furniture/bike_rack", ex - 2.2, ey + 0.6, g(ex - 2.2, ey + 0.6), 90.0, 1.0
        for k2 in range(5):
            bx, by = mid[0] + n[0] * 1.6 + (k2 - 2) * 1.5 * n[1], mid[1] + n[1] * 1.6 + (k2 - 2) * 1.5 * (-n[0])
            if ok(bx, by):
                yield "furniture/bollard", bx, by, g(bx, by), 0.0, 1.0
    # bins at the two parking lots and by the village sheds
    for x, y in ((10077.0, -4645.0), (10106.0, -4608.0), (10134.0, -4622.0), (10163.0, -4607.0),
                 (10046.0, -4786.0), (10060.0, -4784.0)):
        if ok(x, y):
            yield "furniture/bin_steel", x, y, g(x, y, 0.13), 0.0, 1.0
    # containers and their bags by the big sheds
    for x, y, a in ((10068.0, -4757.0, 15.0), (10140.0, -4794.0, 80.0)):
        if ok(x, y):
            yield "furniture/container", x, y, g(x, y), a, 1.0
            yield "furniture/trashbag", x + 2.0, y + 1.2, g(x + 2.0, y + 1.2), 0.0, 1.0
    yield_ok = ok(10052.0, -4786.0)
    if yield_ok:
        yield "furniture/container_green", 10052.0, -4786.0, g(10052.0, -4786.0), -80.0, 1.0