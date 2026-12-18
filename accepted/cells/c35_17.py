"""c35_17: the Хълмчето hillside quarter - the big playground ring, the football pitch
with its worn loop, the sculpture plaza by the corner block, and the allotment gardens
west and east of Богдан with beds, clothes lines and a picnic table."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

_B = None


def _blk(x, y):
    """True inside a mapped building (paths must not run through walls)."""
    global _B
    if _B is None:
        _B = shapely.union_all([b.poly() for b in D.in_cell("buildings", "c35_17")])
    return _B.covers(Point(x, y))


# ---------------------------------------------------------------- small helpers
def _z(S, x, y):
    """Standing height: pavement level on paving, a bit above grass and yards."""
    for k in ("pavement", "path_paved", "steps", "cycleway"):
        g = S.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return ground(x, y) + 0.13
    return ground(x, y) + 0.06


def _free(x, y, m=.6):
    return not R.in_lane(x, y, m) and not _blk(x, y)


def _path(m, pts, w=1.2, color="#d6cbb2"):
    """Worn dirt path: jittered gravel ribbon laid on the ground (dz .02 like path_unpaved)."""
    r = rng(pts[0][0], pts[0][1], "path")
    P = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.dist((x0, y0), (x1, y1)) / 3))
        for i in range(n):
            t = i / n
            x = x0 + (x1 - x0) * t + r.uniform(-.4, .4)
            y = y0 + (y1 - y0) * t + r.uniform(-.4, .4)
            if _free(x, y):
                P.append((x, y))
    if len(P) > 1:
        m.ribbon("gravel", P, w, lambda xs, ys: ground(xs, ys) + 0.10, color=color)


def _clothes(m, a, b):
    """Two wooden posts and a wire with laundry, as in every Sofia courtyard."""
    r = rng(a[0], a[1], "cl")
    (x0, y0), (x1, y1) = a, b
    z0, z1 = ground(x0, y0), ground(x1, y1)
    for (x, y, z) in ((x0, y0, z0), (x1, y1, z1)):
        m.tube("wood", [(x, y, z), (x, y, z + 2.1)], .05, 5, "#7a6046")
    m.tube("metal", [(x0, y0, z0 + 2.0), (x1, y1, z1 + 2.0)], .012, 4, "#8a8a8a")
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    n = r.randrange(3, 6)
    for i in range(n):
        t = (i + 1) / (n + 1)
        x, y = x0 + dx * t, y0 + dy * t
        z = z0 + (z1 - z0) * t + 1.98
        wd, hh = r.uniform(.5, .9), r.uniform(.6, 1.0)
        col = r.choice(["#d8d3c5", "#9db2c8", "#c8a2a2", "#b9cf95", "#e0d9c0", "#8fa3b8"])
        for s in (1, -1):
            ax, ay = x - ux * wd / 2 + nx * .05 * s, y - uy * wd / 2 + ny * .05 * s
            bx, by = x + ux * wd / 2 + nx * .05 * s, y + uy * wd / 2 + ny * .05 * s
            m.quad("fabric", (ax, ay, z), (bx, by, z), (bx, by, z - hh), (ax, ay, z - hh), color=col)


def _bed(m, cx, cy, w=1.1, l=5.0):
    """Narrow vegetable bed with plank edging and dark soil."""
    z = ground(cx, cy)
    a, b = w / 2, l / 2
    ring = [(cx - a, cy - b), (cx + a, cy - b), (cx + a, cy + b), (cx - a, cy + b)]
    t = .06
    inner = [(cx - a + t, cy - b + t), (cx + a - t, cy - b + t), (cx + a - t, cy + b - t), (cx - a + t, cy + b - t)]
    m.prism("wood", ring, z, z + .2, holes=[inner], top=False, color="#7d6248")
    m.polygon("soil", inner, z + .12, color="#6a5238")
    for i in range(int(l / .8)):                                    # rows of young plants
        y = cy - b + .5 + i * .8
        m.polygon("grass_dry", [(cx - a + .2, y - .18), (cx + a - .2, y - .18), (cx + a - .2, y + .18), (cx - a + .2, y + .18)], z + .16, color="#7d8a4f")


def _plaza(m, cx, cy, rr, color="#d9cfb2"):
    """Irregular gravel plaza patch."""
    r = rng(cx, cy, "plaza")
    ring = []
    for i in range(11):
        a = 2 * math.pi * i / 11
        q = rr * r.uniform(.85, 1.12)
        ring.append((cx + q * math.cos(a), cy + q * math.sin(a)))
    m.drape("gravel", Polygon(ring), .18, 2.0, color=color)


# ---------------------------------------------------------------- the cell
def build(cell, m, lod):
    if lod != 0:
        return

    # ---- worn ring around the big Хълмчето playground
    _path(m, [(5311, 1857), (5310, 1862), (5304, 1866), (5296, 1866), (5292, 1862),
              (5291, 1855), (5295, 1850), (5303, 1848), (5308, 1852), (5311, 1857)], 1.1)

    # ---- allotment garden west of Богдан: path, beds, clothes line
    _path(m, [(5296, 1866), (5296, 1872), (5298, 1880), (5300, 1888)], 0.9)
    _bed(m, 5298, 1876, 1.1, 5.0)
    _bed(m, 5302, 1880, 1.1, 5.0)
    _bed(m, 5306, 1884, 1.1, 5.0)
    _clothes(m, (5298, 1890), (5306, 1892))

    # ---- loop around the football pitch (open to the street on the west)
    _path(m, [(5324, 1867), (5330, 1866), (5338, 1868), (5340, 1874), (5341, 1884),
              (5340, 1894), (5338, 1900), (5330, 1902), (5322, 1902), (5319, 1896)], 1.1)

    # ---- sculpture plaza at the corner block, path round the building to the east
    _plaza(m, 5331, 1922, 2.6)
    _path(m, [(5330, 1902), (5336, 1904), (5341, 1908), (5342, 1916), (5344, 1922), (5338, 1922), (5334, 1923), (5331, 1922)], 1.0)
    _path(m, [(5332, 1924), (5338, 1928), (5342, 1930), (5336, 1932), (5333, 1934)], 1.0)

    # ---- allotment garden east: path, beds, clothes line, picnic corner
    _path(m, [(5345, 1928), (5347, 1934), (5349, 1940), (5351, 1946)], 0.9)
    _bed(m, 5347, 1936, 1.1, 5.0)
    _bed(m, 5351, 1942, 1.1, 5.0)
    _clothes(m, (5346, 1948), (5353, 1950))


def place(cell):
    S = surfaces(cell)
    # ---- benches: one for the sculpture, one by the pitch, one in the west garden
    yield "furniture/bench", 5335.0, 1926.0, _z(S, 5335.0, 1926.0), 250, 1.0
    yield "furniture/bench", 5339.0, 1891.0, _z(S, 5339.0, 1891.0), 270, 1.0
    yield "furniture/bench", 5296.0, 1886.0, _z(S, 5296.0, 1886.0), 80, 1.0
    # ---- picnic table in the east garden
    yield "furniture/picnic_table", 5349.0, 1953.0, _z(S, 5349.0, 1953.0), 120, 1.0
    # ---- shrubs edging the plaza and the pitch loop
    for i, (x, y) in enumerate(((5327, 1927), (5328, 1929), (5343, 1912), (5343, 1926))):
        yield "trees/shrub", x, y, _z(S, x, y), 65 * i, .85 + .12 * (i % 3)