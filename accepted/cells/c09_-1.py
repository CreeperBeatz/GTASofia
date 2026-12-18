"""c09_-1: the "Зеленият остров" park, its playgrounds, and the Avalon yard.

The park already has its paved main path; what it lacks is the everyday
footwear geography - worn grass-cutting loops between the benches, a small
second loop by the west playgrounds, and a round flowerbed at the north
end. Two extra benches and a table serve the Avalon-side grass.
Grass is at 0.06; gravel loops at 0.10, flowerbed soil at 0.12, so all
layers stay 2+ cm apart and visible.
"""
import math
from shapely.geometry import LineString, Point
import shapely
from shapely.affinity import scale as aff_scale
from ks import ground, rng, surfaces

TRAIL_DZ = 0.10          # gravel above the 0.06 grass
GRAVEL = "#d9d5cd"
SOIL_DZ = 0.12
SOIL = "#8a7a63"
FLOWERS = ("#a4453c", "#c2a13f", "#b9b3a6", "#7d4a86", "#c05f3a")   # geraniums, dusty


def _trail(pts, w):
    return LineString(pts).buffer(w / 2, cap_style=1, join_style=1, resolution=4)


def _loop(cx, cy, rx, ry, n, r, wob=0.15):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1 + r.uniform(-wob, wob)
        pts.append((cx + rx * math.cos(a) * k, cy + ry * math.sin(a) * k))
    pts.append(pts[0])
    return pts


def build(cell, m, lod):
    if lod >= 1: return
    r = rng(cell, "park")
    sf = surfaces(cell)
    blocked = shapely.union_all([sf[k] for k in ("tram_bed", "carriageway", "building")
                                 if k in sf and sf[k] is not None]).buffer(0.4)

    def lay(mat, g, dz=TRAIL_DZ, tint=GRAVEL):
        g = g.difference(blocked)
        if g.is_empty: return
        m.drape(mat, g, dz, 2, tint)

    # 1. the big worn loop through the middle of the park, crossing the
    #    paved path twice - exactly where people cut corners
    lay("gravel", _trail(_loop(152, -1670, 21, 20, 16, r), 1.6))

    # 2. small loop by the west playgrounds (playground at 129,-1703 ..
    #    145,-1681), linking towards the mapped path at (111,-1692)
    lay("gravel", _trail(_loop(132, -1656, 8, 7, 12, r, wob=0.2), 1.3))
    lay("gravel", _trail([(126, -1662), (121, -1670), (117, -1680)], 1.2))

    # 3. round flowerbed at the park's north-east corner (180,-1650):
    #    soil disc, kerb ring, ring of standing flower tufts
    cx, cy, rx, ry = 180.0, -1650.0, 7.0, 4.6
    bed = aff_scale(Point(cx, cy).buffer(1.0, resolution=24), rx, ry, origin=(cx, cy))
    m.drape("soil", bed, SOIL_DZ, 2, SOIL)
    # kerb: short vertical quads around the rim
    n = 30
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p0 = (cx + rx * math.cos(a0), cy + ry * math.sin(a0))
        p1 = (cx + rx * math.cos(a1), cy + ry * math.sin(a1))
        z0 = min(ground(*p0), ground(*p1)) + 0.02
        z1 = max(ground(*p0), ground(*p1)) + 0.16
        m.quad("kerb", (*p0, z0), (*p1, z0), (*p1, z1), (*p0, z1))
    # flowers: crossed-quads standing on the soil, muted Sofia-park colours
    rf = rng(cell, "flowers")
    for i in range(26):
        a = 2 * math.pi * i / 26 + rf.uniform(-.08, .08)
        k = rf.uniform(.35, .8)
        fx, fy = cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)
        h = rf.uniform(.18, .3)
        w = rf.uniform(.16, .26)
        z = ground(fx, fy) + SOIL_DZ
        col = rf.choice(FLOWERS)
        for da in (0.0, math.pi / 2):
            dx, dy = math.cos(da) * w, math.sin(da) * w
            m.quad("flat", (fx - dx, fy - dy, z), (fx + dx, fy + dy, z),
                   (fx + dx, fy + dy, z + h), (fx - dx, fy - dy, z + h), color=col)


def place(cell):
    g = ground
    yield "furniture/bench", 128, -1668, g(128, -1668), -100, 1.0
    yield "furniture/bench", 160, -1650, g(160, -1650), -110, 1.0
    yield "furniture/bench", 185, -1645, g(185, -1645), -135, 1.0
    yield "furniture/picnic_table", 150, -1636, g(150, -1636) + 0.13, 0, 1.0   # on pavement
    yield "furniture/bench", 58, -1700, g(58, -1700), 90, 1.0
    yield "furniture/bench", 56, -1690, g(56, -1690), 0, 1.0
