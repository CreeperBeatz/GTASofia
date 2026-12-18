"""c10_-1: the fitness park under the power lines, the community gardens by the service road,
the worn courtyards of the 1970s slabs to the north-east and the big construction plot."""
import math
from shapely.geometry import Point, LineString, box as _box
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes (m)
PATH_W, PATH_DZ = 1.7, 0.05          # worn paths
FENCE_H = 1.10                       # low yard fence
HOARD_H, HOARD_T = 1.95, 0.05        # construction hoarding
POLE_H = 2.3                         # clothesline pole

_BL = None


def _clear(cell, x, y, margin=.5, w=0.0, d=0.0, a=0.0):
    """True where something tall may stand: out of traffic lanes and out of building footprints.
    With w/d/a the object's four corners are tested too, not only its centre."""
    global _BL
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    pts = [(x, y)]
    if w or d:
        for u, v in ((w / 2, d / 2), (w / 2, -d / 2), (-w / 2, d / 2), (-w / 2, -d / 2)):
            pts.append((x + u * ca - v * sa, y + u * sa + v * ca))
    for px, py in pts:
        if R.in_lane(px, py, margin):
            return False
    if _BL is None:
        near = _box(*D.cells[cell]["bounds"]).buffer(30)
        _BL = [(b["id"], b.poly()) for b in D.buildings if b.poly().intersects(near)]
    for px, py in pts:
        p = Point(px, py)
        if any(poly.buffer(-.3).contains(p) for _, poly in _BL):
            return False
    return True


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
        if bars:
            nb = max(2, int(L / .28))
            for i in range(1, nb):
                t = i / nb
                x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                m.box(mat, (x, y, ground(x, y) + h / 2 - .05), (.02, .02, h - .3), a, col)


def _hoard(cell, m, p, q):
    """Corrugated construction hoarding with occasional old posters."""
    r = rng(p[0], p[1], "hoard")
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    a = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    n = max(1, int(L / 2.5))
    for i in range(n):
        t = (i + .5) / n
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        if not _clear(cell, x, y, .6, L / n + .1, HOARD_T, a):
            continue
        zg = ground(x, y)
        col = r.choice(("#8f9a9c", "#9aa3a2", "#87928f", "#a3a49a", "#97948a"))
        off = .015 if i % 2 else -.015                  # sheets overlap, staggered off the plane
        nx, ny = -math.sin(math.radians(a)) * off, math.cos(math.radians(a)) * off
        m.box("metal", (x + nx, y + ny, zg + HOARD_H / 2), (L / n + .10, HOARD_T, HOARD_H), a, col)
        m.box("metal_dark", (x + nx, y + ny, zg + HOARD_H + .03), (L / n + .10, .09, .06), a, "#5f6466")
        if r.random() < .3:
            s = r.choice((1, -1))
            px, py = -math.sin(math.radians(a)) * s * .045, math.cos(math.radians(a)) * s * .045
            pcol = r.choice(("#b3543f", "#3f6d94", "#c2a13c", "#7d8f5a", "#a8a294"))
            m.box("flat", (x + px + nx, y + py + ny, zg + HOARD_H * .55),
                  (L / n - .5, .012, HOARD_H * .55), a, pcol)


def _bed(m, x, y, a=0):
    """A raised kitchen-garden bed: wooden frame, dark soil, a few green rows."""
    zg = ground(x, y)
    m.box("wood", (x, y, zg + .17), (2.6, 1.1, .34), a, "#8a6f52")
    m.box("soil", (x, y, zg + .15), (2.4, .9, .26), a, "#5d4a37")
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    for v in (-.25, .25):
        m.box("wood", (x - v * sa, y + v * ca, zg + .32), (2.2, .3, .10), a, "#647352")


