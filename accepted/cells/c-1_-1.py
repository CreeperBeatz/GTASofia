"""Cell c-1_-1: Gardova glava east - the bul. Aleksandar Pushkin cuts the cell in two.

East of the boulevard: the 1970s-80s blocks of zh.k. Bukston (9/6/5 floors, brick and panel)
with a mapped playground that has no surface polygon, so nothing is built there by default.
West: the Pushkin-street brick shops, then the old low quarter - garages, sheds, a bakery,
a flooring shop and the mapped (but unrendered) water tower by Budilnik.
What the generic modules leave empty here: the playground pad and its worn entrance, the
courtyard paths and benches under the courtyard trees, the gravel alley along the garage
rows, clothes lines in the old-quarter yards, and the water tower itself.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString, box
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# --- playground (point -1864.53,-1636.23; the areas module finds no polygon here)
PG_X0, PG_X1, PG_Y0, PG_Y1 = -1870.0, -1859.0, -1640.2, -1632.2   # 11 x 8 m sand pad
SAND_DZ = .10
# --- water tower (point -1968.13,-1741.22, tagged man_made=tower, nothing renders it)
WT_X, WT_Y = -1968.13, -1741.22
WT_LEG_H, WT_FOOT, WT_TOP = 6.8, 1.25, .9                          # leg height, half-spread foot, half-spread top
TANK = [(0.10, 6.8), (1.75, 7.55), (1.75, 9.7), (1.50, 10.1), (0.80, 10.4), (0.10, 10.5)]
TANK_COL = "#7c8583"          # faded grey-green steel, not bright zinc
LEG_COL = "#6a716f"
PATH_DZ = .08                                                       # worn paths above the yard patches (max .06)
POLE_H = 2.3

def _strip(a, b, w):
    """Rectangle polygon from a to b, w metres wide."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < 1e-6: return None
    n = np.array([-d[1], d[0]]) / L * w / 2
    return Polygon([a - n, b - n, b + n, a + n])

def _clothesline(m, c, ang, cb):
    """Two wooden poles with two wire lines, in a yard; c = midpoint, ang = along-wire heading."""
    t = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
    nrm = np.array([-t[1], t[0]])
    A, B = c - t * 2.4, c + t * 2.4
    if not cb.contains(Point(A).buffer(.3)) or not cb.contains(Point(B).buffer(.3)): return
    for p in (A, B):
        zb = ground(p[0], p[1]); top = zb + POLE_H; a = .05
        for (u0, v0), (u1, v1) in (((-a, -a), (a, -a)), ((a, -a), (a, a)), ((a, a), (-a, a)), ((-a, a), (-a, -a))):
            m.quad("wood", (p[0] + u0, p[1] + v0, zb), (p[0] + u1, p[1] + v1, zb),
                   (p[0] + u1, p[1] + v1, top), (p[0] + u0, p[1] + v0, top), color="#8a6a42")
    for h in (2.18, 1.72):
        za, zb2 = ground(A[0], A[1]) + h, ground(B[0], B[1]) + h
        nn = np.array([nrm[1], -nrm[0]]) * .012
        m.quad("metal_dark", (A[0] - nn[0], A[1] - nn[1], za), (B[0] - nn[0], B[1] - nn[1], zb2),
               (B[0] + nn[0], B[1] + nn[1], zb2 + .03), (A[0] + nn[0], A[1] + nn[1], za + .03), color="#43464a")
        m.quad("metal_dark", (B[0] - nn[0], B[1] - nn[1], zb2), (A[0] - nn[0], A[1] - nn[1], za),
               (A[0] + nn[0], A[1] + nn[1], za + .03), (B[0] + nn[0], B[1] + nn[1], zb2 + .03), color="#43464a")

