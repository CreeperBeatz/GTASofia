"""c19_11: school (22. СЕУ "Georgi S. Rakovski"), the small park with the memorial,
playground, 4 asphalt pitches and old village houses on Родосто / Здраве / Цар Асен.

build(): flag pole by the school, clothes lines in the house yards, low hedge
around the memorial bed.  place(): benches and bins in the park, playground
sets on the playground surface, bike rack at the school gate.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, roads

FLAG = ("#e8e6e0", "#2a7d4f", "#b03a30")     # white / green / red, hanging limp


def _pole(m, x, y, h, mat, color, s=0.1):
    z = ground(x, y)
    m.box(mat, (x, y, z + h / 2), (s, s, h), 0.0, color)


def _flag(m, x, y):
    """Pole + the tricolour hanging straight down from the top."""
    z = ground(x, y)
    _pole(m, x, y, 9.0, "metal", "#9aa0a4", 0.12)
    for i, c in enumerate(FLAG):
        m.quad("fabric", (x + .06, y, z + 8.7 - i * .55), (x + .06, y, z + 8.7 - (i + 1) * .55),
               (x + .06, y + .85, z + 8.6 - (i + 1) * .55), (x + .06, y + .85, z + 8.6 - i * .55), color=c)


def _clothesline(m, x, y, rot, r):
    """Two wooden posts and a sagging line between them."""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    L = 5.0 + r.uniform(0, 2.5)
    z = ground(x, y)
    for u in (-L / 2, L / 2):
        px, py = x + u * ca, y + u * sa
        _pole(m, px, py, 2.1, "wood", "#6b4a33", 0.09)
    # 4 sagging segments
    n = 4
    for i in range(n):
        u0, u1 = -L / 2 + L * i / n, -L / 2 + L * (i + 1) / n
        z0 = 2.02 - 0.22 * math.sin(math.pi * i / n)
        z1 = 2.02 - 0.22 * math.sin(math.pi * (i + 1) / n)
        m.box("metal_dark", ((x + u0 * ca + x + u1 * ca) / 2, (y + u0 * sa + y + u1 * sa) / 2, (z + z0 + z + z1) / 2),
              (L / n * 1.02, 0.05, 0.05), rot, "#8d9094")
    if r.random() < .7:                       # one or two hanging cloths
        u = r.uniform(-L / 4, L / 4)
        cx, cy = x + u * ca, y + u * sa
        c = r.choice(["#c9c2b2", "#7f96a8", "#b06a5a", "#d8d3c6"])
        m.quad("fabric", (cx - .45 * ca, cy - .45 * sa, z + 2.0), (cx + .45 * ca, cy + .45 * sa, z + 2.0),
               (cx + .40 * ca, cy + .40 * sa, z + 1.1), (cx - .40 * ca, cy - .40 * sa, z + 1.1), color=c)


def build(cell, m, lod):
    r = rng(cell, "details")
    _flag(m, 2103.0, 741.0)                   # by the school, on the yard edge
    _clothesline(m, 2139.0, 635.0, 10.0, r)   # yard east of the parking strip
    if r.random() < .5:
        _clothesline(m, 2136.0, 624.0, 80.0, r)   # next yard up, same strip


def _on(g, x, y):
    if g is None or g.is_empty:
        return x, y
    pt = Point(x, y)
    if g.contains(pt):
        return x, y
    _, q = nearest_points(g, pt)
    return q.x, q.y


def place(cell):
    S = surfaces(cell)
    grass = S.get("grass")
    # --- the park around the memorial (2157.7, 705.8): benches look at it
    mx, my = 2157.7, 705.8
    for ang in (20.0, 110.0, 200.0, 290.0):
        bx = mx + 4.5 * math.cos(math.radians(ang))
        by = my + 4.5 * math.sin(math.radians(ang))
        x, y = _on(grass, bx, by)
        rot = math.degrees(math.atan2(my - y, mx - x)) + 90.0
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.06, rot, 1.0
    for bx, by in ((2153.0, 711.0), (2162.0, 700.0)):
        x, y = _on(grass, bx, by)
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.06, 0.0, 1.0
    # --- playground (2180,728)-(2200,753); everything well inside the surface
    for name, x, y, rot in (("slide", 2190.0, 736.0, 250.0), ("swing", 2193.0, 743.0, 110.0),
                            ("climbing_frame", 2187.0, 748.0, 25.0), ("seesaw", 2194.0, 750.0, 60.0)):
        yield f"furniture/{name}", x, y, ground(x, y) + 0.06, rot, 1.0
    # --- school gate (lift_gate 2045.1, 706): bike rack + bin on the pavement
    pav = S.get("pavement")
    x, y = _on(pav, 2043.0, 703.0)
    yield "furniture/bike_rack", x, y, ground(x, y) + 0.13, 100.0, 1.0
    x, y = _on(pav, 2044.0, 708.5)
    yield "furniture/bin_steel", x, y, ground(x, y) + 0.13, 0.0, 1.0
    # --- by the bus stops on Vitosha: a bin on the pavement each side
    for bx, by in ((2150.0, 690.0), (2097.0, 704.5)):
        q = roads.push_out(bx, by, .6)
        if q is not None:
            bx, by = q
        yield "furniture/bin_steel", bx, by, ground(bx, by) + 0.13, 0.0, 1.0