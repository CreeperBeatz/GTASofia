"""c18_17 — streets and courtyards of the old part of Krasno Selo North.

What the generic modules leave empty here:
  * the worn courtyard between the 20-ти април and Владайска rows (slab path, two small
    fenced garden plots with clothes lines, benches under the limes),
  * the green strip on the west edge (dirt footpath between the trees, benches),
  * the café terrace of Санта Мария / Магданоз on the yard side of the 1996 corner block,
  * a small paved corner and a worn path in the courtyard north of 20-ти април.
All sizes in metres, heights from ground(x, y); nothing in traffic lanes or in buildings.
"""
import math
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ constants
PATH_W = 1.5              # worn courtyard footpath width
GARDEN = [(1839.0, 1853.0, 1846.0, 1860.0),     # x0, y0, x1, y1: fenced plots
          (1835.0, 1866.0, 1841.5, 1872.0)]
FENCE_H = 0.95            # low wire fence
POST_STEP = 2.0
LINE_Z = (1.35, 1.75)     # clothes lines above ground
CAFE_T = (0.10, 0.92)     # along the café facade, fraction of the edge
CAFE_OFF = 2.3            # terrace band centre, out from the wall
TABLE_R = 0.37


def _lerp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def _strip(m, pts, w, dz, mat, color=None, step=4.0):
    """A worn path: line buffered to a ribbon, draped on the terrain."""
    g = shapely.LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    m.drape(mat, g, dz, step, color)


def _fence(m, x0, y0, x1, y1, r):
    """Low wire fence around a rectangular plot: wood posts, 3 strands of wire."""
    z = ground((x0 + x1) / 2, (y0 + y1) / 2)
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for k in range(4):
        a, b = corners[k], corners[(k + 1) % 4]
        L = math.dist(a, b); n = max(1, round(L / POST_STEP))
        for i in range(n + 1):
            p = _lerp(a, b, i / n)
            m.box("wood", (p[0], p[1], z + FENCE_H / 2), (.07, .07, FENCE_H), 0, color="#8a7a5e")
        for h in (.35, .65, FENCE_H - .05):
            m.tube("metal_dark", [(a[0], a[1], z + h), (b[0], b[1], z + h)], .012, 4, caps=False)
    # soil bed inside
    m.drape("soil", shapely.box(x0 + .25, y0 + .25, x1 - .25, y1 - .25), .10, 2.0)


def _clothes_line(m, a, b, r):
    """Two poles and two sagging lines with a few bits of washing."""
    z = ground(*_lerp(a, b, .5))
    for p in (a, b):
        m.box("wood", (p[0], p[1], z + 1.1), (.08, .08, 2.2), 0, color="#7d6c50")
    CLOTH = ["#d8d4c8", "#9db4c0", "#c8b0a0", "#e0ddd2", "#7f97a8"]
    for h in LINE_Z:
        m.tube("metal_dark", [(a[0], a[1], z + h), (b[0], b[1], z + h)], .008, 4, caps=False)
        L = math.dist(a, b); n = max(2, round(L / 1.6))
        for i in range(n):
            if r.random() < .35: continue
            p = _lerp(a, b, (i + .5) / n)
            wd = .5 + r.random() * .3
            m.box("fabric", (p[0], p[1], z + h - .38), (wd, .03, .72), r.random() * 180,
                  color=r.choice(CLOTH))


def _table(m, x, y, z, r):
    """Round café table with two chairs."""
    m.tube("metal_dark", [(x, y, z), (x, y, z + .72)], .035, 6)
    m.prism("flat", [(x + TABLE_R * math.cos(a * math.pi / 4), y + TABLE_R * math.sin(a * math.pi / 4)) for a in range(8)],
            z + .72, z + .76, color="#cfc8b8")
    for s in (-1, 1):
        cx, cy = x + s * .75, y + (.1 if r.random() < .5 else -.1)
        m.box("metal", (cx, cy, z + .43), (.36, .36, .04), 0, color="#8b8274")
        m.box("metal", (cx + s * .16, cy, z + .62), (.04, .36, .40), 0, color="#8b8274")
        for dx, dy in ((-.14, -.14), (.14, -.14), (-.14, .14), (.14, .14)):
            m.box("metal_dark", (cx + dx, cy + dy, z + .21), (.03, .03, .42), 0)


def _planter(m, x, y, z, rot):
    m.box("concrete", (x, y, z + .26), (.9, .45, .52), rot, color="#a9a294")
    m.box("flat", (x, y, z + .56), (.8, .36, .12), rot, color="#5f7a4c")


