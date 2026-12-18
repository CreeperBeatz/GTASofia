"""c17_06 - Ivan Vazov quarter north end of South Park: the park itself gets
billboards at the two mapped billboard points, gravel desire-lines worn across
the grass between the stops people actually use, a clothes-line in the blk 17
courtyard, a sand pad under the mapped playground point and entrance benches.
Everything here is detail on top of the mapped ground; nothing blocks a lane.
"""
import math
from shapely.geometry import Point, LineString
from ks.data import D, ground, rng, surfaces

CELL = "c17_06"
# ground surface classes a desire-line may cross, and its z above terrain there
LINE_OK = {"grass": 0.09, "wood": 0.09, "yard": 0.09, "bare": 0.09, "path_unpaved": 0.06}
PRIORITY = ("building", "carriageway", "tram_bed", "water", "steps", "cut", "parking",
            "pavement", "path_paved", "path_unpaved", "cycleway", "pitch", "playground",
            "flowerbed", "yard", "wood", "grass", "bare", "industrial")

# mapped billboard points, facing south onto the path / road they are seen from
BILLBOARDS = [(1675.91, -290.65), (1776.78, -327.39)]
# desire-lines: from node to node, only the grass stretches get modelled
LINES = [((1675.15, -335.03), (1702.84, -323.01)),      # info board -> bus stop
         ((1702.84, -323.01), (1675.91, -290.65)),      # bus stop -> billboard
         ((1675.91, -290.65), (1661.93, -267.04)),      # billboard -> ATM by blk 15
         ((1675.15, -335.03), (1660.0, -366.0)),        # info board -> fountain loop
         ((1660.0, -366.0), (1657.83, -392.31)),        # loop -> Obretenvich memorial
         ((1758.23, -224.63), (1759.1, -263.5)),        # playground -> blk 18A door
         ((1632.2, -227.0), (1630.0, -249.0)),          # blk 17 door -> courtyard
         ((1630.0, -249.0), (1632.14, -253.22))]        # courtyard -> parking gate
CLOTHES = [(1624.0, -247.0), (1634.0, -250.5)]          # poles of the courtyard line
CLOTH = ["#a8a294", "#8b98a5", "#b5a88f", "#7e8894"]    # muted, sun-faded laundry
PLAY = (1758.23, -224.63)                               # mapped playground point
PLAY_R = 5.5
# mapped entrances of blk 15/17/18A: bench 1.5 m out of the wall, bin beside it
ENTRIES = [((1643.7, -283.8), (-0.29, -0.96), True),    # Vitosha 202
           ((1612.3, -260.9), (0.96, -0.29), False),    # bl. 15
           ((1759.1, -263.5), (-0.86, 0.51), True),     # bl. 18A
           ((1769.4, -246.2), (-0.86, 0.51), False),
           ((1780.2, -228.1), (-0.86, 0.51), True),
           ((1632.2, -227.0), (0.28, 0.96), False),     # bl. 17
           ((1645.1, -230.6), (0.28, 0.96), False)]


def _cls(sf, x, y):
    p = Point(x, y)
    for k in PRIORITY:
        g = sf.get(k)
        if g is not None and g.contains(p):
            return k
    return None


def _desire(m, sf, a, b, i):
    """One worn path: sample the straight line, keep the unpaved stretches."""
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


def _flush(m, run, r):
    if len(run) < 3:
        return
    line = LineString([p for p, _ in run])
    if line.length < 2.0:
        return
    w = 0.8 + 0.5 * r.random()
    m.drape("soil", line.buffer(w / 2, cap_style=2), dz=LINE_OK[run[0][1]], step=2)


def _billboard(m, x, y, key_a, key_b):
    """Two posts, a panel and two poster cells; faces south (0,-1)."""
    from signs import sign_uv
    g = ground(x, y)
    n = (0.0, -1.0)                      # facing
    r = (-n[1], n[0])                    # right = (-n_y, n_x, 0)
    z0, z1 = g + 2.1, g + 4.5
    C = (x, y)
    for s in (-1.5, 1.5):
        px, py = x + r[0] * s - n[0] * .05, y + r[1] * s - n[1] * .05
        m.box("metal_dark", (px, py, (g - .05 + z0 + .2) / 2), (0.24, 0.24, z0 + .2 - (g - .05)))
    m.box("metal", (x - n[0] * .05, y - n[1] * .05, (z0 + z1) / 2), (4.4, 0.16, z1 - z0), rot=0)
    # panel is a box aligned with world axes only when n is axis aligned; n = (0,-1) here
    for s, key in ((-1.1, key_a), (1.1, key_b)):
        cx, cy = x + r[0] * s + n[0] * .10, y + r[1] * s + n[1] * .10
        a = (cx - r[0] * .975, cy - r[1] * .975, z0 + .22)
        b = (cx + r[0] * .975, cy + r[1] * .975, z0 + .22)
        c = (cx + r[0] * .975, cy + r[1] * .975, z0 + 2.17)
        d = (cx - r[0] * .975, cy - r[1] * .975, z0 + 2.17)
        m.quad("sign", a, b, c, d, uv=sign_uv(key))


def _clothes(m):
    (x0, y0), (x1, y1) = CLOTHES
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (px, py), g in (((x0, y0), g0), ((x1, y1), g1)):
        m.tube("wood", [(px, py, g - .05), (px, py, g + 2.1)], 0.045, sides=6)
    z = 2.0
    m.tube("metal", [(x0, y0, g0 + z), (x1, y1, g1 + z)], 0.012, sides=4)
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L                       # along the line
    for i, col in enumerate(CLOTH):
        t = 0.18 + 0.21 * i
        px, py = x0 + dx * t, y0 + dy * t
        pz = g0 + (g1 - g0) * t + z
        h = 1.0 + 0.15 * (i % 3)
        a = (px - ux * .42, py - uy * .42, pz)
        b = (px + ux * .42, py + uy * .42, pz)
        c = (px + ux * .42, py + uy * .42, pz - h)
        d = (px - ux * .42, py - uy * .42, pz - h)
        m.quad("fabric", a, b, c, d, color=col)


def build(cell, m, lod):
    sf = surfaces(cell)
    for i, (a, b) in enumerate(LINES):
        _desire(m, sf, a, b, i)
    for i, (x, y) in enumerate(BILLBOARDS):
        r = rng("bill", i)
        _billboard(m, x, y, r.choice(["poster_sale", "poster_loto", "poster_concert"]),
                   r.choice(["poster_concert", "poster_sale", "poster_loto"]))
    _clothes(m)
    m.drape("sand", Point(*PLAY).buffer(PLAY_R, quad_segs=10), dz=0.09, step=2)


def place(cell):
    for (px, py), n, bin_ in ENTRIES:
        bx, by = px + n[0] * 1.5, py + n[1] * 1.5
        rot = math.degrees(math.atan2(n[1], n[0]))
        yield "furniture/bench", bx, by, ground(bx, by), rot, 1.0
        if bin_:
            wx, wy = bx - n[1] * 1.1, by + n[0] * 1.1
            yield "furniture/bin_steel", wx, wy, ground(wx, wy), rot, 1.0
    for x, y in ((1763.6, -221.8), (1752.8, -221.6), (1758.0, -230.8)):
        yield "trees/shrub_b", x, y, ground(x, y), rng(x, y, "sh").uniform(0, 360), 1.0