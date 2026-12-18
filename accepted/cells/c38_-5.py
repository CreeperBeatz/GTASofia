"""Cell c38_-5 (Darvenitsa North, бл.9-11 + the 1970 tower + the Дъбница / Айдемир
corners): the worn paved ribbons between the panel slabs, the dirt lane behind the
old Дъбница houses, concrete aprons in front of the garage row and the market,
and a few clothes lines strung in the courts.  Nothing tall near a carriageway,
nothing inside a building footprint."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng, surfaces
from ks import roads as R

PAVE_Z = 0.10        # worn path: just above the 0.06 yard, below the 0.13 pavement
APRON_Z = 0.13       # concrete apron, same as a pavement

# worn paths: polyline, width, material, tint
PATHS = [
    # parking lot -> between бл.9 and Белимел -> up to the Дъбница crossing
    ([(5903, -2574), (5905, -2562), (5907, -2550), (5909, -2538), (5911, -2526), (5913, -2514)], 1.8, "paving_slab", "#c6c2b8"),
    # south court of бл.11 towards the fire station
    ([(5938, -2492), (5952, -2495), (5966, -2497), (5980, -2499), (5992, -2500)], 1.6, "paving_slab", "#c9c5bb"),
    # market -> the old houses of Дъбница 1 / 1А
    ([(5846, -2456), (5854, -2453), (5861, -2451), (5868, -2450)], 1.6, "paving_slab", "#c8c4ba"),
    # court of the tower, towards Белимел
    ([(5859, -2506), (5865, -2501), (5871, -2497), (5877, -2494)], 1.4, "gravel", "#c3b9a3"),
    # west side of бл.9, under the plane trees
    ([(5843, -2562), (5845, -2548), (5847, -2534), (5849, -2522)], 1.5, "paving_slab", "#c4c0b6"),
    # east court of бл.10 towards the fire station yard
    ([(5946, -2540), (5950, -2530), (5954, -2520), (5958, -2510)], 1.4, "paving_slab", "#c7c3b9"),
]
# the unmapped dirt lane behind the house row towards Белимел
VILLAGE = ([(5866, -2452), (5870, -2448), (5875, -2445), (5880, -2443)], 2.2, "gravel", "#c3b9a3")

# concrete aprons in front of the garages / sheds / market (x0, y0, x1, y1)
APRONS = [
    (5852, -2474, 5860, -2470),    # w439600359 garage, south side
    (5864, -2456, 5877, -2452),    # w439600364 garage, south side
    (5896, -2514, 5900, -2503),    # m2589017492 shed, east side
    (5879, -2499, 5893, -2495),    # w439600368 service, south side
    (5820, -2479, 5846, -2475),    # w166109672 market, south side
]

# clothes lines: two poles in a court
CLOTHESLINES = [
    ((5899, -2542), (5904, -2545)),
    ((5936, -2543), (5941, -2546)),
    ((5862, -2457), (5867, -2460)),
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


def _allowed(cell):
    """Ground a worn path may cross: the yards and grass of the cell, never a road."""
    sf = surfaces(cell)
    parts = []
    for k in ("yard", "grass", "bare"):
        g = sf.get(k)
        if g is None:
            continue
        parts.extend(list(g.geoms) if hasattr(g, "geoms") else [g])
    return shapely.union_all(parts) if parts else shapely.Polygon()


def _ribbon(m, pts, w, mat, tint, dz, step, r, allowed, patches, patch_cols):
    """A worn path: the ribbon clipped to open ground, then a few darker / lighter pours on top."""
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).intersection(allowed)
    if g.is_empty or g.area < 1.0:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    line = LineString(pts)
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


def _z(x, y, sf):
    """Standing height: +0.13 on anything paved, +0.06 on open ground."""
    from shapely.geometry import Point
    p = Point(x, y)
    for k in ("pavement", "path_paved", "parking", "steps", "carriageway"):
        g = sf.get(k)
        if g is not None and g.contains(p):
            return 0.13
    return 0.06


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    allowed = _allowed(cell)
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, allowed, fine, PATCH_DARK + PATCH_LIGHT)
    _ribbon(m, VILLAGE[0], VILLAGE[1], VILLAGE[2], VILLAGE[3], 0.08, step, r, allowed, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        for x0, y0, x1, y1 in APRONS:
            g = shapely.box(x0, y0, x1, y1)
            m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
            for _ in range(2):                        # oil stains and patched pours
                cx = r.uniform(x0 + 0.4, x1 - 0.4)
                cy = r.uniform(y0 + 0.4, y1 - 0.4)
                s = r.uniform(0.3, 0.8)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        for p0, p1 in CLOTHESLINES:
            if allowed.contains(shapely.Point(*p0)) and allowed.contains(shapely.Point(*p1)):
                _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", 5907.0, -2532.0, 90),     # court between бл.9 and Белимел, under the trees
        ("furniture/bench", 5864.0, -2454.0, 160),         # court of the Дъбница houses
        ("furniture/bin_steel", 5912.0, -2518.0, 0),       # head of the court path
        ("furniture/bin_steel", 5887.0, -2575.0, 30),      # parking lot edge
        ("furniture/bike_rack", 5847.0, -2452.0, 90),      # market entrance
        ("furniture/bin_steel", 5947.0, -2496.0, 0),       # south court of бл.11
    ):
        if R.in_lane(x, y, .25):
            q = R.push_out(x, y, .55)
            if q is None:
                continue
            x, y = q
        yield n, x, y, ground(x, y) + _z(x, y, sf), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()