"""c40_07: Geo Milev quarter — brick blocks, the 12-storey blk 246 and the BAS
institutes. The courtyards between the blocks get worn footpaths people actually
use, a flowerbed at the block entrances and benches under the trees; the mapped
garden behind "Дом на учения" gets a paved path, two flowerbeds and a bench.
Everything is clipped away from lanes and buildings, so nothing lands in a yard
or on a wall.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

FLOWERS = ["#6f7d54", "#7d8a5e", "#8a9060", "#77855a", "#a05a4a", "#b08a3b", "#946a8a"]
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "grass": .06, "yard": .06, "wood": .06, "flowerbed": .06, "path_unpaved": .02}
GARDEN = Polygon([(6355, -51), (6344, -61), (6363, -79), (6374, -69)])

# worn footpaths of the courtyards (between blk 9, blk 246 and the low blocks)
COURT_PATHS = [
    ([(6250, -76), (6254, -84), (6250, -92)], 1.8),
    ([(6254, -84), (6262, -80)], 1.6),
    ([(6244, -90), (6236, -86)], 1.6),
]


def _lanes(cell):
    near = cell_box(cell).buffer(30)
    ps = [R.line(r).buffer(r["width"] / 2, cap_style=2) for r in R.drivable()
          if not r.get("tunnel") and not r.get("bridge") and R.line(r).intersects(near)]
    return shapely.union_all(ps) if ps else Point(1e9, 1e9)


def _builds(cell):
    box = cell_box(cell)
    ps = [b.poly() for b in D.buildings if b.poly().intersects(box)]
    return shapely.union_all(ps) if ps else Point(1e9, 1e9)


def _dbl(m, mat, A, B, C, E, color=None):
    m.tri(mat, [A, B, C, A, C, E, C, B, A, E, C, A], None, color)


def _clump(m, x, y, z, w, h, color):
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot)
        dx, dy = ca * w / 2, sa * w / 2
        _dbl(m, "plastic", (x - dx, y - dy, z), (x + dx, y + dy, z),
             (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


def _flowerbed(m, cell, g, lod, r):
    g = g.intersection(cell_box(cell))
    if g.is_empty: return
    m.drape("soil", g, .10, 4, "#6a5a48")
    if lod: return
    m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, .18), (-.06, .18)], list(g.exterior.coords),
            closed=True, z=lambda xs, ys: ground(xs, ys), caps=False)
    inner = g.buffer(-.2)
    x0, y0, x1, y1 = inner.bounds
    for k in range(max(6, min(40, int(g.area / 5)))):
        for _ in range(6):
            cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
            if inner.contains(Point(cx, cy)): break
        else: continue
        _clump(m, cx, cy, ground(cx, cy) + .10, r.uniform(.38, .66), r.uniform(.15, .28), r.choice(FLOWERS))


def build(cell, m, lod):
    r = rng(cell, "details")
    free = _lanes(cell).union(_builds(cell))
    box = cell_box(cell)
    step = 4 if lod else 2

    for pts, w in COURT_PATHS:
        g = LineString(pts).buffer(w / 2, cap_style=2, resolution=2).difference(free).intersection(box)
        if not g.is_empty: m.drape("gravel", g, .02, step, "#dcd8d0")

    _flowerbed(m, cell, Point(6247, -83).buffer(1.5, resolution=10).difference(free), lod, r)
    _flowerbed(m, cell, Point(6258, -78).buffer(1.3, resolution=10).difference(free), lod, r)

    # the garden behind the House of Scientists
    gp = LineString([(6352, -53), (6360, -63), (6368, -72)]).buffer(1.2, cap_style=2, resolution=2)
    gp = gp.intersection(GARDEN).difference(free).intersection(box)
    if not gp.is_empty: m.drape("paving", gp, .13, step, "#b6b2aa")
    _flowerbed(m, cell, Point(6356, -60).buffer(1.6, resolution=10).intersection(GARDEN).difference(free), lod, r)
    _flowerbed(m, cell, Point(6366, -70).buffer(1.3, resolution=10).intersection(GARDEN).difference(free), lod, r)


def _dz(cell, x, y):
    for cls, g in surfaces(cell).items():
        if g.contains(Point(x, y)): return DZ.get(cls, .0)
    return .0


def place(cell):
    free = _lanes(cell).union(_builds(cell))
    ok = lambda x, y: not free.contains(Point(x, y))
    z = lambda x, y, extra=0: float(ground(x, y)) + _dz(cell, x, y) + extra
    if ok(6252, -86): yield "furniture/bench", 6252.0, -86.0, z(6252, -86), 160.0, 1.0
    if ok(6260, -76): yield "furniture/bench_iron", 6260.0, -76.0, z(6260, -76), 250.0, 1.0
    if ok(6361, -64): yield "furniture/bench", 6361.0, -64.0, z(6361, -64), 300.0, 1.0
    if ok(6255, -80): yield "furniture/bin_steel", 6255.0, -80.0, z(6255, -80), 160.0, 1.0