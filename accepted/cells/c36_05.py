"""c36_05 — Geo Milev South, the west end: school yards, the big neighbourhood garden
with its old houses' back-yards, playground points.

Lod 0 only: worn gravel paths (the ones people actually cut across the grass), a
flagpole by the school steps, two basketball hoops on the school ground, sandbox,
clotheslines in the garden yards. Benches / swing / slide come in through place().
"""
import math
from shapely.geometry import LineString, box as sbox
from ks import D, ground, rng, cell_box

# ---------------------------------------------------------------- constants
PATH_DZ = .15            # above the grass (.06) and its worn-patch overlays (.115); still flat
PATH_W = 2.2             # main worn paths
GARDEN_W = 1.8           # narrower garden path
CLOTH = ["#b7b1a2", "#93a0aa", "#a8927d", "#7f8a94", "#c0b9a6", "#8d7f8f"]
WOOD_C = "#8a6a42"       # weathered brown
METAL_D = "#43484d"

# ---------------------------------------------------------------- helpers (cell files stand alone)
def _g(x, y):
    return float(ground(x, y))

def _path(m, pts, w=PATH_W, dz=PATH_DZ):
    m.drape("gravel", LineString(pts).buffer(w / 2, cap_style=1, join_style=1), dz, 2.5)

def _clothesline(m, a, b, r):
    """two wooden poles, a sagging wire, a few pieces of laundry on it"""
    ax, ay = a; bx, by = b
    za, zb = _g(ax, ay), _g(bx, by)
    H = 2.1
    for (px, py), zg in ((a, za), (b, zb)):
        m.tube("wood", [(px, py, zg - .15), (px, py, zg + H)], .05, 6, color=WOOD_C)
    L = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    n = max(6, int(L / .8))
    pts = []
    for i in range(n + 1):
        t = i / n
        sag = .30 * math.sin(math.pi * t)
        pts.append((ax + (bx - ax) * t, ay + (by - ay) * t, za + (zb - za) * t + H - sag))
    m.tube("metal_dark", pts, .012, 4, caps=False)
    for _ in range(r.randint(2, 3)):
        t = r.uniform(.2, .8)
        px, py, pz = pts[int(t * n)]
        wdt, drop = r.uniform(.55, .95), r.uniform(.7, 1.1)
        jx, jy = -uy * r.uniform(-.08, .08), ux * r.uniform(-.08, .08)
        m.quad("fabric",
               (px - ux * wdt / 2, py - uy * wdt / 2, pz - .02),
               (px + ux * wdt / 2, py + uy * wdt / 2, pz - .02),
               (px + ux * wdt / 2 + jx, py + uy * wdt / 2 + jy, pz - drop),
               (px - ux * wdt / 2 + jx, py - uy * wdt / 2 + jy, pz - drop),
               color=CLOTH[r.randrange(len(CLOTH))])

def _flagpole(m, x, y, ang=190.0):
    """9 m pole, Bulgarian tricolor hanging at the top, muted"""
    zg = _g(x, y)
    H = 9.0
    m.tube("metal", [(x, y, zg - .2), (x, y, zg + H)], .055, 8)
    a = math.radians(ang)
    wx, wy = math.cos(a), math.sin(a)
    FW, FH = 1.5, .34
    zt = zg + H - .15
    for col, k in (("#d9d5c9", 0), ("#4d7a55", 1), ("#a8523e", 2)):
        z1, z2 = zt - k * FH, zt - (k + 1) * FH
        m.quad("fabric", (x, y, z1),
               (x + wx * FW, y + wy * FW, z1 - .05),
               (x + wx * FW, y + wy * FW, z2 - .12),
               (x, y, z2 - .07), color=col)

