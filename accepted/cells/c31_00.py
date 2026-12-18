"""c31_00 — Комплекс Ловен парк: yard life between the 70s/80s slabs and the 2000s
shops along бул. Никола Габровски. Slab-walks of worn paving slabs from the stair
doors to the pavement, a small playground on gravel, clothes lines in the yard
corners, two vegetable plots by the garages, benches / bins / bike racks at the
tower and clinic entrances, and the bus stop on the boulevard."""
import math
import numpy as np
from shapely.geometry import Polygon, LineString, Point
from ks import D, ground, rng, surfaces

PAV = .10          # our new yard walkings sit a hair under the pavement level
GRASS = .06

WALKS = [  # stair-door to pavement, worn slab walks (kept clear of lanes and footprints)
    [(4496, -1520), (4500, -1520), (4506, -1497)],
    [(4475, -1516), (4483, -1526), (4486, -1526)],
]
PLAY = Polygon([(4545, -1541), (4555, -1541), (4555, -1533), (4545, -1533)])
PLOTS = [Polygon([(4496, -1520), (4500, -1520), (4500, -1516), (4496, -1516)])]
LINES = [((4496, -1517), (4500, -1516)), ((4483, -1537), (4487, -1539))]


def _z(sf, x, y):
    for k, dz in (("pavement", PAV), ("path_paved", PAV), ("grass", GRASS),
                  ("yard", GRASS), ("wood", GRASS), ("path_unpaved", .02)):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return ground(x, y) + dz
    return ground(x, y) + .02


def _box(m, mat, x, y, z, dx, dy, dz, ang, color):
    m.box(mat, (x, y, z), (dx, dy, dz), ang, color)


def build(cell, m, lod):
    sf = surfaces(cell)
    r = rng(cell, "c31_00")
    # --- worn slab walks between the slabs and the pavement
    if lod == 0:
        for pl in WALKS:
            m.drape("paving_slab", LineString(pl).buffer(1.5, cap_style=2, join_style=2), PAV, 2.0)
        # --- playground gravel pad
        m.drape("gravel", PLAY, .08, 2.0)
        # --- vegetable plots: soil + a low picket of four corner posts and two rails
        for p in PLOTS:
            m.drape("soil", p.buffer(-.4), .10, 1.5)
            cs = list(p.exterior.coords)[:-1]
            for i, (x, y) in enumerate(cs):
                g = ground(x, y)
                _box(m, "wood", x, y, g + .5, .07, .07, 1.0, 0, "#8a7a62")
                a = cs[(i + 1) % 4]
                L = math.hypot(a[0] - x, a[1] - y); ang = math.degrees(math.atan2(a[1] - y, a[0] - x))
                g2 = ground(a[0], a[1]); zm = (g + g2) / 2
                for h in (.45, .85):
                    _box(m, "wood", (x + a[0]) / 2, (y + a[1]) / 2, zm + h, L, .04, .12, ang, "#8a7a62")
    # --- clothes lines: two steel poles and one stretched line
    if lod == 0:
        for (a, b) in LINES:
            for (x, y) in (a, b):
                _box(m, "metal", x, y, ground(x, y) + .9, .08, .08, 1.8, 0, "#9b9c9a")
            ga, gb = ground(*a), ground(*b)
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
            _box(m, "metal_dark", (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (ga + gb) / 2 + 1.7, L, .02, .02, ang, "#6d6b66")
            for k in (1, 2):  # hanging laundry, muted
                t = k / 3.0
                x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
                col = r.choice(["#c8c4ba", "#a9b4c0", "#bfb49a"])
                _box(m, "fabric", x, y, (ga + gb) / 2 + 1.42, .5, .02, .55, ang + 90, col)


def place(cell):
    sf = surfaces(cell)
    Z = lambda x, y: _z(sf, x, y)
    yield "furniture/bench", 4505, -1498, Z(4505, -1498), 0, 1.0
    yield "furniture/bench", 4486, -1526, Z(4486, -1526), 90, 1.0
    yield "furniture/bench", 4547, -1535, Z(4547, -1535), 0, 1.0
    yield "furniture/bench", 4552, -1534, Z(4552, -1534), 180, 1.0
    yield "furniture/bin_steel", 4506, -1497, Z(4506, -1497), 0, 1.0
    yield "furniture/bin_steel", 4486, -1524, Z(4486, -1524), 0, 1.0
    yield "furniture/bin_steel", 4554, -1535, Z(4554, -1535), 0, 1.0
    yield "furniture/bike_rack", 4546, -1522, Z(4546, -1522), 20, 1.0
    yield "furniture/bike_rack", 4535, -1447, Z(4535, -1447), 0, 1.0
    # playground on the gravel pad at the complex entrance
    yield "furniture/swing", 4548, -1537, Z(4548, -1537), 0, 1.0
    yield "furniture/slide", 4552, -1537, Z(4552, -1537), 90, 1.0
    yield "furniture/climbing_frame", 4550, -1539, Z(4550, -1539), 0, 1.0
    # bus stop on the boulevard (the mapped "stop" point gets no auto shelter)
    yield "furniture/shelter", 4556, -1529, Z(4556, -1529), 210, 1.0