"""Cell c39_-5 (Darvenitsa North, the бл.12-17 slab row, ДГ №78 and the little
market of Проф. Стоян Киркович): a gravel footpath through the grass park by
бл.13, worn paths between the slabs, paved paths in the kindergarten yard,
concrete aprons at the market and the garage, clothes lines in two courts and
playground sets at the three mapped playgrounds.  Nothing in a traffic lane."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces
from ks import roads as R

PAVE_Z = 0.10        # worn path: just above the 0.06 yard, below the 0.13 pavement
DIRT_Z = 0.08        # park / village dirt path over the 0.06 grass
APRON_Z = 0.13       # concrete apron, same as a pavement

# worn paths: polyline, width, material, tint
PATHS = [
    # the footpath through the park south and east of бл.13
    ([(6006, -2562), (6020, -2554), (6034, -2548), (6048, -2544), (6062, -2542), (6076, -2543)], 1.6, "gravel", "#c3b9a3"),
    # branch from the park into the court of the market
    ([(6040, -2547), (6044, -2556), (6048, -2566)], 1.2, "gravel", "#c8bfa9"),
    # west path of the kindergarten up to its gate
    ([(6082, -2462), (6096, -2456), (6108, -2451), (6120, -2448)], 1.6, "paving_slab", "#c6c2b8"),
    # loop inside the kindergarten yard
    ([(6116, -2428), (6128, -2426), (6140, -2428), (6150, -2434)], 1.4, "paving_slab", "#c9c5bb"),
    # courts between the slabs
    ([(6030, -2536), (6034, -2526), (6038, -2516), (6042, -2506)], 1.5, "paving_slab", "#c8c4ba"),
    ([(6096, -2492), (6100, -2482), (6104, -2472)], 1.5, "paving_slab", "#c4c0b6"),
    ([(6126, -2532), (6130, -2522), (6134, -2512)], 1.5, "paving_slab", "#c7c3b9"),
    # market corner towards the court of бл.16
    ([(6086, -2540), (6092, -2532), (6098, -2524)], 1.4, "paving_slab", "#c6c2b8"),
]

# concrete aprons in front of the market and the garage (x0, y0, x1, y1)
APRONS = [
    (6071, -2568, 6098, -2564),    # w226068272 market, south side
    (6003, -2527, 6016, -2523),    # w439600731 garage, south side
]

# clothes lines: two poles in a court
CLOTHESLINES = [
    ((6032, -2522), (6037, -2525)),
    ((6100, -2502), (6105, -2505)),
]

# the three mapped playgrounds: (x, y, set of props)
PLAYS = [
    (6157.8, -2524.9, (("furniture/swing", 20), ("furniture/slide", 140))),
    (6065.3, -2567.5, (("furniture/slide", 300), ("furniture/seesaw", 60))),
    (6016.1, -2478.8, (("furniture/climbing_frame", 0), ("furniture/swing", 210))),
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
        _ribbon(m, pts, w, mat, tint, DIRT_Z if mat == "gravel" else PAVE_Z,
                step, r, allowed, fine, DIRT_DARK + DIRT_LIGHT if mat == "gravel" else PATCH_DARK + PATCH_LIGHT)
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
            if allowed.contains(Point(*p0)) and allowed.contains(Point(*p1)):
                _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "place")
    items = []
    for x, y, set_ in PLAYS:                          # mapped playgrounds, sand already drawn by ground/areas
        for n, rot in set_:
            items.append((n, x + r.uniform(-1.2, 1.2), y + r.uniform(-1.2, 1.2), rot + r.uniform(-8, 8)))
    items += [
        ("furniture/bench_iron", 6098.0, -2541.0, 250),    # park path, by the two mapped benches
        ("furniture/bench_iron", 6062.0, -2545.0, 260),
        ("furniture/picnic_table", 6072.0, -2548.0, 15),
        ("furniture/bin_steel", 6046.0, -2549.0, 0),       # park path corner
        ("furniture/bin_steel", 6096.0, -2545.0, 0),
        ("furniture/bike_rack", 6074.0, -2566.0, 90),      # market apron
        ("furniture/bin_steel", 6036.0, -2522.0, 0),       # court of бл.12
        ("furniture/bench", 6118.0, -2446.0, 180),         # kindergarten yard
    ]
    for n, x, y, rot in items:
        if R.in_lane(x, y, .25):
            q = R.push_out(x, y, .55)
            if q is None or math.dist(q, (x, y)) > 4:
                continue
            x, y = q
        yield n, x, y, ground(x, y) + _z(x, y, sf), rot, 0.95 + 0.1 * r.random()