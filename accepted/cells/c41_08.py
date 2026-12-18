"""c41_08: the Shipchenski prokhod / Nikola Tesla office corner.

The pocket park north of Nikola Tesla gets its footpath, two flowerbeds and a bench;
the Angel Balevski statue (mapped artwork) stands on a small paved plaza with two
benches; a worn strip links the plaza to the parking aisle. lod1 keeps the drapes,
drops the clumps and kerbs.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

FLOWERS = ["#6f7d54", "#7d8a5e", "#8a9060", "#77855a", "#a05a4a", "#b08a3b", "#946a8a"]
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "grass": .06, "yard": .06, "wood": .06, "flowerbed": .06, "path_unpaved": .02}

PARK = Polygon([(6512, 168), (6537, 153), (6542, 162), (6517, 176)])
STATUE = (6575, 66)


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

    # pocket park: a footpath along its long axis, flowerbeds at the sides
    p = LineString([(6514, 167), (6540, 160)]).buffer(1.1, cap_style=2, resolution=2)
    p = p.intersection(PARK).difference(free).intersection(box)
    if not p.is_empty: m.drape("paving", p, .13, 4 if lod else 2, "#b6b2aa")
    _flowerbed(m, cell, Point(6520, 171).buffer(2.0, resolution=10).intersection(PARK).difference(free), lod, r)
    _flowerbed(m, cell, Point(6536, 158).buffer(1.4, resolution=10).intersection(PARK).difference(free), lod, r)

    # statue plaza and the worn strip to the parking aisle
    pl = Point(*STATUE).buffer(3.6, resolution=12).difference(free).intersection(box)
    if not pl.is_empty: m.drape("paving", pl, .13, 4 if lod else 2, "#b6b2aa")
    w = LineString([(6575, 66), (6566, 61), (6560, 60)]).buffer(.9, cap_style=2, resolution=2)
    w = w.difference(free).intersection(box)
    if not w.is_empty: m.drape("gravel", w, .02, 4 if lod else 2, "#dcd8d0")


def _dz(cell, x, y):
    for cls, g in surfaces(cell).items():
        if g.contains(Point(x, y)): return DZ.get(cls, .0)
    return .0


def place(cell):
    z = lambda x, y, extra=0: float(ground(x, y)) + _dz(cell, x, y) + extra
    yield "furniture/bench", 6527.0, 165.0, z(6527, 165), 205.0, 1.0
    yield "furniture/bench_iron", 6572.6, 63.8, z(6572.6, 63.8, .13), math.degrees(math.atan2(66 - 63.8, 6575 - 6572.6)), 1.0
    yield "furniture/bench_iron", 6577.2, 68.2, z(6577.2, 68.2, .13), math.degrees(math.atan2(66 - 68.2, 6575 - 6577.2)), 1.0
    yield "furniture/bin_steel", 6529.0, 167.6, z(6529, 167.6), 20.0, 1.0