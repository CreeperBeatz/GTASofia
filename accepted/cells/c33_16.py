"""c33_16 — Aleko Konstantinov / Sultan Tepe rows, the university ring and the school.

What this cell still lacked on its own: the university courtyard and the school yard had
no benches or bins (nothing is mapped there), the bus stop on the boulevard had nothing
to sit on, and the courtyard between the two rows of 1970s blocks had no life in it.
Here: benches / bins / bike racks at the places people actually stand, and two
clotheslines strung between poles in the courtyard gap — the one detail Sofia's blocks
really have and no shared module makes.
"""
import math
from ks import ground, rng, surfaces

# (name, x, y, rot-deg, scale-topic) — every spot checked off lanes and off building pads
_BENCHES = [
    # university courtyard (the ring's hole, north half of this cell)
    ("furniture/bench", 4948, 1616, None, (4952, 1610)),
    ("furniture/bench", 4962, 1615, None, (4952, 1610)),
    ("furniture/bench", 4954, 1622, None, (4952, 1610)),
    ("furniture/bench", 4956, 1608, None, (4952, 1610)),
    ("furniture/bench", 4962, 1604, None, (4952, 1610)),
    # school yard, along the south facade
    ("furniture/bench", 4862, 1716, 200.0, None),
    ("furniture/bench", 4856, 1717, 205.0, None),
    # bus stop on Evlogi & Hristo Georgievi
    ("furniture/bench", 4972.8, 1679.2, 190.0, None),
    ("furniture/bench", 4974.0, 1678.0, 195.0, None),
    # courtyard gap between the rows
    ("furniture/bench", 4936, 1704, 90.0, None),
    ("furniture/bench", 4944, 1705, 95.0, None),
    ("furniture/bench", 4949, 1706, 85.0, None),
    ("furniture/bench", 4960, 1704, 265.0, None),
    ("furniture/bench", 4966, 1703, 260.0, None),
    ("furniture/bench", 4930, 1703, 60.0, None),
]
_BINS = [
    ("furniture/bin_steel", 4944, 1608), ("furniture/bin_steel", 4968, 1622),
    ("furniture/bin_steel", 4868, 1718), ("furniture/bin_steel", 4821, 1736),
    ("furniture/bin_steel", 4975.6, 1676.9),
    ("furniture/bin_steel", 4944, 1701), ("furniture/bin_steel", 4978, 1705),
]
_RACKS = [
    ("furniture/bike_rack", 4946, 1626, 30.0), ("furniture/bike_rack", 4950, 1622, 35.0),
    ("furniture/bike_rack", 4972, 1608, 120.0),
    ("furniture/bike_rack", 4826, 1730, 90.0),
    ("furniture/bike_rack", 4930, 1708, 0.0), ("furniture/bike_rack", 4964, 1700, 10.0),
]

# clotheslines in the courtyard gap: (x0, y0, x1, y1)
_LINES = [
    (4932.0, 1702.0, 4945.0, 1703.5),
    (4954.0, 1701.3, 4967.0, 1702.3),
]
_CLOTH = ["#8a4a44", "#4e5d75", "#b5ae9e", "#6a7a5c", "#8f887a", "#9e6a5e"]


def place(cell):
    sf = surfaces(cell)
    for nm, x, y, rot, aim in _BENCHES:
        z = _z(sf, x, y)
        r = rot if rot is not None else math.degrees(math.atan2(aim[1] - y, aim[0] - x))
        k = 0.92 + 0.16 * rng(x, y, "seat").random()
        yield nm, x, y, z, r + rng(x, y, "sr").uniform(-3, 3), k
    for nm, x, y in _BINS:
        yield nm, x, y, _z(sf, x, y), rng(x, y, "bin").uniform(0, 360), 1.0
    for nm, x, y, rot in _RACKS:
        yield nm, x, y, _z(sf, x, y), rot + rng(x, y, "rk").uniform(-6, 6), 1.0


def _z(sf, x, y):
    """ground + the drape height of the surface we stand on"""
    from shapely.geometry import Point
    p = Point(x, y)
    for cl in ("pavement", "path_paved", "cycleway", "steps"):
        g = sf.get(cl)
        if g is not None and g.contains(p):
            return ground(x, y) + 0.13
    return ground(x, y) + 0.06


def build(cell, m, lod):
    """two clotheslines between wooden poles, sagging lines, a few cloths at lod 0"""
    r = rng(cell, "lines")
    for x0, y0, x1, y1 in _LINES:
        z0, z1 = ground(x0, y0), ground(x1, y1)
        for (px, py, pz) in ((x0, y0, z0), (x1, y1, z1)):
            sides = 6 if lod == 0 else 4
            m.tube("wood", [(px, py, pz - 0.1), (px, py, pz + 2.25)], 0.05, sides, "#7a6a52")
            m.tube("wood", [(px, py, pz + 2.05), (px + 0.55, py + 0.12, pz + 1.75)], 0.03, sides, "#7a6a52")
        sides = 6 if lod == 0 else 4
        for t in (0.25, 0.5, 0.75):                       # sagging line, three segments
            a = (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
            za = z0 + (z1 - z0) * t + 2.2 - (0.28 if 0 < t < 1 else 0)
            m.tube("metal", [(a[0], a[1], za), (a[0], a[1], za - 0.02)], 0.012, 4, "#8a8f92")
        pts = []
        for i in range(7):
            t = i / 6.0
            pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        z0 + (z1 - z0) * t + 2.2 - 0.28 * math.sin(math.pi * t)))
        m.tube("metal", pts, 0.012, sides, "#8a8f92")
        if lod == 0:                                     # cloths hanging on the line
            for i in range(3 + r.randrange(2)):
                t = 0.15 + 0.7 * r.random()
                cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                cz = z0 + (z1 - z0) * t + 2.2 - 0.28 * math.sin(math.pi * t)
                w, h = 0.4 + 0.3 * r.random(), 0.5 + 0.4 * r.random()
                col = _CLOTH[r.randrange(len(_CLOTH))]
                # slight yaw so they don't read as stiff flags; bottom kicks out a little
                yaw = math.radians(r.uniform(-25, 25))
                ca, sa = math.cos(yaw), math.sin(yaw)
                kick = r.uniform(0.02, 0.09)
                top_a = (cx - (w / 2) * ca, cy - (w / 2) * sa, cz - 0.06)
                top_b = (cx + (w / 2) * ca, cy + (w / 2) * sa, cz - 0.06)
                bot_a = (cx - (w / 2) * ca - kick * 0.4, cy + kick, cz - 0.06 - h)
                bot_b = (cx + (w / 2) * ca - kick * 0.4, cy + kick, cz - 0.06 - h)
                m.quad("fabric", top_a, top_b, bot_b, bot_a, color=col)