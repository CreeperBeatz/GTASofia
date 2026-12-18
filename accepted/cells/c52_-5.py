"""Cell c52_-5 (Druzhba 2, north end along Obikolna): the courts between the
624-640 block row and the tower / car-repair / 119 buildings get worn paving
ribbons, the tower court and the 627-625 court get clothes lines strung between
the blocks, and the car repair (w595422728) gets a concrete apron with oil
stains.  The east side (201B wing) only gets an entrance apron by the parking.
Nothing tall near a carriageway, nothing inside a footprint."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng
from ks import roads as R

PAVE_Z = 0.13        # worn paving, same as a pavement
DIRT_Z = 0.08        # dirt court path, above the 0.06 grass
APRON_Z = 0.13       # concrete apron

# courtyard ribbons: polyline, width, material, base tint
PATHS = [
    # along the west face of the tower (r21905935), from the service road to blk.119
    ([(8680, -2570), (8682, -2550), (8684, -2530), (8690, -2510), (8700, -2498)], 2.0, "paving_slab", "#c6c2b8"),
    # tower south court -> car repair apron
    ([(8688, -2528), (8705, -2530), (8725, -2532), (8740, -2536)], 1.8, "paving_slab", "#c9c5bb"),
    # blk.628 / 627 link and on down the row
    ([(8640, -2518), (8636, -2500), (8628, -2490), (8622, -2472)], 1.8, "paving_slab", "#c4c0b6"),
    # 625 -> 624 court (west row continues out of the cell)
    ([(8622, -2472), (8615, -2455), (8605, -2442)], 1.6, "paving_slab", "#c6c2b8"),
    # court east of blk.627, between it and the tower
    ([(8650, -2505), (8655, -2495), (8662, -2488), (8672, -2484)], 1.6, "gravel", "#c3b9a3"),
]

# entrance apron for the car repair, west of w595422728 [8742,-2556 .. 8753,-2537]
APRONS = [((8734.0, -2554.0), (8742.0, -2539.0))]

# apron by the 201B wing entrance (w1308458694), west of the building, on the parking side
EAST_APRONS = [((8774.0, -2460.0), (8781.0, -2412.0))]

CLOTHESLINES = [
    ((8675.5, -2558.0), (8683.0, -2552.0)),   # tower court, between 629 and the tower
    ((8650.0, -2495.0), (8656.0, -2490.0)),   # court east of blk.627
    ((8660.0, -2500.0), (8666.0, -2495.5)),   # the same court, second line
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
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
        col = r.choice(patch_cols)
        m.drape(mat, poly, dz + 0.02, 2, col)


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
        top1 = tuple(top0[k] + (b[k] - top0[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        cols = DIRT_DARK + DIRT_LIGHT if mat == "gravel" else PATCH_DARK + PATCH_LIGHT
        dz = DIRT_Z if mat == "gravel" else PAVE_Z
        _ribbon(m, pts, w, mat, tint, dz, step, r, fine, cols)
    if fine:
        for (x0, y0), (x1, y1) in APRONS + EAST_APRONS:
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


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", 8718.0, -2563.0, 15),    # tower court, under the trees (8720,-2574)
        ("furniture/bench", 8652.0, -2497.0, 80),         # court east of blk.627
        ("furniture/bin_steel", 8678.0, -2545.0, 0),      # tower west path head
        ("furniture/bin_steel", 8646.0, -2523.0, 40),     # blk.628 corner
        ("furniture/bin_steel", 8618.0, -2472.0, 0),      # 625 / 627 court
        ("furniture/bike_rack", 8698.0, -2497.0, 90),     # blk.119 front
        ("furniture/bollard", 8736.0, -2540.0, 0),        # car repair apron edge
        ("furniture/bollard", 8736.0, -2551.0, 0),
        ("furniture/bench", 8787.0, -2466.0, 90),         # east parking, by the tree (8790,-2470)
        ("furniture/trashbag", 8737.5, -2538.0, 0),       # car repair yard
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()