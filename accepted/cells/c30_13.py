"""c30_13: the Софийски тенис клубъ 1896 - two clay courts behind a metal fence, the club
buildings (shop, storage shed, gate kiosk), the mapped but unrendered playground point in the
wood, the busts of Любен Каравелов, Марин Дринов and Нешо Бончев, and the Зорница Попова
memorial at the north end.

The shared modules give the courts, the fence, the buildings and the statues; this file adds
what a club yard has between them: worn dirt paths gate -> shop -> playground and gate ->
memorial, a gravel pad under the playground equipment, flower beds around the three busts,
paving under the memorial, and the benches, board and bins that make the place usable.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box

# ---- busts / memorials (D.points) and the things around them
FIGURES = [                                    # x, y, bench spot, bench looks at the figure
    (4314.6, 1017.7, 4312.6, 1015.8),          # Любен Каравелов (bust)
    (4228.9, 1105.6, 4226.9, 1103.7),          # Марин Дринов (bust)
    (4326.3, 1005.1, 4324.3, 1003.2),          # Нешо Бончев (bust)
]
BUSTS = [f[:2] for f in FIGURES]               # artwork_type=bust: furniture skips them
WALKS = [                                      # worn dirt shortcuts, polyline points
    [(4251.7, 1104.1), (4258.0, 1096.0), (4263.0, 1090.0), (4266.0, 1084.0), (4276.0, 1070.0), (4282.5, 1062.5)],  # SW gate -> shop -> playground
    [(4286.1, 1138.7), (4276.0, 1122.0), (4265.0, 1108.0), (4256.0, 1101.0)],   # N gate -> shed
    [(4284.0, 1060.0), (4292.0, 1052.0), (4305.0, 1045.0)],                      # playground -> courts side
    [(4251.0, 1104.5), (4240.0, 1105.0), (4230.0, 1105.5)],                      # SW gate -> Дринов
    [(4287.5, 1137.0), (4296.0, 1155.0), (4306.0, 1180.0), (4311.0, 1196.0)],    # N gate -> Зорница Попова
]
PLAY = (4283.1, 1062.0)                        # mapped playground point: pad + equipment here
EQUIP = [("furniture/slide", 4281.3, 1060.8, 35.0),
         ("furniture/swing", 4285.2, 1061.8, 120.0),
         ("furniture/spring_rider", 4283.3, 1064.6, 210.0)]


def _surface_mask(cell):
    """Everything that is not bare ground: worn paths and beds must not lie on it."""
    s = surfaces(cell)
    keep = ("building", "carriageway", "path_paved", "pavement", "steps", "water", "pitch", "tram_bed", "parking", "yard")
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
        _bed(m, x, y, 1.6, 1.05, mask)         # flower bed ring around the plinth
    _pad(m, 4311.5, 1199.1, 4.0, 4.0, 0, mask)             # Зорница Попова memorial plaza
    g = Point(*PLAY).buffer(3.8, 20).difference(mask)       # gravel under the playground set
    if not g.is_empty and g.area > 5:
        m.drape("gravel", g, .13, 3)


def place(cell):
    s = surfaces(cell)                                   # stand on the surface underfoot
    pave = shapely.union_all([s[k] for k in ("path_paved", "pavement", "steps", "yard") if k in s]) \
        if any(k in s for k in ("path_paved", "pavement", "steps", "yard")) else shapely.Polygon()

    def z(x, y):
        return ground(x, y) + (.13 if pave.contains(Point(x, y)) else .06)

    for fx, fy, bx, by in FIGURES:
        rot = math.degrees(math.atan2(fy - by, fx - bx))
        yield "furniture/bench", bx, by, z(bx, by), rot + rng(bx, by, "seat").uniform(-4, 4), 1.0
    for x, y in BUSTS:                         # the mapped busts the furniture module skips
        r = rng(x, y, "bust")
        yield "furniture/statue", x, y, z(x, y), r.uniform(200, 340), .8
    for name, x, y, rot in EQUIP:              # the mapped playground point has no area record
        yield name, x, y, ground(x, y) + .13, rot, 1.0  # stands on the gravel pad
    # club-yard benches: one by the SW gate facing the courts, one on the north walk
    rot = math.degrees(math.atan2(1094.7 - 1092.0, 4300.0 - 4272.0))
    yield "furniture/bench", 4272.0, 1092.0, z(4272.0, 1092.0), rot, 1.0
    rot = math.degrees(math.atan2(1094.7 - 1130.0, 4300.0 - 4290.0))
    yield "furniture/bench_iron", 4290.0, 1130.0, z(4290.0, 1130.0), rot + 90, 1.0
    yield "furniture/bench", 4309.5, 1196.5, z(4309.5, 1196.5), 52.0, 1.0       # faces the memorial
    yield "furniture/info_board", 4254.0, 1105.5, z(4254.0, 1105.5), 293.0, 1.0  # at the SW gate, faces the walk
    yield "furniture/bin_steel", 4268.0, 1090.0, z(4268.0, 1090.0), 15.0, 1.0   # by the shop walk
    yield "furniture/bike_rack", 4288.0, 1136.5, z(4288.0, 1136.5), 125.0, 1.0  # at the N gate
    for x, y, sc in ((4308.5, 1200.5, 1.0), (4306.0, 1197.5, .85), (4249.5, 1101.5, .9)):
        yield "trees/shrub", x, y, ground(x, y) + .06, rng(x, y, "shrub").uniform(0, 360), sc