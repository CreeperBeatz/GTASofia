"""c43_17 - Dotsanitsa street, Suhata reka south-east.

A village street that turned into suburb: small houses with deep yards along a
6 m road, workshops and a garage row by the old railway, a wooded ravine to the
west. The generic ground leaves the verges empty, so this file adds what people
actually made there: worn earth paths from the pavement to the front doors, a
footpath across to the old office by the railway, clothes lines in the back
yards, an electricity substation by the workshops, and a bench / bin / container
group where the bus would stop if there were one.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

BXY = D.cells["c43_17"]["bounds"]

# ---------------------------------------------------------------- helpers
def _sur(cs):
    if not hasattr(_sur, "c"): _sur.c = {}
    if cs not in _sur.c: _sur.c[cs] = surfaces(cs)
    return _sur.c[cs]

ORDER = ("building", "cut", "carriageway", "tram_bed", "water", "pavement", "path_paved", "cycleway", "steps", "parking", "industrial", "yard", "grass", "wood", "bare")

def cls(x, y):
    for k in ORDER:
        g = _sur("c43_17").get(k)
        if g is not None and g.contains(Point(x, y)): return k
    return "grass"

def free(x, y, pad=0.3):
    """true where a person or a post may stand: out of the traffic lanes, out of the buildings, inside the cell"""
    if not (BXY[0] + 1 < x < BXY[2] - 1 and BXY[1] + 1 < y < BXY[3] - 1): return False
    if R.in_lane(x, y, pad): return False
    for b in D.buildings:
        if abs(b["centre"][0] - x) < 40 and abs(b["centre"][1] - y) < 40:
            if b.poly().buffer(-0.2).covers(Point(x, y)): return False
    return True

def z_on(x, y):
    k = cls(x, y)
    return ground(x, y) + (0.13 if k in ("pavement", "path_paved", "steps") else 0.0)

# worn earth paths: ribbon of quads a little above the grass
def path(m, pts, w=1.5, mat="soil", color="#cfc0a4"):
    r = rng(pts[0][0], pts[0][1], "path")
    line = shapely.LineString(pts)
    n = max(2, int(line.length / 1.3))
    prev = None
    for i in range(n + 1):
        t = i / n
        p = line.interpolate(t)
        q = line.interpolate(min(1.0, t + 0.02)) if t < 1 else line.interpolate(0.98)
        dx, dy = q.x - p.x, q.y - p.y
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L, dx / L
        ww = w * (0.75 + 0.5 * r.random())
        cur = ((p.x + nx * ww / 2, p.y + ny * ww / 2), (p.x - nx * ww / 2, p.y - ny * ww / 2))
        if prev:
            z0 = ground(prev[2][0], prev[2][1]) + 0.075
            z1 = ground(p.x, p.y) + 0.075
            m.quad(mat, (*prev[0], z0), (*prev[1], z0), (*cur[1], z1), (*cur[0], z1), color)
        prev = (cur[0], cur[1], (p.x, p.y))

def clothesline(m, a, b, r):
    """two steel posts with three sagging lines and a few pieces of laundry"""
    ax, ay = a; bx, by = b
    za = ground(ax, ay); zb = ground(bx, by)
    for (x, y, z) in ((ax, ay, za), (bx, by, zb)):
        m.tube("metal", [(x, y, z), (x, y, z + 2.1)], 0.03, 5, "#8f9498")
    CLOTH = ["#b9c2c6", "#c9b8a2", "#a26e5e", "#7d8a92", "#c6c1b2", "#87a08e"]
    for k in range(3):
        h = 1.55 + 0.25 * k
        m.tube("metal", [(ax, ay, za + h), (bx, by, zb + h)], 0.006, 4, "#6f7478")
    n = max(2, int(math.hypot(bx - ax, by - ay) / 1.6))
    for i in range(n):
        if r.random() < 0.45: continue
        t = (i + 0.5) / n
        x = ax + (bx - ax) * t; y = ay + (by - ay) * t
        z = za + (zb - za) * t + 1.55
        wd = 0.34 + 0.2 * r.random(); ln = 0.55 + 0.35 * r.random()
        dx, dy = (bx - ax), (by - ay)
        L = math.hypot(dx, dy) or 1.0
        ux, uy = dx / L * wd / 2, dy / L * wd / 2          # cloth width lies ALONG the line
        m.quad("fabric", (x - ux, y - uy, z), (x + ux, y + uy, z),
               (x + ux * 0.8, y + uy * 0.8, z - ln), (x - ux * 0.8, y - uy * 0.8, z - ln),
               r.choice(CLOTH))

def substation(m, x, y, r):
    """a grey-green eLO transformer cabin on a concrete plinth"""
    z = ground(x, y)
    w, d, h = 2.6, 1.9, 2.5
    col = "#79837b" if r.random() < 0.5 else "#8a8f86"
    m.box("concrete", (x, y, z + 0.12), (w + 0.3, d + 0.3, 0.24), 0, "#a9a49a")
    m.box("metal", (x, y, z + 0.24 + h / 2), (w, d, h), 0, col)
    m.box("metal", (x, y, z + 0.24 + h + 0.06), (w + 0.24, d + 0.24, 0.12), 0, "#5f6a64")
    for s in (-1, 1):                                        # vent louvres high on two sides
        for k in range(3):
            m.quad("metal_dark", (x + s * (w / 2 + 0.011), y - 0.55, z + h - 0.15 - k * 0.16),
                   (x + s * (w / 2 + 0.011), y + 0.55, z + h - 0.15 - k * 0.16),
                   (x + s * (w / 2 + 0.011), y + 0.55, z + h - 0.24 - k * 0.16),
                   (x + s * (w / 2 + 0.011), y - 0.55, z + h - 0.24 - k * 0.16), "#4c534e")
    m.quad("metal_dark", (x - w / 2 + 0.25, y - d / 2 - 0.011, z + 0.3), (x - w / 2 + 1.15, y - d / 2 - 0.011, z + 0.3),
           (x - w / 2 + 1.15, y - d / 2 - 0.011, z + 2.1), (x - w / 2 + 0.25, y - d / 2 - 0.011, z + 2.1), "#565f59")

# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if cell != "c43_17": return
    r = rng(cell, "details")

    if lod > 1: return
    # worn paths from the pavement to the front doors along Dotsanitsa
    path(m, [(6907, 1859), (6919, 1859)])                          # w245646126
    path(m, [(6913, 1898), (6929, 1899)])                          # m2693421899
    path(m, [(6914, 1912), (6929, 1914)])                          # w245646124
    path(m, [(6912, 1890), (6948, 1888)])                          # w245646127, the long one
    path(m, [(6895, 1857), (6890, 1859), (6884, 1861), (6880, 1861.5)])   # across the workshop yard to the old office
    path(m, [(6916, 1948), (6966, 1949)])                          # yard track to the two houses
    path(m, [(6917, 1970), (6930, 1977)])                          # up to w414267709

    # clothes lines in the back yards
    for a, b in [((6946, 1962), (6952, 1963)), ((6962, 1949), (6968, 1950)),
                 ((6944, 1877), (6950, 1878)), ((6928, 1926), (6934, 1927))]:
        if all(free(x, y, 0.6) for x, y in (a, b)):
            clothesline(m, a, b, r)

    # substation by the workshops near the railway, in the yard strip between hall and road
    if free(6906, 1822, 1.6):
        substation(m, 6906, 1822, r)

# ---------------------------------------------------------------- place
def place(cell):
    if cell != "c43_17": return
    r = rng(cell, "props")
    # bench on the east pavement, facing the road, under the trees
    for (x, y) in ((6919, 1932), (6915, 1911), (6908, 1866)):
        if free(x, y, 0.4):
            rot = math.degrees(math.atan2(y - 1930, 6910 - x))
            yield "furniture/bench", x, y, z_on(x, y), rot + r.uniform(-6, 6), 1.0
    # a bin where people leaving the houses drop things
    for (x, y) in ((6918, 1920), (6911, 1873)):
        if free(x, y, 0.4):
            yield "furniture/bin_steel", x, y, z_on(x, y), r.uniform(0, 360), 1.0
    # two grey containers by the garage row, aligned with the street
    for i in range(2):
        x, y = 6916.5 + i * 1.7, 1885.0
        if free(x, y, 0.5):
            yield "furniture/container", x, y, z_on(x, y), 96.0 + r.uniform(-4, 4), 1.0