def build(cell, m, lod):
    if lod > 0: return
    r = rng(cell, "court")
    sf = surfaces(cell)

    # ---- 1. worn slab path through the courtyard between the two rows (Z1)
    _strip(m, [(1852, 1852), (1845, 1861), (1838.5, 1870), (1839, 1880), (1845, 1890)],
           PATH_W, .05, "paving", "#b9b4a6")
    _strip(m, [(1839, 1872), (1830, 1876), (1826, 1884)], 1.2, .04, "paving", "#b5b0a2")

    # ---- 2. fenced garden plots with clothes lines
    for i, g in enumerate(GARDEN):
        _fence(m, *g, r)
    _clothes_line(m, (1839.6, 1855.0), (1845.6, 1856.6), r)
    _clothes_line(m, (1840.0, 1858.6), (1845.2, 1859.4), r)

    # ---- 3. west green strip: dirt footpath between the trees. It ends before the
    # small shed of the neighbouring cell (w305137392, c17_17) at the NW corner.
    _strip(m, [(1815, 1901), (1812.5, 1918), (1813.5, 1936), (1811, 1952), (1807.5, 1957), (1805, 1961)],
           1.4, .03, "gravel", None)

    # ---- 4. café terrace of Санта Мария / Магданоз (yard side of w305132594)
    a, b = (1811.5, 1912.1), (1828.5, 1924.0)          # facade points from the data
    nx, ny = .57, -.82                                  # outward normal of that edge
    t0, t1 = CAFE_T
    p0, p1 = _lerp(a, b, t0), _lerp(a, b, t1)
    deck = shapely.LineString([(p0[0] + nx * .6, p0[1] + ny * .6), (p1[0] + nx * (CAFE_OFF + 1.1), p1[1] + ny * (CAFE_OFF + 1.1))])
    m.drape("paving", deck.buffer(1.7, cap_style=2, join_style=2), .12, 2.0, "#b9b4a6")
    for t in (.16, .42, .68):
        p = _lerp(a, b, t)
        _table(m, p[0] + nx * CAFE_OFF, p[1] + ny * CAFE_OFF, ground(p[0] + nx * CAFE_OFF, p[1] + ny * CAFE_OFF) + .12, r)
    for p in (p0, p1):
        q = (p[0] + nx * (CAFE_OFF + .6), p[1] + ny * (CAFE_OFF + .6))
        _planter(m, q[0], q[1], ground(*q) + .12, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))

    # ---- 5. small paved corner + worn path in the courtyard north of 20-ти април
    _strip(m, [(1921, 1929), (1928, 1938), (1931, 1947)], 1.3, .04, "paving", "#b5b0a2")
    m.drape("paving", shapely.box(1927, 1938, 1934, 1945), .05, 2.0, "#b9b4a6")


def _blocked():
    """Union of building footprints (shrunk 30 cm) near this cell, exactly as ks check tests it."""
    cached = getattr(_blocked, "_cache", None)
    if cached is None:
        bx = D.cells["c18_17"]["bounds"]; near = shapely.box(*bx).buffer(30)
        cached = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)])
        shapely.prepare(cached)
        _blocked._cache = cached
    return cached


def place(cell):
    """Benches under the trees, bins by the courtyard entrances — nothing in lanes or buildings."""
    out = []
    hs = _blocked()

    def put(name, x, y, rot, dz=.06):
        if R.in_lane(x, y, .3): return
        if hs.contains(shapely.Point(x, y)): return
        out.append((name, x, y, ground(x, y) + dz, rot, 1.0))

    # courtyard Z1: benches by the limes, facing the worn path
    put("furniture/bench", 1832.5, 1864.0, 40)
    put("furniture/bench", 1844.5, 1876.5, 210)
    put("furniture/bin_steel", 1835.5, 1901.5, 0)
    # west green strip
    put("furniture/bench", 1812.0, 1944.0, 95)
    put("furniture/bench", 1809.5, 1956.5, 80)
    put("furniture/bin_steel", 1810.0, 1940.0, 0)
    # garage yard by Владаяска 43
    put("furniture/bench", 1946.0, 1866.5, 300)
    put("furniture/bin_steel", 1945.0, 1869.0, 0)
    # café corner: iron bench and a bin by the terrace
    put("furniture/bench_iron", 1818.5, 1914.5, 325, .12)
    put("furniture/bin_steel", 1825.5, 1917.0, 0, .12)
    # courtyard north of 20-ти април
    put("furniture/bench", 1930.0, 1941.0, 250)
    return out