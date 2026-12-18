"""c14_11 — Lagera East, north block: the УМБАЛ "Св. Иван Рилски" complex
with its four courtyard holes, the Митев cardio hospital with its entrance
loop, and bl. 120 (1973) on the west edge.

Details: ring paths with planted centres in the three courtyard holes that
fall in this cell, a paved strip along the bl. 120 entrance row, and two
flowerbeds in the Митев grounds.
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
    """Courtyard hole of the hospital block: ring path, planted centre."""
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


HOLES = [
    Polygon([(1181.8, 601.1), (1169.0, 596.8), (1162.3, 617.0), (1175.0, 621.2)]),
    Polygon([(1172.6, 628.2), (1160.0, 624.0), (1153.9, 642.5), (1166.4, 646.7)]),
    Polygon([(1144.0, 672.8), (1156.2, 676.9), (1164.0, 654.2), (1151.5, 650.0)]),
]


def build(cell, m, lod):
    r = rng(cell, "detail")
    step = 2 if not lod else 4

    for h in HOLES:
        # the first hole is cut by the cell border; its south part is drawn by c14_10
        h = h.intersection(shapely.box(1000, 600, 1200, 800))
        if h.is_empty:
            continue
        _court(m, h, r, lod, step)

    # ---- bl. 120 entrance row on the east face (its south end is in c14_10)
    _path(m, [(1030.0, 600.0), (1027.0, 605.0), (1017.0, 628.0)], 2.4)

    # ---- flowerbeds in the Митев entrance loop, off the carriageway
    _bed(m, shapely.box(1090.0, 761.0, 1102.0, 767.0), r, lod)
    _bed(m, shapely.box(1120.0, 750.0, 1130.0, 756.0), r, lod)


def place(cell):
    g = ground
    # benches on the ring path of the two middle courtyard holes
    yield "furniture/bench", 1177.0, 610.5, g(1177.0, 610.5) + PAV, 200.0, 0.95
    yield "furniture/bench", 1168.0, 636.5, g(1168.0, 636.5) + PAV, 195.0, 0.95
    # benches inside the Митев entrance loop, by the flowerbeds
    yield "furniture/bench", 1088.0, 760.0, g(1088.0, 760.0) + PAV, 20.0, 0.95
    yield "furniture/bench", 1118.0, 753.0, g(1118.0, 753.0) + PAV, 180.0, 0.95