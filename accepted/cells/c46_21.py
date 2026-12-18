"""Cell c46_21 (Vasil Levski East / бул. Ботевградско шосе corner): the mown grass
wedge north of the boulevard gets worn dirt cuts from the house row to the cycleway
and an east-west track to the zebra at Дряновски манастир; the shop front of the
8-floor slab gets a worn paved strip; a small playground appears on the wedge; the
construction site south-east of the junction gets a panel fence with a gate, a site
hut and material stacks; a few clothes lines go up in the back yards.
Nothing tall stands in a traffic lane or inside a building."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces

PAVE_Z = 0.145       # worn paved ribbon: 1 cm above pavement (0.13), no coplanar flicker
DIRT_Z = 0.10        # dirt / gravel track on grass or yard (0.06)
SAND_Z = 0.09        # playground sand on grass
FENCE_H = 2.0        # construction site panel fence
FENCE_STEP = 2.35    # panel length
GATE_W = 4.0         # gate opening on the north-east edge

# worn paths through the north wedge: polyline, width, material, tint
PATHS = [
    ([(7425, 2743.5), (7421, 2732), (7420, 2722)], 1.8, "soil", "#bfae94"),
    ([(7449, 2751), (7450, 2740), (7451, 2728)], 1.8, "soil", "#c2b198"),
    ([(7477, 2742), (7479, 2738), (7481, 2734)], 1.6, "soil", "#b8a78c"),
    ([(7484, 2745), (7500, 2747), (7518, 2749), (7532, 2751), (7542, 2752)], 2.0,
     "soil", "#c6b59c"),
    ([(7518, 2749), (7516.5, 2755), (7516, 2758.5)], 1.4, "soil", "#bfae94"),
]
# shop front of w364042216: worn paving between the shops and the pavement
SHOPFRONT = ([(7430, 2679), (7446, 2680), (7460, 2681), (7472, 2682)], 2.0,
             "paving_slab", "#c6c2b8")

# concrete aprons: (x0, y0, x1, y1)
APRONS = []                              # garage doors open straight onto the street

# clothes lines in the back yards of the south houses: (x0, y0), (x1, y1)
CLOTHESLINES = [
    ((7465.0, 2629.0), (7470.0, 2629.5)),
    ((7478.0, 2660.0), (7483.0, 2660.5)),
]

# construction site ring (from the map data), fenced 0.5 m inside it
SITE_RING = [(7549.82, 2681.44), (7518.35, 2673.19), (7527.49, 2637.89),
             (7557.77, 2645.28)]
SITE_GATE_EDGE = 3          # the D->A edge, north-east, faces the junction
PLAYGROUND = (7516.0, 2762.0, 4.5, 3.2)   # cx, cy, rx, ry

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#a99a80", "#9c8d74")
DIRT_LIGHT = ("#e9dfcb", "#f2ead8")
FENCE_COL = ("#6f7a72", "#78827b", "#68736c", "#7d877f", "#727c74")


def _z(cell, x, y):
    """ground + the surface height, same convention as gen/props/furniture."""
    z = float(ground(x, y))
    p = Point(x, y)
    for c, g in surfaces(cell).items():
        if g.covers(p):
            return z + {"pavement": .13, "path_paved": .13, "cycleway": .13,
                        "steps": .13, "path_unpaved": .02, "grass": .06, "yard": .06,
                        "wood": .06, "playground": .06, "pitch": .06,
                        "flowerbed": .06}.get(c, 0.0)
    return z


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


def _fence(m, r, lod):
    """Panel fence 0.5 m inside the site ring, gate gap on the north-east edge."""
    ring = shapely.Polygon(SITE_RING).buffer(-0.5).exterior.coords
    pts = list(ring)[:-1]
    n = len(pts)
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        L = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        rot = math.degrees(math.atan2(y1 - y0, x1 - x0))
        segs = [(0.0, L)]
        if i == SITE_GATE_EDGE:
            segs = [(0.0, (L - GATE_W) / 2), ((L + GATE_W) / 2, L)]
            for t in ((L - GATE_W) / 2, (L + GATE_W) / 2):
                gz = ground(x0 + ux * t, y0 + uy * t)
                m.box("metal_dark", (x0 + ux * t, y0 + uy * t, gz + 1.05),
                      (0.10, 0.10, 2.1), rot, "#6e736f", bottom=False)
        for s0, s1 in segs:
            k = max(1, int(round((s1 - s0) / FENCE_STEP)))
            for j in range(k):
                a = s0 + (s1 - s0) * j / k
                b = s0 + (s1 - s0) * (j + 1) / k
                cx, cy = x0 + ux * (a + b) / 2, y0 + uy * (a + b) / 2
                gz = ground(cx, cy)
                m.box("metal", (cx, cy, gz + FENCE_H / 2),
                      (b - a - 0.04, 0.05, FENCE_H), rot,
                      r.choice(FENCE_COL), bottom=False)
                px, py = x0 + ux * a, y0 + uy * a          # post at the panel joint
                pz = ground(px, py)
                m.box("metal_dark", (px, py, pz + 1.05), (0.09, 0.09, 2.1), rot,
                      "#5d645e", bottom=False)
            m.box("metal_dark", (x0 + ux * (s0 + s1) / 2, y0 + uy * (s0 + s1) / 2,
                                 ground(x0 + ux * (s0 + s1) / 2, y0 + uy * (s0 + s1) / 2) + FENCE_H - 0.03),
                  (s1 - s0, 0.05, 0.07), rot, "#5d645e", bottom=False)   # top rail


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "wedge")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, DIRT_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    pts, w, mat, tint = SHOPFRONT
    _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    if fine:
        for (x0, y0), (x1, y1) in APRONS:
            g = shapely.box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
            m.drape("concrete", g, PAVE_Z, 8, "#a9a59d")
            for _ in range(2):                        # oil stains and patched pours
                cx = r.uniform(min(x0, x1) + 0.4, max(x0, x1) - 0.4)
                cy = r.uniform(min(y0, y1) + 0.4, max(y0, y1) - 0.4)
                s = r.uniform(0.3, 0.8)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        PAVE_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)
    # playground sand on the wedge
    cx, cy, rx, ry = PLAYGROUND
    ring = [(cx + rx * math.cos(a * math.pi / 8), cy + ry * math.sin(a * math.pi / 8))
            for a in range(16)]
    m.drape("sand", shapely.Polygon(ring), SAND_Z, 4, "#d6c9a8")
    # construction site: fence, hut, material stacks
    _fence(m, r, lod)
    gz = ground(7537, 2657)
    m.box("plaster", (7537, 2657, gz + 1.3), (6.0, 2.4, 2.6), 15, "#c9c2b2", bottom=False)
    m.box("flat", (7537, 2657, gz + 2.66), (6.2, 2.6, 0.12), 15, "#8f8b83", bottom=False)
    m.box("concrete", (7545, 2662, ground(7545, 2662) + 0.45), (2.4, 1.2, 0.9), 15,
          "#a9a59d", bottom=False)
    m.box("brick", (7548.5, 2658, ground(7548.5, 2658) + 0.55), (1.2, 0.9, 1.1), 15,
          "#a5604a", bottom=False)
    m.box("gravel", (7530, 2668, ground(7530, 2668) + 0.3), (3.0, 2.0, 0.6), 10,
          "#b9b09a", bottom=False)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", 7490.0, 2746.0, 195),   # wedge path, faces the boulevard
        ("furniture/bench", 7510.0, 2749.0, 185),        # by the playground spur
        ("furniture/bench_iron", 7538.0, 2751.0, 200),   # by the zebra crossing
        ("furniture/bench", 7513.0, 2765.0, 20),         # playground, faces the equipment
        ("furniture/bin_steel", 7452.0, 2681.0, 15),     # shop front
        ("furniture/bin_steel", 7468.0, 2682.0, 15),     # shop front east end
        ("furniture/bin_steel", 7541.0, 2751.5, 200),    # crossing
        ("furniture/bin_steel", 7513.5, 2759.0, 0),      # playground edge
        ("furniture/bin_steel", 7419.0, 2714.5, 15),     # cycleway pavement
        ("furniture/trashbag", 7453.2, 2681.4, 0),       # next to the shop bin
        ("furniture/bike_rack", 7407.0, 2672.0, 105),    # bus stop "ул. Рилска Обител"
        ("furniture/slide", 7514.0, 2761.5, 200),
        ("furniture/swing", 7518.5, 2762.5, 20),
        ("furniture/seesaw", 7516.0, 2764.5, 100),
        ("vehicles/logan", 7441.0, 2678.5, 15),
        ("vehicles/punto", 7448.0, 2679.5, 15),
        ("vehicles/hatch", 7455.0, 2680.5, 15),
        ("vehicles/wagon", 7462.0, 2681.0, 15),
    ):
        yield n, x, y, _z(cell, x, y), rot + r.uniform(-5, 5), 0.95 + 0.1 * r.random()