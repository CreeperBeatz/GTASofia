"""Cell c44_-9 (Младост 2 north edge: the long blk.224 slab, the 17-storey blk.56 tower,
the post-2007 blk.262 with its shop base, the row of shop pavilions and car washes on the
service lane, McDonald's and the two bus stops of the metro): worn paving in the courts and
in front of the shops, a little paved plaza at the tower, clothes lines in the blk.224
court, benches and bins where the point list has none."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13
APRON_Z = 0.11
UNPAVE_Z = 0.08

# worn paved ribbons: polyline, width, material, base tint
PATHS = [
    # blk.224 south court: west walk between the stairwells (the car wash row breaks it to the east)
    ([(7022, -3373), (7032, -3376), (7042, -3380), (7049, -3380.5), (7056, -3381.5)], 1.6, "paving_slab", "#c6c2b8"),
    # blk.224 south court: east walk past the car wash row
    ([(7094, -3387.5), (7104, -3388), (7114, -3389)], 1.8, "paving_slab", "#c5c1b7"),
    # shop pavilions west end, in front of w314994649 / w314994650 / w314994653
    ([(7061, -3345), (7066, -3345.5), (7070, -3346.5)], 1.6, "paving_slab", "#c9c5bb"),
    # shop pavilions east of the lane crossing, in front of w1222510110 / w314994650
    ([(7093, -3355), (7098, -3356), (7103, -3358), (7106, -3362), (7108, -3366)], 1.6, "paving_slab", "#c5c1b7"),
    # McDonald's terrace front (w166110023), along its open north-east strip
    ([(7145, -3340.5), (7150, -3341.5), (7155, -3343), (7160, -3344.5), (7164, -3346)], 1.6, "paving_slab", "#ccc8be"),
    # tower blk.56 plaza: the strip between its south wall and the Lyapchev pavement
    ([(7156, -3215), (7164, -3216), (7172, -3215), (7180, -3216)], 2.0, "paving_slab", "#c8c4ba"),
]
# dirt link through the grass strip south of blk.224, into the west court walk
DIRT = ([(7010, -3368), (7015, -3370.5), (7020, -3373)], 1.8, "gravel", "#c3b9a3")

# concrete aprons in front of the car wash (w1055101798) and the tyre shop (w437076283)
APRONS = [
    ((7072.0, -3362.0), (7090.0, -3358.5)),
    ((7071.0, -3327.0), (7082.0, -3324.0)),
]

CLOTHESLINES = [
    ((7032.0, -3377.5), (7038.0, -3377.5)),   # blk.224 court, by the west walk
    ((7062.0, -3386.0), (7068.0, -3388.0)),   # blk.224 court, east
]

HUTS = [
    (7048.0, -3395.5, 8),     # blk.224 court, middle
    (7106.0, -3390.0, -12),   # blk.224 court, east end
]

FABRIC = ("#8a8172", "#767e86", "#84786c", "#68746c", "#7c6f67", "#948e80")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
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
    for t in sorted((r.uniform(0.22, 0.40), r.uniform(0.55, 0.75))):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        wf = r.uniform(0.45, 0.72)
        top1 = tuple(top0[k] + (b[k] - a[k]) * wf for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        mid0 = tuple(top0[k] + (bot0[k] - top0[k]) * 0.55 for k in range(3))
        mid1 = tuple(top1[k] + (bot1[k] - top1[k]) * 0.55 for k in range(3))
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (mid1[0] + ox, mid1[1] + oy, mid1[2]),
                   (mid0[0] + ox, mid0[1] + oy, mid0[2]), col)
            m.quad("fabric",
                   (mid0[0] + ox, mid0[1] + oy, mid0[2]),
                   (mid1[0] + ox, mid1[1] + oy, mid1[2]),
                   (bot1[0] + ox + nx * 0.06, bot1[1] + oy + ny * 0.06, bot1[2]),
                   (bot0[0] + ox + nx * 0.06, bot0[1] + oy + ny * 0.06, bot0[2]), col)


def _hut(m, x, y, rot, r):
    gz = ground(x, y)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def P(u, v):
        return (x + u * c - v * s, y + u * s + v * c)
    m.box("concrete", (*P(0, 0), gz + 0.12), (2.6, 1.6, 0.24), rot)
    m.box("metal", (*P(0, 0), gz + 1.15), (2.4, 1.4, 1.9), rot, color="#8d9194")
    for u in (-0.7, 0.7):
        a, b = P(u - 0.35, 0.71), P(u + 0.35, 0.71)
        m.quad("metal_dark", (*a, gz + 1.5), (*b, gz + 1.5), (*b, gz + 1.75), (*a, gz + 1.75))
    m.box("metal_dark", (*P(0.15, -0.71), gz + 0.95), (0.85, 0.05, 1.45), rot)
    for u in (-0.7, 0.7):
        m.box("metal_dark", (*P(u, -0.71), gz + 1.62), (0.7, 0.05, 0.25), rot)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    _ribbon(m, DIRT[0], DIRT[1], DIRT[2], DIRT[3], UNPAVE_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if not fine:
        return
    for (x0, y0), (x1, y1) in APRONS:
        g = shapely.box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
        m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
        for _ in range(2):
            cx = r.uniform(min(x0, x1) + 0.4, max(x0, x1) - 0.4)
            cy = r.uniform(min(y0, y1) + 0.4, max(y0, y1) - 0.4)
            s = r.uniform(0.3, 0.8)
            m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                    APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
    for p0, p1 in CLOTHESLINES:
        _clothesline(m, p0, p1, r)
    for x, y, rot in HUTS:
        _hut(m, x, y, rot, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", 7007.0, -3395.0, 70),     # blk.224 court, under tree (7005.9,-3396.6)
        ("furniture/bench_iron", 7061.0, -3350.0, 200),    # shop row, west end
        ("furniture/bench_iron", 7136.6, -3336.0, 250),    # under tree (7135.6,-3337)
        ("furniture/bench_iron", 7161.2, -3333.6, 260),    # under tree (7160.3,-3334.7)
        ("furniture/bench", 7162.0, -3213.2, 90),          # tower plaza, between wall and walk
        ("furniture/bench", 7179.0, -3213.2, 90),          # tower plaza, between wall and walk
        ("furniture/bin_steel", 7040.0, -3380.0, 0),       # blk.224 stairwell head
        ("furniture/bin_steel", 7080.0, -3384.0, 30),      # blk.224 court middle
        ("furniture/bin_steel", 7104.0, -3388.0, 0),       # blk.224 court east
        ("furniture/bin_steel", 7170.5, -3213.2, 0),       # tower plaza, by the wall
        ("furniture/container", 7036.0, -3381.0, 8),       # waste point for the court
        ("furniture/container", 7037.6, -3381.4, 8),
        ("furniture/bike_rack", 7164.0, -3218.8, 90),      # tower plaza, south end
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()