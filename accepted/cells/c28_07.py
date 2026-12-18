"""c28_07: the church square at Св. Иван Рилски.

The mapped ground has grass and a paving approach; the church wants the small formal
details of a Sofia parish square: two flowerbeds flanking the approach, two round
planters by the steps, benches towards the church and a notice board.
"""
import math
from shapely.geometry import Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

FLOWERS = ["#a8524a", "#b8923f", "#cfc8ba", "#6f5588", "#b06038", "#94405a", "#a89a45"]
GREENS = ["#5f7047", "#6d7c4e", "#57683f"]
KERB_H = .16

# church entrance (steps at 3977..3981, y -155..-157); approach comes from the west
BEDS = [sbox(3969.8, -152.0, 3976.2, -150.2),      # north bed, along the approach
        sbox(3969.8, -161.0, 3976.2, -159.2)]      # south bed
PLANTERS = [(3979.0, -152.6, .7), (3979.0, -158.6, .7)]


def _dbl(m, mat, A, B, C, Dq, color=None):
    m.tri(mat, [A, B, C, A, C, Dq, C, B, A, Dq, C, A], None, color)


def _clump(m, x, y, z, w, h, color):
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        _dbl(m, "plastic", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


def _bed(m, cell, poly, lod, r):
    """Rectangular flowerbed: soil, kerb ring, flower clumps (as ground/areas does)."""
    if not cell_box(cell).covers(poly.representative_point()): return
    m.drape("soil", poly, .10, 4)
    ring = list(poly.exterior.coords)
    m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, KERB_H), (-.06, KERB_H)], ring, closed=True,
            z=lambda xs, ys: ground(xs, ys), caps=False, color="#a9a59d")
    if lod: return
    inner = poly.buffer(-.25)
    x0, y0, x1, y1 = inner.bounds
    for k in range(max(20, min(90, int(poly.area * 6)))):
        for _ in range(6):
            cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
            if inner.contains(Point(cx, cy)): break
        else: continue
        col = r.choice(FLOWERS) if r.random() < .45 else r.choice(GREENS)
        _clump(m, cx, cy, float(ground(cx, cy)) + .10, r.uniform(.3, .5), r.uniform(.16, .3), col)


def _planter(m, cell, cx, cy, rad, lod, r):
    ring = [(cx + rad * math.cos(2 * math.pi * i / 20), cy + rad * math.sin(2 * math.pi * i / 20)) for i in range(21)]
    z = float(ground(cx, cy))
    m.sweep("kerb", [(-.07, 0), (.07, 0), (.07, .22), (-.07, .22)], ring, closed=True, z=lambda xs, ys: ground(xs, ys), caps=False, color="#a9a59d")
    m.drape("soil", Polygon(ring), z + .19, 3)
    if lod: return
    for k in range(16):
        a = r.uniform(0, 2 * math.pi); rr = r.uniform(0, rad - .18)
        col = r.choice(FLOWERS) if r.random() < .45 else r.choice(GREENS)
        _clump(m, cx + rr * math.cos(a), cy + rr * math.sin(a), z + .19, r.uniform(.28, .45), r.uniform(.15, .28), col)


def build(cell, m, lod):
    r = rng(cell, "churchsq")
    for b in BEDS: _bed(m, cell, b, lod, r)
    for cx, cy, rad in PLANTERS: _planter(m, cell, cx, cy, rad, lod, r)


def place(cell):
    """Benches towards the church entrance, notice board by the north planter."""
    for x, y, rot in ((3977.9, -150.4, -32), (3977.9, -160.6, 32)):
        if R.in_lane(x, y, .3): continue
        yield "furniture/bench_iron", x, y, float(ground(x, y)) + .06, rot, 1.0
    x, y = 3978.6, -151.6
    if not R.in_lane(x, y, .3):
        yield "furniture/info_board", x, y, float(ground(x, y)) + .06, 200.0, 1.0