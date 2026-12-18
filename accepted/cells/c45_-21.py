"""Business park 10-15 (Младост 4 юг): entrance planters, courtyard seats,
bike racks and bins at the office doors, picnic tables in Вкусното's yard."""
import math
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


def build(cell, m, lod):
    if lod > 0:
        return
    # concrete planters with a hedge: BP10 east door, BP11 east door
    for x, y, rot in ((7250.8, -5698.0, 90), (7250.8, -5692.0, 90), (7261.0, -5620.0, 90)):
        z = _z(cell, x, y)
        m.box("concrete", (x, y, z + .27), (1.5, .6, .54), rot)
        m.box("hedge", (x, y, z + .72), (1.36, .48, .42), rot)
    # low kerb around the two courtyard benches so they read as a place, not clutter
    for cx, cy in ((7311.0, -5736.5),):
        z = _z(cell, cx, cy)
        m.prism("paving", [(cx - 2.2, cy - 1.2), (cx + 2.2, cy - 1.2), (cx + 2.2, cy + 1.2), (cx - 2.2, cy + 1.2)], z + .005, z + .05)


def place(cell):
    r = rng(cell, "furn")
    items = [
        # BP10 entrance
        ("bike_rack", 7252.6, -5699.0, 90), ("bin_steel", 7251.2, -5700.5, 0),
        # BP11 entrance
        ("bike_rack", 7261.6, -5623.0, 90), ("bin_steel", 7260.2, -5617.5, 0),
        # courtyard between BP14 and BP12
        ("bench", 7308.5, -5736.5, 0), ("bench", 7313.5, -5736.5, 180),
        ("bin_steel", 7322.0, -5736.5, 0),
        # Вкусното yard: picnic tables + a bin, south of the service road
        ("picnic_table", 7381.5, -5748.5, 0), ("picnic_table", 7386.5, -5749.5, 90),
        ("bin_steel", 7379.6, -5739.3, 0), ("bench_iron", 7384.0, -5750.5, 180),
    ]
    for name, x, y, rot in items:
        if R.in_lane(x, y, .25):
            continue
        yield "furniture/" + name, x, y, _z(cell, x, y), rot + r.uniform(-3, 3), 1.0