"""c13_10 — Lagera East / ж.к. Хиподрума, north block.

Street-level details the ground modules don't know about:
the worn walking corridor between the two parallel 8-storey panel slabs
(bl. 116 / 117, 1972-73), paved strips in front of the entrance rows of
bl. 34 / 39, the little paved plaza of the Св. Пимен Зографски chapel
(2012) at the school's north-east corner, school and clinic forecourts.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng

PAV = 0.15        # paving above terrain: yard .06, apron .08, existing paths .13 -> +2 cm
SOIL = 0.10
FLOWERS = ["#8e4a50", "#a07c40", "#77566a", "#96604a", "#687890"]


def _path(m, pts, w=2.4):
    m.ribbon("paving", pts, w, lambda xs, ys: ground(xs, ys) + PAV)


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
            m.tri("plastic", [A, B, C, A, C, D, C, B, A, D, C, A], None, r.choice(FLOWERS))


def build(cell, m, lod):
    r = rng(cell, "detail")
    step = 2 if not lod else 4

    # ---- walking corridor across the bare yard between bl. 117 (front, SE)
    # and the back wall of bl. 116 (NW), ~50 m of worn ground today
    _path(m, [(959.0, 532.6), (947.6, 549.0), (936.0, 565.0), (931.6, 572.0)], 2.6)
    _path(m, [(928.0, 572.0), (940.0, 563.0), (952.0, 554.0)], 2.0)

    # ---- entrance rows of bl. 39 (1948) and bl. 34 (1962): worn strips
    _path(m, [(919.0, 453.0), (931.0, 461.0), (946.0, 471.0)], 2.4)
    _path(m, [(828.0, 587.0), (838.0, 594.0), (848.0, 601.0)], 2.4)

    # ---- chapel plaza: round paving around the 2012 chapel, links to school
    plaza = Point(868.2, 556.1).buffer(6.5, 24)
    m.drape("paving_slab", plaza, PAV, step)
    _path(m, [(873.0, 560.0), (884.0, 562.0), (891.0, 556.0)], 2.0)

    # ---- school forecourts and clinic entrance
    _path(m, [(861.0, 505.0), (869.0, 510.0)], 3.0)
    _path(m, [(877.0, 429.0), (874.0, 434.0)], 7.0)

    # ---- two small flowerbeds: one beside the corridor, one west of the plaza
    _bed(m, shapely.box(952.0, 544.0, 960.0, 550.0), r, lod)
    _bed(m, shapely.box(858.0, 545.0, 866.0, 551.0), r, lod)


def place(cell):
    g = ground
    # benches looking at the chapel plaza
    for a in (35.0, 150.0, 265.0):
        x = 868.2 + 5.2 * math.cos(math.radians(a))
        y = 556.1 + 5.2 * math.sin(math.radians(a))
        rot = math.degrees(math.atan2(556.1 - y, 868.2 - x))
        yield "furniture/bench", x, y, g(x, y) + PAV, rot, 0.95
    # bike racks by the school's south-east entrance
    yield "furniture/bike_rack", 863.0, 506.0, g(863.0, 506.0) + PAV, 20.0, 1.0
    yield "furniture/bike_rack", 865.0, 507.6, g(865.0, 507.6) + PAV, 20.0, 1.0
    # a bench in the corridor, facing the bl. 117 facade
    yield "furniture/bench", 944.0, 556.0, g(944.0, 556.0) + PAV, -35.0, 0.95