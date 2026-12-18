"""c30_12: the literary park below bulag "Цариградско шосе" - mixed forest on the slope,
two park shelters (amenity=shelter), busts of Elin Pelin, Stef Karadzhala, the Slaveykov
brothers, Dimcho Debelyanov and the statue "Баща и деца", the SW gates and the little
raised garden by the bridge.

The shared modules give the forest, the paved paths and the statues; this file adds what
a real park has between them: worn dirt shortcuts where people actually walk (bust to bust,
gate to shelter), small paving pads under each bust so the grass around it is not trampled
into mud, flower beds in the mapped garden, and the benches and boards that face them.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box

# ---- busts / memorials (D.points) and the things around them
FIGURES = [                                   # x, y, bench spot, bench looks at the figure
    (4282.9, 861.1, 4280.6, 858.6),           # Елин Пелин
    (4208.3, 959.4, 4205.8, 957.4),           # Стефан Караджа
    (4229.4, 940.1, 4227.0, 937.8),           # Димчо Дебелянов
    (4308.4, 843.6, 4306.0, 841.0),           # Баща и деца
    (4371.5, 961.2, 4369.2, 959.2),           # Петко Рачов Славейков (bust)
    (4377.6, 957.0, 4375.4, 954.9),           # Пенчо Петков Славейков (bust)
]
BUSTS = [(4371.5, 961.2), (4377.6, 957.0)]    # artwork_type=bust: furniture skips them
WALKS = [                                     # worn dirt shortcuts, polyline points
    [(4283.5, 828.0), (4283.0, 845.0), (4282.9, 858.5)],          # bridge plaza -> Елин Пелин
    [(4282.9, 863.5), (4272.0, 888.0), (4261.0, 908.0)],          # Елин Пелин -> shelter I
    [(4258.5, 913.5), (4244.0, 928.0), (4231.0, 938.5)],          # shelter I -> Дебелянов
    [(4229.4, 943.0), (4218.0, 952.0), (4209.5, 958.0)],          # Дебелянов -> Караджа
    [(4206.5, 961.5), (4202.0, 966.0)],                           # Караджа -> shelter II
    [(4306.0, 841.5), (4296.0, 833.0), (4287.0, 828.0)],          # Баща и деца -> plaza
]
GARDEN_BEDS = [(4248.0, 830.5), (4252.6, 830.0), (4248.0, 837.0), (4252.6, 837.4)]


def _surface_mask(cell):
    """Everything that is not bare ground: worn paths and beds must not lie on it."""
    s = surfaces(cell)
    keep = ("building", "carriageway", "path_paved", "pavement", "steps", "water", "pitch", "tram_bed", "parking")
    g = shapely.union_all([s[k] for k in keep if k in s]) if any(k in s for k in keep) else shapely.Polygon()
    return g


def _wear(m, cell, pts, width, box, mask):
    r = rng(pts[0][0], pts[0][1], "wear")
    line = LineString(pts).intersection(box)
    if line.is_empty or line.length < 3: return
    parts = [line.interpolate(t).buffer(width * .5 * r.uniform(.7, 1.25), 6)
             for t in np.arange(0.0, line.length + .1, .7)]
    g = shapely.union_all(parts).difference(mask)
    if not g.is_empty and g.area > 2:
        m.drape("soil", g, .10, 3)


def _pad(m, x, y, w, h, ang, mask, mat="paving", dz=.12):
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    ring = [(x + ca * u - sa * v, y + sa * u + ca * v) for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    g = Polygon(ring).difference(mask)
    if not g.is_empty and g.area > 1:
        m.drape(mat, g, dz, 2)


def _bed(m, x, y, r_out, r_in, mask):
    g = Point(x, y).buffer(r_out, 14).difference(Point(x, y).buffer(r_in, 10)).difference(mask)
    if g.is_empty or g.area < .5: return
    m.drape("soil", g, .17, 2)
    ring = [(x + math.cos(a) * r_out, y + math.sin(a) * r_out) for a in np.linspace(0, 2 * math.pi, 19)]
    m.tube("kerb", [(px, py, ground(px, py) + .20) for px, py in ring], .07, 5, "#a29d92")


def build(cell, m, lod):
    if lod: return
    box = cell_box(cell)
    mask = _surface_mask(cell)
    for pts in WALKS:
        _wear(m, cell, pts, 1.5, box, mask)
    for x, y, _, _ in FIGURES:
        _pad(m, x, y, 3.4, 3.4, 20, mask)
    for x, y in GARDEN_BEDS:
        _bed(m, x, y, 1.15, .45, mask)


def place(cell):
    z_grass, z_pave = .06, .13
    for fx, fy, bx, by in FIGURES:
        rot = math.degrees(math.atan2(fy - by, fx - bx))
        yield "furniture/bench", bx, by, ground(bx, by) + z_grass, rot + rng(bx, by, "seat").uniform(-4, 4), 1.0
    yield "furniture/bench", 4203.4, 964.6, ground(4203.4, 964.6) + z_grass, 145.0, 1.0        # by shelter II
    yield "furniture/info_board", 4216.0, 803.0, ground(4216.0, 803.0) + z_grass, 45.0, 1.0     # at the SW gates
    yield "furniture/bin_steel", 4284.5, 824.6, ground(4284.5, 824.6) + z_pave, 20.0, 1.0      # bridge plaza
    yield "furniture/bin_steel", 4257.6, 909.2, ground(4257.6, 909.2) + z_pave, 130.0, 1.0     # shelter I
    yield "furniture/bike_rack", 4217.5, 801.0, ground(4217.5, 801.0) + z_grass, 35.0, 1.0
    for x, y in BUSTS:                        # the mapped busts the furniture module skips
        r = rng(x, y, "bust")
        yield "furniture/statue", x, y, ground(x, y) + z_pave, r.uniform(200, 340), .8
    for x, y, s in ((4247.4, 829.4, .9), (4254.6, 838.6, 1.1), (4250.4, 839.6, .8)):
        yield "trees/shrub", x, y, ground(x, y) + z_grass, rng(x, y, "shrub").uniform(0, 360), s