"""Cell c-11_02 (kv. Karpuzhica, between Burya and Stefan Peshev): the four
Burya row houses get gravel driveway aprons up to the service street, a worn
dirt footway runs from the pavement head past both bus stops to the cafe
"Sandi", another worn ribbon ties the camp service road (c-12_02) into the
pavement, and clothes lines stand in the open yard to the south.
Nothing tall goes near a carriageway or into a building footprint."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.12        # worn footway above terrain, just under the pavement 0.13
APRON_Z = 0.14       # gravel driveway, above the 0.06 yard

# worn footways: polyline, width, material, dz
PATHS = [
    # pavement head -> bus stop 1 -> bus stop 2 -> north of the cafe
    ([(-3900.0, -1036.8), (-3885.0, -1034.5), (-3870.0, -1034.0),
      (-3858.0, -1033.0), (-3852.5, -1032.5)], 1.8, "soil", PAVE_Z - 0.01),
    # camp service road (cell edge) -> along its south side -> pavement head
    ([(-3998.5, -1033.5), (-3985.0, -1034.0), (-3970.0, -1034.2),
      (-3957.0, -1034.4), (-3952.5, -1036.0), (-3950.8, -1037.3)], 1.8, "gravel", PAVE_Z),
    # cafe south side, short spur into the house pocket
    ([(-3861.5, -1058.0), (-3858.5, -1063.0), (-3855.8, -1068.0)], 1.6, "soil", PAVE_Z - 0.02),
    # from the c-12_01 shop footway up through the open yard
    ([(-3991.0, -1201.0), (-3989.0, -1192.0), (-3987.5, -1185.0)], 1.6, "soil", PAVE_Z),
]

# gravel driveway aprons from the Burya 1-4 east ends to the service street
APRONS = [
    ((-3965.2, -1118.5), (-3959.8, -1108.5)),   # Burya 1
    ((-3962.2, -1096.5), (-3957.2, -1084.5)),   # Burya 2
    ((-3960.8, -1074.5), (-3955.8, -1061.5)),   # Burya 3
    ((-3958.2, -1051.0), (-3953.8, -1038.0)),   # Burya 4
    ((-3895.2, -1119.0), (-3889.5, -1113.8)),   # small pad by the utility house
]

# clothes lines in the back yards: (p0, p1)
LINES = [
    ((-3886.0, -1166.0), (-3880.0, -1163.0)),   # open yard in the south, west
    ((-3853.0, -1100.0), (-3848.5, -1096.5)),   # pocket north of Peshev 13
    ((-3848.0, -1048.0), (-3843.5, -1046.0)),   # between the cafe and the houses
    ((-3876.0, -1169.0), (-3870.0, -1166.0)),   # open yard in the south, east
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2",
          "#84919d", "#9c5a48", "#6f7a68")
DIRT_DARK = ("#b0a48e", "#a89c86", "#9c9078")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")
GRAVEL_DARK = ("#b4ab97", "#a89f8b")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, None)
    if not patches:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _apron(m, box, r, fine):
    (x0, y0), (x1, y1) = box
    g = shapely.box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
    m.drape("gravel", g, APRON_Z, 4 if fine else 8, None)
    if fine:
        for _ in range(2):                      # oil stains and worn patches
            cx = r.uniform(min(x0, x1) + 0.4, max(x0, x1) - 0.4)
            cy = r.uniform(min(y0, y1) + 0.4, max(y0, y1) - 0.4)
            s = r.uniform(0.4, 1.1)
            poly = shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7).intersection(g)
            if poly.is_empty or poly.area < 0.4:
                continue
            m.drape("gravel", poly, APRON_Z + 0.02, 2, r.choice(GRAVEL_DARK))


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        fold = r.uniform(0.06, 0.16) * r.choice((1, -1))   # shallow V-fold down the middle
        mid_t = ((top0[0] + top1[0]) / 2, (top0[1] + top1[1]) / 2, (top0[2] + top1[2]) / 2)
        mid_b = ((bot0[0] + bot1[0]) / 2 + nx * fold, (bot0[1] + bot1[1]) / 2 + ny * fold,
                 (bot0[2] + bot1[2]) / 2 - r.uniform(0.0, 0.08))
        for off in (0.015, -0.015):              # two faces 3 cm apart, no flicker
            ox, oy = nx * off, ny * off
            for q in ((top0, mid_t, mid_b, bot0), (mid_t, top1, bot1, mid_b)):
                m.quad("fabric",
                       (q[0][0] + ox, q[0][1] + oy, q[0][2]),
                       (q[1][0] + ox, q[1][1] + oy, q[1][2]),
                       (q[2][0] + ox, q[2][1] + oy, q[2][2]),
                       (q[3][0] + ox, q[3][1] + oy, q[3][2]), col)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, dz in PATHS:
        _ribbon(m, pts, w, mat, dz, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    for box in APRONS:
        _apron(m, box, r, fine)
    if fine:
        for p0, p1 in LINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", -3893.0, -1031.8, 165),   # bus stop 1, faces the road
        ("furniture/bin_steel", -3891.2, -1033.2, 0),      # bus stop 1
        ("furniture/bench", -3849.2, -1031.6, 195),        # bus stop 2
        ("furniture/bin_steel", -3859.0, -1060.0, 30),     # end of the cafe spur
        ("trees/shrub", -3868.6, -1042.5, 0),              # cafe west corner
        ("trees/shrub", -3846.5, -1032.2, 0),              # strip north of the low house
        ("trees/shrub", -3894.3, -1030.2, 0),              # bus stop 1 side
        ("trees/shrub", -3849.5, -1032.4, 0),              # strip north of the low house
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.9 + 0.25 * r.random()