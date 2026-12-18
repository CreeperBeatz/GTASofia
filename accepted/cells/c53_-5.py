"""Cell c53_-5 (heart of Druzhba 2): the bare dirt plaza between tower 202,
the RUM block and blk.204 gets a worn dirt crossing and a paved spur up from
the Maria Neikova-side footway; a walkway runs down the west face of the 205
slab between it and the 8920 street; the 201B / 204 court gets clothes lines;
the industrial shed (w441843098) and the two mapped waste points get aprons
and containers.  Nothing tall near a carriageway, nothing inside a footprint."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng
from ks import roads as R

PAVE_Z = 0.13        # worn paving, same as a pavement
DIRT_Z = 0.08        # dirt plaza crossing, above the 0.06 grass / bare ground
APRON_Z = 0.13       # concrete apron

# courtyard ribbons: polyline, width, material, base tint
PATHS = [
    # worn dirt crossing of the bare plaza (tower 202 - blk.204 - 205 slab)
    ([(8846, -2488), (8862, -2505), (8885, -2525), (8900, -2532)], 2.4, "gravel", "#c3b9a3"),
    # spur from the plaza crossing to the tower 202 entrance
    ([(8846, -2490), (8834, -2494), (8824, -2497)], 1.8, "paving_slab", "#c9c5bb"),
    # paved spur north from the footway crossing into the plaza
    ([(8858, -2470), (8851, -2480), (8846, -2490)], 2.0, "paving_slab", "#c6c2b8"),
    # walkway down the west face of the 205 slab, between it and the street
    ([(8935, -2500), (8933, -2525), (8930, -2550), (8928, -2572)], 2.0, "paving_slab", "#c4c0b6"),
    # along the south end of the plaza, by the RUM front
    ([(8868, -2531), (8884, -2533)], 1.8, "paving_slab", "#c9c5bb"),
    # 201B court between it and blk.204 / 6955
    ([(8840, -2456), (8844, -2435), (8850, -2415)], 1.8, "paving_slab", "#c6c2b8"),
]

# concrete aprons: industrial shed w441843098 west side, service huts by 8920
APRONS = [
    ((8924.0, -2462.5), (8929.0, -2456.0)),   # w441843098, east of the 8920 street
    ((8933.0, -2510.0), (8938.0, -2495.0)),   # w1056155882 service, west face
]

CLOTHESLINES = [
    ((8858.0, -2452.0), (8863.5, -2448.0)),   # 201B / 204 gap
    ((8862.0, -2430.0), (8868.0, -2426.0)),   # court south of blk.204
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


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/container", 8970.3, -2469.0, 0),      # mapped waste_disposal
        ("furniture/container_green", 8966.5, -2469.0, 0),  # mapped recycling
        ("furniture/container", 8833.5, -2471.0, 0),      # mapped waste_disposal
        ("furniture/container_green", 8829.6, -2471.0, 0),  # mapped recycling
        ("furniture/bench_iron", 8830.0, -2500.0, 250),   # tower 202 court, facing the plaza
        ("furniture/bench", 8858.0, -2498.0, 20),         # plaza, mid crossing
        ("furniture/bench", 8874.0, -2529.0, 180),        # plaza south end, RUM front
        ("furniture/bench_iron", 8930.0, -2515.0, 90),    # 205 walkway, by the tree (8941,-2512)
        ("furniture/bench", 8977.0, -2440.0, 270),        # Lazarov 110 shops front
        ("furniture/bike_rack", 8850.0, -2534.0, 0),      # plaza south-west corner
        ("furniture/bin_steel", 8870.0, -2466.0, 0),      # blk.204 entrance
        ("furniture/bin_steel", 8830.0, -2457.0, 40),     # blk.201B entrance
        ("furniture/bin_steel", 8933.5, -2502.0, 0),      # 205 walkway head
        ("furniture/bollard", 8845.0, -2483.0, 0),        # plaza corner, east of the service road
        ("furniture/bollard", 8904.0, -2530.0, 0),
        ("furniture/trashbag", 8835.5, -2471.5, 0),       # by the west waste point
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()