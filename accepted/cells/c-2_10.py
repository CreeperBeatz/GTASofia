"""Streets and courtyards of c-2_10 (Овча купел 1, north): the old mahala between the panel block
and the newer flats. What the generic modules leave empty: worn dirt paths across the yards,
a concrete apron at the stairwell doors of бл. 1, clothes lines between the houses, and a few
benches and a picnic table under the trees. Heights always from ground(x, y)."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- worn paths people really take (x, y) polylines, in the yards between the houses --------
PATHS = [
    # бл. 1: from the stairwell doors west across the little yard, then north towards Маестро Кънев
    [(-2173.5, 421.5), (-2180, 423), (-2186, 425), (-2188, 431), (-2186, 438), (-2183, 443)],
    [(-2170.5, 404.0), (-2178, 405), (-2185, 408)],
    # mahala yard west of Рафаел Камхи: houses to the road, and across the grass to the shop row
    [(-2152, 551), (-2146, 556), (-2142, 562), (-2140, 570), (-2143, 578), (-2148, 584)],
    [(-2160, 550), (-2152, 552), (-2144, 557)],
    # big yard between the new flats and the old houses (around -2100, 525)
    [(-2113, 528), (-2105, 527), (-2097, 525), (-2089, 523), (-2080, 521)],
    [(-2101, 517), (-2096, 522), (-2093, 529), (-2092, 537)],
    # yard north of Маестро Кънев between Проф. Стефан Петков flats
    [(-2064, 555), (-2058, 560), (-2053, 566), (-2050, 573)],
    # service road -> car park by the construction site
    [(-2184, 534), (-2190, 537), (-2194, 541)],
    # worn shortcuts from the house doors across the grass strips to Маестро Кънев
    [(-2112, 462), (-2105, 470), (-2100, 480), (-2098, 484)],
    [(-2126, 452), (-2118, 458), (-2110, 464)],
    [(-2094, 444), (-2090, 452), (-2088, 462), (-2088, 472)],
    [(-2064, 452), (-2060, 460), (-2058, 470), (-2057, 478)],
]
PATH_W = 1.5

# ---- clothes lines in the mahala yards (x, y, angle of the line, length) -------------------
# every spot checked to stand on free yard grass, >= 3 m from any house and out of the lanes
LINES = [
    (-2113.9, 543.5, 20, 6.0),
    (-2119.9, 578.1, 55, 5.0),
    (-2170.9, 540.9, 60, 5.5),
    (-2135.2, 468.4, 30, 5.5),
    (-2124.7, 472.6, -20, 5.0),
    (-2073.1, 490.1, 150, 5.0),
    (-2069.5, 554.6, 120, 5.0),
    (-2055.5, 566.8, 90, 5.0),
    (-2097.0, 502.1, 160, 5.5),
]


def build(cell, m, lod):
    if lod >= 1: return                                     # far views: the yards read as grass already
    r = rng(cell, "yards")
    # only open ground: yards and grass, minus every house (paths never run through a wall)
    s = surfaces(cell)
    free = Polygon([(-2202, 398), (-1998, 398), (-1998, 602), (-2202, 602)])
    for k in ("yard", "grass"):
        g = s.get(k)
        if g is not None and not g.is_empty: free = free.union(g)
    hs = shapely.union_all([b.poly() for b in D.buildings if b.cell == cell])
    free = free.difference(hs.buffer(.25))
    # worn dirt paths, cut on the terrain
    for pts in PATHS:
        g = LineString(pts).buffer(PATH_W / 2, cap_style=2, join_style=2).intersection(free)
        if g.is_empty: continue
        m.drape("gravel", g, .03, 2.0)
    # clothes lines: two wooden poles, one sagging line, sometimes a second
    for (x, y, ang, L) in LINES:
        a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
        x0, y0 = x - ca * L / 2, y - sa * L / 2; x1, y1 = x + ca * L / 2, y + sa * L / 2
        if R.in_lane(x0, y0) or R.in_lane(x1, y1): continue
        if not free.contains(Point(x0, y0)) or not free.contains(Point(x1, y1)): continue
        z0, z1 = ground(x0, y0), ground(x1, y1)
        for (px, py, pz) in ((x0, y0, z0), (x1, y1, z1)):
            m.tube("wood", [(px, py, pz), (px, py, pz + 2.3)], .045, 5, color="#8a6a42")
        h = 2.25; sag = .12 + r.random() * .1
        n = 9; pts = []
        for i in range(n):
            t = i / (n - 1); s = math.sin(math.pi * t)
            pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t + h - sag * s))
        m.tube("pvc", pts, .012, 4, color="#d9d5c6")
        if r.random() < .55:                                 # a second line, lower
            pts2 = [(px, py, pz - .35) for (px, py, pz) in pts]
            m.tube("pvc", pts2, .012, 4, color="#cfc9ba")


# ---- props from the shared kit: benches under trees, a picnic table -------------------------
BENCHES = [                                               # x, y, rot (facing), name
    (-2044, 476, 150, "furniture/bench"),                 # Маестро Кънев, under the limes
    (-2032, 486, 160, "furniture/bench"),
    (-2076, 490, 200, "furniture/bench_iron"),
    (-2058, 492, 190, "furniture/bench_iron"),
    (-2132, 486, 130, "furniture/bench"),                 # near бл. 1 / panel
    (-2140, 479, 120, "furniture/bench"),
    (-2106, 493, 90, "furniture/bench_iron"),
    (-2115, 542, 270, "furniture/bench"),                 # mahala yard
    (-2126, 536, 250, "furniture/bench"),
    (-2099, 548, 300, "furniture/bench_iron"),
    (-2059, 567, 330, "furniture/bench"),
    (-2182, 565, 90, "furniture/bench"),                  # by the car park
]


def place(cell):
    for (x, y, rot, name) in BENCHES:
        if R.in_lane(x, y, .4): continue
        if any(shapely.contains(b.poly().buffer(-.3), Point(x, y)) for b in D.buildings): continue
        z = ground(x, y) + .13
        yield name, x, y, z, rot, 1.0
    # picnic table where families sit in the big yard
    for (x, y, rot) in ((-2097, 530, 200), (-2137, 566, 160)):
        if R.in_lane(x, y, .5): continue
        if any(shapely.contains(b.poly().buffer(-.3), Point(x, y)) for b in D.buildings): continue
        yield "furniture/picnic_table", x, y, ground(x, y) + .06, rot, 1.0
    # a steel bin beside the benches, where people drop their wrappers
    for (x, y) in ((-2114, 545), (-2101, 526), (-2096, 481)):
        if R.in_lane(x, y, .4): continue
        if any(shapely.contains(b.poly().buffer(-.3), Point(x, y)) for b in D.buildings): continue
        yield "furniture/bin_steel", x, y, ground(x, y) + .13, 30, 1.0