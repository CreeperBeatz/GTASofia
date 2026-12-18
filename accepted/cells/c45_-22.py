"""BP5 / Арена Младост parking: camera poles on the mapped surveillance points,
bike racks, bins and benches at the parking islands and the cinema entrance."""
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


def _cam(cell, m, x, y, rot):
    """surveillance camera: steel pole, bracket, camera box with a sun shield"""
    z = _z(cell, x, y)
    m.box("metal_dark", (x, y, z + 1.7), (.09, .09, 3.4))
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    hx, hy = x + c * .25, y + s * .25
    m.box("metal_dark", (hx, hy, z + 3.35), (.55, .10, .10), rot)
    m.box("metal", (x + c * .45, y + s * .45, z + 3.30), (.34, .12, .13), rot)
    m.box("metal_dark", (x + c * .45, y + s * .45, z + 3.42), (.38, .16, .02), rot)


def build(cell, m, lod):
    if lod > 0:
        return
    for x, y, rot in ((7340.5, -5937.5, 200), (7297.0, -5962.6, 160), (7362.4, -5964.9, 190)):
        if R.in_lane(x, y, .3):                      # the mapped point stands in the drive: pole goes to its edge
            q = R.push_out(x, y, .5)
            if q is None or R.in_lane(q[0], q[1], .3) or math.dist(q, (x, y)) > 5: continue
            x, y = q
        _cam(cell, m, x, y, rot)
    # planters with a hedge in front of the Арена Младост entrance
    for x, y in ((7252.0, -5933.0), (7252.0, -5929.0)):
        z = _z(cell, x, y)
        m.box("concrete", (x, y, z + .27), (1.5, .6, .54), 90)
        m.box("hedge", (x, y, z + .72), (1.36, .48, .42), 90)
    # wheel stops at the two island ends of the BP5 forecourt
    for x, y, rot in ((7286.0, -5940.0, 0), (7316.0, -5940.0, 0)):
        z = _z(cell, x, y)
        m.box("concrete", (x, y, z + .08), (1.8, .28, .16), rot)


def place(cell):
    r = rng(cell, "furn")
    items = [
        # Арена Младост entrance
        ("bike_rack", 7246.0, -5932.0, 0), ("bin_steel", 7245.0, -5930.0, 0),
        ("bench_iron", 7249.5, -5936.0, 90),
        # BP5 forecourt islands
        ("bike_rack", 7318.0, -5939.5, 0), ("bin_steel", 7300.0, -5939.5, 0),
        ("bin_steel", 7322.0, -5939.5, 0),
        # bus stop "Кино Арена II": bin and a bench a little back from the kerb
        ("bin_steel", 7253.5, -5963.0, 0), ("bench_iron", 7247.0, -5963.5, 180),
    ]
    for name, x, y, rot in items:
        if R.in_lane(x, y, .25):
            continue
        yield "furniture/" + name, x, y, _z(cell, x, y), rot + r.uniform(-3, 3), 1.0