"""c-11_13 — Овча купел 2, slabs 19Б/21/22/24 and the shop row on бул. Линкълн.

The yard between the eight-storey slabs is worn down by feet, not by the paths
module: dirt desire-lines between the staircase doors, a playground the map only
marks with a point, clothes-lines strung in the grass, containers at the stairs.
Everything here is small, dusty and sits on ground() — nothing floats.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ helpers (copied, cells stand alone)
_KEYS = ("building", "cut", "carriageway", "tram_bed", "water", "steps", "cycleway", "pavement",
         "path_paved", "path_unpaved", "parking", "pitch", "playground", "flowerbed", "wood",
         "grass", "bare", "industrial", "yard")
_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06, "yard": .06,
       "wood": .06, "parking": .0, "carriageway": .0, "industrial": .0, "bare": .0, "playground": .06}

def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _KEYS:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return k
    return None

def _worn(m, pts, width=1.5, dz=.09, color="#e2d8c4"):
    """Dirt desire-line: a ribbon draped on the terrain, kept under 0.2 m so the
    checker never mistakes it for an object standing in a lane."""
    out = [tuple(pts[0])]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) / 2.0))
        for i in range(1, n + 1):
            out.append((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n))
    m.ribbon("gravel", out, width, lambda xs, ys: ground(xs, ys) + dz, color)

def _apron(m, x, y, r=1.4, dz=.09, color="#e2d8c4"):
    """Round worn patch in front of a door."""
    ring = [(x + r * math.cos(a), y + r * math.sin(a)) for a in
            [2 * math.pi * k / 10 for k in range(10)]]
    m.polygon("gravel", ring, lambda xs, ys: ground(xs, ys) + dz, color=color)

def _clothesline(m, p, q, r):
    """Two poles and a sagging wire with a few faded sheets on it."""
    for (x, y) in (p, q):
        z = ground(x, y)
        m.tube("metal_dark", [(x, y, z), (x, y, z + 2.2)], .045, 6, "#6b6f68")
    n, pts = 8, []
    for i in range(n + 1):
        t = i / n
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        pts.append((x, y, ground(x, y) + 2.1 - .3 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, .012, 4, "#8a8a84", caps=False)
    for i in (2, 3, 5, 6):
        x, y, z = pts[i]
        col = r.choice(("#b9cfb4", "#a4543e", "#8fa3b8", "#d9d2c0", "#7a8894"))
        w = .55
        m.quad("fabric", (x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z - .7), (x - w / 2, y, z - .7), color=col)
        m.quad("fabric", (x + w / 2, y - .02, z), (x - w / 2, y - .02, z), (x - w / 2, y - .02, z - .7), (x + w / 2, y - .02, z - .7), color=col)

# ------------------------------------------------------------------ build
def build(cell, m, lod):
    r = rng(cell, "c11_13")
    fine = (lod == 0)
    # desire-lines: 19Б doors into the grass between the slabs (the two south
    # doors lie across the cell border, so the dirt starts at the edge)
    _worn(m, [(-3921.7, 1012.5), (-3912, 1008), (-3902, 1000), (-3895, 999), (-3890, 1005), (-3888, 1012)], 1.3)
    # corridor 21 - playground - 22
    _worn(m, [(-3862.0, 1013.5), (-3855, 1020), (-3844, 1029), (-3835, 1035), (-3825, 1038), (-3812, 1030), (-3805, 1026)], 1.6)
    # grass track north from the corridor towards the road
    _worn(m, [(-3844, 1029), (-3850, 1060), (-3855, 1090), (-3858, 1112)], 1.1)
    # slab 24: line in front of all five staircase doors
    _worn(m, [(-3906.2, 1132.0), (-3887, 1135), (-3870, 1138), (-3852, 1141), (-3834, 1144)], 1.4)
    # shop row: worn verge in front of the facades, where the doors open
    _worn(m, [(-3952.5, 1071.5), (-3944, 1073.0), (-3936, 1074.5), (-3930, 1076.0)], 1.2)
    if fine:
        for (x, y) in ((-3920.2, 1012.8), (-3862.0, 1013.5), (-3804.2, 1024.7),
                       (-3906.2, 1131.3), (-3852.0, 1139.7)):
            _apron(m, x, y, 1.2)
        # clothes-lines in the grass gaps
        _clothesline(m, (-3896, 1002), (-3889, 1007), r)
        _clothesline(m, (-3845, 1040), (-3838, 1044), r)

# ------------------------------------------------------------------ place
def place(cell):
    sf = surfaces(cell)
    def ok(x, y):
        if R.in_lane(x, y, .3):
            return False
        return _cls(sf, x, y) != "building"
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, .06)
    items = [
        # benches in the yard, turned to the path they watch
        ("furniture/bench", -3869.0, 1028.0, -10, 1.0), ("furniture/bench", -3862.0, 1102.0, 180, 1.0),
        ("furniture/bench", -3841.0, 1036.0, 200, 1.0), ("furniture/bench", -3811.0, 1042.0, 160, 1.0),
        ("furniture/bench", -3900.0, 1108.0, 90, 1.0), ("furniture/bench", -3858.0, 1120.0, 90, 1.0),
        # bins at the staircase doors
        ("furniture/bin_steel", -3917.7, 989.6, 0, 1.0), ("furniture/bin_steel", -3863.6, 1013.2, 0, 1.0),
        ("furniture/bin_steel", -3805.8, 1024.4, 0, 1.0), ("furniture/bin_steel", -3906.4, 1132.9, 0, 1.0),
        ("furniture/bin_steel", -3887.4, 1135.9, 0, 1.0),
        # container groups at the stairs, aligned with the building face
        ("furniture/container", -3921.7, 1012.5, 100, 1.0), ("furniture/container", -3923.6, 1012.0, 100, 1.0),
        ("furniture/container", -3810.0, 1042.6, 70, 1.0), ("furniture/container", -3811.9, 1042.2, 70, 1.0),
        ("furniture/container_green", -3866.0, 1141.0, 8, 1.0), ("furniture/container", -3864.2, 1141.3, 8, 1.0),
        # the playground the map marks with a single point
        ("furniture/swing", -3847.0, 1031.0, 90, 1.0), ("furniture/slide", -3842.5, 1028.5, 0, 1.0),
        ("furniture/seesaw", -3845.0, 1026.0, 45, 1.0),
        # bike racks by two staircases
        ("furniture/bike_rack", -3866.0, 1013.0, 15, 1.0), ("furniture/bike_rack", -3809.2, 1042.7, 75, 1.0),
        ("furniture/bike_rack", -3904.0, 1131.0, 0, 1.0),
    ]
    for nm, x, y, rot, k in items:
        if ok(x, y):
            yield nm, x, y, z(x, y), rot, k