def build(cell, m, lod):
    if lod > 0:
        return

    # ---- 1. the park under the lines: a gravel walk and two bins -------------------
    _path(m, [(202, -1633), (210, -1626), (218, -1618), (225, -1609), (227, -1601.5)], 1.8)
    _path(m, [(210, -1626), (218, -1633), (226, -1634.5)], 1.4)

    # ---- 2. community gardens by the service road (beds kept west of the track) ----
    _path(m, [(264, -1682), (268, -1677), (272, -1674)], 1.2, "soil")
    for (x, y, a) in ((266.5, -1685, 90), (266.5, -1681.5, 90), (266.5, -1678, 90),
                      (270, -1684.5, 90), (270, -1681, 90), (269, -1675.5, 0)):
        if _clear(cell, x, y, 1.0, 2.6, 1.1, a):
            _bed(m, x, y, a)
    if _clear(cell, 272.5, -1676.5, 1.6, 3.2, 2.2, 90):
        zg = ground(272.5, -1676.5); a = 90
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        def G(u, v, z):
            return (272.5 + u * ca - v * sa, -1676.5 + u * sa + v * ca, z)
        for u in (-1.4, 0, 1.4):
            for v in (-.9, .9):
                m.box("wood", G(u, v, zg + .9), (.08, .08, 1.8), a, "#7d6a50")
        m.box("glass", (272.5, -1676.5, zg + .9), (2.86, 1.76, 1.8), a, "#e7efec")
        rl, rw, zr = 1.5, 1.06, zg + 2.3
        for s in (1, -1):
            m.quad("roof_metal", G(-rl, 0, zr), G(rl, 0, zr), G(rl, s * rw, zg + 1.82), G(-rl, s * rw, zg + 1.82),
                   color="#9a9c96")
        m.box("wood", G(0, 0, zr - .03), (2 * rl, .09, .08), a, "#6e5c44")

    # ---- 3. the big construction plot (258-345, -1678..-1608) ----------------------
    _hoard(cell, m, (258.5, -1678.5), (258.5, -1645))
    _hoard(cell, m, (258.5, -1645), (258.5, -1612))
    _hoard(cell, m, (258.5, -1608.5), (300, -1608.5))
    _hoard(cell, m, (300, -1608.5), (344, -1608.5))
    r = rng(300, -1645, "plot")
    m.drape("soil", _box(259.5, -1677.5, 343.5, -1609.5), .03, 3.5, "#8a7a63")
    for i in range(9):
        x = r.uniform(262, 340); y = r.uniform(-1674, -1613)
        w = r.uniform(2.5, 5.0); d = r.uniform(2.0, 3.5); h = r.uniform(.5, 1.0); ra = r.uniform(0, 180)
        col = r.choice(("#7d6d55", "#8a7a63", "#6e6049"))
        if not _clear(cell, x, y, 1.5, w, d, ra):
            continue
        m.box("soil", (x, y, ground(x, y) + .22), (w, d, h), ra, col)
    # site cabin and a container inside the fence
    if _clear(cell, 320, -1620, 1.5, 6.3, 2.7, 90):
        zg = ground(320, -1620)
        m.box("plaster", (320, -1620, zg + 1.3), (6.0, 2.4, 2.6), 90, "#cfc8b8")
        m.box("roof_metal", (320, -1620, zg + 2.68), (6.3, 2.7, .16), 90, "#6f7a76")
        m.box("door", (318.9, -1618.9, zg + 1.0), (.9, .06, 2.0), 90, "#5d6f63")

    # ---- 4. worn courtyards between the north-east slabs ---------------------------
    # the slot between w166219144, w166218715 and w166219090
    _path(m, [(334, -1796), (340, -1785), (345, -1775)], 1.4, "soil")
    _path(m, [(352, -1782), (356, -1772), (354, -1762)], 1.3, "soil")
    _pole_line(cell, m, (336, -1788), (341, -1785), 2)
    _pole_line(cell, m, (337, -1792), (343, -1789), 3)
    _pole_line(cell, m, (352, -1780), (357, -1776), 2)
    # w166218996 / w863630020 courts
    _pole_line(cell, m, (362, -1758), (367, -1755), 2)
    # w1240809341 / w313491403 courts to the west
    _path(m, [(230, -1770), (240, -1762), (252, -1756)], 1.3, "soil")
    _pole_line(cell, m, (236, -1758), (240.5, -1756.5), 2)
    _fence_run(cell, m, [(330, -1770), (342, -1766), (348, -1763)], 1.0)


def place(cell):
    out = [
        # park: bins at the two path junctions
        ("furniture/bin_steel", 210.5, -1625.5, 40, 1.0),
        ("furniture/bin_steel", 218.5, -1632.5, 200, 1.0),
        # gardens: a bench at the plot gate
        ("furniture/bench", 264.5, -1683, 120, 0.95),
        # construction plot: container + cabins gear
        ("furniture/container", 330, -1616, 90, 1.0),
        # the mapped playground spot (no area drawn for it): slide + swing
        ("furniture/slide", 294.0, -1719.5, 130, 0.9),
        ("furniture/swing", 296.5, -1721.5, 310, 0.9),
        # slab courtyards: benches and bins
        ("furniture/bench", 339.5, -1783.5, 215, 1.0),
        ("furniture/bin_steel", 352.5, -1772.5, 0, 1.0),
        ("furniture/bench", 363, -1757, 60, 1.0),
        ("furniture/bench", 240, -1761, 300, 1.0),
    ]
    for n, x, y, rot, k in out:
        if not _clear(cell, x, y, .4):
            continue
        yield n, x, y, _z(cell, x, y), rot, k