"""Cell c19_20 (Centre / Vazrazhdane): the school's east court gets a paved
apron with benches and bins, the worn pocket yards between the low blocks on
Пиротска get dirt ribbons and two clothes lines, and the wide south pavement
of Пиротска in front of the corner shops gets a few cafe tables.  Nothing tall
goes near a carriageway or into a building footprint."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
UNPAVE_Z = 0.10      # dirt: above the 0.06 grass, below the pavement
YARD_Z = 0.04        # props standing on open yard ground

# worn ribbons through the pocket yards (west of the low blocks): polyline, width, material, tint
PATHS = [
    # pocket middle: tree (2049,2499) -> tree (2050,2507) -> bench spot
    ([(2046.0, 2496.0), (2049.0, 2499.0), (2050.0, 2507.0), (2051.0, 2512.0)], 1.8, "gravel", "#d0c5af"),
    # pocket north: tree (2048,2524) -> clothesline pocket -> the pavement edge
    ([(2048.0, 2524.0), (2045.5, 2531.0), (2044.5, 2537.0), (2044.0, 2542.0)], 1.6, "gravel", "#ccc1ab"),
    # school east court: paved spine from the gate north to the far bench
    ([(2190.0, 2448.0), (2190.0, 2460.0), (2190.0, 2472.0), (2190.0, 2480.0)], 2.0, "paving_slab", "#c7c3b9"),
]

CLOTHESLINES = [
    ((2043.0, 2508.0), (2048.0, 2515.0)),   # between the two low blocks, by the tree
    ((2044.0, 2522.0), (2047.0, 2529.0)),   # north pocket, under the tree line
]

# cafe tables on the Пиротска south pavement (x, y, rotation of the table row)
CAFE = [
    (2043.0, 2565.5, 12),
    (2049.0, 2566.5, -6),
    (2055.0, 2565.5, 8),
    (2061.0, 2566.0, -10),
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")
CHAIR = ("#5f6a63", "#6d675c", "#5a656d", "#6b5f57")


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
    def P(t):
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        return (x, y, g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t))
    pts = [P(i / 6) for i in range(7)]
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    half = 0.30 / L                                  # each garment spans ~60 cm of the line
    for tc in sorted(r.uniform(0.3, 0.7) for _ in range(2)):
        t0, t1 = tc - half, tc + half
        a, b = P(t0), P(t1)
        drop = r.uniform(0.7, 0.95)
        sway = r.uniform(-0.12, 0.12)
        bot0 = (a[0] + nx * sway, a[1] + ny * sway, a[2] - drop)
        bot1 = (b[0] + nx * sway, b[1] + ny * sway, b[2] - drop + r.uniform(-0.05, 0.05))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):                  # two faces 3 cm apart, no flicker
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (a[0] + ox, a[1] + oy, a[2]),
                   (b[0] + ox, b[1] + oy, b[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def _cafe_chair(m, cx, cy, z, rot, col):
    """Plastic chair facing -local x (the table), rot turns it around z."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def W(lx, ly):
        return cx + lx * ca - ly * sa, cy + lx * sa + ly * ca
    m.box("plastic", (cx, cy, z + 0.44), (0.36, 0.36, 0.04), rot, col)
    bx, by = W(-0.17, 0)
    m.box("plastic", (bx, by, z + 0.66), (0.03, 0.36, 0.40), rot, col)
    for lx, ly in ((-0.15, -0.15), (-0.15, 0.15), (0.15, -0.15), (0.15, 0.15)):
        wx, wy = W(lx, ly)
        m.box("metal", (wx, wy, z + 0.21), (0.03, 0.03, 0.42), rot, "#71777b")


def _cafe_table(m, x, y, z, rot, r):
    """One round cafe table with two plastic chairs, on the pavement."""
    m.revolve("metal", [(0.05, 0.0), (0.04, 0.06), (0.035, 0.68), (0.34, 0.70), (0.34, 0.73), (0.0, 0.73)],
              (x, y, z), 10, "#8f8a80")
    for side in (-1, 1):
        a = math.radians(rot + side * 90)
        cx, cy = x + 0.62 * math.cos(a), y + 0.62 * math.sin(a)
        _cafe_chair(m, cx, cy, z, rot + side * 90, r.choice(CHAIR))


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        dz = PAVE_Z if mat == "paving_slab" else UNPAVE_Z
        _ribbon(m, pts, w, mat, tint, dz, step, r, fine, PATCH_DARK + PATCH_LIGHT if mat == "paving_slab" else DIRT_DARK + DIRT_LIGHT)
    # school east court: the paved apron itself, east of the school block
    g = shapely.box(2183.5, 2447.0, 2199.5, 2481.0)
    m.drape("paving_slab", g, PAVE_Z, step, "#c2beb4")
    if fine:
        for _ in range(5):                            # patched pours and oil on the apron
            cx = r.uniform(2184.5, 2198.5)
            cy = r.uniform(2448.0, 2480.0)
            s = r.uniform(0.5, 1.1)
            m.drape("paving_slab", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                    PAVE_Z + 0.02, 2, r.choice(PATCH_DARK + PATCH_LIGHT))
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)
        for x, y, rot in CAFE:
            _cafe_table(m, x, y, ground(x, y) + 0.11, rot, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot, dz in (
        # Sofronii Vrachanski east pavement: benches facing the road, bins at the ends
        ("furniture/bench_iron", 2166.5, 2502.5, 180, PAVE_Z),
        ("furniture/bench_iron", 2170.0, 2526.0, 180, PAVE_Z),
        ("furniture/bench_iron", 2166.0, 2542.0, 180, PAVE_Z),
        ("furniture/bin_steel", 2166.8, 2504.0, 0, PAVE_Z),
        ("furniture/bin_steel", 2171.0, 2526.5, 0, PAVE_Z),
        # Hotel Anel front strip: benches among the artworks
        ("furniture/bench", 2105.0, 2418.0, 270, YARD_Z),
        ("furniture/bench", 2115.0, 2418.0, 270, YARD_Z),
        ("furniture/bin_steel", 2110.0, 2420.0, 0, YARD_Z),
        # Antim I pavements
        ("furniture/bench_iron", 2091.0, 2515.0, 180, PAVE_Z),
        ("furniture/bench_iron", 2087.0, 2530.0, 0, PAVE_Z),
        # school east court: benches along the east edge, bins at the spine
        ("furniture/bench_iron", 2196.0, 2460.0, 180, PAVE_Z),
        ("furniture/bench_iron", 2196.0, 2472.0, 180, PAVE_Z),
        ("furniture/bin_steel", 2190.0, 2450.0, 0, PAVE_Z),
        ("furniture/bin_steel", 2190.0, 2478.0, 0, PAVE_Z),
        # pocket yard: one bench under the tree line
        ("furniture/bench", 2051.0, 2509.0, 120, YARD_Z),
    ):
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()