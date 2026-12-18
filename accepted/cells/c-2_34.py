"""Cell c-2_34 - the north-west tail of Lyulin: the gravel lane of 332-ра
through the 1970s village, the garage cooperative squeezed between the
houses and 329-та, and the slabs climbing toward bul. Slivnica.

What this file adds is the worn layer the village wore into itself: a gravel
path in the pocket of ground north of 332-ра where the laundry hangs, a
second spur down into the court of the garage cooperative, and a concrete
apron where the garage doors open.  Nothing tall goes near a carriageway or
into a footprint; benches and bins stand on the grass beside the paths.
"""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

GRAVEL_Z = 0.10       # unpaved path: above the 0.06 grass, below the pavement
APRON_Z = 0.13        # concrete apron, same as a pavement

# The village has no open street left: the houses and the garage rows fill
# everything between 329-та and 328-ма, and 332-ра cuts diagonally across
# what is left.  What is open is the pocket of ground north of the road by
# w1244074266, the court of the garage cooperative south of it, and the
# broad empty plot east of the last house row, between it and 328-ма.  The
# paths go exactly there and no further - none of them touches the asphalt.

# Gravel in the pocket: from the grass behind w1244074266 south-east to the
# pavement by the road, where the laundry hangs and the bench stands.
POCKET_PATH = [(-2136, 5286), (-2131, 5285), (-2126, 5284.5)]

# Gravel spur: from the south pavement into the garage court, between
# w26666663 and w26669575, down onto the concrete apron by the sheds.
COURT_PATH = [(-2128, 5275), (-2124, 5270), (-2121, 5262), (-2118, 5251)]

# Concrete apron in the open patch between the garage rows (w26649611 to
# w26669575), where the doors open and the oil soaks in.
APRON = ((-2120.6, 5247.4), (-2115.4, 5252.4))

CLOTHESLINES = [
    ((-2133.0, 5288.0), (-2128.0, 5289.0)),   # the pocket, on the grass
    ((-2122.6, 5263.0), (-2119.0, 5261.5)),   # court spur, by tree (-2123,5259)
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
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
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
    r = rng(cell, "village")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    _ribbon(m, POCKET_PATH, 1.6, "gravel", "#c3b9a3", GRAVEL_Z, step, r,
            fine, PATCH_DARK + PATCH_LIGHT)
    _ribbon(m, COURT_PATH, 1.8, "gravel", "#bfb5a0", GRAVEL_Z, step, r,
            fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        (x0, y0), (x1, y1) = APRON
        g = shapely.box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
        m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
        for _ in range(2):                        # oil stains and patched pours
            cx = r.uniform(min(x0, x1) + 0.4, max(x0, x1) - 0.4)
            cy = r.uniform(min(y0, y1) + 0.4, max(x0, y1) - 0.4)
            s = r.uniform(0.3, 0.8)
            m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                    APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", -2135.5, 5287.5, 120),   # pocket, on the grass by the path
        ("furniture/bin_steel", -2130.5, 5289.5, 0),      # pocket, behind the bench
        ("furniture/container_green", -2123.5, 5253.5, 115),  # garage court, by the spur
        ("furniture/bench", -2121.0, 5268.0, 90),         # court path, mid-way
        ("furniture/bollard", -2136.8, 5285.2, 0),        # pocket head, keeps cars off the grass
        ("furniture/bollard", -2134.6, 5284.4, 0),
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()