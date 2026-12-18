"""c11_-2: courtyard of the U-block (Ivan Kirkov / Boyan Petrov), the old village yards
with their garages, the shop gallery frontage and the construction site to the east."""
import math
from shapely.geometry import Point, LineString, box as _box
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes (m)
PATH_W, PATH_DZ = 1.7, 0.05          # worn dirt/gravel paths, laid 5 cm over the terrain
FENCE_H = 1.15                       # low yard fence
HOARD_H, HOARD_T = 1.95, 0.05        # construction hoarding
POLE_H = 2.3                         # clothesline pole

_BL = None


def _clear(cell, x, y, margin=.5):
    """True where something tall may stand: out of traffic lanes and out of building footprints."""
    global _BL
    if R.in_lane(x, y, margin):
        return False
    if _BL is None:
        near = _box(*D.cells[cell]["bounds"]).buffer(30)
        _BL = [(b["id"], b.poly()) for b in D.buildings if b.poly().intersects(near)]
    p = Point(x, y)
    return all(not poly.buffer(-.3).contains(p) for _, poly in _BL)


def _z(cell, x, y):
    sf = surfaces(cell)
    for k, d in (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
                 ("playground", .06), ("pitch", .06), ("flowerbed", .06), ("grass", .06), ("wood", .06),
                 ("path_unpaved", .02), ("bare", .02), ("yard", .02), ("parking", .0)):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return ground(x, y) + d
    return ground(x, y)


def _path(m, pts, w=PATH_W, mat="gravel"):
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    m.drape(mat, g, PATH_DZ, 2.0, "#a89a82")


def _pole_line(cell, m, p, q, n_cloth=3):
    """Two poles with a sagging line and a few pieces of laundry between them."""
    if not (_clear(cell, *p, .3) and _clear(cell, *q, .3)):
        return
    r = rng(p[0], p[1], "line")
    for (x, y) in (p, q):
        zg = ground(x, y)
        m.tube("metal_dark", [(x, y, zg), (x, y, zg + POLE_H)], .035, 6, "#7c8084")
    z1 = ground(*p) + POLE_H - .12; z2 = ground(*q) + POLE_H - .12
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (z1 + z2) / 2 - .09)
    m.tube("metal_dark", [(p[0], p[1], z1), mid, (q[0], q[1], z2)], .008, 4, "#b9b4a6")
    for i in range(n_cloth):
        t = .18 + .64 * (i + r.random() * .5) / max(1, n_cloth)
        x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t
        z = z1 + (z2 - z1) * t - .15 - .06 * math.sin(math.pi * t)
        w = r.uniform(.5, .8); h = r.uniform(.6, .95)
        col = r.choice(("#b9c0c4", "#c4b7a4", "#9fb0bd", "#c9c2b2", "#aebfae"))
        a = math.atan2(q[1] - p[1], q[0] - p[0])
        u = (math.cos(a) * w / 2, math.sin(a) * w / 2)
        m.quad("fabric", (x - u[0], y - u[1], z), (x + u[0], y + u[1], z),
               (x + u[0] + r.uniform(-.05, .05), y + u[1] + r.uniform(-.05, .05), z - h),
               (x - u[0] + r.uniform(-.05, .05), y - u[1] + r.uniform(-.05, .05), z - h), color=col)


