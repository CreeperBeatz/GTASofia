"""Cell c-2_-4 (Gardova glava East, the Дъбова гора estate): worn dirt paths through
the yard strip between Дъбова гора and the row houses, door stubs to each front
door, a court path up to the 1970 pair at the north end, a path from the pitch
corner past the two benches to the outdoor fitness station; clothes lines in the
gaps between the houses.  Nothing stands in a traffic lane or inside a building."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.10     # worn dirt on yard / grass, above the 0.06 terrain tints
PITCH_Z = 0.11    # where the path crosses the pitch edge: clear of the 0.09 lines

# the yard lane, parallel to Дъбова гора, between pavement and houses
YARD = [(-2131.0, -2331.3), (-2124.0, -2334.4), (-2116.0, -2338.0), (-2108.0, -2341.6),
        (-2100.0, -2345.2), (-2092.0, -2348.7), (-2084.0, -2352.4), (-2076.0, -2355.9),
        (-2069.0, -2359.1)]
STUBS = [   # from the yard lane to each front door on the street side
    ((-2124.0, -2334.4), (-2124.5, -2332.2)),
    ((-2108.0, -2341.6), (-2110.0, -2334.6)),
    ((-2100.0, -2345.2), (-2098.0, -2340.6)),
    ((-2084.0, -2352.4), (-2085.0, -2345.6)),
    ((-2076.0, -2355.9), (-2071.6, -2351.2)),
    ((-2069.0, -2359.1), (-2064.6, -2348.2)),
]
COURT = [(-2110.0, -2334.6), (-2114.0, -2320.0), (-2120.0, -2308.0), (-2121.9, -2303.5)]
PITCH = [(-2135.0, -2369.0), (-2128.8, -2371.6), (-2124.0, -2374.0), (-2118.0, -2365.5),
         (-2110.0, -2370.0), (-2098.0, -2376.0), (-2086.0, -2382.0)]

LINES = [
    ((-2123.5, -2295.0), (-2119.0, -2296.0)),    # court north of the 1970 pair
    ((-2119.5, -2327.0), (-2115.0, -2329.0)),    # gap between the two north houses
    ((-2093.5, -2337.5), (-2089.5, -2339.5)),    # gap between the middle pair
    ((-2070.5, -2352.5), (-2066.5, -2354.0)),    # court south of the last pair
]
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches):
    """A worn path: the ribbon, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 12))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.0)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = g.intersection(shapely.Polygon(q))
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(DIRT_DARK + DIRT_LIGHT))


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - .05), (x, y, gz + 1.9)], .05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        pts.append((x, y, g0 + (g1 - g0) * t + 1.86 - .24 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, .012, 4, "#71695f")
    for t in sorted(r.uniform(.28, .72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * .55 for k in range(3))
        drop, sway = r.uniform(.9, 1.15), r.uniform(-.15, .15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-.06, .06))
        col = r.choice(FABRIC)
        for off in (.015, -.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]), (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]), (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "estate")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    _ribbon(m, YARD, 2.0, "gravel", "#b5a992", PAVE_Z, step, r, fine)
    for (a, b) in STUBS:
        _ribbon(m, [a, b], 1.2, "gravel", "#c6bca6", PAVE_Z, step, r, fine)
    _ribbon(m, COURT, 1.2, "gravel", "#c6bca6", PAVE_Z, step, r, fine)
    _ribbon(m, PITCH, 1.5, "gravel", "#c0b6a0", PITCH_Z, step, r, fine)
    if fine:
        for p0, p1 in LINES:
            _clothesline(m, p0, p1, r)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/picnic_table", -2122.0, -2294.5, 15),    # court north of the 1970 pair
        ("furniture/bin_steel", -2116.8, -2363.0, 40),       # by the fitness station
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 1.0