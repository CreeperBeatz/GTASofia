"""Cell c-12_02 (the old camp yards, Gorna banya south-east): the cafe "Sandi"
gets a gravel forecourt with picnic tables on its east corner, the small sheds
by the service road get a concrete working apron, the big hall a gravel pad on
its open side, and two worn dirt footways tie the camp tracks and the cafe into
the footway network that runs east into c-11_02. Military-looking, kept spare."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng

YARD_Z = 0.13        # gravel / concrete pads above the 0.06 yard
PATH_Z = 0.10        # worn dirt footway

# gravel and concrete pads: kind, geometry builder key, box or centre+radius
PADS = [
    ("gravel", ("cafe",)),        # forecourt east of the cafe, circle
    ("gravel", ("hall",)),        # pad east of the big hall
    ("concrete", ("sheds",)),     # working apron north of the small sheds
]

# worn footways: polyline, width
PATHS = [
    # forecourt -> east to the cell edge, where c-11_02 takes it on
    # (the round cap reaches ~1 m past the end point, so stop at -3999.4)
    ([(-4014.0, -1036.0), (-4005.0, -1035.0), (-3999.4, -1033.4)], 2.0),
    # the old N-S camp path -> north of the cafe -> down to the forecourt
    ([(-4129.0, -1028.0), (-4100.0, -1029.0), (-4078.0, -1030.0),
      (-4062.0, -1026.0), (-4052.0, -1016.0), (-4042.0, -1012.0),
      (-4033.0, -1016.0), (-4027.0, -1022.0), (-4027.0, -1030.0)], 2.0),
    # hall pad -> south -> forecourt
    ([(-4023.0, -1110.0), (-4021.0, -1090.0), (-4024.0, -1065.0),
      (-4026.0, -1048.0), (-4024.0, -1042.0)], 1.8),
]

# clothes line behind the lone house in the camp
LINES = [
    ((-4036.5, -1087.0), (-4031.5, -1085.5)),
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#b9a8a0", "#d3cec2",
          "#84919d", "#9c5a48", "#6f7a68")
DIRT_DARK = ("#b0a48e", "#a89c86", "#9c9078")
GRAVEL_DARK = ("#b4ab97", "#a89f8b")
CONC_DARK = ("#8f8b83", "#9d998f")


def _pad_geom(key):
    """The pad shapes, from the map footprints."""
    if key == ("cafe",):
        return [Point(-4021.0, -1036.0).buffer(7.5, resolution=6)]
    if key == ("hall",):
        return [shapely.box(-4027.5, -1148.0, -4020.0, -1112.0)]
    if key == ("sheds",):
        return [shapely.box(-4006.0, -1035.5, -3998.3, -1030.5)]
    return []


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, dz, step, r, patches, patch_cols):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape("soil", g, dz, step, None)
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
        m.drape("soil", poly, dz + 0.02, 2, r.choice(patch_cols))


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
        for off in (0.015, -0.015):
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
    r = rng(cell, "camp")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w in PATHS:
        _ribbon(m, pts, w, PATH_Z, step, r, fine, DIRT_DARK)
    for kind, key in PADS:
        for g in _pad_geom(key):
            m.drape(kind, g, YARD_Z, step, "#a9a59d" if kind == "concrete" else None)
            if fine:
                cols = CONC_DARK if kind == "concrete" else GRAVEL_DARK
                x0, y0, x1, y1 = g.bounds
                for _ in range(2):
                    cx = r.uniform(x0 + 0.4, x1 - 0.4)
                    cy = r.uniform(y0 + 0.4, y1 - 0.4)
                    s = r.uniform(0.4, 1.2)
                    poly = shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7).intersection(g)
                    if poly.is_empty or poly.area < 0.4:
                        continue
                    m.drape(kind, poly, YARD_Z + 0.02, 2, r.choice(cols))
    if fine:
        for p0, p1 in LINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/picnic_table", -4019.0, -1040.5, 30),    # cafe forecourt
        ("furniture/picnic_table", -4020.5, -1030.5, -60),   # cafe forecourt
        ("furniture/bench", -4015.5, -1036.0, 185),          # forecourt, faces the cafe
        ("furniture/bin_steel", -4024.5, -1041.5, 0),        # forecourt corner
        ("furniture/container", -4007.0, -1024.5, 20),       # by the small sheds
        ("furniture/container_green", -4008.0, -1008.0, 200),
        ("furniture/trashbag", -4006.2, -1022.6, 0),
        ("furniture/trashbag", -3998.6, -1015.8, 0),
        ("trees/shrub", -4014.5, -1043.5, 0),                # forecourt flank
        ("trees/shrub", -4027.5, -1027.5, 0),                # forecourt flank
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.9 + 0.25 * r.random()