"""Cell c38_12 (Geo Milev North, east half): the small grass courts behind
Manastirska / Tradolyubie get worn dirt desire lines from the doors to the
court middle, the garages get concrete aprons and a gravel track along the
south side, and the courts get their first benches, bins and clothes lines -
none of it is mapped, the residents put it there themselves.  Nothing tall
goes near a carriageway or into a building footprint."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces

GRASS_Z = 0.06        # grass / yard drape above terrain
PAVE_Z = 0.13         # pavement / concrete apron
DIRT_Z = 0.08         # desire line: above the grass, below the pavement

# worn desire lines through the central grass court (verified on grass/yard)
COURT = [
    ([(5866.0, 908.0), (5872.0, 912.0), (5884.0, 918.0), (5896.0, 924.0)], 1.8),
    ([(5884.0, 918.0), (5882.0, 928.0)], 1.3),           # branch to the north houses
]
# gravel track in the yard south of the court
GRAVEL = ([(5866.0, 830.0), (5874.0, 828.0), (5882.0, 830.0)], 2.2)

# concrete apron in front of the garage row w306179024: edge (p, q),
# pushed out by _APRON_N * depth onto the yard
_APRON_P = (5915.6, 900.2)
_APRON_Q = (5930.0, 895.5)
_APRON_N = (-0.31, -0.95)
_APRON_DEPTH = 2.6

# clothes lines strung between poles in the courts / yards
CLOTHESLINES = [
    ((5880.0, 913.0), (5885.0, 917.0)),     # Manastirska 15, out in the court
    ((5866.0, 908.0), (5869.0, 906.0)),     # between Manastirska 13 and 15
    ((5850.5, 913.5), (5854.0, 922.0)),     # side yard of Tradolyubie 14
]

# sun-faded laundry, not fresh detergent ads: dusty, low-chroma tones
FABRIC = ("#a89f8e", "#8e979e", "#a29684", "#7f8c85", "#9c8d85", "#b5b0a4")
DIRT = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")
DIRT_DARK = ("#9d998f", "#a8a49a")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 12))
    for _ in range(n):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.8, 2.0)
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


def _dzc(sf, x, y):
    """surface class at a point + its height offset above terrain"""
    pt = Point(x, y)
    for k, dz in (("pavement", PAVE_Z), ("path_paved", PAVE_Z), ("cycleway", PAVE_Z),
                  ("path_unpaved", 0.02), ("grass", GRASS_Z), ("yard", GRASS_Z),
                  ("wood", GRASS_Z), ("playground", GRASS_Z), ("pitch", GRASS_Z),
                  ("flowerbed", GRASS_Z)):
        g = sf.get(k)
        if g is not None and g.covers(pt):
            return dz
    return 0.0


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w in COURT:
        _ribbon(m, pts, w, "soil", "#b3a78f", DIRT_Z, step, r, fine, DIRT + DIRT_LIGHT)
    _ribbon(m, GRAVEL[0], GRAVEL[1], "gravel", "#c3b9a3", DIRT_Z, step, r,
            fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        p, q, (nx, ny), d = _APRON_P, _APRON_Q, _APRON_N, _APRON_DEPTH
        m.quad("concrete",
               (p[0], p[1], ground(*p) + PAVE_Z),
               (q[0], q[1], ground(*q) + PAVE_Z),
               (q[0] + nx * d, q[1] + ny * d, ground(q[0] + nx * d, q[1] + ny * d) + PAVE_Z),
               (p[0] + nx * d, p[1] + ny * d, ground(p[0] + nx * d, p[1] + ny * d) + PAVE_Z),
               "#a9a59d")
        for _ in range(3):                        # oil stains and patched pours
            t = r.uniform(0.1, 0.9)
            cx = p[0] + (q[0] - p[0]) * t + nx * r.uniform(0.4, d - 0.4)
            cy = p[1] + (q[1] - p[1]) * t + ny * r.uniform(0.4, d - 0.4)
            s = r.uniform(0.3, 0.8)
            m.quad("concrete",
                   (cx - s, cy - s * 0.7, ground(cx, cy) + PAVE_Z + 0.02),
                   (cx + s, cy - s * 0.7, ground(cx, cy) + PAVE_Z + 0.02),
                   (cx + s, cy + s * 0.7, ground(cx, cy) + PAVE_Z + 0.02),
                   (cx - s, cy + s * 0.7, ground(cx, cy) + PAVE_Z + 0.02),
                   r.choice(("#8f8b83", "#b6b2aa")))
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "place")
    items = (
        # benches in the courts and by the garages
        ("furniture/bench_iron", 5886.0, 919.0, -30),   # court middle, by the line
        ("furniture/bench", 5881.0, 927.0, 15),         # north court corner
        ("furniture/bench_iron", 5851.0, 924.0, -60),   # by Tradolyubie 14
        ("furniture/bench", 5939.0, 927.0, 120),        # east yard
        ("furniture/bench_iron", 5916.0, 904.0, 200),   # by the garages
        # bins: court middle, east yard next to the bench
        ("furniture/bin_steel", 5890.0, 917.0, 45),
        ("furniture/bin_steel", 5937.5, 928.5, 160),
        # a picnic table for the court
        ("furniture/picnic_table", 5888.0, 921.0, 30),
    )
    for n, x, y, rot in items:
        z = ground(x, y) + _dzc(sf, x, y)
        yield n, x, y, z, rot + r.uniform(-7, 7), 0.95 + 0.1 * r.random()