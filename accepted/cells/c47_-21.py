"""Cell c47_-21 (Младост 4 - юг, west part): worn paved paths from the бл.474 door
north through the court strip, a long worn walk east of the residential lane along
the south face of бл.480 (north of the multi-sport pitch), a gravel link from the
бл.469 doors to the playground shelter and on to the service road, concrete aprons
in front of the two garage sheds, and a clothes line in the 474/480 court.
Nothing in the lanes, nothing inside a building."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
UNPAVE_Z = 0.10      # dirt: above the 0.06 grass, below the pavement
APRON_Z = 0.13

# courtyard / link ribbons: polyline, width, material, base tint
PATHS = [
    # blk.474 east door -> north through the strip between the block and the lane
    ([(7657, -5764), (7660, -5755), (7661, -5746), (7661, -5737)], 1.8, "paving_slab", "#c7c3b9"),
    # east of the lane: along the south face of blk.480, north of the pitch
    ([(7675, -5743), (7683, -5738), (7692, -5734), (7700, -5732), (7718, -5733), (7736, -5734), (7752, -5733)], 1.8, "paving_slab", "#c4c0b6"),
    # blk.469 doors -> playground / shelter (worn dirt, people cut this corner)
    ([(7731, -5643), (7717, -5640), (7703, -5638), (7689, -5637)], 1.7, "gravel", "#c3b9a3"),
    # shelter -> the service road north (short worn link through the trees)
    ([(7681.5, -5634.5), (7682, -5628.5)], 1.6, "gravel", "#c3b9a3"),
]

# concrete aprons in front of the garage sheds
APRONS = [
    ((7642.0, -5722.0), (7656.5, -5718.5)),   # w463341539 car repair, south side
    ((7788.0, -5721.0), (7798.0, -5716.8)),   # w463341540, south side, clear of the road stub
]

CLOTHESLINES = [
    ((7737.5, -5737.0), (7742.5, -5736.2)),   # blk.480 court, between the two trees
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
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L          # line normal, for the cloth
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
        top1 = (top0[0] + (b[0] - a[0]) * 0.55, top0[1] + (b[1] - a[1]) * 0.55, top0[2])
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):                  # two faces 3 cm apart, no flicker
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
        _ribbon(m, pts, w, mat, tint, PAVE_Z if mat != "gravel" else UNPAVE_Z, step, r,
                fine, PATCH_DARK + PATCH_LIGHT if mat != "gravel" else DIRT_DARK + DIRT_LIGHT)
    if fine:
        for (x0, y0), (x1, y1) in APRONS:
            g = shapely.box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
            m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
            for _ in range(2):                        # oil stains and patched pours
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
        ("furniture/bench_iron", 7688.0, -5639.5, 160),   # playground, facing the shelter
        ("furniture/bench", 7706.0, -5650.0, 250),        # under the tree (7709,-5652)
        ("furniture/bench_iron", 7738.0, -5742.0, 90),    # west edge of the multi-sport pitch
        ("furniture/bin_steel", 7657.5, -5763.0, 40),     # blk.474 east door
        ("furniture/bike_rack", 7695.5, -5732.5, 90),     # by the blk.480 court walk
        ("furniture/bollard", 7659.8, -5737.3, 0),        # path head, west side
        ("furniture/bollard", 7662.2, -5737.3, 0),        # path head, east side
        ("furniture/bollard", 7659.2, -5762.0, 0),        # path by the blk.474 door
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()