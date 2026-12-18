"""c37_05 — east of Geo Milev: the small park (w358477776) with its loop path, the
embassy quarter to the south-east, back yards of the low houses along the north.

Lod 0 only: a worn gravel loop through the park (the road w1133160281 cuts its
north-west corner, so the loop stays east of it), benches and a bin by the loop,
clotheslines in the yards behind the houses.
"""
import math
from shapely.geometry import LineString
from ks import D, ground, rng, cell_box

# ---------------------------------------------------------------- constants
PATH_DZ = .15            # above the grass (.06) and its worn-patch overlays (.115); still flat
PATH_W = 2.0
CLOTH = ["#b7b1a2", "#93a0aa", "#a8927d", "#7f8a94", "#c0b9a6", "#8d7f8f"]
WOOD_C = "#8a6a42"

# ---------------------------------------------------------------- helpers (cell files stand alone)
def _g(x, y):
    return float(ground(x, y))

def _path(m, pts, w=PATH_W):
    m.drape("gravel", LineString(pts).buffer(w / 2, cap_style=1, join_style=1), PATH_DZ, 2.5)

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

    # the park loop: in at the south, around the east side, back along the road verge
    _path(m, [(5614, -575), (5628, -565), (5630, -549), (5626, -538), (5618, -540),
              (5610, -546), (5606, -552), (5604, -557), (5610, -569), (5614, -575)])

    # clotheslines in the yards behind the houses
    _clothesline(m, (5720, -533), (5720, -527), r)
    _clothesline(m, (5657.4, -546.5), (5662.6, -543.5), r)
    _clothesline(m, (5620, -443), (5620, -437), r)
    _clothesline(m, (5783, -444), (5785, -448), r)

# ---------------------------------------------------------------- place
def place(cell):
    g = lambda x, y: float(ground(x, y)) + .06
    yield "furniture/bench", 5612, -563, g(5612, -563), 340.0, 1.0
    yield "furniture/bench_iron", 5626, -557, g(5626, -557), 0.0, 1.0
    yield "furniture/bench", 5620, -543, g(5620, -543), 60.0, 1.0
    yield "furniture/bin_steel", 5606, -566, g(5606, -566), 0.0, 1.0