"""парк Възраждане (c16_17): the fountain basin the data names but nobody builds,
flower beds with kerbs round the east entrance, worn desire-lines across the lawn,
the cafe terrace by the kiosk row, benches along the paths. Sizes in metres;
everything sits on ground(x, y)."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c16_17"
_SF = None

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}

FLOWERS = ["#8f5a6e", "#a89458", "#96604a", "#7a5a86", "#a06a52", "#b8b4a0"]


def _sf():
    global _SF
    if _SF is None:
        _SF = surfaces(CELL)
    return _SF


def _cls(x, y):
    pt = Point(x, y)
    for k, g in _sf().items():
        if g is not None and shapely.covers(g, pt):
            return k
    return None


def _z(x, y):
    return ground(x, y) + _DZ.get(_cls(x, y) or "", 0.0)


def _runs(pts):
    """Split a polyline where it would cross a traffic lane; keep the free runs."""
    out, run = [], []
    for p in pts:
        if R.in_lane(p[0], p[1], .5):
            if len(run) > 1:
                out.append(run)
            run = []
        else:
            run.append(p)
    if len(run) > 1:
        out.append(run)
    return out


def _bed(m, cx, cy, rx, ry, r):
    """Oval flower bed: soil pad, low kerb ring, crossed flower quads."""
    ring = [(cx + rx * math.cos(t), cy + ry * math.sin(t))
            for t in [2 * math.pi * i / 22 for i in range(22)]]
    m.drape("soil", Polygon(ring), .10, 2.0, "#7d7260")
    m.sweep("kerb", [(-.10, 0), (.10, 0), (.10, .16), (-.10, .16)], ring,
            lambda xs, ys: ground(xs, ys) + .06, closed=True, color="#b8b4aa")
    for i in range(60):
        t = r.uniform(0, 2 * math.pi); rr = math.sqrt(r.random()) * .82
        x, y = cx + rx * rr * math.cos(t), cy + ry * rr * math.sin(t)
        z0 = ground(x, y) + .10
        a = r.uniform(0, math.pi); dx, dy = math.cos(a) * .08, math.sin(a) * .08
        h = r.uniform(.15, .28)
        col = r.choice(FLOWERS)
        m.quad("flat", (x - dx, y - dy, z0), (x + dx, y + dy, z0), (x + dx, y + dy, z0 + h), (x - dx, y - dy, z0 + h), col)
        m.quad("flat", (x + dy, y - dx, z0), (x - dy, y + dx, z0), (x - dy, y + dx, z0 + h), (x + dy, y - dx, z0 + h), col)


def _parasol(m, x, y, z0, col, r):
    m.tube("wood", [(x, y, z0), (x, y, z0 + 2.5)], .035, 6, "#8a6b4a")
    a = r.uniform(0, math.pi)
    m.revolve("fabric", [(1.30, 2.10), (.05, 2.52), (1.22, 2.17)], (x, y, z0), 10, col)


def _table(m, x, y, z0):
    m.revolve("metal", [(.05, 0), (.05, .72), (.45, .72), (.45, .76), (.05, .76)], (x, y, z0), 10, "#9aa0a4")
    for s in (-1, 1):
        m.box("plastic", (x + s * .8, y, z0 + .42), (.42, .42, .06), color="#7a8288")
        m.box("plastic", (x + s * .98, y, z0 + .62), (.06, .42, .40), color="#7a8288")


def build(cell, m, lod):
    if lod > 0:
        return                                   # ground-level detail only from close in
    r = rng(cell, "c1617")
    gz = ground(1524, 1926)

    # ---- the fountain the data names (amenity=fountain, 95 m2): round basin
    cx, cy = 1524, 1926
    ring = lambda rad: [(cx + rad * math.cos(t), cy + rad * math.sin(t)) for t in [2 * math.pi * i / 26 for i in range(26)]]
    m.revolve("stone", [(5.0, 0), (5.0, .55)], (cx, cy, gz), 26, "#b1aca3")
    m.polygon("stone", ring(5.05), gz + .55, [ring(4.55)], color="#b5b0a6")           # rim
    m.polygon("concrete", ring(4.55), gz + .15, color="#9d998f")                      # inner floor
    m.polygon("water", ring(4.50), gz + .42, color="#4d7c94")                         # water
    m.revolve("stone", [(.85, .15), (.85, 1.0), (.55, 1.0)], (cx, cy, gz), 14, "#a8a39a")   # pedestal
    m.revolve("stone", [(.25, 1.0), (1.35, 1.28), (1.35, 1.40), (.30, 1.46), (.20, 1.52), (.06, 1.72)], (cx, cy, gz), 14, "#b1aca3")
    m.polygon("water", ring(1.22), gz + 1.34, color="#54839b")                        # upper bowl water
    m.tube("metal", [(cx, cy, gz + 1.70), (cx, cy, gz + 1.92)], .03, 5, "#8f969b")    # finial spout

    # ---- flower beds by the east entrance and on the lawn
    _bed(m, 1495, 1918, 3.2, 2.0, r)
    _bed(m, 1543, 1917, 2.6, 2.0, r)
    _bed(m, 1509, 1947, 2.2, 1.6, r)

    # ---- worn desire-lines across the lawn: entrance -> fountain -> north benches
    for pts, w in (([(1487, 1922), (1500, 1928), (1512, 1928)], .8),
                   ([(1518, 1932), (1520, 1948), (1514, 1966)], .7),
                   ([(1531, 1930), (1541, 1940), (1548, 1948)], .65)):
        for run in _runs(pts):
            m.ribbon("grass_dry", run, w, lambda xs, ys: ground(xs, ys) + .07, "#cfc39a")

    # ---- cafe terrace on the outdoor_seating patch by the kiosk row
    for x, y, col in ((1527, 1834, "#b0563c"), (1530.5, 1837.5, "#c9c2b0")):
        z0 = _z(x, y)
        _table(m, x, y, z0)
        _parasol(m, x + .9, y + .3, z0, col, r)


def place(cell):
    r = rng(cell, "c1617p")

    # ---- benches along the paths and facing the fountain (none are mapped here)
    for x, y, rot in ((1516, 1919, 300),      # facing the fountain
                      (1533, 1936, 250),
                      (1487, 1930, 90),
                      (1479, 1943, 120),
                      (1500, 1958, 20),
                      (1495, 1972, 350),
                      (1459, 1884, 270)):
        if R.in_lane(x, y, .6):
            continue
        yield "furniture/bench_iron", x, y, _z(x, y), rot + r.uniform(-5, 5), .94 + .12 * r.random()

    # ---- park notice boards at the two entrances
    for x, y, rot in ((1487, 1921, 180), (1531, 1902, 270)):
        if R.in_lane(x, y, .6):
            continue
        yield "furniture/info_board", x, y, _z(x, y), rot, 1.0

    # ---- a picnic table on the lawn near the pitches
    yield "furniture/picnic_table", 1466, 1932, _z(1466, 1932), 25 + r.uniform(-6, 6), 1.0