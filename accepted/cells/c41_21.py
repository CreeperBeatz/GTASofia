"""Cell c41_21 (ж.к. Сухата река, north of Васкидович: the school 44. СУ „Неофит
Бозвели", the retail corner, the 60-80s blocks east, the old mahala west):
a paved front walk along the school with a gate spur to the street pavement,
gravel desire lines through the block courts, a gravel lane past the mahala
with a clothes line, a concrete forecourt for the shop, benches and bins at
the gate.  Nothing tall near a carriageway, nothing inside a building, and
nothing south of y=2600 (the school pitches belong to the neighbour cell)."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces
from ks import roads as R

PAVE_Z = 0.16        # paved walk above terrain, 2-3 cm over the mapped pavement
UNPAVE_Z = 0.10      # worn gravel: above grass, below the pavement
SAND_Z = 0.09

# ---- paved walks (polyline, width): school front + gate + shop link
WALKS = [
    # school north facade, gate spur to the Васкидович pavement
    ([(6452.0, 2651.5), (6478.0, 2652.0), (6504.0, 2651.5), (6512.0, 2656.0)], 2.0),
    ([(6512.0, 2656.0), (6513.0, 2662.0), (6513.5, 2669.0)], 1.6),
    # school main entrance spur, south into the yard
    ([(6460.3, 2623.3), (6460.3, 2617.0), (6461.0, 2610.0)], 1.6),
    # shop forecourt link to the street pavement
    ([(6535.0, 2691.0), (6535.0, 2682.0), (6534.0, 2675.0)], 1.6),
    # shop forecourt slab
    ([(6526.0, 2690.0), (6544.0, 2690.0)], 4.0),
]
# ---- worn gravel desire lines
GRAVEL = [
    # court lane through the gap бл.(27854)/бл.(30844) up to бл.(30910)
    ([(6465.0, 2686.0), (6464.0, 2702.0), (6465.0, 2718.0), (6466.0, 2736.0),
      (6468.0, 2752.0), (6470.0, 2766.0)], 1.5),
    ([(6465.0, 2718.0), (6478.0, 2720.0)], 1.2),      # spur to бл.30844 south face
    # alley between бл.30844 and бл.28606
    ([(6504.0, 2726.0), (6504.0, 2742.0), (6503.0, 2758.0), (6503.0, 2768.0)], 1.4),
    # mahala lane between the house row and the school yard
    ([(6441.0, 2603.0), (6441.0, 2620.0), (6442.0, 2636.0), (6444.0, 2648.0),
      (6450.0, 2652.0)], 1.6),
    # spur from the lane to a house door
    ([(6441.0, 2608.0), (6436.0, 2607.0)], 1.2),
    # gate to the recycling point
    ([(6513.0, 2662.0), (6518.0, 2660.5)], 1.2),
]
# ---- clothes lines in the mahala (p0, p1)
LINES = [
    ((6436.0, 2644.0), (6441.5, 2640.5)),
    ((6432.0, 2620.0), (6437.0, 2617.0)),
]
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 14))):
        p = line.interpolate(r.random() * line.length)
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
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        pts.append((x, y, g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)))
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
    for pts, w in WALKS:
        _ribbon(m, pts, w, "paving_slab", "#c7c3b9", PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    for pts, w in GRAVEL:
        _ribbon(m, pts, w, "gravel", "#c3b9a3", UNPAVE_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        for p0, p1 in LINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.03}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


def place(cell):
    r = rng(cell, "place")
    sf = surfaces(cell)
    def z_at(x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = sf.get(k)
            if g is not None and shapely.covers(g, pt):
                return None
        for k, g in sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt):
                return float(ground(x, y)) + _DZ.get(k, 0.0)
        return float(ground(x, y)) + 0.03
    items = [
        # benches by the school walk and the court lane
        ("furniture/bench_iron", 6495.0, 2654.0, 180),     # school front, facing north
        ("furniture/bench", 6467.5, 2693.0, 350),          # court lane start
        ("furniture/bench_iron", 6530.0, 2688.0, 90),      # shop forecourt
        # bins at the gate, the shop, the lane
        ("furniture/bin_steel", 6511.0, 2663.0, 0),        # school gate
        ("furniture/bin_steel", 6536.5, 2684.5, 0),        # shop forecourt
        ("furniture/bin_steel", 6442.5, 2646.0, 0),        # mahala lane
        # bikes at the school gate
        ("furniture/bike_rack", 6509.5, 2665.5, 90),
        ("furniture/bike_rack", 6508.0, 2665.0, 90),
    ]
    for n, x, y, rot in items:
        z = z_at(x, y)
        if z is None or R.in_lane(x, y, 0.3):
            q = R.push_out(x, y, 0.6)
            if q is None:
                continue
            x, y = q
            z = float(ground(x, y)) + 0.13
        yield n, x, y, z, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()