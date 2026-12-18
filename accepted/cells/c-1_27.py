"""Cell c-1_27 (Lyulin 7, blk. 701/704/705/706 and the shop row on the service
lane): worn paved ribbons from the slab entrances to the residential street,
dirt yards behind the shed row and the single house, two clothes lines strung
in the court between 704 and 705, a small fenced garden by the house.  Ribbons
are clipped to free space so nothing lands in a lane or a footprint."""
import math
import shapely
from shapely.geometry import LineString, box as sbox
from ks import D, ground, rng, cell_box
from ks import roads as R

PAVE_Z = 0.13
UNPAVE_Z = 0.02
GRASS_Z = 0.06

# worn paved ribbons: polyline, width, tint
PATHS = [
    ([(-1936, 3856), (-1928, 3864), (-1918, 3870), (-1910, 3876)], 2.0, "#c6c2b8"),   # blk.704 entrance -> residential st.
    ([(-1962, 3906), (-1958, 3898), (-1952, 3892)], 1.8, "#c9c5bb"),                  # blk.705 court
    ([(-1893, 3886), (-1884, 3888), (-1876, 3894), (-1870, 3900)], 2.0, "#c4c0b6"),   # shop row -> service lane
    ([(-1866, 3856), (-1856, 3850), (-1846, 3844), (-1838, 3838)], 2.0, "#c8c4ba"),   # blk.701 tower entrance -> st.
    ([(-1945, 3903), (-1950, 3910), (-1957, 3918)], 2.0, "#c5c1b7"),                  # blk.706 foot -> road 703-та
]
# dirt yards behind the sheds and the house
DIRT = [
    ([(-1962, 3828), (-1948, 3832), (-1934, 3836)], 2.5, "#b0a48e"),
    ([(-1856, 3830), (-1850, 3836), (-1846, 3840)], 2.0, "#cfc4ac"),
]
CLOTHESLINES = [
    ((-1972, 3846), (-1966, 3851)),   # court between blk.704 and blk.705
    ((-1946, 3846), (-1940, 3850)),
    ((-1852, 3838), (-1846, 3834)),   # house yard
]
GARDEN = [(-1866, 3820), (-1859, 3820), (-1859, 3834), (-1866, 3834)]   # west of the house
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")


def _neighbours(cell):
    s, rest = cell[2:].split("_")
    c, r = int(s), int(rest)
    return [f"c{c + dc}_{r + dr}" for dc, dr in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1))]


def _free(cell):
    """Cell box minus building footprints, road corridors and paved/parking areas."""
    x0, y0, x1, y1 = cell_box(cell).bounds
    free = sbox(x0 + 1, y0 + 1, x1 - 1, y1 - 1)
    bad = []
    for c in _neighbours(cell):
        for b in D.in_cell("buildings", c):
            bad.append(shapely.Polygon(b["ring"]).buffer(1.5))
        for rd in D.in_cell("roads", c):
            if rd["kind"] in ("footway", "path"):
                continue
            bad.append(LineString(rd["pts"]).buffer(rd.get("width", 4) / 2 + 0.7))
        for a in D.in_cell("areas", c):
            k = (a.get("tags") or {}).get("amenity") or a.get("kind")
            if k in ("parking", "fuel"):
                g = a.get("geom") or a.get("polygon")
                if g is not None:
                    bad.append(shapely.shape(g) if not isinstance(g, shapely.Geometry) else g)
    if bad:
        free = free.difference(shapely.union_all(bad))
    return free


def _ribbon(m, free, pts, w, mat, dz, tint, step, r, patches, patch_cols):
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).intersection(free)
    if g.is_empty or g.area < 0.5:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    line = LineString(pts)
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
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def _garden(m, ring):
    """Small fenced plot: soil, low wire fence on metal tubes."""
    g = shapely.Polygon(ring)
    m.drape("soil", g, 0.08, 6, "#8a7a5e")
    pts = list(ring) + [ring[0]]
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 2.5))
        for k in range(n + 1):
            t = k / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            gz = ground(x, y)
            m.tube("metal_dark", [(x, y, gz), (x, y, gz + 1.0)], 0.03, 5, "#6e6a63")
        for h in (0.5, 1.0):
            m.tube("metal_dark", [(x0, y0, ground(x0, y0) + h), (x1, y1, ground(x1, y1) + h)], 0.008, 4, "#8a8781")


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    free = _free(cell)
    for pts, w, tint in PATHS:
        _ribbon(m, free, pts, w, "paving_slab", PAVE_Z, tint, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    for pts, w, tint in DIRT:
        _ribbon(m, free, pts, w, "gravel", UNPAVE_Z, tint, step, r, fine, ("#a89c86", "#d8ceb8"))
    if fine:
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)
        _garden(m, GARDEN)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", -1868.0, 3852.0, 205),    # blk.701 entrance
        ("furniture/bench", -1930.0, 3862.0, 150),         # blk.704 court
        ("furniture/bin_steel", -1926.0, 3866.0, 0),       # blk.704 entrance
        ("furniture/bin_steel", -1890.0, 3886.0, 0),       # shop row
        ("furniture/bin_steel", -1950.0, 3906.0, 0),       # blk.705 foot
        ("trees/shrub", -1862.0, 3824.0, 0),               # garden by the house
        ("trees/shrub", -1863.5, 3828.0, 0),
        ("trees/shrub", -1861.0, 3831.0, 0),
    ):
        dz = 0.08 if n.startswith("trees") else PAVE_Z
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-6, 6), 0.9 + 0.2 * r.random()