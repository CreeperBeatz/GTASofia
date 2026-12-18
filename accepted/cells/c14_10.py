"""c14_10 — Lagera East, south block: the hospital wings off bul. Гешов,
the 17-storey tower bl. 121, the 10-storey bl. 122 with ground shops and
the low retail pavilion with its café terrace.

Details: paved forecourt and walking lane through the hospital courtyard
between the two wings with planted beds, tower entrance pads, a paved
terrace in front of the retail pavilion, and the south courtyard hole of
the УМБАЛ complex (ring path + planted centre).
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng

PAV = 0.15        # paving above terrain: yard .06, apron .08, existing paths .13 -> +2 cm
SOIL = 0.10
FLOWERS = ["#8e4a50", "#a07c40", "#77566a", "#96604a", "#687890"]


def _path(m, pts, w=2.4):
    m.ribbon("paving", pts, w, lambda xs, ys: ground(xs, ys) + PAV)


def _dbl(m, mat, A, B, C, D, color):
    m.tri(mat, [A, B, C, A, C, D, C, B, A, D, C, A], None, color)


def _bed(m, g, r, lod):
    m.drape("soil", g, SOIL, 4)
    if lod:
        return
    m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, .16), (-.05, .16)], list(g.exterior.coords),
            closed=True, z=lambda xs, ys: ground(xs, ys), caps=False)
    inner = g.buffer(-.25)
    x0, y0, x1, y1 = inner.bounds
    for _ in range(max(6, min(30, int(g.area / 4)))):
        cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
        if not inner.contains(Point(cx, cy)):
            continue
        z = ground(cx, cy) + SOIL
        h, w = r.uniform(.16, .28), r.uniform(.4, .7)
        for rot in (0, math.pi / 2):
            ca, sa = math.cos(rot) * w / 2, math.sin(rot) * w / 2
            A, B = (cx - ca, cy - sa, z), (cx + ca, cy + sa, z)
            C, D = (cx + ca, cy + sa, z + h), (cx - ca, cy - sa, z + h)
            _dbl(m, "plastic", A, B, C, D, r.choice(FLOWERS))


def _court(m, hole, r, lod, step):
    """Courtyard hole of a hospital block: ring path, planted centre."""
    m.drape("paving", hole.buffer(-.6).difference(hole.buffer(-2.6, 12)), PAV, step)
    m.drape("soil", hole.buffer(-2.6, 12), SOIL, step)
    if lod:
        return
    inner = hole.buffer(-2.6, 12)
    x0, y0, x1, y1 = inner.bounds
    for _ in range(max(8, min(40, int(inner.area / 3)))):
        cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
        if not inner.contains(Point(cx, cy)):
            continue
        z = ground(cx, cy) + SOIL
        h, w = r.uniform(.16, .28), r.uniform(.4, .7)
        for rot in (0, math.pi / 2):
            ca, sa = math.cos(rot) * w / 2, math.sin(rot) * w / 2
            A, B = (cx - ca, cy - sa, z), (cx + ca, cy + sa, z)
            C, D = (cx + ca, cy + sa, z + h), (cx - ca, cy - sa, z + h)
            _dbl(m, "plastic", A, B, C, D, r.choice(FLOWERS))


def build(cell, m, lod):
    r = rng(cell, "detail")
    step = 2 if not lod else 4

    # ---- hospital courtyard between the lung hospital (S) and the next wing (N)
    _path(m, [(1162.0, 440.0), (1160.0, 449.0)], 8.0)          # main entrance forecourt
    _path(m, [(1132.0, 470.0), (1160.0, 468.0), (1188.0, 466.0), (1198.0, 466.0)], 3.0)
    _bed(m, shapely.box(1146.0, 477.0, 1158.0, 483.0), r, lod)
    _bed(m, shapely.box(1176.0, 476.0, 1188.0, 482.0), r, lod)

    # ---- tower bl. 121: small paved pads at its two ground entrances
    _path(m, [(1040.0, 492.0), (1043.0, 489.0)], 5.0)
    _path(m, [(1029.0, 510.0), (1026.0, 513.0)], 5.0)

    # ---- café terrace in front of the retail pavilion (clipped to the cell)
    m.drape("paving_slab", shapely.box(999.0, 507.0, 1012.0, 514.0), PAV, step)
    # ---- the north end of the bl. 120 entrance strip (its cell is c14_11)
    _path(m, [(1033.0, 578.0), (1030.0, 600.0)], 2.4)

    # ---- the two south courtyard holes of the УМБАЛ complex (lie in this cell);
    # the second is cut by the cell border, the rest belongs to c14_11
    _court(m, Polygon([(1190.8, 574.5), (1178.6, 570.5), (1172.3, 589.6), (1184.5, 593.6)]), r, lod, step)
    _court(m, Polygon([(1181.8, 601.1), (1169.0, 596.8), (1162.3, 617.0), (1175.0, 621.2)]).intersection(shapely.box(1000, 400, 1200, 600)), r, lod, step)


def place(cell):
    g = ground
    # café tables on the terrace
    for i, (x, y) in enumerate(((1001.5, 509.5), (1005.0, 510.5), (1008.5, 511.5))):
        yield "furniture/picnic_table", x, y, g(x, y) + PAV, 15.0 + 30.0 * i, 1.0
    # benches at the flowerbed edge, facing the walking lane
    yield "furniture/bench", 1152.0, 474.5, g(1152.0, 474.5) + PAV, -90.0, 0.95
    yield "furniture/bench", 1182.0, 473.5, g(1182.0, 473.5) + PAV, -90.0, 0.95
    # drinking fountain by the tower pad
    yield "furniture/drinking_fountain", 1045.0, 488.0, g(1045.0, 488.0) + PAV, 0.0, 1.0
    # a bench at the terrace end, facing the tower entrance
    yield "furniture/bench", 1000.0, 511.0, g(1000.0, 511.0) + PAV, 0.0, 0.95