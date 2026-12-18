"""c37_15: the village half of the district — diagonal streets, house yards, the little park with the
playground, and one bare landuse=construction plot. What the generic modules leave empty: a galvanised
fence with an open gate around the construction plot (graded soil, a site container, two soil heaps,
a pallet stack), clothes lines in the open yards, two small vegetable plots behind the houses, and
benches around the playground in the park. Everything sits on ground(x, y), nothing in a lane or in
a building."""
import math
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ construction plot (landuse=construction, inset 0.9 m)
FENCE = [(5785.3, 1434.2), (5774.3, 1437.2), (5764.3, 1439.7), (5771.5, 1466.1), (5794.8, 1459.4)]
GATE_EDGE = 2                                        # the west edge (5764.3,1439.7)-(5771.5,1466.1) keeps a gate gap
PLOT = shapely.Polygon(FENCE)
GALV = ["#a7abad", "#b2b5b6", "#9ba1a4", "#aeb1ad"]  # sun-faded galvanised sheet

def _fence(m, lod):
    step = 2.6 if lod == 0 else 3.4
    for i in range(len(FENCE)):
        x0, y0 = FENCE[i]; x1, y1 = FENCE[(i + 1) % len(FENCE)]
        L = math.hypot(x1 - x0, y1 - y0); ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        z0, z1 = ground(x0, y0), ground(x1, y1)
        n = max(1, int(L / step))
        r = rng("fence", i)
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            if i == GATE_EDGE and 0.38 < (t0 + t1) / 2 < 0.62: continue     # gate gap
            za, zb = z0 + (z1 - z0) * t0, z0 + (z1 - z0) * t1
            mx, my = x0 + (x1 - x0) * (t0 + t1) / 2, y0 + (y1 - y0) * (t0 + t1) / 2
            h = max(za, zb) - min(za, zb) + 2.5
            m.box("metal", (mx, my, min(za, zb) + h / 2 - 0.15), (L / n + 0.04, 0.05, h), ang, r.choice(GALV))
            if lod == 0:                                                     # press rib on the sheet
                m.box("metal", (mx, my, min(za, zb) + h / 2 - 0.15), (L / n + 0.04, 0.09, 0.06), ang, "#8f9497")
        for k in range(n + 1):                                               # posts
            t = k / n
            if i == GATE_EDGE and 0.36 < t < 0.64: continue
            px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            pz = z0 + (z1 - z0) * t
            m.box("metal_dark", (px, py, pz + 1.1), (0.08, 0.08, 2.6), ang, "#6d7275")
    # gate posts, a touch taller
    (gx0, gy0), (gx1, gy1) = FENCE[GATE_EDGE], FENCE[(GATE_EDGE + 1) % len(FENCE)]
    for t in (0.375, 0.625):
        px, py = gx0 + (gx1 - gx0) * t, gy0 + (gy1 - gy0) * t
        m.box("metal_dark", (px, py, ground(px, py) + 1.2), (0.1, 0.1, 2.8), 0, "#5d6265")

def _plot(m, lod):
    z = ground(5780, 1450)
    m.drape("soil", PLOT.buffer(-0.1), 0.04, 3 if lod == 0 else 6, color="#b0a189")   # graded bare soil
    if lod: return
    r = rng("plot", "stuff")
    # site container, aligned with the north-east fence edge
    ang = math.degrees(math.atan2(1459.4 - 1466.1, 5794.8 - 5771.5))
    cx, cy = 5786.5, 1452.5; cz = ground(cx, cy)
    m.box("metal", (cx, cy, cz + 1.28), (6.0, 2.35, 2.56), ang, "#c9ced0")            # faded white-blue cabin
    m.box("metal_dark", (cx, cy, cz + 2.62), (6.1, 2.45, 0.1), ang, "#7d8285")        # roof lip
    m.box("metal_dark", (cx + 2.2 * math.cos(math.radians(ang)), cy + 2.2 * math.sin(math.radians(ang)), cz + 1.05),
          (0.9, 0.06, 2.0), ang, "#565b5e")                                           # door
    # two soil heaps
    for (hx, hy, hr, hh) in ((5769.5, 1455.5, 1.8, 1.0), (5775.5, 1446.5, 1.3, 0.75)):
        hz = ground(hx, hy)
        m.revolve("soil", [(0, 0), (hr, 0), (hr * 0.72, hh * 0.55), (hr * 0.35, hh * 0.88), (0, hh)],
                  (hx, hy, hz - 0.05), 10 if lod == 0 else 7, "#a3906f")
    # pallet stack + brick pallet near the gate
    for (px, py, wd, ht, col) in ((5766.8, 1443.0, 1.2, 0.5, "#b9a888"), (5767.6, 1444.4, 1.2, 0.85, "#a89272")):
        pz = ground(px, py)
        m.box("wood" if col == "#b9a888" else "soil", (px, py, pz + ht / 2 - 0.05), (wd, wd * 0.8, ht), 20, col)

