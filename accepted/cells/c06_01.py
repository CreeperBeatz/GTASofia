"""Courtyard life at the Казбек / Родопски извор corner (c06_01).

What the generic modules leave empty here: the dirt yard between the Казбек 57 blocks
has no worn paths, no seats and no bins, and the shop front of Родопски извор 59Г gets
nothing in front of it. This file lays the paths people actually walk (from the stair
doors across the lawn to the street), puts benches and waste containers where the
data has none, hangs two clothes lines between the blocks, and grows the little
allotment garden at the west edge.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes (m) ---------------------------------------------------------------
PATH_W = 1.9          # worn shortcut: a bit wider than the shoes
PATH_DZ = 0.10        # above the terrain, like the dry halos in ground/areas
LINE_H = 2.3          # clothes-line poles
POLE_R = 0.035
WIRE_R = 0.014
DRY = "#c8d2c8"       # worn-grass tint (multiplies the straw texture, can only darken)
DRY2 = "#c2b8a0"      # dusty soil where the grass gave up
CLOTH = ["#9a5a50", "#4a5e78", "#c4bda9", "#667a52", "#7d6a80", "#cfc9b8", "#98a0a4"]

_SF = {}


def _site(cell):
    if cell not in _SF:
        _SF[cell] = (surfaces(cell),
                     shapely.union_all([b.poly().buffer(-.3) for b in D.in_cell("buildings", cell)]),
                     shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                        for r in R.drivable() if not r["tunnel"] and not r["bridge"]]))
    return _SF[cell]


def _free(cell, x, y, gap=.5):
    """True where a person or a pole can stand: out of the lanes, out of the buildings."""
    sf, hs, lane = _site(cell)
    p = Point(x, y)
    if lane.contains(p) or hs.contains(p):
        return False
    for k in ("building", "cut", "carriageway", "tram_bed", "water"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, p):
            return False
    return True


def _push(cell, x, y):
    """Nearest free spot within a few metres (lanes first, then buildings)."""
    if _free(cell, x, y):
        return x, y
    q = R.push_out(x, y)
    if q and _free(cell, *q):
        return q
    sf, hs, lane = _site(cell)
    p = Point(x, y)
    for d in np.arange(.8, 7.1, .8):
        for a in np.arange(0, 2 * math.pi, math.pi / 4):
            q = (x + d * math.cos(a), y + d * math.sin(a))
            if _free(cell, *q):
                return q
    return None


def _z(cell, x, y):
    """Standing height: terrain + the surface that is laid there."""
    sf = _site(cell)[0]
    p = Point(x, y)
    for k, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
                  ("path_unpaved", .02), ("playground", .06), ("pitch", .06), ("flowerbed", .06),
                  ("grass", .06), ("wood", .06)):
        g = sf.get(k)
        if g is not None and shapely.covers(g, p):
            return float(ground(x, y)) + dz
    return float(ground(x, y))


def _path(m, cell, pts, w=PATH_W, dz=PATH_DZ, color=DRY):
    """A worn strip laid on the terrain, clipped to the cell (+2 m tolerance)."""
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=2)
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    g = g.intersection(sbox(x0 - 2, y0 - 2, x1 + 2, y1 + 2))
    if not g.is_empty:
        m.drape("grass_dry", g, dz, 4, color)


def _clothesline(m, cell, x, y, ang, L=8.0, h=LINE_H, n_cloth=3, r=None):
    """Two steel poles and three sagging wires with a few cloths: the yard default."""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    a = (x - c * L / 2, y - s * L / 2)
    b = (x + c * L / 2, y + s * L / 2)
    if not (_free(cell, *a) and _free(cell, *b)):
        return                                    # a pole in a wall would float; skip the line
    za, zb = float(ground(*a)), float(ground(*b))
    for p, z in ((a, za), (b, zb)):
        m.tube("metal_dark", [(p[0], p[1], z - .1), (p[0], p[1], z + h)], POLE_R, 6, "#565a5e")
    for k, hh in enumerate((h - .15, h - .6)):
        pts = []
        for t in np.linspace(0, 1, 6):
            sag = .1 * math.sin(math.pi * t) * (1 + .4 * k)
            pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                        za + (zb - za) * t + hh - sag))
        m.tube("metal", pts, WIRE_R, 4, "#7a7e82", caps=False)
        if r and k < n_cloth:                                   # cloths on the wires
            for t in (.22, .5, .78):
                if r.random() > .7:
                    continue
                w, hh2 = .5 + .25 * r.random(), .6 + .3 * r.random()
                u = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                zt = za + (zb - za) * t + hh - .12 * math.sin(math.pi * t) * (1 + .3 * k)
                col = r.choice(CLOTH)
                nx, ny = -s * .06, c * .06                      # a slight twist out of the wire
                m.quad("fabric", (u[0] - c * w / 2, u[1] - s * w / 2, zt),
                       (u[0] + c * w / 2, u[1] + s * w / 2, zt),
                       (u[0] + c * w / 2 + nx, u[1] + s * w / 2 + ny, zt - hh2),
                       (u[0] - c * w / 2 + nx, u[1] - s * w / 2 + ny, zt - hh2), col)


def build(cell, m, lod):
    r = rng(cell, "yard")
    # ---- worn paths of the Казбек 57 courtyard: stair doors, across the lawn, to the street
    _path(m, cell, [(-474, -1321), (-486, -1330), (-502, -1338), (-522, -1342), (-546, -1340), (-566, -1333)])
    _path(m, cell, [(-496, -1307), (-490, -1318), (-486, -1330)])
    _path(m, cell, [(-474, -1321), (-460, -1331), (-447, -1339), (-436, -1345)])
    _path(m, cell, [(-546, -1340), (-556, -1332), (-560, -1322)])
    # ---- shop front of Родопски извор 59Г and the little park by the playground
    _path(m, cell, [(-552, -1229), (-558, -1226), (-566, -1222)], w=1.5, color=DRY2)
    _path(m, cell, [(-550, -1214), (-556, -1218), (-562, -1224)], w=1.4)
    if lod == 0:
        # ---- clothes lines in the sunny gap between 57А and 57Б
        _clothesline(m, cell, -516, -1326, 18, 8.0, r=r)
        _clothesline(m, cell, -530, -1331, -8, 7.0, r=r)
        # ---- allotment garden at the west edge: narrow soil rows between grass walks
        garden = sbox(-600, -1247, -583, -1228)
        for k, y0 in enumerate((-1243.5, -1240.8, -1238.1, -1235.4)):
            row = LineString([(-600, y0 + 1.2), (-583, y0 - .9)]).buffer(.62, cap_style=1)
            row = row.intersection(garden)
            if row.area > 4:
                m.drape("soil", row, .13, 4, "#7d6a50" if k % 2 else "#8a7355")
        _path(m, cell, [(-599, -1231), (-590, -1233), (-582, -1236)], w=1.1, color=DRY2)


def place(cell):
    """Benches, bins and a bike rack where the map data has none (c06_01 has no bench)."""
    spots = [
        ("furniture/bench", -500, -1336, 8),
        ("furniture/bench", -524, -1344, -12),
        ("furniture/bench_iron", -462, -1332, 160),
        ("furniture/bench", -556, -1224, 200),
        ("furniture/container_green", -508, -1331, 30),
        ("furniture/container", -452, -1337, 120),
        ("furniture/bin_steel", -553, -1231, 0),
        ("furniture/bike_rack", -560, -1227, 90),
    ]
    for name, x, y, rot in spots:
        q = _push(cell, x, y)
        if q:
            yield name, q[0], q[1], _z(cell, *q), rot, 1.0