def _fence_run(cell, m, pts, h=FENCE_H, mat="metal_dark", col="#77807f", bars=True):
    """Post fence along a polyline; a segment that is not clear is left out."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        if L < .4:
            continue
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        if not _clear(cell, mx, my, .5):
            continue
        a = math.degrees(math.atan2(y1 - y0, x1 - x0))
        z0 = ground(mx, my)
        for v in (.10, h - .05):
            m.box(mat, (mx, my, z0 + v), (L, .05, .05), a, col)
        n = max(1, int(L / 2.5))
        for i in range(n + 1):
            t = i / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            m.box(mat, (x, y, ground(x, y) + h / 2), (.07, .07, h), a, col)
        if bars:                                        # vertical pickets between the rails
            nb = max(2, int(L / .28))
            for i in range(1, nb):
                t = i / nb
                x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                m.box(mat, (x, y, ground(x, y) + h / 2 - .05), (.02, .02, h - .3), a, col)


def _hoard(cell, m, p, q):
    """Corrugated construction hoarding: one sheet per 2.5 m, faded, some with old posters."""
    r = rng(p[0], p[1], "hoard")
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    a = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    n = max(1, int(L / 2.5))
    for i in range(n):
        t = (i + .5) / n
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        if not _clear(cell, x, y, .6):
            continue
        zg = ground(x, y)
        col = r.choice(("#8f9a9c", "#9aa3a2", "#87928f", "#a3a49a", "#97948a", "#8a9494"))
        m.box("metal", (x, y, zg + HOARD_H / 2), (L / n - .06, HOARD_T, HOARD_H), a, col)
        m.box("metal_dark", (x, y, zg + HOARD_H + .03), (L / n - .06, .09, .06), a, "#5f6466")
        if r.random() < .3:                             # a faded poster on one face
            s = r.choice((1, -1))
            nx, ny = -math.sin(math.radians(a)) * s, math.cos(math.radians(a)) * s
            pcol = r.choice(("#b3543f", "#3f6d94", "#c2a13c", "#7d8f5a", "#a8a294"))
            m.box("flat", (x + nx * .045, y + ny * .045, zg + HOARD_H * .55),
                  (L / n - .5, .012, HOARD_H * .55), a, pcol)


def build(cell, m, lod):
    if lod > 0:
        return

    # ---- 1. courtyard of the U-block w1123183364 (opens to the north) ------------
    _path(m, [(449, -1904), (445, -1934), (441, -1963)], 1.9)
    _path(m, [(427, -1946), (444, -1950), (461, -1953)], 1.3, "soil")
    _path(m, [(436, -1908), (442, -1918)], 1.2, "soil")
    _pole_line(cell, m, (429, -1957), (436.5, -1954.5), 3)
    _pole_line(cell, m, (452, -1938), (458, -1936), 2)
    # low fence along the two inner courtyard walls, 1.6 m clear of them
    _fence_run(cell, m, [(459.5, -1966), (462.2, -1946), (464.2, -1930)], 1.0)
    _fence_run(cell, m, [(425.4, -1952.4), (430.0, -1934.0), (434.6, -1915.6)], 1.0)

    # ---- 2. the old village: yards, gardens, clotheslines (east of the brick block) --
    _path(m, [(451, -1858), (445, -1849), (442, -1842)], 1.6, "soil")
    _path(m, [(483, -1822), (488, -1824), (493, -1826), (497, -1830)], 1.4, "soil")
    _path(m, [(498, -1843), (494, -1838), (490, -1834)], 1.3, "soil")
    _path(m, [(488, -1862), (483, -1859), (478, -1857)], 1.2, "soil")
    _pole_line(cell, m, (461.5, -1864.5), (466, -1862.5), 3)
    _pole_line(cell, m, (477, -1867.5), (481.5, -1865.5), 2)
    _pole_line(cell, m, (492, -1828), (497, -1826), 2)
    _pole_line(cell, m, (455, -1856), (461, -1857.5), 3)
    _pole_line(cell, m, (480, -1848), (488.5, -1845.5), 2)
    # kitchen gardens: raised beds and one greenhouse in the open corners
    for (x, y, a) in ((450, -1871, 15), (454, -1869.5, 15),
                      (492.5, -1846.5, 75), (495, -1845, 75)):
        if not _clear(cell, x, y, 1.0):
            continue
        zg = ground(x, y)
        m.box("wood", (x, y, zg + .17), (2.6, 1.1, .34), a, "#8a6f52")
        m.box("soil", (x, y, zg + .15), (2.4, .9, .26), a, "#5d4a37")
    if _clear(cell, 487, -1846, 1.6):
        zg = ground(487, -1846); a = 20
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        def G(u, v, z):                       # local (along, across) -> world
            return (487 + u * ca - v * sa, -1846 + u * sa + v * ca, z)
        # frame posts and two rails along the long walls
        for u in (-1.8, 0, 1.8):
            for v in (-1.1, 1.1):
                m.box("wood", G(u, v, zg + 1.0), (.09, .09, 2.0), a, "#7d6a50")
        for v in (-1.1, 1.1):
            m.box("wood", G(0, v, zg + 1.3), (3.6, .05, .05), a, "#7d6a50")
        # glazed box, then a gabled roof: ridge along the long axis
        m.box("glass", (487, -1846, zg + 1.0), (3.56, 2.16, 2.0), a, "#e7efec")
        rl, rw, zr = 1.9, 1.28, zg + 2.55
        for s in (1, -1):
            m.quad("roof_metal", G(-rl, 0, zr), G(rl, 0, zr), G(rl, s * rw, zg + 2.0), G(-rl, s * rw, zg + 2.0),
                   color="#9a9c96")
        m.box("wood", G(0, 0, zr - .03), (2 * rl, .10, .09), a, "#6e5c44")
    # low fences between the yard plots
    _fence_run(cell, m, [(450, -1872), (460, -1871), (468, -1872)], 1.05)
    _fence_run(cell, m, [(499, -1828), (505, -1831)], 1.05)

    # ---- 3. shop gallery frontage (w1412115928) -----------------------------------
    _path(m, [(540, -1888), (556, -1882), (570, -1877)], 1.6, "gravel")

    # ---- 4. the construction site east of Kosteets -------------------------------
    _hoard(cell, m, (500, -1966.5), (540, -1966.5))
    _hoard(cell, m, (540, -1966.5), (580, -1966))
    _hoard(cell, m, (495.5, -1962), (494.5, -1944))
    _hoard(cell, m, (494.5, -1944), (494, -1930))
    # the plot inside: graded soil, not mown grass; a few spoil heaps and a gravel pile
    r = rng(520, -1950, "site")
    soil = _box(501, -1965, 583, -1934)
    m.drape("soil", soil, .03, 3.0, "#8a7a63")
    for i in range(7):
        x = r.uniform(505, 578); y = r.uniform(-1962, -1938)
        if not _clear(cell, x, y, 1.5):
            continue
        m.box("soil", (x, y, ground(x, y) + .22), (r.uniform(2.0, 4.5), r.uniform(1.5, 3.0), r.uniform(.5, .95)),
              r.uniform(0, 180), r.choice(("#7d6d55", "#8a7a63", "#6e6049")))
    if _clear(cell, 517, -1952, 2.0):
        x, y = 517, -1952
        m.drape("gravel", Point(x, y).buffer(3.2), .06, 2.5, "#9b9077")
        m.box("soil", (x, y, ground(x, y) + .5), (3.4, 3.4, 1.1), 30, "#93876c")
    # site cabin inside the fence
    if _clear(cell, 560, -1950, 1.5):
        zg = ground(560, -1950)
        m.box("plaster", (560, -1950, zg + 1.3), (6.0, 2.4, 2.6), 12, "#cfc8b8")
        m.box("roof_metal", (560, -1950, zg + 2.68), (6.3, 2.7, .16), 12, "#6f7a76")
        m.box("door", (557.4, -1948.9, zg + 1.0), (.9, .06, 2.0), 12, "#5d6f63")
    m.cover("w1123183364", "w1412115928")


def place(cell):
    out = [
        # U-block courtyard: benches by the inner walls, bin at the mouth
        ("furniture/bench", 436.5, -1919.5, 55, 1.0),
        ("furniture/bench", 459, -1943, 235, 1.0),
        ("furniture/bin_steel", 446.5, -1909, 20, 1.0),
        # village: a bench where the old women sit in the shade
        ("furniture/bench", 463, -1863, 150, 0.95),
        # shop frontage
        ("furniture/bench", 552, -1884.5, 250, 1.0),
        ("furniture/bench", 560, -1884.5, 250, 1.0),
        ("furniture/bike_rack", 545, -1890, 250, 1.0),
        ("furniture/bin_steel", 556, -1886, 0, 1.0),
        # construction site: container
        ("furniture/container", 552, -1958, 12, 1.0),
    ]
    for n, x, y, rot, k in out:
        if not _clear(cell, x, y, .4):
            continue
        yield n, x, y, _z(cell, x, y), rot, k