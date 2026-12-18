"""c31_01 — Басейн Дианабад sports quarter: the pool terrace gets its yard fence
(posts + mesh panels + top rail, Sofia school-yard style) with an open gate on the
south side, a blue enamel name board "БАСЕЙН ДИАНАБАД" at the gate, a worn walk
from the gate to the water, benches and a drinking fountain by the pools, bins,
bike racks at the sports centres, and the info board at the west gate."""
import math
from shapely.geometry import Point
from ks import D, ground, rng, surfaces

GRASS = .06

FENCE = [  # closed loop around pools + grandstand, gap on the south side 4538..4541
    [(4496, -1382), (4592, -1382)],
    [(4592, -1382), (4592, -1348)],
    [(4592, -1348), (4541, -1348)],
    [(4538, -1348), (4496, -1348)],
    [(4496, -1348), (4496, -1382)],
]
WALK = [(4540, -1346), (4540, -1358), (4535, -1370)]

GLYPH = {  # stroke letters, unit box, y up (copied pattern from the landmarks)
    "Г": [(0, 0, 0, 1), (0, 1, .6, 1)],
    "А": [(0, 0, .3, .98), (.3, .98, .6, 0), (.12, .36, .48, .36)],
    "Б": [(0, 0, 0, 1), (0, 1, .55, 1), (0, 0, .55, 0), (.55, 0, .55, .5), (.55, .5, 0, .5)],
    "С": [(0, 1, .6, 1), (0, 1, 0, 0), (0, 0, .6, 0)],
    "Е": [(0, 0, 0, 1), (0, 1, .55, 1), (0, .5, .45, .5), (0, 0, .55, 0)],
    "Й": [(0, 0, 0, 1), (0, 0, .6, 1), (.6, 1, .6, 0), (.15, 1.02, .3, 1.16), (.3, 1.16, .45, 1.02)],
    "Н": [(0, 0, 0, 1), (0, .45, .6, .45), (.6, 0, .6, 1)],
    "Д": [(.06, 0, .12, .9), (.12, .9, .48, .9), (.48, .9, .54, 0)],
    "И": [(0, 0, 0, 1), (0, 0, .6, 1), (.6, 1, .6, 0)],
    "О": [(0, .06, 0, .94), (0, .94, .6, .94), (.6, .94, .6, .06), (.6, .06, 0, .06)],
}


