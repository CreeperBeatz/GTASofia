"""Cell c39_-3 (Дървеница north of the metro, hospital cluster and бл.11/11a):
paved desire lines from the service road to the hospital door, from the block
court to the metro cut, worn slabs by the vending machines, a dirt yard
between the two 1960s houses of the south-west corner, concrete aprons in
front of the three garage blocks, and two clothes lines in that yard.  Ribbons
are cut back from buildings, carriageways and the mapped pavements."""
import math

import shapely
from shapely.geometry import LineString

from ks import ground, rng
from ks.data import D, cell_box, surfaces

PAVE_Z = 0.12       # worn slabs: above the yard, 1 cm under the 0.13 pavement
DIRT_Z = 0.08
APRON_Z = 0.12

PATHS = [
    # hospital door: from the service road west of the cluster to the entrance
    ([(6016, -2068), (6023, -2063), (6029, -2059)], 2.0, "paving_slab", "#c8c4ba"),
    # block court -> metro cut: the footway the commuters actually use
    ([(6142, -2146), (6150, -2139), (6158, -2133), (6163, -2127)], 2.0, "paving_slab", "#c6c2b8"),
    # apron-walk in front of the retail / бл.11a south face
    ([(6100, -2085), (6112, -2083), (6124, -2082)], 1.6, "paving_slab", "#c9c5bb"),
]

DIRT = [
    # south-west houses: off the lane edge along the yard side to the trees
    ([(6028, -2171), (6023, -2162), (6019, -2152), (6016, -2145)], 1.5, "gravel", "#c3b9a3"),
    # between the garages and the industrial shed
    ([(6072, -2130), (6066, -2122), (6062, -2112)], 1.3, "soil", "#b5a992"),
]

# concrete aprons on the open sides of the garage blocks
APRONS = [
    ([(6080, -2157), (6090, -2157), (6100, -2156)], 4.0),   # w362862982, south
    ([(6058, -2130), (6057, -2120), (6057, -2110)], 4.0),   # w362862992, west
    ([(6017, -2016), (6022, -2016), (6027, -2015)], 3.5),   # w439574829, south
]

CLOTHESLINES = [
    ((6014.0, -2163.0), (6019.5, -2160.0)),    # open grass by the trees, across the lane
    ((6033.9, -2148.7), (6035.5, -2152.3)),    # the 3.5 m side yard between the two house bars
]

# vending machines by the loop road (mapped points, no prop exists for them)
VENDING = [
    (6085.2, -2070.6, 144, "#7a4038"),
    (6085.8, -2071.8, 144, "#4c5a52"),
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")


def _free(cell):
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
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).difference(free)
    if g.is_empty or g.area < 0.3:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches or not patch_cols:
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


def _vending(m, x, y, rot, col):
    """One 0.8 x 0.6 x 1.7 m machine on a small pad: body, glass front, header."""
    z = ground(x, y)
    m.drape("concrete", shapely.box(x - 0.7, y - 0.6, x + 0.7, y + 0.6), 0.10, 2, "#a5a199")
    m.box("metal_dark", (x, y, z + 0.85), (0.80, 0.62, 1.70), rot, col)
    a = math.radians(rot)
    s, c = math.sin(a), math.cos(a)
    m.box("glass_shop", (x + 0.34 * s, y - 0.34 * c, z + 0.95), (0.62, 0.05, 1.15), rot, "#8d9a97")
    m.box("sign", (x + 0.33 * s, y - 0.33 * c, z + 1.62), (0.66, 0.04, 0.20), rot, "#d8d3c6")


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
    for pts, w in APRONS:
        _ribbon(m, pts, w, "concrete", "#a9a59d", APRON_Z, step, r, fine,
                ("#8f8b83", "#b6b2aa"), free)
    if fine:
        for x, y, rot, col in VENDING:
            _vending(m, x, y, rot, col)
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r, free)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bin_steel", 6086.6, -2069.6, 144),     # by the vending machines
        ("furniture/bin_steel", 6024.0, -2062.0, 20),      # hospital door
        ("furniture/bench_iron", 6149.0, -2141.5, 210),    # metro footway, by the trees
        ("furniture/bollard", 6142.5, -2146.5, 40),        # footway head at the court
        ("furniture/bollard", 6018.5, -2068.0, 115),       # hospital path head
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()