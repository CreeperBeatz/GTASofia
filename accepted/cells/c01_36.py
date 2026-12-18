"""c01_36: the Оптима Парк estate (3 six-floor blocks off ул. Светла), houses on Светла / Абел Тасман,
the small playground at the south end and the wood to the north. What the generic modules leave
empty: slab paths from the pavement to each block door, flowerbeds, benches and bins by the doors,
playground equipment, a worn path into the wood.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import Mesh, Wall

X0, Y0, X1, Y1 = -1600.0, 5600.0, -1400.0, 5800.0

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "carriageway": 0., "parking": 0., "tram_bed": 0.}
_SF = {}


def _sf(cell):
    if cell not in _SF:
        _SF[cell] = surfaces(cell)
    return _SF[cell]


def zsurf(x, y, cell):
    for k, dz in _DZ.items():
        g = _sf(cell).get(k)
        if g is not None and g.contains(Point(x, y)):
            return ground(x, y) + dz
    return ground(x, y) + .06


FLOWERS = ["#b04a5e", "#c8752e", "#c9b23a", "#7d5a9c", "#b8503e", "#d0913a"]
GREENS = ["#4e6b3f", "#5d7346", "#57704a"]


def _clump(m, x, y, z, w, h, color):
    """A bushy clump: three crossed leaf cards, slightly domed by height steps."""
    for rot in (0, math.pi / 3, 2 * math.pi / 3):
        ca, sa = math.cos(rot), math.sin(rot)
        dx, dy = ca * w / 2, sa * w / 2
        m.quad("plastic", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h * .82), (x - dx, y - dy, z + h * .82), color)
        m.quad("plastic", (x - dx * .62, y - dy * .62, z + h * .55), (x + dx * .62, y + dy * .62, z + h * .55),
               (x + dx * .62, y + dy * .62, z + h), (x - dx * .62, y - dy * .62, z + h), color)


def _bed(m, cx, cy, ln, wd, rot, cell, r):
    """Small oval flowerbed with a kerb ring: two by every block door."""
    a = math.radians(rot)
    pts = [(cx + math.cos(a) * ln / 2 * math.cos(t) - math.sin(a) * wd / 2 * math.sin(t),
            cy + math.sin(a) * ln / 2 * math.cos(t) + math.cos(a) * wd / 2 * math.sin(t))
           for t in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
    g = shapely.Polygon(pts)
    z = ground(cx, cy)
    m.drape("soil", g, .08, 2, "#6a5a48")
    m.sweep("kerb", [(-.04, 0), (.04, 0), (.04, .11), (-.04, .11)], pts, closed=True,
            z=lambda xs, ys: ground(xs, ys) + .0, caps=False, color="#a39d90")
    inner = g.buffer(-.18)
    x0, y0, x1, y1 = inner.bounds
    for k in range(int(inner.area * 1.6)):
        for _ in range(6):
            px, py = r.uniform(x0, x1), r.uniform(y0, y1)
            if inner.contains(Point(px, py)):
                break
        else:
            continue
        # a green mound, a few coloured chips of flowers on top of it
        gw, gh = r.uniform(.5, .8), r.uniform(.3, .55)
        _clump(m, px, py, ground(px, py) + .08, gw, gh, r.choice(GREENS))
        for _ in range(r.randint(4, 7)):
            a = r.uniform(0, 2 * math.pi); rr = r.uniform(.1, gw * .42)
            qx, qy = px + math.cos(a) * rr, py + math.sin(a) * rr
            qz = ground(qx, qy) + .08 + gh * r.uniform(.6, 1.0)
            s = r.uniform(.07, .11); c = r.choice(FLOWERS)
            m.quad("plastic", (qx - s, qy, qz), (qx + s, qy, qz), (qx + s, qy, qz + s), (qx - s, qy, qz + s), c)
            m.quad("plastic", (qx, qy - s, qz), (qx, qy + s, qz), (qx, qy + s, qz + s), (qx, qy - s, qz + s), c)


# ---- slab paths: pavement -> each block door, across the grass ----
PATHS = [
    # block 1 (Светла 48А): front door to the pavement
    ([(-1504.5, 5615.5), (-1508.0, 5611.0), (-1511.5, 5606.5)], 1.6),
    # block 2 (Светла 48Б)
    ([(-1536.0, 5639.5), (-1542.0, 5636.0), (-1548.5, 5633.0)], 1.6),
    # block 3 (Светла 48В)
    ([(-1566.0, 5667.0), (-1571.0, 5662.0), (-1575.5, 5657.5)], 1.6),
    # block 3 back door to the service road
    ([(-1552.0, 5682.0), (-1558.0, 5678.5), (-1566.0, 5676.5)], 1.4),
    # estate footpath along the blocks toward the playground
    ([(-1548.5, 5633.0), (-1530.0, 5620.0), (-1512.0, 5610.5), (-1498.0, 5607.0)], 1.2),
]

# worn dirt path from the service road into the wood
WOOD_PATH = [(-1553.0, 5723.0), (-1556.0, 5712.0), (-1563.0, 5700.0), (-1570.0, 5688.0)]


def build(cell, m, lod):
    if lod:
        return
    r = rng(cell, "detail")
    for pts, w in PATHS:
        ln = shapely.LineString(pts)
        g = ln.buffer(w / 2, cap_style=2, join_style=2).intersection(SBox(X0, Y0, X1, Y1))
        if not g.is_empty:
            m.drape("paving_slab", g, .14, 2, "#c6c1b6")
    # worn path into the wood (already mapped from the north, we connect the estate to it)
    g = shapely.LineString(WOOD_PATH).buffer(.8, cap_style=2).intersection(SBox(X0, Y0, X1, Y1))
    if not g.is_empty:
        m.drape("gravel", g, .09, 2, "#cfc6b4")
    # flowerbeds flanking each block door (offset along the front wall, outward)
    _bed(m, -1502.3, 5611.0, 4.4, 1.6, 130, cell, r)
    _bed(m, -1509.3, 5616.7, 4.4, 1.6, 130, cell, r)
    _bed(m, -1534.8, 5634.8, 4.0, 1.5, 137, cell, r)
    _bed(m, -1541.1, 5640.4, 4.0, 1.5, 137, cell, r)
    _bed(m, -1564.6, 5662.7, 4.0, 1.5, 138, cell, r)
    _bed(m, -1570.2, 5669.0, 4.0, 1.5, 138, cell, r)


def place(cell):
    z = lambda x, y: zsurf(x, y, cell)
    # benches at the block doors, turned to the street
    yield "furniture/bench", -1509.5, 5612.0, z(-1509.5, 5612.0), 320.0, 1.0
    yield "furniture/bench", -1541.0, 5634.5, z(-1541.0, 5634.5), 320.0, 1.0
    yield "furniture/bench", -1570.5, 5660.0, z(-1570.5, 5660.0), 315.0, 1.0
    # bins and containers behind the blocks, by the staircases
    yield "furniture/container", -1516.5, 5627.5, z(-1516.5, 5627.5), 38.0, 1.0
    yield "furniture/container", -1514.8, 5629.3, z(-1514.8, 5629.3), 38.0, 1.0
    yield "furniture/container", -1545.0, 5652.5, z(-1545.0, 5652.5), 47.0, 1.0
    yield "furniture/bin_steel", -1540.5, 5636.1, z(-1540.5, 5636.1), 0.0, 1.0
    yield "furniture/bin_steel", -1570.0, 5660.5, z(-1570.0, 5660.5), 0.0, 1.0
    # playground at the south end of Светла
    yield "furniture/slide", -1487.0, 5605.5, z(-1487.0, 5605.5), 210.0, 1.0
    yield "furniture/swing", -1480.0, 5607.5, z(-1480.0, 5607.5), 30.0, 1.0
    yield "furniture/climbing_frame", -1473.0, 5605.0, z(-1473.0, 5605.0), 0.0, 1.0
    yield "furniture/bench", -1492.5, 5611.0, z(-1492.5, 5611.0), 300.0, 1.0
    # a table in the wood where the path bends
    yield "furniture/picnic_table", -1554.5, 5717.0, z(-1554.5, 5717.0), 15.0, 1.0
    # shrubs softening the block corners
    rr = rng(cell, "shrub")
    for x, y in [(-1513.0, 5622.0), (-1498.0, 5641.0), (-1527.0, 5632.0), (-1544.0, 5645.0),
                 (-1556.0, 5658.0), (-1576.0, 5674.0), (-1552.0, 5684.0), (-1562.0, 5691.0)]:
        yield "trees/shrub_b", x, y, z(x, y), rr.uniform(0, 360), rr.uniform(.8, 1.2)