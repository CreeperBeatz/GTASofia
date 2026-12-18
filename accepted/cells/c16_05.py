"""c16_05 - south end of South Park on the hill: the two mapped points that no
shared module models - the "Часовник на приятелството" pillar clock and the
Reagan bust (furniture skips artwork_type=bust) - plus worn desire-lines across
the big lawn between the bench rows and the footpath.
"""
import math
from shapely.geometry import Point, LineString
from ks.data import D, ground, rng, surfaces

CELL = "c16_05"
LINE_OK = {"grass": 0.09, "wood": 0.09, "yard": 0.09, "bare": 0.09, "path_unpaved": 0.06}
PRIORITY = ("building", "carriageway", "tram_bed", "water", "steps", "cut", "parking",
            "pavement", "path_paved", "path_unpaved", "cycleway", "pitch", "playground",
            "flowerbed", "yard", "wood", "grass", "bare", "industrial")
CLOCK = (1419.95, -518.48)          # "Часовник на приятелството"
BUST = (1599.84, -549.99)           # Ronald Reagan, artwork_type=bust
LINES = [((1419.95, -518.48), (1408.0, -496.0)),     # clock -> footpath north
         ((1419.95, -518.48), (1426.0, -556.0)),     # clock -> bench row south
         ((1426.0, -556.0), (1456.0, -560.0)),       # bench row -> path east
         ((1440.0, -544.0), (1464.0, -528.0))]       # across the lawn


def _cls(sf, x, y):
    p = Point(x, y)
    for k in PRIORITY:
        g = sf.get(k)
        if g is not None and g.contains(p):
            return k
    return None


def _flush(m, run, r):
    if len(run) < 3:
        return
    line = LineString([p for p, _ in run])
    if line.length < 2.0:
        return
    w = 0.8 + 0.5 * r.random()
    m.drape("soil", line.buffer(w / 2, cap_style=2), dz=LINE_OK[run[0][1]], step=2)


def _desire(m, sf, a, b, i):
    r = rng("desire", i)
    la = LineString([a, b])
    n = max(2, int(la.length / 0.7))
    run = []
    for t in range(n + 1):
        p = la.interpolate(la.length * t / n)
        c = _cls(sf, p.x, p.y)
        if c in LINE_OK:
            run.append((p, c))
        else:
            _flush(m, run, r)
            run = []
    _flush(m, run, r)


def _disc(m, mat, cx, cy, cz, n, R, segs=10):
    """Flat fan disc, normal n (axis aligned), centre (cx,cy,cz)."""
    n = tuple(float(v) for v in n)
    up = (0.0, 0.0, 1.0)
    u = (up[1] * n[2] - up[2] * n[1], up[2] * n[0] - up[0] * n[2], up[0] * n[1] - up[1] * n[0])
    ln = math.hypot(*u[:2]) or 1.0
    u = (u[0] / ln, u[1] / ln, u[2] / ln)
    v = (n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0])
    ring = [(cx + R * (u[0] * math.cos(t) + v[0] * math.sin(t)),
             cy + R * (u[1] * math.cos(t) + v[1] * math.sin(t)),
             cz + R * (u[2] * math.cos(t) + v[2] * math.sin(t)))
            for t in [i * 2 * math.pi / segs for i in range(segs)]]
    c = (cx, cy, cz)
    for k in range(segs):
        m.tri(mat, [c, ring[k], ring[(k + 1) % segs]], None, "#f0ede2")


def _clock(m):
    """White pillar clock: slab, shaft, cube head with four dials, cap, finial."""
    x, y = CLOCK
    g = ground(x, y)
    sq = lambda h: [(x - h, y - h), (x + h, y - h), (x + h, y + h), (x - h, y + h)]
    m.prism("concrete", sq(0.75), g - .05, g + 0.30, color="#b6b2a9")
    m.prism("plaster", sq(0.375), g + 0.30, g + 2.5, color="#e6e2d8")
    m.prism("plaster", sq(0.575), g + 2.5, g + 3.7, color="#e6e2d8")
    m.prism("concrete", sq(0.65), g + 3.7, g + 3.84, color="#b6b2a9")
    m.revolve("metal_dark", [(0.0, 0.0), (0.09, 0.04), (0.12, 0.12), (0.08, 0.2), (0.0, 0.24)],
              (x, y, g + 3.84), sides=8, color="#5d5a54")
    for nx, ny in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        cx, cy = x + nx * 0.575, y + ny * 0.575
        cz = g + 3.1
        _disc(m, "plaster", cx + nx * .02, cy + ny * .02, cz, (nx, ny, 0), 0.42)
        # 3 o'clock: minute hand up, hour hand horizontal, both axis aligned
        m.box("metal_dark", (cx + nx * .05, cy + ny * .05, cz + 0.16), (0.05, 0.05, 0.34))
        m.box("metal_dark", (cx + nx * .05 + (0.17 if ny else 0), cy + ny * .05 + (0.17 if nx else 0), cz + 0.02),
              (0.34, 0.05, 0.05) if ny else (0.05, 0.34, 0.05))
        m.box("metal_dark", (cx + nx * .06, cy + ny * .06, cz), (0.09, 0.09, 0.09))


def _bust(m):
    """Bronze bust on a concrete pedestal with a plaque, facing the footpath west."""
    x, y = BUST
    g = ground(x, y)
    sq = lambda h: [(x - h, y - h), (x + h, y - h), (x + h, y + h), (x - h, y + h)]
    m.prism("concrete", sq(0.475), g - .05, g + 1.05, color="#b7b3aa")
    br = "#6f5638"
    m.box("metal", (x, y, g + 1.24), (0.34, 0.62, 0.38), color=br)
    m.box("metal", (x, y, g + 1.47), (0.17, 0.20, 0.12), color=br)
    m.box("metal", (x - 0.02, y, g + 1.70), (0.27, 0.25, 0.34), color=br)
    m.quad("metal", (x - .48, y + .25, g + .60), (x - .48, y - .25, g + .60),
           (x - .48, y - .25, g + .90), (x - .48, y + .25, g + .90), color="#7a6a4a")


def build(cell, m, lod):
    sf = surfaces(cell)
    for i, (a, b) in enumerate(LINES):
        _desire(m, sf, a, b, i)
    _clock(m)
    _bust(m)


def place(cell):
    yield "furniture/bin_steel", 1421.5, -516.5, ground(1421.5, -516.5), 30, 1.0
    yield "furniture/bin_steel", 1598.5, -548.0, ground(1598.5, -548.0), 90, 1.0