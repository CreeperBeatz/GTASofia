"""Камбаните business centre + Витошки камбани edge: blank billboards on the two
mapped points, benches and bins by the office door, hedge along the house garden."""
import math
import shapely
from shapely.geometry import Point
from ks import Mesh, ground, rng, surfaces, roads as R

_PAVE = ("pavement", "path_paved", "cycleway", "steps")
_SOFT = ("grass", "wood", "flowerbed", "playground", "pitch")


def _z(cell, x, y):
    p = Point(x, y)
    for cls, g in surfaces(cell).items():
        if g.contains(p):
            return ground(x, y) + (.13 if cls in _PAVE else .06 if cls in _SOFT else .02 if cls == "path_unpaved" else 0.0)
    return ground(x, y)


def _board(cell, m, x, y, rot):
    """blank roadside billboard: two posts, steel frame, plain light panel (no brand)"""
    z = _z(cell, x, y)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for u in (-2.2, 2.2):
        m.box("metal_dark", (x + c * u, y + s * u, z + 1.3), (.16, .16, 2.6))
    m.box("metal_dark", (x, y, z + 3.95), (6.1, .18, 2.7))
    m.box("flat", (x - c * .11, y - s * .11, z + 3.95), (5.9, .02, 2.5), color="#b5afa2")


def build(cell, m, lod):
    if lod > 0:
        return
    for x, y, rot in ((7350.7, -6050.1, 180), (7280.1, -6046.8, 180)):
        if R.in_lane(x, y, .3):                      # the mapped point is on the carriageway: move to its south edge
            q = R.push_out(x, y, .5)
            if q is None or R.in_lane(q[0], q[1], .3) or math.dist(q, (x, y)) > 6: continue
            x, y = q
        _board(cell, m, x, y, rot)
    # paved apron in front of the Камбаните business centre entrance (the mapped ground is bare industrial asphalt)
    m.drape("paving", shapely.box(7302, -6073, 7360, -6062), .02, 2.0)
    # hedge along the south plot edge of the house (Витошки камбани)
    for i in range(4):
        x = 7284.0 + i * 3.0
        z = _z(cell, x, -6117.2)
        m.box("hedge", (x, -6117.2, z + .55), (2.9, .5, 1.1))
    # a bench and bin at the shop corner (m2727013890)
    z = _z(cell, 7277.0, -6099.0)
    m.box("paving", (7277.0, -6099.0, z + .02), (3.0, 2.0, .05))


def place(cell):
    r = rng(cell, "furn")
    items = [
        # Камбаните entrance, south side
        ("bench", 7320.0, -6068.5, 0), ("bin_steel", 7317.0, -6068.0, 0),
        ("bike_rack", 7324.0, -6068.5, 0), ("bin_steel", 7330.0, -6068.0, 0),
        # benches under the trees on the Витошки камбани pavement
        ("bench_iron", 7244.0, -6034.0, 180), ("bin_steel", 7245.5, -6035.5, 0),
        ("bench_iron", 7259.5, -6065.5, 90),
        # shop corner
        ("bench", 7276.5, -6099.0, 90), ("bin_steel", 7278.0, -6100.0, 0),
        # house front
        ("bin_steel", 7290.5, -6118.5, 0),
    ]
    for name, x, y, rot in items:
        if R.in_lane(x, y, .25):
            continue
        yield "furniture/" + name, x, y, _z(cell, x, y), rot + r.uniform(-3, 3), 1.0