"""c34_-3: ж.к. Студентски град - the dormitory slabs of Sofia University's student camp.

The generic modules give the slabs, the trees, the pitches and the mapped benches; what is
missing here is what students actually left behind: worn dirt paths between the blocks,
clothes lines in the courtyards, bike racks at the entrances and a couple of benches and
bins where people sit. All sizes in metres, heights from ground(x, y).
"""
import math

import shapely
from shapely.geometry import LineString, Point

from ks import D, ground, rng, surfaces
from ks import roads as R

DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "playground": .06,
      "parking": 0.0, "carriageway": 0.0, "tram_bed": 0.0, "bare": 0.0, "industrial": 0.0, "cut": 0.0}
CLOTH = ["#d8d3c8", "#b9c0c6", "#c9b8a0", "#8f9aa0", "#d0c8b8", "#a89880"]

_cache = {}


def _near(cell):
    """Surfaces of the cell + the buildings around it, prepared once."""
    if cell not in _cache:
        bx = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
        hs = []
        for b in D.buildings:
            try:
                p = b.poly()
            except Exception:
                continue
            if p is not None and shapely.intersects(bx, p):
                hs.append(p.buffer(-.3))
        _cache[cell] = (surfaces(cell), shapely.union_all(hs) if hs else shapely.Point(1e7, 1e7))
    return _cache[cell]


def _z(sf, x, y):
    for k in ("pavement", "path_paved", "cycleway", "steps", "playground", "wood", "grass", "yard", "path_paved", "parking", "carriageway"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return ground(x, y) + DZ[k]
    return ground(x, y)


def _free(hs, x, y, r=.3):
    if R.in_lane(x, y, r):
        return False
    return not hs.contains(Point(x, y))


def _push(hs, x, y):
    q = R.push_out(x, y, .6)
    if q and math.dist(q, (x, y)) < 3.5 and _free(hs, q[0], q[1]):
        return q
    return None


def _clothes_line(m, sf, hs, p, q, n, r):
    """Two steel poles, a wire between them and a few sheets of laundry on it."""
    h = 2.3
    for x, y in (p, q):
        if not _free(hs, x, y, .2):
            q2 = _push(hs, x, y)
            if not q2:
                return
            x, y = q2
        zg = ground(x, y)
        m.tube("metal_dark", [(x, y, zg), (x, y, zg + h)], .035, 5, color="#4e5254")
    zp = _z(sf, *p) + h
    zq = _z(sf, *q) + h
    m.tube("metal_dark", [(p[0], p[1], zp), (q[0], q[1], zq)], .007, 4, color="#6e7274")
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    for i in range(n):
        t = (i + 1) / (n + 1) + r.uniform(-.04, .04)
        x, y = p[0] + dx * t, p[1] + dy * t
        z = zp + (zq - zp) * t - .03
        w = .55 + .45 * r.random()
        hg = .75 + .55 * r.random()
        col = CLOTH[r.randrange(len(CLOTH))]
        for off, sgn in ((.012, 1), (-.012, -1)):                     # seen from both sides
            a = (x + ux * w / 2 + nx * off, y + uy * w / 2 + ny * off, z)
            b = (x - ux * w / 2 + nx * off, y - uy * w / 2 + ny * off, z)
            c = (b[0], b[1], z - hg)
            d = (a[0], a[1], z - hg)
            if sgn > 0:
                m.quad("fabric", a, b, c, d, color=col)
            else:
                m.quad("fabric", d, c, b, a, color=col)


def _worn_path(sf, hs, pts, w=1.6):
    """The dirt strip people cut across the grass instead of walking around it.
    Clipped to the walkable ground so it never lies on asphalt or in a building."""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1)
    g = g.intersection(_ALLOWED)
    if g.is_empty or g.area < 1.0:
        return
    _M.drape("soil", g, .09, 2.0, color="#a99c8a")


_M = None
_ALLOWED = None


def build(cell, m, lod):
    global _M
    if lod >= 1:            # near detail only; lod 1 keeps the budget for the buildings
        return
    _M = m
    sf, hs = _near(cell)
    global _ALLOWED
    _ALLOWED = shapely.union_all([sf[k] for k in ("grass", "yard", "wood") if sf.get(k) is not None and not sf[k].is_empty])
    r = rng(cell, "yard")

    # worn paths: dorm 3 door -> benches by the pavilion, between the two slabs, dorm 2 -> service road
    _worn_path(sf, hs, [(5078, -2099), (5095, -2086), (5115, -2066), (5132, -2046), (5142, -2032)])
    _worn_path(sf, hs, [(5103, -2155), (5103, -2132), (5100, -2106), (5095, -2086)])
    _worn_path(sf, hs, [(5162, -2107), (5150, -2110), (5139, -2113)])
    _worn_path(sf, hs, [(5062, -2140), (5080, -2135), (5098, -2131)], 1.2)

    # clothes lines in the courtyard between the slabs
    _clothes_line(m, sf, hs, (5098, -2122), (5108, -2120), 3, r)
    _clothes_line(m, sf, hs, (5115, -2146), (5125, -2144), 2, r)

    # two low plots the residents dug up next to the third slab: wire fence on steel posts
    for ring in (((5086, -2152), (5096, -2152), (5096, -2158), (5086, -2158)),
                 ((5098, -2152), (5106, -2152), (5106, -2157), (5098, -2157))):
        if not all(_free(hs, x, y, .2) for x, y in ring):
            continue
        for i in range(len(ring)):
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            n = max(1, round(L / 2.0))
            pts = []
            for k in range(n + 1):
                x = p[0] + (q[0] - p[0]) * k / n
                y = p[1] + (q[1] - p[1]) * k / n
                zg = ground(x, y)
                m.tube("metal_dark", [(x, y, zg), (x, y, zg + 1.0)], .025, 4, color="#4e5254")
                pts.append((x, y, zg))
            for zz in (.35, .65, .95):
                m.tube("metal_dark", [(x, y, z + zz) for x, y, z in pts], .005, 4, color="#6e7274")


def place(cell):
    sf, hs = _near(cell)
    r = rng(cell, "place")

    def put(name, x, y, rot=None, scale=1.0, dz=0.0):
        if not _free(hs, x, y):
            q = _push(hs, x, y)
            if not q:
                return
            x, y = q
        yield name, x, y, _z(sf, x, y) + dz, (r.uniform(0, 360) if rot is None else rot), scale

    # benches where the courtyard sits, under the trees
    for x, y, rot in ((5103, -2128, 0), (5110, -2090, 90), (5086, -2140, 180), (5140, -2050, 270), (5120, -2100, 45)):
        yield from put("furniture/bench_iron", x, y, rot)

    # bikes at every entrance of the two slabs and by the pavilion
    for x, y in ((5070, -2118), (5074, -2117), (5096, -2127), (5136, -2140), (5140, -2139), (5150, -2126), (5130, -2030), (5150, -2040)):
        yield from put("furniture/bike_rack", x, y)

    # bins and a table by the pavilion plaza
    for x, y in ((5145, -2045), (5125, -2035)):
        yield from put("furniture/bin_steel", x, y)
    yield from put("furniture/picnic_table", 5158, -2043, 20)