def _hoop(m, x, y, ang):
    """basketball hoop: pole, backboard, rim; board faces `ang`"""
    zg = _g(x, y)
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    m.tube("metal_dark", [(x, y, zg - .1), (x, y, zg + 3.35)], .07, 8)
    m.box("metal", (x + ux * .30, y + uy * .30, zg + 3.0), (.05, 1.0, .7), rot=ang, color="#c9c8bd")
    # weathered target square on the board face, bottom edge at rim level
    zc = zg + 2.68 + .225
    # pieces: (shift along board width, z offset, horizontal length, height)
    for dy, dz, ln, ht in ((0, .225 - .0175, .59, .035), (0, -.225 + .0175, .59, .035),
                           (.2775, 0, .035, .45), (-.2775, 0, .035, .45)):
        m.box("metal", (x + ux * .335 - uy * dy, y + uy * .335 + ux * dy, zc + dz),
              (.02, ln, ht), rot=ang, color="#96543f")
    # rim + tapered net
    rx, ry = x + ux * .46, y + uy * .46
    rim, low = [], []
    for i in range(9):
        b = 2 * math.pi * i / 8
        rim.append((rx - uy * .115 * math.cos(b) + ux * .115 * math.sin(b),
                    ry + ux * .115 * math.cos(b) + uy * .115 * math.sin(b),
                    zg + 2.68))
        bb = b + math.pi / 8
        low.append((rx - uy * .06 * math.cos(bb) + ux * .06 * math.sin(bb),
                    ry + ux * .06 * math.cos(bb) + uy * .06 * math.sin(bb),
                    zg + 2.26))
    m.tube("metal_dark", rim, .015, 4, color="#a85a32")
    m.tube("metal", low, .008, 4, caps=False, color="#c9c4b4")
    for i in range(8):
        m.tube("metal", [rim[i], low[i]], .006, 3, caps=False, color="#c9c4b4")

def _sandbox(m, cx, cy, r):
    """3 x 3 m wooden frame with sand sunk inside"""
    SB, T, H = 3.0, .09, .30
    z0 = _g(cx, cy)
    h = SB / 2
    for sx, sy, dx, dy in ((SB, T, 0, -(h - T / 2)), (SB, T, 0, h - T / 2),
                           (T, SB - 2 * T, -(h - T / 2), 0), (T, SB - 2 * T, h - T / 2, 0)):
        m.box("wood", (cx + dx, cy + dy, z0 + H / 2 - .1), (sx, sy, H + .2), color=WOOD_C)
    m.drape("sand", sbox(cx - h + T, cy - h + T, cx + h - T, cy + h - T), .15, 1.5)

# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod: return
    r = rng(cell, "detail")

    # worn gravel paths: school steps -> across the west school yard
    _path(m, [(5481, -516), (5476, -509), (5468, -505)])
    # east school yard, from the gate toward the hoop
    _path(m, [(5504, -517), (5512, -510), (5528, -504)])
    # the garden path: from the school fence west, then north between the houses
    _path(m, [(5441, -509), (5433, -503), (5428, -495), (5428, -483), (5428, -471)], GARDEN_W)

    # school yard furniture
    _flagpole(m, 5477, -510)      # 5.5 m clear of the ash whose canopy swallowed a closer spot
    _hoop(m, 5448, -511, 90)
    _hoop(m, 5512, -511, 0)

    # garden: sandbox by the old houses, clotheslines in their back yards
    _sandbox(m, 5430, -470, r)
    _clothesline(m, (5487.4, -557.5), (5492.6, -554.5), r)
    _clothesline(m, (5481.9, -554.1), (5486.1, -549.9), r)
    _clothesline(m, (5424, -463), (5424, -457), r)
    _clothesline(m, (5452, -492), (5458, -492), r)
    _clothesline(m, (5441.9, -532.1), (5446.1, -527.9), r)

# ---------------------------------------------------------------- place
def place(cell):
    g = lambda x, y: float(ground(x, y)) + .06
    yield "furniture/swing", 5440.8, -515.0, g(5440.8, -515.0), 30.0, 1.0
    yield "furniture/slide", 5438.5, -512.0, g(5438.5, -512.0), 300.0, 1.0
    yield "furniture/bench", 5426, -476, g(5426, -476), 0.0, 1.0
    yield "furniture/bench_iron", 5436, -500, g(5436, -500), 205.0, 1.0
    yield "furniture/bench", 5412, -549, g(5412, -549), 20.0, 1.0