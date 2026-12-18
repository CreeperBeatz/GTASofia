"""c01_44 - Obelya 1, the old village core south of the Vladayska curve.

The map gives this cell 42 low houses, 23 garages and sheds and one park
(leisure=park) with a monument to Dmitry Likhachev on its west side.  The
ground modules lay the grass, the L-shaped paved path, the four playgrounds
and the three table-tennis pitches (sport=table_tennis - the pitch module
draws nothing but grass for those).  What this cell file adds is everything
that makes the park read as a lived-in Sofia park rather than mown lawn:

  - the monument plaza: a paving-slab ellipse with a low kerb around it,
    the statue prop stands on it, its east edge meets the N-S path;
  - four flowerbeds (soil + kerb + flower clumps) at the entrances;
  - worn desire-lines (thin soil ribbons) from the bus stop and the
    playgrounds to the tables, the fountain and the path ends;
  - three real table-tennis tables on small concrete pads, on the mapped
    pitches;
  - a gravel pad for the fountain prop at the north end of the path;
  - clotheslines with hanging laundry in the garage yards to the south.

lod 1 draws nothing: from 140-700 m the park is plain grass and paths.
"""
import math
from shapely.geometry import Polygon, Point
from ks import ground, rng

# ---------------------------------------------------------------- constants
PLAZA = (-1515.0, 7290.6, 4.5, 3.4)          # cx, cy, rx, ry of the monument plaza
PLAZA_DZ = .15                               # plaza 2 cm above the path (0.13)
SOIL_DZ = .08                                # flowerbed soil, 2 cm above grass
LINE_DZ = .09                                # worn desire-lines and gravel pads
BED_KERB_H = .14                             # low kerb around the flowerbeds
PAD_DZ = .10                                 # table-tennis concrete pad
TT_PAD = (2.4, 3.8)                          # pad size x, y
TABLE_W, TABLE_L, TABLE_H = 1.525, 2.74, .76

BEDS = [                                     # cx, cy, wx, wy, rotation deg
    (-1503.0, 7286.5, 2.4, 1.8, 0),          # west path, by the plaza
    (-1501.2, 7281.0, 3.2, 1.6, 8),          # south entrance, by the bus stop
    (-1484.5, 7303.0, 2.4, 1.6, -6),         # east, by the benches
    (-1506.9, 7315.8, 2.0, 1.6, 4),          # west of the big playground
]
DESIRES = [                                  # worn soil lines, width
    ([(-1509.6, 7275.2), (-1508.0, 7274.6), (-1506.6, 7274.4)], 1.2),   # path end -> bus stop
    ([(-1505.5, 7275.0), (-1499.0, 7279.0), (-1493.5, 7284.0), (-1490.5, 7290.0), (-1490.0, 7296.2)], 1.4),  # bus stop -> E-W path
    ([(-1490.5, 7329.0), (-1497.0, 7335.0), (-1504.0, 7341.0), (-1509.0, 7345.0)], 1.2),  # playground -> N path
    ([(-1488.5, 7287.5), (-1497.0, 7295.0), (-1505.0, 7303.0), (-1512.0, 7309.0), (-1516.5, 7312.5)], 1.1),  # benches -> table 1
    ([(-1493.0, 7300.0), (-1500.0, 7308.0), (-1503.5, 7314.5), (-1504.2, 7317.5)], 1.0),  # -> table 2
    ([(-1497.0, 7306.0), (-1505.0, 7315.0), (-1512.0, 7324.0), (-1515.0, 7327.5)], 1.0),  # table 1 -> table 3
    ([(-1511.6, 7348.8), (-1513.5, 7349.0), (-1515.6, 7349.4)], 1.0),   # N path -> fountain
]
PITCHES = [(-1517.3, 7313.8), (-1504.2, 7319.1), (-1515.15, 7328.65)]   # mapped table-tennis pitches
FOUNTAIN = (-1516.8, 7349.5)                 # fountain prop, gravel pad below
FOUNT_W = 4.4                                # clothesline: cx, cy, rotation, length
LINES_YARD = [(-1492.5, 7226.0, 0.06, 4.6), (-1479.5, 7228.0, -0.10, 5.0), (-1448.5, 7226.0, 1.62, 4.4)]

FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]
CLOTH = ["#8d9aa8", "#a89f8d", "#9a8f9e", "#7f8d7a", "#b0a894", "#a3826e", "#96726a"]


