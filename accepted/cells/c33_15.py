"""c33_15 — the military academy campus: the big L-shaped main building (with the
mapped wall clock on its west facade), the two slab blocks and the monument lawn.
The campus is mapped as bare yard: nothing to sit on, no clocks. Here: the clock on
w112226984's west wall at the mapped point, benches and bins around the monument and
the main entrance, bike racks, and two benches on the footway by the south slab.
"""
import math
from ks import D, ground, rng, surfaces

# west facade of w112226984: edge 35 of its ring, entrance at 14.25 m along it
_CLOCK_AT = (4801.7, 1543.0)          # mapped clock poi, on the wall
_CLOCK_N = (-0.9618, 0.2739)          # outward normal of that edge
_CLOCK_T = (-0.2739, -0.9618)         # horizontal tangent along the facade

_BENCHES = [
    # main entrance, west facade
    ("furniture/bench", 4800.5, 1540.0, 164.0, None),
    # monument lawn: benches looking at the statue
    ("furniture/bench", 4922, 1553, (4927.4, 1556.7), None),
    ("furniture/bench", 4932, 1554, (4927.4, 1556.7), None),
    ("furniture/bench", 4927, 1562, (4927.4, 1556.7), None),
    # footway by the south slab
    ("furniture/bench", 4936, 1434, 45.0, None),
    ("furniture/bench", 4933, 1424, 45.0, None),
]
_BINS = [
    ("furniture/bin_steel", 4803, 1548),
    ("furniture/bin_steel", 4930, 1552),
]
_RACKS = [("furniture/bike_rack", 4935, 1550, 90.0)]


def place(cell):
    sf = surfaces(cell)
    for nm, x, y, rot, _ in _BENCHES:
        z = _z(sf, x, y)
        if isinstance(rot, tuple):
            rot = math.degrees(math.atan2(rot[1] - y, rot[0] - x))
        k = 0.92 + 0.16 * rng(x, y, "seat").random()
        yield nm, x, y, z, rot + rng(x, y, "sr").uniform(-4, 4), k
    for nm, x, y in _BINS:
        yield nm, x, y, _z(sf, x, y), rng(x, y, "bin").uniform(0, 360), 1.0
    for nm, x, y, rot in _RACKS:
        yield nm, x, y, _z(sf, x, y), rot + rng(x, y, "rk").uniform(-6, 6), 1.0


def _z(sf, x, y):
    from shapely.geometry import Point
    p = Point(x, y)
    for cl in ("pavement", "path_paved", "cycleway", "steps"):
        g = sf.get(cl)
        if g is not None and g.contains(p):
            return ground(x, y) + 0.13
    return ground(x, y) + 0.06


def build(cell, m, lod):
    """the academy clock: dark round case on the plaster, white face, two hands"""
    cx, cy = _CLOCK_AT
    nx, ny = _CLOCK_N
    tx, ty = _CLOCK_T
    z = ground(cx, cy) + 4.6                       # between the top windows, under the eaves
    sides = 16 if lod == 0 else 10
    def pt(a, off, zz):
        return (cx + tx * a + nx * off, cy + ty * a + ny * off, zz)
    # case: a short cylinder with its axis along the wall normal
    m.tube("metal_dark", [pt(0, .02, z), pt(0, .16, z)], 0.46, sides, "#3c3a36")
    m.tube("flat", [pt(0, .155, z), pt(0, .17, z)], 0.40, sides, "#e9e5da")
    if lod == 0:
        # hour marks + hands, flat quads on the face plane
        for i in range(12):
            a = math.radians(i * 30)
            u, v = math.sin(a), math.cos(a)
            p0 = pt(u * .33, .175, z + v * .33)
            p1 = pt(u * .38, .175, z + v * .38)
            m.tube("flat", [p0, p1], 0.012, 4, "#2e2c28")
        for ang, ln, wd in ((math.radians(300), .26, .020), (math.radians(60), .34, .014)):
            u, v = math.sin(ang), math.cos(ang)
            p0 = pt(-u * .04, .18, z - v * .04)
            p1 = pt(u * ln, .18, z + v * ln)
            m.tube("flat", [p0, p1], wd, 4, "#2e2c28")
        m.tube("metal_dark", [pt(0, .18, z), pt(0, .19, z)], 0.03, 6, "#2e2c28")