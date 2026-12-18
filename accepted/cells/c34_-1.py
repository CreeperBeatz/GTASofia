"""c34_-1: ж.к. Дианабад - the 1970s core of the quarter: eight-floor panel blocks, five-floor
brick co-ops and the slip-form tower of бл. 56. The courtyards here are lived-in: mapped
playgrounds have no equipment, nobody mapped a bench. This file adds the wear of thirty years:
desire-line paths, sand under the swings, playground sets, benches under the trees, clothes
lines between the brick blocks and two small fenced plots. Sizes in metres, heights from ground.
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
    for k in ("pavement", "path_paved", "cycleway", "steps", "playground", "wood", "grass", "yard", "parking", "carriageway"):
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


_M = None
_ALLOWED = None


def _worn(pts, w=1.6):
    """Desire line, clipped to the walkable ground so it never lies on asphalt."""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1).intersection(_ALLOWED)
    if g.is_empty or g.area < 1.0:
        return
    _M.drape("soil", g, .09, 2.0, color="#a99c8a")


def _clothes_line(hs, p, q, n, r):
    h = 2.3
    for x, y in (p, q):
        if not _free(hs, x, y, .2):
            return
        zg = ground(x, y)
        m = _M
        m.tube("metal_dark", [(x, y, zg), (x, y, zg + h)], .035, 5, color="#4e5254")
    zp, zq = ground(*p) + h, ground(*q) + h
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
        for off, sgn in ((.012, 1), (-.012, -1)):
            a = (x + ux * w / 2 + nx * off, y + uy * w / 2 + ny * off, z)
            b = (x - ux * w / 2 + nx * off, y - uy * w / 2 + ny * off, z)
            c, d = (b[0], b[1], z - hg), (a[0], a[1], z - hg)
            if sgn > 0:
                m.quad("fabric", a, b, c, d, color=col)
            else:
                m.quad("fabric", d, c, b, a, color=col)


def _fenced_plot(ring, r):
    """A resident's plot: steel posts, three strands of wire, a gate gap left open."""
    m = _M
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
    m.drape("soil", shapely.geometry.Polygon(ring), .14, 1.5)   # +14 cm: a dug bed carries its own lip; thinner drapes sink into the ground mesh


def build(cell, m, lod):
    global _M
    if lod >= 1:            # near detail only; lod 1 keeps the budget for the buildings
        return
    _M = m
    sf, hs = _near(cell)
    global _ALLOWED
    _ALLOWED = shapely.union_all([sf[k] for k in ("grass", "yard", "wood") if sf.get(k) is not None and not sf[k].is_empty])
    r = rng(cell, "yard")

    # desire lines: every block door to the pavement it actually meets
    _worn([(5079, -1662), (5079, -1672), (5082, -1682)])
    _worn([(5058, -1624), (5058, -1634), (5062, -1644)])
    _worn([(5037, -1682), (5040, -1692), (5046, -1700)])
    _worn([(5173, -1658), (5160, -1662), (5146, -1666), (5132, -1670)])
    _worn([(5175, -1672), (5175, -1680)], 1.2)
    _worn([(5119, -1755), (5119, -1763)], 1.2)

    # sand under the three playgrounds (the mapped points carry no equipment of their own)
    for x, y in ((5175.1, -1675.3), (5023.9, -1640.1), (5118.8, -1758.6)):
        if _free(hs, x, y, .5):
            m.drape("sand", Point(x, y).buffer(5.0, resolution=12), .14, 1.5)

    # clothes lines between the brick co-ops
    _clothes_line(hs, (5058, -1668), (5066, -1666), 3, r)
    _clothes_line(hs, (5046, -1630), (5054, -1628), 2, r)

    # two fenced plots behind the brick blocks
    for ring in (((5042, -1686), (5052, -1686), (5052, -1692), (5042, -1692)),
                 ((5062, -1616), (5070, -1616), (5070, -1621), (5062, -1621))):
        if all(_free(hs, x, y, .2) for x, y in ring):
            _fenced_plot(ring, r)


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

    # playground sets on the three mapped playground points
    for (px, py), items, sc in (((5175.1, -1675.3), ("swing", "slide", "seesaw"), 1.0),
                                ((5023.9, -1640.1), ("swing", "slide"), .82),
                                ((5118.8, -1758.6), ("climbing_frame", "spring_rider"), .82)):
        a = r.uniform(0, 360)
        for i, nm in enumerate(items):
            t = a + i * 2.1
            yield from put("furniture/" + nm, px + math.cos(math.radians(t)) * 2.2,
                           py + math.sin(math.radians(t)) * 2.2, math.degrees(t) + 180, sc, .06)
        yield from put("furniture/picnic_table", px + 4.0, py + 2.0, a, 1.0, .06)

    # benches under the trees along the paths - none of them was ever mapped
    for x, y, rot in ((5034, -1690, 0), (5054, -1694, 90), (5104, -1676, 180), (5128, -1663, 270),
                      (5142, -1669, 45), (5021, -1681, 135), (5077, -1692, 0), (5116, -1782, 90),
                      (5049, -1712, 180), (5126, -1654, 270)):
        yield from put("furniture/bench_iron", x, y, rot)

    # bikes at the entrances of the panel blocks and the brick co-ops
    for x, y in ((5060, -1712), (5110, -1722), (5050, -1660), (5165, -1652), (5085, -1730), (5140, -1646)):
        yield from put("furniture/bike_rack", x, y)

    # bins by the playgrounds and the entrances
    for x, y in ((5170, -1670), (5029, -1644), (5114, -1755), (5085, -1716)):
        yield from put("furniture/bin_steel", x, y)
