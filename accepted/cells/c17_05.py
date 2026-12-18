"""c17_05 - south-west corner of South Park below the kiosk: the mapped
playground point gets a sand pad (no area is mapped, so no shared set lands
here), the kiosk gets its two picnic tables and a bin under the trees, and
desire-lines tie the play clearing and the kiosk terrace to the footpaths.
"""
import math
from shapely.geometry import Point, LineString
from ks.data import D, ground, rng, surfaces

CELL = "c17_05"
LINE_OK = {"grass": 0.09, "wood": 0.09, "yard": 0.09, "bare": 0.09, "path_unpaved": 0.06}
PRIORITY = ("building", "carriageway", "tram_bed", "water", "steps", "cut", "parking",
            "pavement", "path_paved", "path_unpaved", "cycleway", "pitch", "playground",
            "flowerbed", "yard", "wood", "grass", "bare", "industrial")
PLAY = (1683.02, -469.77)           # mapped playground point on the grass
PLAY_R = 5.0
KIOSK_TABLES = [(1649.2, -550.4, 20), (1654.3, -550.0, -35)]
LINES = [((1696.0, -470.0), (1683.02, -469.77)),     # footpath -> playground
         ((1696.0, -446.0), (1683.02, -469.77)),     # footpath bend -> playground
         ((1632.0, -543.0), (1649.2, -550.4)),       # path -> kiosk terrace
         ((1664.0, -556.0), (1654.3, -550.0))]       # path -> kiosk terrace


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


def build(cell, m, lod):
    sf = surfaces(cell)
    for i, (a, b) in enumerate(LINES):
        _desire(m, sf, a, b, i)
    m.drape("sand", Point(*PLAY).buffer(PLAY_R, quad_segs=10), dz=0.09, step=2)


def place(cell):
    for x, y, rot in KIOSK_TABLES:
        yield "furniture/picnic_table", x, y, ground(x, y), rot, 1.0
    yield "furniture/bin_steel", 1651.8, -551.6, ground(1651.8, -551.6), 140, 1.0
    for x, y in ((1688.6, -472.6), (1677.4, -466.4)):
        yield "trees/shrub_b", x, y, ground(x, y), rng(x, y, "sh").uniform(0, 360), 1.0