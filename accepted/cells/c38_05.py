"""c38_05 — the new block east of the old houses: big playground (w475463956, the
furniture module equips it), the construction site in the south (fence, site office,
spoil heap), surface parking to the east, the Tsarigradsko shose boulevard beyond.

Lod 0 only: sheet-metal site fence on the north and east edges, a container office
and a spoil heap inside the site, worn gravel paths around the playground,
clotheslines in the yards of the old houses in the west.
"""
import math
from shapely.geometry import LineString
from ks import D, ground, rng, cell_box

# ---------------------------------------------------------------- constants
PATH_DZ = .15            # above the grass (.06) and its worn-patch overlays (.115); still flat
PATH_W = 1.6
FENCE_H = 2.0            # sheet-metal site fence
FENCE_COLS = ["#66707c", "#5d6874", "#6b7480", "#77808a"]
CLOTH = ["#b7b1a2", "#93a0aa", "#a8927d", "#7f8a94", "#c0b9a6", "#8d7f8f"]
WOOD_C = "#8a6a42"

# ---------------------------------------------------------------- helpers (cell files stand alone)
def _g(x, y):
    return float(ground(x, y))

def _path(m, pts, w=PATH_W):
    m.drape("gravel", LineString(pts).buffer(w / 2, cap_style=1, join_style=1), PATH_DZ, 2.5)

def _fence(m, a, b, r, gap=None):
    """posts every ~2.5 m, corrugated-look sheet panels between; gap = (t0, t1) omitted"""
    ax, ay = a; bx, by = b
    L = math.hypot(bx - ax, by - ay)
    ang = math.degrees(math.atan2(by - ay, bx - ax))
    ux, uy = (bx - ax) / L, (by - ay) / L
    n = max(1, round(L / 2.5))
    seg = L / n
    for i in range(n + 1):
        px, py = ax + ux * seg * i, ay + uy * seg * i
        zg = _g(px, py)
        m.box("metal_dark", (px, py, zg + 1.1), (.07, .07, 2.35), rot=ang, color="#4c545e")
    for i in range(n):
        t = (i + .5) * seg / L
        if gap and gap[0] < t < gap[1]: continue
        px, py = ax + (bx - ax) * t, ay + (by - ay) * t
        zg = _g(px, py)
        col = FENCE_COLS[r.randrange(len(FENCE_COLS))]
        m.box("metal", (px, py, zg + FENCE_H / 2 - .05), (seg - .08, .03, FENCE_H), rot=ang, color=col)

def _office(m, cx, cy, r):
    """container site office, door and two windows on the south side"""
    W, Dp, H = 6.0, 2.44, 2.6
    z0 = _g(cx, cy)
    m.box("concrete", (cx, cy, z0 + .02), (W + .3, Dp + .3, .25), color="#9b968c")
    m.box("metal", (cx, cy, z0 + .15 + H / 2), (W, Dp, H), color="#9aa8ad")
    m.box("metal", (cx, cy, z0 + H + .19), (W + .2, Dp + .2, .08), color="#8b9296")
    yf = cy - Dp / 2 - .03
    m.box("door", (cx - 1.6, yf, z0 + .15 + 1.0), (.9, .05, 2.0), color="#6f7a80")
    for wx in (cx + .2, cx + 1.8):
        m.box("glass", (wx, yf, z0 + 1.75), (1.1, .04, 1.0), color="#414c55")

def _mound(m, cx, cy, rad, h, r, n=16):
    """a spoil heap: irregular cone of soil"""
    z0 = _g(cx, cy)
    ring = []
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = rad * r.uniform(.75, 1.2)
        ring.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    ax, ay = cx + r.uniform(-.4, .4), cy + r.uniform(-.4, .4)
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        m.tri("soil", [(p[0], p[1], _g(*p) - .08), (q[0], q[1], _g(*q) - .08), (ax, ay, z0 + h)])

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

# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod: return
    r = rng(cell, "detail")

    # construction site: fence along the north and east edges; the north run jogs
    # around the small playground at (5856.4..5876.4, -567.8..-548.1) so it stays outside
    _fence(m, (5850.5, -562.5), (5855.2, -562.5), r)
    _fence(m, (5855.2, -562.5), (5855.2, -569.0), r)
    _fence(m, (5855.2, -569.0), (5877.6, -569.0), r, gap=(.44, .56))
    _fence(m, (5877.6, -569.0), (5877.6, -562.5), r)
    _fence(m, (5877.6, -562.5), (5886, -562.5), r)
    _fence(m, (5899.5, -598), (5899.5, -574), r)
    _office(m, 5860, -573.5, r)
    _mound(m, 5890, -590, 4.5, 2.4, r)
    _mound(m, 5886.5, -587, 2.6, 1.4, r)

    # worn paths around the big playground
    _path(m, [(5845, -441), (5853, -441)])
    _path(m, [(5831, -468), (5841, -462)])
    _path(m, [(5872, -415), (5872, -408)])

    # clotheslines in the yards of the old houses to the west
    _clothesline(m, (5881.9, -524.1), (5886.1, -519.9), r)
    _clothesline(m, (5914, -475), (5914, -469), r)
    _clothesline(m, (5817.4, -541.5), (5822.6, -538.5), r)
    _clothesline(m, (5806, -473), (5806, -467), r)

# ---------------------------------------------------------------- place
def place(cell):
    g = lambda x, y: float(ground(x, y)) + .06
    yield "furniture/bench", 5851, -441, float(ground(5851, -441)) + .15, 270.0, 1.0
    yield "furniture/bench_iron", 5887, -447, g(5887, -447), 180.0, 1.0
    yield "furniture/bench", 5863, -417, g(5863, -417), 90.0, 1.0
    yield "furniture/picnic_table", 5857, -429, g(5857, -429), 25.0, 1.0