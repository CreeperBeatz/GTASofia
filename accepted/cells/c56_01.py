"""c56_01 - the old village lane by Iskarsko shose: small houses 1930-1990 with gardens,
the DKC 28 clinic block, the new 6-floor block, two dog parks by the wood and the pond bank.
Worn dirt paths between the house doors, clothes lines, vegetable beds, benches by the water."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, surfaces

BLOCK = ("building", "carriageway", "tram_bed", "water", "cut")


def _sf(cell):
    return surfaces(cell)


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
       "wood": .06, "flowerbed": .06, "path_unpaved": .02, "bare": .0, "industrial": .0}


def _z(sf, x, y, extra=0.0):
    c = _cls(sf, x, y)
    return float(ground(x, y)) + _DZ.get(c, 0.0) + extra


def _strip(m, mat, a, b, w, dz, color=None, step=2.0):
    """A worn path: rectangle a->b, w wide, draped on the terrain."""
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1e-9
    nx, ny = -dy / L * w / 2, dx / L * w / 2
    ring = [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)]
    m.drape(mat, Polygon(ring), dz, step, color)


def _bed(m, sf, x, y, lx, ly, rot):
    """A vegetable bed: soil patch with a low earth ridge."""
    r = math.radians(rot); c, s = math.cos(r), math.sin(r)
    ring = [(x + u * c - v * s, y + u * s + v * c) for u, v in ((-lx / 2, -ly / 2), (lx / 2, -ly / 2), (lx / 2, ly / 2), (-lx / 2, ly / 2))]
    m.drape("soil", Polygon(ring), .05, 1.0)
    m.drape("soil", Polygon([(x + (u * 1.18) * c - (v * 1.3) * s, y + (u * 1.18) * s + (v * 1.3) * c) for u, v in ((-lx / 2, -ly / 2), (lx / 2, -ly / 2), (lx / 2, ly / 2), (-lx / 2, ly / 2))], ), .03, 1.0)


def _line(m, a, b, z, sag=.06):
    """Clothes line: thin dark tube with a slight sag, plus two poles."""
    n = 4; pts = []
    for i in range(n + 1):
        t = i / n; pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z - sag * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, .008, 3, "#3a3a38")
    for p in (a, b):
        m.tube("wood", [(p[0], p[1], z - 1.9), (p[0], p[1], z + .1)], .035, 5, "#8a7452")


def build(cell, m, lod):
    sf = _sf(cell)
    if lod > 1: return
    r = __import__("ks").rng(cell, "c56_01")

    # worn dirt paths people took between the house doors and the lane
    paths = [((9444, -1382), (9456, -1372), 1.3), ((9456, -1372), (9464, -1352), 1.2),
             ((9464, -1352), (9468, -1330), 1.2), ((9468, -1330), (9472, -1304), 1.3),
             ((9472, -1304), (9484, -1292), 1.1), ((9456, -1372), (9478, -1368), 1.0),
             ((9478, -1368), (9490, -1366), 1.0), ((9490, -1366), (9498, -1348), 1.0),
             ((9464, -1352), (9450, -1346), 1.0), ((9450, -1346), (9441, -1344), 1.1),
             ((9484, -1292), (9496, -1284), 1.0), ((9496, -1284), (9504, -1262), 1.1),
             ((9472, -1304), (9462, -1296), 1.0)]
    for a, b, w in paths:
        if _cls(sf, *b) in BLOCK: b = (b[0] - 1.5, b[1] - 1.0)
        _strip(m, "soil", a, b, w, .03)

    # village gardens: vegetable beds and two clothes lines (never inside a house)
    inB = lambda x, y: sf.get("building") is not None and sf["building"].contains(Point(x, y))
    for (x, y, rot) in [(9444, -1390, 10), (9461, -1366, -20), (9486, -1360, 5), (9458, -1338, 0), (9494, -1300, 30), (9452, -1297, -15)]:
        c = _cls(sf, x, y)
        if c in BLOCK or c in ("path_paved", "pavement") or inB(x, y): continue
        _bed(m, sf, x, y, 1.6, 3.6, rot)
    for (a, b) in [((9459, -1386), (9465, -1384.5)), ((9477, -1287), (9481, -1285.5))]:
        if inB(*a) or inB(*b): continue
        z = _z(sf, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        _line(m, a, b, z + 1.85)

    # clinic forecourt: a paved strip along the entry side, low kerb
    a, b = (9584, -1368), (9596, -1352)
    _strip(m, "paving_slab", a, b, 3.0, .12)
    # benches by the pond and by the wood footpath
    # (the benches themselves are placed as props in place())
    if lod == 0:
        # small stone steps where the village path meets the lane at (9441,-1344)
        for i in range(3):
            m.box("concrete", (9442.4 + i * .34, -1344.6 - i * .0, ground(9442, -1344) + .02 - i * .04), (.32, 1.2, .08), 90, "#a9a49a")


def place(cell):
    sf = _sf(cell)
    ok = lambda x, y: _cls(sf, x, y) not in BLOCK and _cls(sf, x, y) is not None

    def put(name, x, y, rot=0.0, sc=1.0, extra=0.0):
        if not ok(x, y): return
        yield name, x, y, _z(sf, x, y, extra), rot, sc

    # pond bank: a bench and a bin facing the water
    yield from put("furniture/bench", 9431.5, -1299, rot=200)
    yield from put("furniture/bin_steel", 9433.5, -1301.5)
    # grass by the wood: picnic table and bench
    yield from put("furniture/picnic_table", 9470, -1245, rot=15)
    yield from put("furniture/bench_iron", 9473.5, -1243, rot=190)
    # dog parks: bench and bin at the gate of each
    yield from put("furniture/bench", 9489, -1221, rot=115)
    yield from put("furniture/bin_steel", 9492.5, -1219.5)
    yield from put("furniture/bench", 9452, -1211, rot=60)
    yield from put("furniture/bin_steel", 9455.5, -1212)
    # clinic entry: bench, bin, two bollards
    yield from put("furniture/bench", 9585.5, -1370.5, rot=300)
    yield from put("furniture/bin_steel", 9588, -1367.5)
    yield from put("furniture/bollard", 9583, -1372.5)
    yield from put("furniture/bollard", 9586.5, -1370)
    # new block: bench and bin by the entrance from the lane
    yield from put("furniture/bench", 9557, -1246, rot=30)
    yield from put("furniture/bin_steel", 9560, -1244.5)
    # parked cars in the village yard, out of the lane
    for (x, y, rot, n) in [(9469, -1300, 125, "vehicles/punto"), (9472.5, -1298, 125, "vehicles/hatch"),
                           (9497, -1256, 145, "vehicles/logan"), (9500, -1253.5, 145, "vehicles/compact"),
                           (9462, -1332, 30, "vehicles/vaz"), (9478, -1364, 60, "vehicles/wagon")]:
        yield from put(n, x, y, rot=rot)