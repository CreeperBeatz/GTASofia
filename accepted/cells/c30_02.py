"""c30_02 — the old "Гара Пионер" station row at the forest edge: the station
building gets its enamel name board on the street wall (white plate, black stroke
letters), a worn paved walk from the forest gate to the station, benches and a bin
at the path head, bollards where the parking meets the pavement."""
import math
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, Wall

GRASS = .06
WALK = [(4361, -1197), (4335, -1194), (4310, -1192)]

GLYPH = {  # stroke letters, unit box, y up
    "Г": [(0, 0, 0, 1), (0, 1, .6, 1)],
    "А": [(0, 0, .3, .98), (.3, .98, .6, 0), (.12, .36, .48, .36)],
    "Р": [(0, 0, 0, 1), (0, 1, .5, 1), (.5, 1, .62, .86), (.62, .86, .62, .64), (.62, .64, .5, .5), (0, .5, .5, .5)],
    "П": [(0, 0, 0, 1), (0, 1, .6, 1), (.6, 1, .6, 0)],
    "И": [(0, 0, 0, 1), (0, 0, .6, 1), (.6, 1, .6, 0)],
    "О": [(0, .06, 0, .94), (0, .94, .6, .94), (.6, .94, .6, .06), (.6, .06, 0, .06)],
    "Н": [(0, 0, 0, 1), (0, .45, .6, .45), (.6, 0, .6, 1)],
    "Е": [(0, 0, 0, 1), (0, 1, .55, 1), (0, .5, .45, .5), (0, 0, .55, 0)],
}


def _seg(m, w, x0, y0, x1, y1, t, n0, n1, color):
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    px, py = -dy / L * t / 2, dx / L * t / 2
    A, B, C, Dd = (x0 + px, y0 + py), (x1 + px, y1 + py), (x1 - px, y1 - py), (x0 - px, y0 - py)
    import numpy as np
    P = [w.at(a[0], a[1], n0) for a in (A, B, C, Dd)] + [w.at(a[0], a[1], n1) for a in (A, B, C, Dd)]
    c = np.mean(np.asarray(P), axis=0)
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        q = [P[i] for i in f]
        n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
        if np.dot(n, np.subtract(np.mean(q, axis=0), c)) < 0:
            q = q[::-1]
        m.quad("plastic", q[0], q[1], q[2], q[3], color)


def _text(m, w, u, v, h, s, color, n0, n1):
    t = .17 * h
    x = 0.0
    for ch in s:
        if ch == " ":
            x += .45 * h
            continue
        for (a, b, c, d) in GLYPH.get(ch, GLYPH["О"]):
            _seg(m, w, u + x + a * h, v + b * h, u + x + c * h, v + d * h, t, n0, n1, color)
        x += .74 * h
    return x


def _z(sf, x, y):
    for k, dz in (("pavement", .13), ("path_paved", .13), ("grass", GRASS), ("yard", GRASS), ("wood", GRASS)):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return ground(x, y) + dz
    return ground(x, y) + .02


def build(cell, m, lod):
    sf = surfaces(cell)
    r = rng(cell, "c30_02")
    # ---- worn paved walk from the forest gate to the station row
    if lod == 0:
        m.drape("paving_slab", LineString(WALK).buffer(1.4, cap_style=2, join_style=2), .10, 2.0)
    # ---- "ГАРА ПИОНЕР" enamel board on the street wall of бл.207
    b = D.by_id["w166205114"]
    R = b["ring"]
    best, bi = -1, 0
    for i, e in enumerate(b["edges"]):
        if e.get("road") and e.get("len", 0) > best and e.get("party", 0) <= .5:
            best, bi = e["len"], i
    if bi is not None and best > 3:
        w = Wall(R[bi], R[(bi + 1) % len(R)], b.z0, b.z1)
        L = w.L
        h = .34
        tw = (11 * .74 + .45) * h
        wd = tw + .5
        if L > wd + .6:
            u0 = (L - wd) / 2
            v0 = (b.zg - b.z0) + 2.3
            m.block("plastic", w, u0, v0, wd, .62, .02, .05, "#ddd8c8")
            m.block("plastic", w, u0 - .03, v0 - .03, wd + .06, .68, .005, .02, "#8f8b83")
            _text(m, w, u0 + (wd - tw) / 2, v0 + (.62 - h) / 2, h, "ГАРА ПИОНЕР", "#232528", .06, .05)


def place(cell):
    sf = surfaces(cell)
    Z = lambda x, y: _z(sf, x, y)
    from ks import roads as R
    for name, (x, y), rot in (("bench", (4362, -1199), 0), ("bench", (4333, -1198), 0),
                              ("bin_steel", (4360, -1194), 0), ("bollard", (4302, -1192), 0),
                              ("bollard", (4306, -1194), 0), ("bollard", (4310, -1196), 0)):
        q = R.push_out(x, y, gap=.8)
        if q:
            yield "furniture/" + name, q[0], q[1], Z(*q), rot, 1.0