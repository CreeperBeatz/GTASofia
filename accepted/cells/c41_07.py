"""c41_07: the BAS institute campus and the green wedge park between the
boulevard and the institute slabs. The park gets its footpath from the
"ж.к. Гео Милев" bus stop down the wedge, worn desire-lines to the parking,
flowerbeds at the stop and a bench or two on the way.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

FLOWERS = ["#6f7d54", "#7d8a5e", "#8a9060", "#77855a", "#a05a4a", "#b08a3b", "#946a8a"]
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "grass": .06, "yard": .06, "wood": .06, "flowerbed": .06, "path_unpaved": .02}

PARK = Polygon([(6434, -44), (6410, -69), (6484, -137), (6538, -187), (6611, -256),
                (6616, -257), (6675, -192), (6668, -186), (6654, -182), (6638, -179),
                (6624, -175), (6619, -172), (6604, -160), (6599, -158), (6591, -157),
                (6586, -159), (6571, -174), (6562, -166), (6565, -163)])

MAIN_PATH = [(6551, -42), (6528, -64), (6500, -92), (6472, -120), (6448, -146), (6438, -160)]
DESIRES = [[(6528, -64), (6540, -57)], [(6500, -92), (6512, -86)], [(6472, -120), (6462, -112)]]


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

    # the institute slabs and the crossing lane interrupt the walk, so the
    # path is clipped by the free ground and falls in short worn fragments
    p = LineString(MAIN_PATH).buffer(1.4, cap_style=2, resolution=2)
    p = p.difference(free).intersection(box)
    if not p.is_empty: m.drape("paving", p, .13, step, "#b6b2aa")
    for pts in DESIRES:
        g = LineString(pts).buffer(.8, cap_style=2, resolution=2)
        g = g.difference(free).intersection(box).difference(p)
        if not g.is_empty: m.drape("gravel", g, .02, step, "#dcd8d0")

    _flowerbed(m, cell, Point(6546, -41).buffer(1.5, resolution=10).difference(free), lod, r)
    _flowerbed(m, cell, Point(6478, -88).buffer(1.3, resolution=10).difference(free), lod, r)
    _flowerbed(m, cell, Point(6516, -150).buffer(1.6, resolution=10).difference(free), lod, r)


def _dz(cell, x, y):
    for cls, g in surfaces(cell).items():
        if g.contains(Point(x, y)): return DZ.get(cls, .0)
    return .0


def place(cell):
    free = _lanes(cell).union(_builds(cell))
    ok = lambda x, y: not free.contains(Point(x, y))
    z = lambda x, y, extra=0: float(ground(x, y)) + _dz(cell, x, y) + extra
    if ok(6547, -41.5): yield "furniture/bench_iron", 6547.0, -41.5, z(6547, -41.5), 145.0, 1.0
    if ok(6545.5, -40.0): yield "furniture/bin_steel", 6545.5, -40.0, z(6545.5, -40.0), 145.0, 1.0
    if ok(6502, -90): yield "furniture/bench", 6502.0, -90.0, z(6502, -90), 135.0, 1.0
    if ok(6452, -142): yield "furniture/bench_iron", 6452.0, -142.0, z(6452, -142), 135.0, 1.0