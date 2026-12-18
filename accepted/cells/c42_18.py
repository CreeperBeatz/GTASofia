"""c42_18 - Zhelezni vrata / Vidul voyvoda, Suhata reka south-east.

The old village core: small houses and 1950s low blocks behind gardens, a big
unpaved-and-paved car park where the old workshops kept their yards, sheds and
a garage row along the service road by the railway. The generic ground leaves
the verges and the car park bare, so this file adds the traces of daily use:
worn earth paths from the pavements to the doors and through the blocks,
bollards keeping cars off the pavement edge, benches and bins by the stops and
the blocks, containers by the workshops, clothes lines in the back yards and a
substation for the shed row.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

BXY = D.cells["c42_18"]["bounds"]

# ---------------------------------------------------------------- helpers
def _sur(cs):
    if not hasattr(_sur, "c"): _sur.c = {}
    if cs not in _sur.c: _sur.c[cs] = surfaces(cs)
    return _sur.c[cs]

ORDER = ("building", "cut", "carriageway", "tram_bed", "water", "pavement", "path_paved", "cycleway", "steps", "parking", "industrial", "yard", "grass", "wood", "bare")

def cls(x, y):
    for k in ORDER:
        g = _sur("c42_18").get(k)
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
    z = ground(x, y)
    w, d, h = 2.6, 1.9, 2.5
    col = "#79837b" if r.random() < 0.5 else "#8a8f86"
    m.box("concrete", (x, y, z + 0.12), (w + 0.3, d + 0.3, 0.24), 0, "#a9a49a")
    m.box("metal", (x, y, z + 0.24 + h / 2), (w, d, h), 0, col)
    m.box("metal", (x, y, z + 0.24 + h + 0.06), (w + 0.24, d + 0.24, 0.12), 0, "#5f6a64")
    for s in (-1, 1):
        for k in range(3):
            m.quad("metal_dark", (x + s * (w / 2 + 0.011), y - 0.55, z + h - 0.15 - k * 0.16),
                   (x + s * (w / 2 + 0.011), y + 0.55, z + h - 0.15 - k * 0.16),
                   (x + s * (w / 2 + 0.011), y + 0.55, z + h - 0.24 - k * 0.16),
                   (x + s * (w / 2 + 0.011), y - 0.55, z + h - 0.24 - k * 0.16), "#4c534e")
    m.quad("metal_dark", (x - w / 2 + 0.25, y - d / 2 - 0.011, z + 0.3), (x - w / 2 + 1.15, y - d / 2 - 0.011, z + 0.3),
           (x - w / 2 + 1.15, y - d / 2 - 0.011, z + 2.1), (x - w / 2 + 0.25, y - d / 2 - 0.011, z + 2.1), "#565f59")

# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if cell != "c42_18": return
    r = rng(cell, "details")

    if lod > 1: return
    # worn paths off Zhelezni vrata and Vidul voyvoda to the doors
    path(m, [(6652, 2126), (6668, 2123)])                          # to w245185762
    path(m, [(6667, 2190), (6683, 2191)])                          # to w245185807
    path(m, [(6655, 2160), (6666, 2158)])                          # between the blocks
    path(m, [(6690, 2148), (6702, 2150)])                          # courtyard track
    path(m, [(6712, 2130), (6726, 2128)])                          # between w245185761/764
    path(m, [(6660, 2104), (6672, 2100)])                          # short cut to the car park
    path(m, [(6745, 2085), (6757, 2082)])                          # along the service road
    path(m, [(6700, 2160), (6703, 2172)])                          # yard track between 805/806

    # clothes lines in the back yards
    for a, b in [((6698, 2168), (6704, 2169)), ((6660, 2147), (6666, 2147)),
                 ((6712, 2160), (6718, 2161)), ((6645, 2185), (6651, 2186))]:
        if all(free(x, y, 0.6) for x, y in (a, b)):
            clothesline(m, a, b, r)

    # substation for the shed row by the service road
    if free(6656, 2058, 1.6):
        substation(m, 6656, 2058, r)

# ---------------------------------------------------------------- place
def place(cell):
    if cell != "c42_18": return
    r = rng(cell, "props")
    # bollards along the south edge of the service road, keeping the parking rows clear
    for (x, y) in ((6701.1, 2063.7), (6710.2, 2059.4), (6719.2, 2055.2), (6728.2, 2050.9), (6737.3, 2046.7), (6746.3, 2042.4)):
        if free(x, y, 0.3):
            yield "furniture/bollard", x, y, z_on(x, y), 0, 1.0
    # benches: one by the blocks on Zhelezni vrata, one at the car park edge, one on Vidul voyvoda
    for (x, y, tx, ty) in ((6652, 2112, 6650, 2108), (6674, 2103, 6672, 2098), (6657, 2178, 6660, 2182)):
        if free(x, y, 0.4):
            rot = math.degrees(math.atan2(ty - y, tx - x))
            yield "furniture/bench", x, y, z_on(x, y), rot + r.uniform(-6, 6), 1.0
    # bins by the entrances and the car park
    for (x, y) in ((6686, 2101), (6670, 2107), (6694, 2078), (6663, 2133)):
        if free(x, y, 0.4):
            yield "furniture/bin_steel", x, y, z_on(x, y), r.uniform(0, 360), 1.0
    # containers by the workshops, aligned with the service road
    for i in range(2):
        x, y = 6660.0 + i * 1.7, 2037.0
        if free(x, y, 0.5):
            yield "furniture/container", x, y, z_on(x, y), -25.0 + r.uniform(-4, 4), 1.0