def build(cell, m, lod):
    cb = cell_box(cell)
    inner = cb.buffer(-2)
    step = 2 if lod == 0 else 6
    own = {b.id: Polygon(b.ring).buffer(.4) for b in D.in_cell("buildings", cell)}
    others = list(own.values())
    for o in others: shapely.prepare(o)

    def clear(g, keep=None):
        """True where the strip touches no building and no traffic lane."""
        if g.is_empty or not cb.contains(g): return False
        if any(o is not keep and o.intersects(g) for o in others): return False
        c = g.representative_point()
        return not R.in_lane(c.x, c.y, .8)

    # ---- playground: sand pad with a worn soil halo (photo 064: fenced sand plots between blocks)
    pad = box(PG_X0, PG_Y0, PG_X1, PG_Y1).buffer(1.2)
    m.drape("soil", pad.buffer(1.1).difference(pad), .07, step, "#a89a80")
    m.drape("sand", pad, SAND_DZ, step)
    if lod == 0:
        m.drape("soil", _strip((-1871.5, -1636.2), (-1868.5, -1636.2), 1.6), PATH_DZ, 2, "#a89a80")   # entrance from the pavement

    # ---- Bukston courtyard: worn paths linking the trees and the Купените pavement
    for a, b, w in [((-1841.4, -1676.0), (-1841.7, -1660.5), 1.2),
                    ((-1841.7, -1660.5), (-1834.5, -1671.8), 1.1),
                    ((-1845.5, -1652.0), (-1841.7, -1660.5), 1.0)]:
        g = _strip(a, b, w)
        if g is not None and clear(g): m.drape("gravel", g, PATH_DZ, step, "#c9c3b6")

    # ---- old quarter: worn paths through the gaps between the low buildings
    for a, b, w in [((-1984.0, -1696.5), (-1958.0, -1698.5), 1.5),   # the gap behind w313024887, road to the shed
                    ((-1990.5, -1670.0), (-1979.0, -1670.5), 1.6),   # in front of the garage row w516824955
                    ((-1989.0, -1662.0), (-1981.0, -1657.0), 1.4)]:  # bend up to w313024972
        g = _strip(a, b, w)
        if g is not None and clear(g): m.drape("gravel", g, .06, step, "#c9c3b6")

    # ---- clothes lines in the old-quarter yards
    if lod == 0:
        for c, ang in [((-1973.5, -1697.0), 10), ((-1963.0, -1717.0), 80), ((-1986.0, -1746.0), -15)]:
            if not any(o.distance(Point(c)) < 1.6 for o in others) and not R.in_lane(c[0], c[1], 1.2) \
               and inner.contains(Point(c).buffer(3.4)):
                _clothesline(m, np.asarray(c, float), ang, inner)

    # ---- water tower on the mapped point (modest: 4 legs + tank, ~10.5 m)
    zb = ground(WT_X, WT_Y)
    if lod >= 2:
        m.prism("metal", [(WT_X + 1.7 * math.cos(a), WT_Y + 1.7 * math.sin(a)) for a in
                          [2 * math.pi * k / 8 for k in range(8)]], zb + 6.8, zb + 9.7, color=TANK_COL)
    else:
        sides = 8 if lod == 0 else 5
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            m.tube("metal", [(WT_X + sx * WT_FOOT, WT_Y + sy * WT_FOOT, zb),
                             (WT_X + sx * WT_TOP, WT_Y + sy * WT_TOP, zb + WT_LEG_H)], .09, sides, LEG_COL)
        if lod == 0:                                                       # cross braces on every face
            for (p0, p1) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
                for za, zbb in ((0.3, 3.4), (3.4, 6.6)):
                    f0 = WT_FOOT + (WT_TOP - WT_FOOT) * za / WT_LEG_H
                    f1 = WT_FOOT + (WT_TOP - WT_FOOT) * zbb / WT_LEG_H
                    m.tube("metal", [(WT_X + p0[0] * f0, WT_Y + p0[1] * f0, zb + za),
                                     (WT_X + p1[0] * f1, WT_Y + p1[1] * f1, zb + zbb)], .045, 4, LEG_COL)
        m.revolve("metal", TANK, (WT_X, WT_Y, zb), sides * 2, TANK_COL)
        if lod == 0:
            m.tube("metal_dark", [(WT_X + 1.72, WT_Y, zb + 8.6), (WT_X + 2.6, WT_Y, zb + 8.35)], .05, 5, LEG_COL)  # pipe out


def place(cell):
    """Playground equipment on the sand pad, benches by the courtyard trees and the stop."""
    S = surfaces(cell)
    pav = [S[k] for k in ("pavement", "path_paved") if k in S and S[k] is not None and not S[k].is_empty]
    buildings = [Polygon(b.ring).buffer(.5) for b in D.in_cell("buildings", cell)]
    for o in buildings: shapely.prepare(o)

    def z_at(x, y):
        z = ground(x, y)
        if any(p.contains(Point(x, y)) for p in pav): z += .13
        else: z += .06
        return z

    def ok(x, y, r=.6):
        if R.in_lane(x, y, .5): return False
        if any(o.distance(Point(x, y)) < r * .5 for o in buildings): return False
        return True

    # ---- playground (on the sand pad, SAND_DZ)
    zp = ground(-1864.5, -1636.2) + SAND_DZ
    for name, x, y, rot in (("swing", -1868.0, -1636.5, 0.0), ("slide", -1860.5, -1637.8, 180.0),
                            ("climbing_frame", -1866.0, -1638.9, 30.0), ("spring_rider", -1864.6, -1633.6, 200.0)):
        if PG_X0 < x < PG_X1 and PG_Y0 < y < PG_Y1:
            yield "furniture/" + name, x, y, zp, rot, 1.0
    yield "furniture/bin_steel", -1869.6, -1632.8, ground(-1869.6, -1632.8) + .05, 40.0, 1.0

    # ---- Bukston courtyard: benches under the two mapped trees, a bin between them
    for x, y, tx, ty in ((-1840.0, -1660.9, -1841.77, -1660.02), (-1835.4, -1671.4, -1833.88, -1672.67)):
        if ok(x, y):
            yield "furniture/bench_iron", x, y, z_at(x, y), math.degrees(math.atan2(ty - y, tx - x)), 1.0
    if ok(-1838.6, -1661.8):
        yield "furniture/bin_steel", -1838.6, -1661.8, ground(-1838.6, -1661.8) + .05, 20.0, 1.0

    # ---- bus stop without a shelter (ref 0278): a bench facing the boulevard
    x, y = -1890.4, -1653.4
    if ok(x, y):
        yield "furniture/bench", x, y, z_at(x, y), 0.0, 1.0