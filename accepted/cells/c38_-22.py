"""Cell c38_-22 (Simeonovo east, south of the Околовръстен): the village half of a
suburban cell.  Worn gravel driveways from each house / yard to the lane it faces,
a concrete apron in front of the shed on 183-та's side road, gravel pads where the
bus stop and the two shop doors wear the grass away, and three clothes lines in
the yards.  Nothing tall stands near a carriageway or inside a building."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

UNPAVE_Z = 0.10      # dirt / gravel: above the 0.06 grass, below the 0.13 pavement
APRON_Z = 0.13       # concrete apron, same as a pavement
PAD_Z = 0.09         # trodden gravel patch, 3 cm over the grass

# worn gravel driveways: ((x0, y0), (x1, y1)), width in m — house yard -> lane edge
DRIVES = [
    ((5839.0, -5974.3), (5846.6, -5978.9), 1.8),   # w171857147 -> Койчев stub
    ((5832.9, -5981.3), (5842.0, -5986.8), 1.6),   # w417964379 shed -> Койчев stub
    ((5850.5, -5957.6), (5851.6, -5949.6), 1.8),   # m2585014040 -> ring side road
    ((5888.1, -5977.0), (5895.6, -5974.3), 1.8),   # w171857226 -> Начев stub
    ((5909.6, -5977.2), (5905.3, -5978.8), 1.6),   # w417964392 -> Начев stub
    ((5921.0, -5962.9), (5921.4, -5958.3), 1.6),   # w171857239 -> ring side road
    ((5909.2, -5959.5), (5909.5, -5957.1), 1.4),   # w417964381 -> ring side road
    ((5974.7, -5973.9), (5975.2, -5970.9), 1.6),   # w171857208 -> ring side road
    ((5983.4, -5973.9), (5983.6, -5971.8), 1.4),   # w417964384 -> ring side road
    ((5998.3, -5984.5), (6000.6, -5984.8), 1.4),   # w171857227 -> service road
    ((5944.1, -5986.4), (5958.0, -5966.8), 2.0),   # w417964355, long village drive
    ((5923.9, -5994.5), (5912.4, -5998.7), 1.8),   # w417964377 -> Начев stub
    ((5861.0, -5912.5), (5859.7, -5921.7), 1.8),   # shop w440410834 -> side road
    ((5923.0, -5915.6), (5922.2, -5926.0), 2.0),   # hall m2592314094 -> frontage
    ((5897.4, -5901.0), (5884.2, -5902.8), 1.6),   # w440410916 -> 183-та
    ((5870.6, -5896.7), (5876.4, -5896.4), 1.4),   # w440410944 -> 183-та
]

# concrete aprons in front of a garage / shed door
APRONS = [
    ((5835.5, -5917.5), (5844.5, -5913.2)),   # w440410818 shed, south side
]

# trodden gravel pads: bus stop, and the shop / office doors on the side road
PADS = [
    ((5988.0, -5926.0), (5996.0, -5921.5)),   # в.з. Малинова долина stop
    ((5855.0, -5914.5), (5867.0, -5912.5)),   # retail shopfront
    ((5869.5, -5916.0), (5879.5, -5913.7)),   # office door
]

CLOTHESLINES = [
    ((5842.5, -5967.5), (5846.5, -5970.5)),   # yard between w171857147 and m2585014040
    ((5902.5, -5969.5), (5906.5, -5972.5)),   # yard by the Начев stub
    ((5938.0, -5966.0), (5942.0, -5969.0)),   # yard south of the ring side road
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
        ("furniture/bench_iron", 5988.0, -5922.0, 350),   # bus stop, Малинова долина
        ("furniture/bin_steel", 5862.0, -5914.0, 20),     # retail shopfront
        ("furniture/bin_steel", 5878.0, -5915.0, 140),    # office door
        ("furniture/bin_steel", 5925.0, -5917.0, 60),     # hall by its drive
        ("furniture/postbox", 5866.0, -5913.8, 270),      # shop row
        ("furniture/bollard", 5835.8, -5917.3, 0),        # shed apron corners
        ("furniture/bollard", 5844.2, -5917.3, 0),
        ("furniture/picnic_table", 5848.5, -5964.0, 30),  # yard by the Койчев stub
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()