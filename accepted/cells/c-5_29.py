"""Cell c-5_29 (Lyulin SE): the old village of Lyulin - a dirt lane that winds
between the single-storey houses and the farmland, clothes lines in the yards -
and the new blocks to the north-east: worn paved courts between the diagonal
slabs, a sandbox and a transformer in the court of w762550992 / w317806175."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
UNPAVE_Z = 0.10      # dirt lane: above the grass, below the pavement

# new-block courts: worn paving ribbons (polyline, width, material, tint)
COURTS = [
    # court corridor between w317806175 and the south-west face of w762550992
    ([(-2666, 4318), (-2661, 4314), (-2656, 4310)], 2.4, "paving_slab", "#c6c2b8"),
    # notch pocket south of w762550992, between w258245618 and w317806178
    ([(-2652, 4336), (-2648, 4340), (-2644, 4344), (-2642, 4348)], 2.0, "paving_slab", "#c9c5bb"),
]

# village dirt lane between the houses and the farmland (unmapped track)
VILLAGE = [(-2614, 4206), (-2622, 4211), (-2629, 4212), (-2628, 4218), (-2627, 4226),
           (-2628, 4234), (-2630, 4242), (-2632, 4248), (-2633, 4252), (-2638, 4257),
           (-2646, 4259), (-2653, 4258)]

# parking lot to the garage block w317806180
WEST = [(-2714, 4362), (-2708, 4357), (-2703, 4353)]

PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")

CLOTHESLINES = [
    ((-2627, 4218), (-2622, 4221)),   # village yard, east of w317806172
    ((-2634, 4256), (-2629, 4258)),   # village yard, south of w26670760
    ((-2663, 4316), (-2658, 4312)),   # new-block court corridor
]
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")

SANDBOX = (-2661.0, 4314.0, 45.0)     # x, y, rotation: 3 x 3 m sand, wood edges 0.35 high
TRANSFORMER = (-2634.0, 4366.0, 0.0)
TR_GREEN = "#5d6e60"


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
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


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


def _sandbox(m, x, y, rot, r):
    """3 x 3 m sand pit with wooden edges, a little uneven surface."""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    def pt(u, v):
        return (x + u * ca - v * sa, y + u * sa + v * ca)
    s = shapely.Polygon([pt(-1.5, -1.5), pt(1.5, -1.5), pt(1.5, 1.5), pt(-1.5, 1.5)])
    m.drape("sand", s, 0.10, 2, "#d2b98a")
    for u, v, w, h in ((0, -1.5, 3.24, 0.12), (0, 1.5, 3.24, 0.12), (-1.5, 0, 0.12, 3.0), (1.5, 0, 0.12, 3.0)):
        gz = ground(*pt(u, v))
        m.box("wood", (*pt(u, v), gz + 0.10 + 0.175), (w, h, 0.35), rot, "#9b8a6c")


def _transformer(m, x, y, rot, r):
    """Concrete pad + a muted-green box with a lid and two vent louvres."""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    def pt(u, v):
        return (x + u * ca - v * sa, y + u * sa + v * ca)
    gz = ground(x, y)
    pad = shapely.Polygon([pt(-1.6, -1.3), pt(1.6, -1.3), pt(1.6, 1.3), pt(-1.6, 1.3)])
    m.drape("concrete", pad, PAVE_Z, 2, "#a9a59d")
    m.box("concrete", (*pt(0, 0), gz + 0.13 + 1.0), (2.2, 1.6, 2.0), rot, TR_GREEN)
    m.box("metal_dark", (*pt(0, 0), gz + 0.13 + 2.06), (2.3, 1.7, 0.12), rot, "#4a564c")
    for s in (-0.55, 0.55):
        m.box("metal_dark", (*pt(s, 0.82), gz + 0.13 + 1.0), (0.7, 0.06, 0.9), rot, "#3f4a42")


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in COURTS:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    _ribbon(m, VILLAGE, 2.5, "gravel", "#c3b9a3", UNPAVE_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    _ribbon(m, WEST, 2.2, "gravel", "#c3b9a3", UNPAVE_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)
        _sandbox(m, *SANDBOX, r)
        _transformer(m, *TRANSFORMER, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot, sc in (
        ("furniture/bench_iron", -2666.0, 4318.0, 45, 1.0),   # court corridor head
        ("furniture/bench", -2631.0, 4246.0, 120, 1.0),       # village, under the tree
        ("furniture/bin_steel", -2646.0, 4260.0, 0, 1.0),     # village, by w317806170
        ("furniture/bin_steel", -2655.0, 4338.0, 90, 1.0),    # notch pocket
        ("trees/street", -2654.0, 4308.0, 0, 0.95),           # court entrance
        ("trees/lime", -2652.0, 4306.0, 0, 0.9),              # court head
        ("trees/fruit", -2618.0, 4230.0, 0, 0.9),             # village orchard
        ("trees/fruit", -2636.0, 4236.0, 0, 0.8),             # village orchard
        ("trees/maple", -2626.0, 4216.0, 0, 0.85),            # village yard
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), sc * (0.95 + 0.1 * r.random())