# ---------------------------------------------------------------- helpers (cells stand alone)
def _dbl(m, mat, A, B, C, D, color=None):
    """Double-sided quad: A, B on top, C under B, D under A."""
    m.tri(mat, [A, B, C, A, C, D, C, B, A, D, C, A], None, color)


def _clump(m, x, y, z, w, h, color):
    """Two crossed double-sided quads: a coloured flower clump."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        _dbl(m, "plastic", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


def _ellipse(cx, cy, rx, ry, n=26, wob=.05, r=None):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1 + (wob * (r.random() * 2 - 1) if r else 0)
        pts.append((cx + rx * math.cos(a) * k, cy + ry * math.sin(a) * k))
    return Polygon(pts)


def _bedpoly(cx, cy, wx, wy, ang, r, n=14, wob=.10):
    """Rounded-rectangle flowerbed outline with a little wobble."""
    ca, sa = math.cos(ang), math.sin(ang); pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        x = wx / 2 * math.copysign(abs(c) ** .7, c) * (1 + wob * (r.random() * 2 - 1))
        y = wy / 2 * math.copysign(abs(s) ** .7, s) * (1 + wob * (r.random() * 2 - 1))
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return Polygon(pts)


def _bed(m, cx, cy, wx, wy, ang_deg, r):
    g = _bedpoly(cx, cy, wx, wy, math.radians(ang_deg), r)
    m.drape("soil", g, SOIL_DZ, 2.0)
    m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, BED_KERB_H), (-.05, BED_KERB_H)],
            list(g.exterior.coords), closed=True, z=lambda xs, ys: ground(xs, ys), caps=False)
    inner = g.buffer(-.22)
    x0, y0, x1, y1 = inner.bounds
    for _ in range(max(6, min(16, int(g.area * 2.4)))):
        for _ in range(6):
            px, py = r.uniform(x0, x1), r.uniform(y0, y1)
            if inner.contains(Point(px, py)): break
        else:
            continue
        _clump(m, px, py, ground(px, py) + SOIL_DZ, r.uniform(.5, .9), r.uniform(.2, .38), r.choice(FLOWERS))


def _table(m, cx, cy):
    """A table-tennis table on its concrete pad: top, lines, net, legs."""
    hw, hl = TT_PAD[0] / 2, TT_PAD[1] / 2
    m.drape("concrete", Polygon([(cx - hw, cy - hl), (cx + hw, cy - hl), (cx + hw, cy + hl), (cx - hw, cy + hl)]),
            PAD_DZ, 2.0, "#a8a5a0")
    zg = ground(cx, cy) + PAD_DZ                      # pad top
    top = zg + TABLE_H
    m.box("plastic", (cx, cy, top - .015), (TABLE_W, TABLE_L, .03), color="#3f6b80")
    m.box("marking", (cx, cy, top + .003), (.04, TABLE_L - .04, .006), color="#e3e1da")
    for sy in (-1, 1):
        m.box("marking", (cx, cy + sy * (TABLE_L / 2 - .04), top + .003), (TABLE_W - .03, .04, .006), color="#e3e1da")
    for sx in (-1, 1):                                # net posts, mesh, white tape
        m.tube("metal_dark", [(cx + sx * .79, cy, zg), (cx + sx * .79, cy, zg + .92)], .016, 5, "#3a3a3a")
    m.box("fabric", (cx, cy, zg + .865), (1.56, .01, .13), color="#2e2e2c")
    m.box("marking", (cx, cy, zg + .938), (1.58, .014, .016), color="#e6e4dc")
    for sx in (-1, 1):                                # legs and under-top rails
        for sy in (-1, 1):
            m.box("metal_dark", (cx + sx * .58, cy + sy * 1.12, zg + .365), (.05, .05, .73), color="#4a4f52")
    for sy in (-1, 1):
        m.box("metal_dark", (cx, cy + sy * 1.12, zg + .70), (1.16, .04, .05), color="#4a4f52")


def _clothesline(m, cx, cy, ang, L, r):
    """Two posts, a sagging wire and a few pieces of hanging laundry."""
    ca, sa = math.cos(ang), math.sin(ang)
    ax, ay = cx - ca * L / 2, cy - sa * L / 2
    bx, by = cx + ca * L / 2, cy + sa * L / 2
    H = 2.05 + .1 * r.random()
    sag = .14 + .08 * r.random()
    za, zb = ground(ax, ay), ground(bx, by)
    for px, py, pz in ((ax, ay, za), (bx, by, zb)):
        m.tube("metal_dark", [(px, py, pz - .02), (px, py, pz + H)], .028, 5, "#5a5f63")
    P = lambda t: (ax + (bx - ax) * t, ay + (by - ay) * t,
                   za + (zb - za) * t + H - sag * math.sin(math.pi * t))
    m.tube("metal_dark", [P(k / 8) for k in range(9)], .006, 4, "#3f4347")
    for _ in range(2 + int(r.random() * 2.4)):
        t = r.uniform(.12, .88)
        w = .5 + .35 * r.random(); h = .6 + .3 * r.random()
        dt = w / (2 * L)
        p1, p2 = P(max(0.0, t - dt)), P(min(1.0, t + dt))
        side = (.04 + .05 * r.random()) * (1 if r.random() < .5 else -1)
        nx, ny = -sa * side, ca * side
        _dbl(m, "fabric", p1, p2, (p2[0] + nx, p2[1] + ny, p2[2] - h), (p1[0] + nx, p1[1] + ny, p1[2] - h),
             r.choice(CLOTH))


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod: return                                     # lod 1+: the park is plain grass and paths
    r = rng(cell, "park")
    # 1. monument plaza around the statue
    plaza = _ellipse(*PLAZA, r=r)
    m.drape("paving_slab", plaza, PLAZA_DZ, 2.0)
    m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, PLAZA_DZ), (-.05, PLAZA_DZ)],
            list(plaza.exterior.coords), closed=True, z=lambda xs, ys: ground(xs, ys), caps=False)
    # 2. flowerbeds at the entrances
    for bed in BEDS:
        _bed(m, *bed, r)
    # 3. worn desire-lines
    for pts, w in DESIRES:
        m.ribbon("soil", pts, w, lambda xs, ys: ground(xs, ys) + LINE_DZ)
    # 4. table-tennis tables on the mapped pitches
    for cx, cy in PITCHES:
        _table(m, cx, cy)
    # 5. gravel pad under the fountain prop
    m.drape("gravel", _ellipse(FOUNTAIN[0], FOUNTAIN[1], 1.9, 1.9, n=18, wob=.06), LINE_DZ, 2.0)
    # 6. clotheslines in the garage yards
    for cx, cy, ang, L in LINES_YARD:
        _clothesline(m, cx, cy, ang, L, r)


# ---------------------------------------------------------------- place
def place(cell):
    g = lambda x, y, dz=.06: ground(x, y) + dz
    # fountain at the north end of the path, on its gravel pad
    yield "furniture/fountain", FOUNTAIN[0], FOUNTAIN[1], g(*FOUNTAIN, .09), 0, 1.0
    # benches: by the plaza, by the E-W path, by the shelter, by the fountain
    yield "furniture/bench", -1507.4, 7294.6, g(-1507.4, 7294.6), 210, 1.0
    yield "furniture/bench", -1497.8, 7295.6, g(-1497.8, 7295.6), 78, 1.0
    yield "furniture/bench", -1506.6, 7310.6, g(-1506.6, 7310.6), 33, 1.0
    yield "furniture/bench", -1508.8, 7346.5, g(-1508.8, 7346.5), 159, 1.0
    # bins: at the path junction and by the shelter
    yield "furniture/bin_steel", -1508.2, 7295.9, g(-1508.2, 7295.9), 0, 1.0
    yield "furniture/bin_steel", -1505.4, 7306.4, g(-1505.4, 7306.4), 0, 1.0
    # park map board at the big playground's south-west corner
    yield "furniture/info_board", -1495.9, 7306.9, g(-1495.9, 7306.9), 270, 1.0
    # garden tables in the garage yards
    yield "furniture/picnic_table", -1496.5, 7227.5, g(-1496.5, 7227.5), 25, 1.0
    yield "furniture/picnic_table", -1469.0, 7221.5, g(-1469.0, 7221.5), 110, 1.0
    # shrubs and a thuja along the park edges
    yield "trees/shrub", -1507.2, 7278.0, g(-1507.2, 7278.0), 0, .9
    yield "trees/thuja", -1507.9, 7302.0, g(-1507.9, 7302.0), 0, .55
    yield "trees/shrub_b", -1486.0, 7330.5, g(-1486.0, 7330.5), 0, .8
    yield "trees/shrub_b", -1503.2, 7336.5, g(-1503.2, 7336.5), 0, .7
    yield "trees/shrub", -1444.8, 7293.2, g(-1444.8, 7293.2), 0, .85
    yield "trees/shrub", -1485.5, 7341.5, g(-1485.5, 7341.5), 0, .8