def _wl(m, o, r, u, x0, y0, x1, y1, t, color):
    """One flat letter stroke on a vertical plane: o origin, r right, u up."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    px, py = -dy / L * t / 2, dx / L * t / 2
    def P(x, y):
        return (o[0] + x * r[0] + y * u[0], o[1] + x * r[1] + y * u[1], o[2] + x * r[2] + y * u[2])
    a, b, c, d = P(x0 + px, y0 + py), P(x1 + px, y1 + py), P(x1 - px, y1 - py), P(x0 - px, y0 - py)
    m.quad("plastic", a, b, c, d, color)


def _wtext(m, o, r, u, h, s, color):
    x = 0.0
    for ch in s:
        if ch == " ":
            x += .45 * h
            continue
        t = .17 * h
        for (a, b, c, d) in GLYPH.get(ch, GLYPH["О"]):
            _wl(m, o, r, u, x + a * h, b * h, x + c * h, d * h, t, color)
        x += .74 * h


def _z(sf, x, y):
    g = sf.get("grass")
    dz = GRASS if g is not None and g.contains(Point(x, y)) else .02
    return ground(x, y) + dz


def _box(m, mat, x, y, z, dx, dy, dz, ang, color):
    m.box(mat, (x, y, z), (dx, dy, dz), ang, color)


def build(cell, m, lod):
    sf = surfaces(cell)
    r = rng(cell, "c31_01")
    # ---- yard fence around the pool terrace. The terrace slopes (up to .4 m in
    # 4 m), so every post / panel / rail segment sits on its own ground height.
    for run in FENCE:
        (x0, y0), (x1, y1) = run
        L = math.hypot(x1 - x0, y1 - y0)
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        if lod > 0:  # distance: just the top rail line, one box per run
            g0, g1 = ground(x0, y0), ground(x1, y1)
            _box(m, "metal_dark", (x0 + x1) / 2, (y0 + y1) / 2, (g0 + g1) / 2 + 1.5, L, .05, .06, ang, "#6f7376")
            continue
        n = max(1, int(L / 2.2))
        pts = []
        for i in range(n + 1):
            t = i / n
            x = x0 + (x1 - x0) * t; y = y0 + (y1 - y0) * t
            pts.append((x, y, ground(x, y)))
        for i, (x, y, g) in enumerate(pts):
            _box(m, "metal_dark", x, y, g + .78, .07, .07, 1.56, 0, "#6f7376")
        for i in range(n):
            (xa, ya, ga), (xb, yb, gb) = pts[i], pts[i + 1]
            ang = math.degrees(math.atan2(yb - ya, xb - xa))
            segL = math.hypot(xb - xa, yb - ya)
            _box(m, "concrete", (xa + xb) / 2, (ya + yb) / 2, (ga + gb) / 2 + .06, segL, .18, .14, ang, "#a5a199")
            a = (xa, ya, ga + .14); b = (xb, yb, gb + .14)
            c = (xb, yb, gb + 1.46); d = (xa, ya, ga + 1.46)
            m.quad("metal_dark", a, b, c, d, color="#7d8286")
            m.quad("metal_dark", d, c, b, a, color="#7d8286")
            _box(m, "metal_dark", (xa + xb) / 2, (ya + yb) / 2, (ga + gb) / 2 + 1.52, segL, .05, .06, ang, "#6f7376")
    # ---- gate posts + two open leaves at the south gap
    for x in (4538, 4541):
        gz = ground(x, -1348)
        _box(m, "metal_dark", x, -1348, gz + .8, .09, .09, 1.6, 0, "#565a5c")
    if lod == 0:
        for (gx, ga) in ((4538, -35), (4541, 35)):
            gz = ground(gx, -1348)
            La = 1.4
            cx = gx + math.cos(math.radians(ga)) * La / 2 * (1 if gx == 4538 else -1)
            cy = -1348 + math.sin(math.radians(abs(ga))) * .3
            _box(m, "metal", cx, cy, gz + .8, La, .05, 1.1, ga if gx == 4538 else 180 - ga, "#77797b")
    # ---- worn walk gate -> water
    if lod == 0:
        from shapely.geometry import LineString
        m.drape("paving_slab", LineString(WALK).buffer(1.2, cap_style=2, join_style=2), .10, 2.0)
    # ---- name board at the gate, facing the road (west)
    sx, sy = 4539.2, -1346.0
    gz0 = ground(sx, sy)
    for dy in (1.3, -1.3):
        gp = ground(sx, sy + dy)
        _box(m, "metal_dark", sx, sy + dy, (gp + gz0 + 2.0) / 2 + .3, .08, .08, gz0 + 2.0 - gp + .6, 0, "#565a5c")
    _box(m, "plastic", sx, sy, gz0 + 2.15, .08, 3.3, .8, 0, "#2e5f8a")
    h = .30
    tw = (14 * .74 + .45) * h
    o = (sx - .05, sy + tw / 2, gz0 + 2.15 - .32)
    _wtext(m, o, (0, -1, 0), (0, 0, 1), h, "БАСЕЙН ДИАНАБАД", "#e8e6da")
    o = (sx + .05, sy - tw / 2, gz0 + 2.15 - .32)
    _wtext(m, o, (0, 1, 0), (0, 0, 1), h, "БАСЕЙН ДИАНАБАД", "#e8e6da")


def place(cell):
    sf = surfaces(cell)
    Z = lambda x, y: _z(sf, x, y)
    yield "furniture/bench", 4502, -1360, Z(4502, -1360), 0, 1.0
    yield "furniture/bench", 4530, -1362, Z(4530, -1362), 0, 1.0
    yield "furniture/bench", 4560, -1355, Z(4560, -1355), 90, 1.0
    yield "furniture/bench", 4575, -1352, Z(4575, -1352), 90, 1.0
    yield "furniture/bin_steel", 4539, -1351, Z(4539, -1351), 0, 1.0
    yield "furniture/bin_steel", 4521, -1341, Z(4521, -1341), 0, 1.0
    yield "furniture/drinking_fountain", 4534, -1358, Z(4534, -1358), 0, 1.0
    yield "furniture/bike_rack", 4478, -1330, Z(4478, -1330), 0, 1.0
    yield "furniture/bike_rack", 4470, -1270, Z(4470, -1270), 0, 1.0
    from ks import roads as R
    q = R.push_out(4484, -1307, gap=.8)
    if q:
        yield "furniture/info_board", q[0], q[1], Z(*q), 90, 1.0