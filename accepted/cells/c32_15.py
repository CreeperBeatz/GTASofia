"""c32_15 — the academy park: pond, steps, gates, the Levski memorial, four villas on
Han Omurtag. The park is all lawn and footways with nothing mapped on it: no benches,
no bins, no picnic tables. Here: benches on the main paved footway and looking at the
pond, bins by the two gates and the memorial, picnic tables on the grass by the water,
and a small wooden viewing deck at the pond edge (the only structure this cell adds).
"""
import math
from ks import ground, rng, surfaces

# benches: (name, x, y, rot or (aim x, y), scale-topic)
_BENCHES = [
    # main footway through the park, and the pond edge
    ("furniture/bench", 4620, 1578, (4623, 1590), None),
    ("furniture/bench_iron", 4615, 1580, (4623, 1592), None),
    ("furniture/bench_iron", 4628, 1581, (4623, 1592), None),
    ("furniture/bench", 4700, 1512, (4706, 1516), None),
    ("furniture/bench", 4740, 1546, (4746, 1550), None),
    ("furniture/bench", 4762, 1500, (4768, 1496), None),
    # the memorial: two benches facing the statue
    ("furniture/bench", 4722, 1527, (4726.5, 1530.8), None),
    ("furniture/bench", 4730, 1528, (4726.5, 1530.8), None),
    # villa frontage on Han Omurtag
    ("furniture/bench", 4642, 1410, 233.0, None),
    ("furniture/bench", 4608, 1432, 228.0, None),
]
_BINS = [
    ("furniture/bin_steel", 4724, 1534),          # memorial
    ("furniture/bin_steel", 4746, 1496),          # gate 1
    ("furniture/bin_steel", 4753, 1556),          # gate 2
    ("furniture/bin_steel", 4644, 1406),          # villas
    ("furniture/bin_steel", 4634, 1578),          # pond
]
_PICNIC = [(4620, 1576), (4634, 1577)]

# the viewing deck at the pond edge: centre, size, rotation
_DECK = (4627.0, 1583.0, 3.0, 1.8, 12.0)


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
    for x, y in _PICNIC:
        yield "furniture/picnic_table", x, y, _z(sf, x, y), rng(x, y, "picnic").uniform(0, 180), 1.0


def _z(sf, x, y):
    from shapely.geometry import Point
    p = Point(x, y)
    for cl in ("pavement", "path_paved", "cycleway", "steps"):
        g = sf.get(cl)
        if g is not None and g.contains(p):
            return ground(x, y) + 0.13
    return ground(x, y) + 0.06


def build(cell, m, lod):
    """small wooden deck on four posts at the pond edge, with a low rail on the water side"""
    cx, cy, w, d, rot = _DECK
    z = ground(cx, cy)
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def P(u, v):
        return (cx + u * ca - v * sa, cy + u * sa + v * ca)
    sides = 6 if lod == 0 else 4
    for u in (-w / 2 + .15, w / 2 - .15):
        for v in (-d / 2 + .15, d / 2 - .15):
            x, y = P(u, v)
            m.tube("wood", [(x, y, z - 0.4), (x, y, z + 0.30)], 0.07, sides, "#6f6049")
    # deck slab with a visible fascia: boards at +0.45 so it reads as a platform
    ring = [P(-w / 2, -d / 2), P(w / 2, -d / 2), P(w / 2, d / 2), P(-w / 2, d / 2)]
    m.prism("wood", ring, z + 0.30, z + 0.45, color="#7d6c52")
    if lod == 0:
        for i in range(1, 6):                              # board joints
            u = -w / 2 + w * i / 6.0
            a, b = P(u, -d / 2), P(u, d / 2)
            m.tube("wood", [(a[0], a[1], z + 0.455), (b[0], b[1], z + 0.455)], 0.008, 4, "#5d5040")
        # rail on the water side (v = +d/2): three posts + top rail
        for u in (-w / 2 + .2, 0, w / 2 - .2):
            x, y = P(u, d / 2 - .05)
            m.tube("wood", [(x, y, z + 0.42), (x, y, z + 1.35)], 0.05, sides, "#6f6049")
        a, b = P(-w / 2 + .2, d / 2 - .05), P(w / 2 - .2, d / 2 - .05)
        m.tube("wood", [(a[0], a[1], z + 1.3), (b[0], b[1], z + 1.3)], 0.04, sides, "#6f6049")