"""Cell c39_-4 (ж.к. Дървеница, blocks 1..315 along Пловдивско поле): worn
paving-slab desire lines through the block courts and to the four bench points
by бл.2, a concrete apron in front of the garage row, dirt patches between the
1965-71 four-storeys, and two clothes lines strung in the courts.  Every
ribbon is cut back from buildings, carriageways and the mapped pavements so
nothing flickers or stands in traffic."""
import math

import shapely
from shapely.geometry import LineString

from ks import ground, rng
from ks.data import D, cell_box, surfaces

PAVE_Z = 0.12       # worn slabs: above the 0.06 yard, 1 cm under the 0.13 pavement
DIRT_Z = 0.08       # dirt / gravel: over grass, under everything paved
APRON_Z = 0.12      # concrete in front of the garages

# worn slab desire lines: polyline, width, material, base tint
PATHS = [
    # court of бл.2: from the service loop round to the four mapped benches
    ([(6136, -2338), (6143, -2336), (6148, -2329), (6151, -2322), (6147, -2315), (6142, -2312)], 1.6, "paving_slab", "#c7c3b9"),
    # same court, other arm: from the service loop to the bench by the tower
    ([(6117, -2306), (6126, -2308), (6134, -2310), (6141, -2311)], 1.6, "paving_slab", "#c4c0b6"),
    # court between бл.136/324/3246 and the 1971 four-storey row
    ([(6048, -2322), (6056, -2318), (6064, -2316), (6072, -2313)], 1.4, "paving_slab", "#c9c5bb"),
]

# dirt / gravel links across the grass between the rows
DIRT = [
    ([(6120, -2262), (6126, -2268), (6130, -2276)], 1.3, "gravel", "#c0b6a0"),
]

# concrete apron along the door side of the garage row (door line + 2.8 m)
APRON = ([(6013.7, -2260.2), (6024.9, -2254.5), (6037.5, -2251.2), (6050.2, -2247.9), (6058.2, -2233.7)], 5.0)

# clothes lines in the courts: (p0, p1)
CLOTHESLINES = [
    ((6143.0, -2325.0), (6147.0, -2323.0)),    # бл.2 court, by the bench row
    ((6058.0, -2318.0), (6065.0, -2317.0)),    # court between бл.136 and бл.145
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")


def _free(cell):
    """Ground already taken: mapped surfaces plus every building near the cell."""
    sf = surfaces(cell)
    parts = [sf[k] for k in ("carriageway", "pavement", "path_paved",
                             "cycleway", "parking", "steps") if k in sf and not sf[k].is_empty]
    box = cell_box(cell).buffer(6)
    for b in D.buildings:
        p = b.poly()
        if p.intersects(box):
            parts.append(p)
    return shapely.union_all(parts) if parts else shapely.Point(1e9, 1e9)


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols, free):
    """A worn path cut back from everything occupied, then a few patched pours."""
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).difference(free)
    if g.is_empty or g.area < 0.3:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches or not patch_cols:
        return
    line = LineString(pts)
    n = max(2, int(line.length / 14))
    for _ in range(n):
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


def _clothesline(m, p0, p1, r, free):
    (x0, y0), (x1, y1) = p0, p1
    if LineString([p0, p1]).buffer(0.8).intersection(free).area > 0:
        return                                    # a pole in a court, never in a wall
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
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    free = _free(cell)
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT, free)
    for pts, w, mat, tint in DIRT:
        _ribbon(m, pts, w, mat, tint, DIRT_Z, step, r, fine, (), free)
    pts, w = APRON
    _ribbon(m, pts, w, "concrete", "#a9a59d", APRON_Z, step, r, fine,
            ("#8f8b83", "#b6b2aa"), free)
    if fine:
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r, free)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bin_steel", 6140.0, -2333.0, 210),     # head of the bench desire line
        ("furniture/bin_steel", 6062.0, -2238.0, 135),     # end of the garage apron
        ("furniture/bench_iron", 6137.5, -2337.0, 234),    # facing the benches, by the path
        ("furniture/bollard", 6118.0, -2306.5, 60),        # path foot at the service loop
        ("furniture/bollard", 6141.0, -2310.5, 100),       # path foot by the tower
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()