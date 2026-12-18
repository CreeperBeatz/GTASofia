"""Cell c39_-22 (Simeonovo east, north of the Околовръстен): the Кална река village
side and the roadside of the frontage track.  Gravel driveways from the houses and
the sheds to Кална река, a concrete apron and a trodden pad at the transport
garage, a paved-by-feet apron in front of the climbing hall, gravel where the bus
stop and the restaurant corner wear the grass, and two clothes lines in the yards."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

UNPAVE_Z = 0.10      # dirt / gravel: above the 0.06 grass, below the 0.13 pavement
APRON_Z = 0.13       # concrete apron, same as a pavement
PAD_Z = 0.09         # trodden gravel patch, 3 cm over the grass

# worn gravel driveways: ((x0, y0), (x1, y1)), width in m — yard -> lane edge
DRIVES = [
    ((6021.1, -5856.1), (6018.6, -5854.2), 1.4),   # w440410980 -> Кална река
    ((6017.3, -5834.0), (6021.8, -5837.3), 1.6),   # w440411022 -> Кална река
    ((6006.9, -5849.0), (6010.9, -5852.0), 1.4),   # w440410945 -> Кална река
    ((6037.3, -5845.6), (6029.3, -5839.7), 1.8),   # w440410817 shed -> Кална река
    ((6005.5, -5877.7), (6002.8, -5875.7), 1.4),   # w1084375425 -> Кална река
    ((6050.3, -5820.1), (6046.1, -5817.0), 1.6),   # m2605514176 -> Кална река
    ((6067.7, -5803.5), (6062.0, -5799.6), 1.8),   # w440411079 -> Кална река
    ((6054.0, -5914.0), (6052.7, -5928.7), 2.0),   # climbing hall -> frontage track
]

# concrete aprons in front of a garage / hall door
APRONS = [
    ((6113.0, -5983.9), (6125.4, -5979.4)),   # w395180218 transport garage, north side
    ((6048.0, -5914.0), (6060.0, -5909.5)),   # w1256637676 climbing hall, south door
]

# trodden gravel pads: bus stop and the restaurant corner
PADS = [
    ((6022.0, -5976.2), (6030.0, -5973.2)),   # в.з. Малинова долина stop
    ((6092.0, -5933.0), (6097.0, -5926.0)),   # restaurant west corner
]

CLOTHESLINES = [
    ((6039.0, -5829.0), (6042.5, -5832.0)),   # yard by the Кална река bend
    ((6049.0, -5814.0), (6053.0, -5816.5)),   # yard north of m2605514176
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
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


def _pad(m, box, r, fine):
    """Trodden gravel where feet wear the grass: a slab plus one or two stains."""
    (x0, y0), (x1, y1) = box
    g = shapely.box(x0, y0, x1, y1)
    m.drape("gravel", g, PAD_Z, 4, "#c2b8a2")
    if fine:
        for _ in range(2):
            cx = r.uniform(x0 + 0.6, x1 - 0.6)
            cy = r.uniform(y0 + 0.4, y1 - 0.4)
            s = r.uniform(0.5, 1.3)
            m.drape("gravel", shapely.box(cx - s, cy - s * 0.6, cx + s, cy + s * 0.6),
                    PAD_Z + 0.02, 2, r.choice(DIRT_DARK))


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
    for (x0, y0), (x1, y1), w in DRIVES:
        _ribbon(m, [(x0, y0), (x1, y1)], w, "gravel", "#c3b9a3", UNPAVE_Z, step,
                r, fine, DIRT_DARK + DIRT_LIGHT)
    for box in PADS:
        _pad(m, box, r, fine)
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
        ("furniture/bench_iron", 6020.5, -5974.7, 90),    # bus stop, Малинова долина
        ("furniture/bin_steel", 6121.5, -5923.0, 210),    # restaurant corner
        ("furniture/bin_steel", 6049.0, -5912.0, 120),    # climbing hall apron
        ("furniture/bin_steel", 6049.5, -5845.0, 30),     # shed by Кална река
        ("furniture/picnic_table", 6121.5, -5929.5, 15),  # restaurant terrace
        ("furniture/picnic_table", 6124.0, -5931.5, 80),
        ("furniture/bollard", 6113.5, -5980.0, 0),        # garage apron corners
        ("furniture/bollard", 6124.9, -5980.0, 0),
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()