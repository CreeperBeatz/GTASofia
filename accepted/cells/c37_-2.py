"""Cell c37_-2 (TU campus south): the institute's entrance plaza with flower
beds and benches, the worn lane between institute, sports halls and tennis
courts, and the two old staff houses with small wire-fenced gardens, a clothes
line and corner-cut dirt stubs.  Heights from ground(x, y); nothing in lanes
or inside footprints."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.15
DIRT_Z = 0.10

PAVED = [
    ([(5638, -1890), (5644, -1890), (5648, -1890)], 2.2, "paving_slab", "#c8c4ba"),   # institute west plaza
    ([(5678, -1847), (5685, -1849), (5692, -1847)], 2.0, "paving_slab", "#c9c5bb"),   # institute north forecourt
]
DIRT = [
    ([(5666, -1928), (5668, -1936), (5669, -1944)], 1.8, "gravel", "#c3b9a3"),  # institute -> sports halls
    ([(5660, -1929), (5652, -1938), (5645, -1945)], 1.4, "gravel", "#c5bba5"),  # to the tennis courts
    ([(5627, -1898), (5636, -1898)], 1.2, "gravel", "#c3b9a3"),                 # house A garden path
    ([(5627, -1875), (5636, -1875)], 1.2, "gravel", "#c3b9a3"),                 # house B garden path
]
# gardens of the two old staff houses: fenced yards east of each house,
# gate = (side, u0, u1) left open on the west side facing the road
GARDENS = [
    ((5626, -1907, 5641, -1889), ("w", -1900, -1896)),
    ((5622, -1880, 5641, -1862), ("w", -1877, -1873)),
]
BEDS = [
    (5672, -1852, 5678, -1849),
    (5690, -1852, 5696, -1849),
]
CLOTHESLINE = ((5610, -1881.5), (5620, -1881.5))

PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")
SOIL = ("#8a7a62", "#94846c", "#7e7058")
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0")


def _ribbon(m, pts, w, mat, tint, dz, r, patches, patch_cols):
    line = LineString(pts)
    m.ribbon(mat, pts, w, lambda xs, ys: ground(xs, ys) + dz, tint)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    if not patches:
        return
    for _ in range(max(1, int(line.length / 12))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.8, 1.6)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.3:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _fence(m, rect, gate, r):
    """Low wire fence with wooden posts; gate = (side, u0, u1) left open."""
    x0, y0, x1, y1 = rect
    side, g0, g1 = gate
    runs = {
        "s": [(x0, y0), (x1, y0)], "n": [(x0, y1), (x1, y1)],
        "w": [(x0, y0), (x0, y1)], "e": [(x1, y0), (x1, y1)],
    }
    posts = []
    for sd, (a, b) in runs.items():
        L = math.dist(a, b)
        n = max(1, int(L / 2.2))
        pts = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
        keep = []
        for i, p in enumerate(pts):
            u = p[0] if sd in ("n", "s") else p[1]
            if sd == side and g0 < u < g1:
                continue
            keep.append(p)
        if keep:
            posts.append(keep)
    allp = [p for run in posts for p in run]
    for (x, y) in allp:
        z = ground(x, y)
        m.tube("wood", [(x, y, z - 0.05), (x, y, z + 0.95)], 0.04, 5, "#8d7d64")
    for run in posts:
        for h in (0.45, 0.85):
            m.tube("metal_dark", [(x, y, ground(x, y) + h) for (x, y) in run], 0.012, 4, "#6e6a62")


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


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "houses")
    fine = lod == 0
    for pts, w, mat, tint in PAVED:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, r, fine, PATCH_DARK + PATCH_LIGHT)
    for pts, w, mat, tint in DIRT:
        _ribbon(m, pts, w, mat, tint, DIRT_Z, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        for (x0, y0, x1, y1) in BEDS:
            m.drape("soil", shapely.box(x0, y0, x1, y1), DIRT_Z, 4, r.choice(SOIL))
            for _ in range(3):                      # sparse dry tufts, muted colours
                cx, cy = r.uniform(x0 + 0.3, x1 - 0.3), r.uniform(y0 + 0.3, y1 - 0.3)
                m.drape("grass_dry", shapely.buffer(shapely.Point(cx, cy), r.uniform(0.16, 0.3)), DIRT_Z + 0.02, 2,
                        r.choice(("#a49c78", "#93906c", "#aca47e")))
        for rect, gate in GARDENS:
            _fence(m, rect, gate, r)
        _clothesline(m, *CLOTHESLINE, r=r)


def _z(cell, x, y):
    from ks import surfaces
    for cls, g in surfaces(cell).items():
        if cls in ("pavement", "path_paved", "steps") and g.contains(shapely.Point(x, y)):
            return ground(x, y) + 0.13
    return ground(x, y) + 0.06


def place(cell):
    for n, x, y, rot in (
        ("furniture/bench_iron", 5642.0, -1893.0, 270),    # institute west plaza
        ("furniture/bench", 5646.0, -1893.0, 250),
        ("furniture/bike_rack", 5640.0, -1887.0, 90),
        ("furniture/bin_steel", 5644.0, -1888.0, 0),
        ("furniture/bench_iron", 5685.0, -1927.0, 180),    # rest strip between road and institute
        ("furniture/bench", 5643.0, -1946.0, 190),         # spectator, tennis court
        ("furniture/bench", 5647.0, -1946.5, 170),
        ("furniture/cabinet_s", 5660.0, -1928.5, 0),
    ):
        yield n, x, y, _z(cell, x, y), rot, 1.0