"""Courtyard life at the Манастирски ливади / school corner (c07_01).

The 10-floor МЛ blocks and the school leave a lot of bare lawn between them: this file
lays the worn paths from the stair doors across the courtyard, hangs two clothes lines
in the sunny gap west of бл. 3, walks through the small park by ТК 69, and puts benches,
bins and a bike rack where the map data has none near the school gate and the retail
row along Синанишко езеро 9.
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
    """Two steel poles and two sagging wires with a few cloths: the yard default."""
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
                zt = za + (zb - za) * t + hh - .12 * math.sin(math.pi * t) * (1 + .4 * k)
                col = r.choice(CLOTH)
                nx, ny = -s * .06, c * .06                      # a slight twist out of the wire
                m.quad("fabric", (u[0] - c * w / 2, u[1] - s * w / 2, zt),
                       (u[0] + c * w / 2, u[1] + s * w / 2, zt),
                       (u[0] + c * w / 2 + nx, u[1] + s * w / 2 + ny, zt - hh2),
                       (u[0] - c * w / 2 + nx, u[1] - s * w / 2 + ny, zt - hh2), col)


def build(cell, m, lod):
    r = rng(cell, "yard")
    # ---- worn paths of the МЛ courtyard: stair doors, across the lawn, block to block
    _path(m, cell, [(-316, -1348), (-308, -1354), (-300, -1358)])
    _path(m, cell, [(-316, -1345), (-310, -1339)])
    _path(m, cell, [(-284, -1365), (-276, -1367), (-268, -1364)])
    # ---- toward the retail row along Синанишко езеро 9
    _path(m, cell, [(-366, -1378), (-356, -1382), (-346, -1386)])
    # ---- footpath through the small park by ТК 69
    _path(m, cell, [(-300, -1208), (-306, -1203), (-312, -1199)])
    if lod == 0:
        # ---- clothes lines in the open ground between the МЛ blocks
        _clothesline(m, cell, -322, -1336, 25, 6.0, r=r)
        _clothesline(m, cell, -318, -1356, 10, 7.0, r=r)


def place(cell):
    """Benches, bins and a bike rack where the map data has none."""
    spots = [
        ("furniture/bench", -398, -1332, 130),        # school gate, facing Казбек
        ("furniture/bench", -396, -1327, 45),
        ("furniture/bin_steel", -398, -1329, 0),
        ("furniture/bike_rack", -395, -1331, 130),
        ("furniture/bench", -300, -1210, 200),        # small park by ТК 69
        ("furniture/bench_iron", -310, -1200, 20),
        ("furniture/bin_steel", -330, -1390, 0),      # retail row by Син. езеро 9
        ("furniture/bike_rack", -312, -1390, 90),
        ("furniture/container_green", -312, -1341, 30),   # МЛ courtyard waste room
        ("furniture/container", -238, -1290, 120),    # by the parking of ТК 69
    ]
    for name, x, y, rot in spots:
        q = _push(cell, x, y)
        if q:
            yield name, q[0], q[1], _z(cell, *q), rot, 1.0