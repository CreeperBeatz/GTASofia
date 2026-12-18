"""Cell c12_20 (Krasno Selo west, бул. Александър Стамболийски / бул. Константин
Величков tram line): gravel desire-lines worn across the two big grass parks
west and east of the tram, cut by the residents between the stops and the
crossings; a few iron benches and bins at the park entries.  Everything flat
(dz <= 0.10) stays out of the traffic lanes; benches and bins verified on grass.
"""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

GRAVE_Z = 0.10       # gravel desire-line: above the 0.06 grass, below the pavement

# desire-lines: polyline, width, base tint
PATHS = [
    # west park: from the Стамболийски pavement down to the middle lawn
    ([(683.0, 2537.0), (678.0, 2524.0), (674.0, 2508.0)], 1.6, "#c3b9a3"),
    # west park: across the middle, toward the Velichkov side
    ([(660.0, 2499.0), (668.0, 2494.0), (674.0, 2493.0)], 1.4, "#c6bca6"),
    # west park: south lawn, from the Татарли side
    ([(662.0, 2462.0), (668.0, 2471.0), (674.0, 2480.0)], 1.4, "#c0b6a0"),
    # west park: short cut from the main path to the south-west corner
    ([(692.0, 2533.0), (686.0, 2527.0), (681.0, 2522.0)], 1.2, "#c9bfa9"),
    # east park: diagonal from the stop area to the far south-east corner
    ([(741.0, 2530.0), (747.0, 2521.0), (756.0, 2513.0), (766.0, 2505.0)], 1.6, "#c3b9a3"),
    # east park: second diagonal, parallel
    ([(762.0, 2530.0), (768.0, 2521.0), (771.0, 2512.0)], 1.4, "#c6bca6"),
]

DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, tint, dz, step, r, patches):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape("gravel", g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        col = r.choice(DIRT_DARK + DIRT_LIGHT)
        m.drape("gravel", poly, dz + 0.02, 2, col)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "park")
    step = 4 if lod == 0 else 16
    for pts, w, tint in PATHS:
        _ribbon(m, pts, w, tint, GRAVE_Z, step, r, lod == 0)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", 676.0, 2506.0, 180),   # west park, middle lawn
        ("furniture/bench_iron", 690.0, 2484.0, 90),    # west park, south lawn
        ("furniture/bench_iron", 776.0, 2492.0, 0),     # east park, by the trees
        ("furniture/bin_steel", 668.0, 2541.0, 0),      # west park entry, Стамболийски
        ("furniture/bin_steel", 649.0, 2538.0, 60),     # west park, second entry
        ("furniture/bin_steel", 743.0, 2497.0, 120),    # east park, mid entry
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()