# ------------------------------------------------------------------ clothes lines in the open yards
LINES = [(5712, 1404, 30), (5657, 1550, 35), (5642, 1561, 135)]
CLOTH = ["#e9e7e1", "#b9c6d2", "#c99a8e", "#e0d8c2", "#9db3c9", "#d8d3c4", "#aebfae"]

def _clothes_line(m, x, y, ang, r):
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    z = ground(x, y); L, H = 7.0, 2.3
    for s in (-1, 1):
        m.box("metal", (x + ca * L / 2 * s, y + sa * L / 2 * s, z + H / 2), (.07, .07, H), ang, "#8f9294")
    n = 6; top = []
    for i in range(n + 1):
        t = i / n
        top.append((x + ca * L * (t - .5), y + sa * L * (t - .5), z + H - .22 * math.sin(math.pi * t)))
    m.tube("metal_dark", top, .012, 4, "#5a5c5e")
    for _ in range(r.randint(4, 6)):
        t = r.uniform(.08, .92); wd, ht = r.uniform(.7, 1.35), r.uniform(.65, 1.15)
        px, py = x + ca * L * (t - .5), y + sa * L * (t - .5)
        pz = z + H - .22 * math.sin(math.pi * t) - .04
        ax, ay, bx2, by2 = px - ca * wd / 2, py - sa * wd / 2, px + ca * wd / 2, py + sa * wd / 2
        m.quad("fabric", (ax, ay, pz), (bx2, by2, pz), (bx2, by2, pz - ht), (ax, ay, pz - ht), color=r.choice(CLOTH))

# ------------------------------------------------------------------ vegetable plots behind the houses
PLOTS = [(5729, 1448, 75), (5718, 1418, 60)]        # x, y, angle of the rows

def _veg_plot(m, x, y, ang):
    r = rng(x, y, "veg")
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    z = ground(x, y)
    for k in range(-2, 3):                          # five soil ridges
        ox, oy = x - sa * k * 1.0, y + ca * k * 1.0
        m.box("soil", (ox, oy, ground(ox, oy) + 0.05), (5.2, 0.42, 0.22), ang,
              "#c9b489" if r.random() < .5 else "#d4c096")
        if r.random() < .7:                         # a few seedling tufts
            for j in range(4):
                t = (j - 1.5) * 1.3
                m.box("fabric", (ox + ca * t, oy + sa * t, ground(ox, oy) + 0.22), (.34, .22, .1), ang, "#7d9c5a")
    for s in (-1, 1):                               # corner stakes
        px, py = x + ca * 2.7 * s, y + sa * 2.7 * s
        m.box("wood", (px, py, ground(px, py) + 0.55), (.07, .07, 1.1), 0, "#8d7a5c")

# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod > 1: return
    _fence(m, lod)
    _plot(m, lod)
    if lod: return
    for x, y, a in LINES:
        _clothes_line(m, x, y, a, rng(x, y, "line"))
    for x, y, a in PLOTS:
        _veg_plot(m, x, y, a)

# ------------------------------------------------------------------ place: benches around the playground in the park
BENCHES = [                                          # x, y, rot (faces the playground)
    (5779.1, 1543.8, 180), (5779.8, 1549.3, -150), (5782.3, 1564.9, -120),
    (5770.1, 1574.0, -90), (5764.2, 1554.0, -60), (5762.2, 1548.3, -30),
    (5761.1, 1543.8, 0),
]

def place(cell):
    for bx, by, ang in BENCHES:
        if R.in_lane(bx, by, .45): continue
        r = rng(bx, by, "seat")
        yield ("furniture/bench_iron" if r.random() < .5 else "furniture/bench", bx, by, ground(bx, by) + .06, ang + r.uniform(-6, 6), 1.0)