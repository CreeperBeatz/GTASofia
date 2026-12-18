"""Cell c-1_05 (Ovcha kupel south, the old village): worn gravel lanes between
the house yards and the Букет dirt road and under the Полски венец row, clothes
lines in the front yards, fruit trees the map has no points for, a bench by the
pond, wear on every yard, and a container by the industrial plot.  Nothing tall
goes into a traffic lane or a building."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces
from ground import barriers as BR

# village lane north of the Букет dirt road, between road and house front yards
LANE1 = [(-1998, -457), (-1985, -459), (-1970, -461), (-1955, -463), (-1940, -465),
         (-1925, -468), (-1910, -470), (-1895, -472), (-1885, -474), (-1875, -475)]
# worn strip behind the Полски венец row
LANE2 = [(-1994, -436), (-1975, -434), (-1955, -432), (-1935, -430), (-1915, -428),
         (-1900, -427), (-1885, -425)]
# spur from lane 1 up to the Полски венец strip
SPUR = [(-1950, -463), (-1950, -450), (-1949, -436), (-1948, -432)]
CLOTHESLINES = [
    ((-1985, -455), (-1980, -454)),      # by w437363065
    ((-1928, -458), (-1923, -457)),      # Букет 8 front yard
    ((-1960, -459), (-1955, -458)),      # open yard
    ((-1893, -470), (-1888, -469.5)),    # Букет 4 front yard
]
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
DIRT = ("#b0a48e", "#a89c86", "#cfc4ac", "#9d9480", "#c3b7a0")
# yard wear scatters inside these boxes (clipped to the yard surface)
WEAR_BOXES = [sbox(-2000, -560, -1930, -515), sbox(-2000, -460, -1870, -400), sbox(-1900, -555, -1860, -520)]


def _lane(cell):
    from ks import roads as RO
    bx = D.cells[cell]["bounds"]
    near = sbox(*bx).buffer(30)
    gs = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in RO.drivable()
          if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
    return shapely.union_all(gs) if gs else None


def _pave(cell):
    """Union of the 0.13-dz classes (pavement, path_paved, cycleway, steps): a worn lane
    drapes at 0.13, so where the two meet, the pavement simply wins and cuts the lane."""
    gs = [surfaces(cell)[k] for k in ("pavement", "path_paved", "cycleway", "steps")
          if surfaces(cell).get(k) is not None and not surfaces(cell)[k].is_empty]
    return shapely.union_all(gs) if gs else None


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols, hs=None, cut=None):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    if hs is not None:
        g = g.difference(hs.buffer(0.2))
    if cut is not None:
        g = g.difference(cut)
    if g.is_empty:
        return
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
        poly = shapely.Polygon(q)
        if hs is not None:
            poly = poly.difference(hs)
        if cut is not None:
            poly = poly.difference(cut)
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
        drop, sway = r.uniform(0.9, 1.15), r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric", (top0[0] + ox, top0[1] + oy, top0[2]), (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]), (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b.poly().intersects(sbox(*D.cells[cell]["bounds"]).buffer(30))])
    step = 4 if lod == 0 else 16
    pave = _pave(cell)
    _ribbon(m, LANE1, 2.4, "gravel", "#c3b9a3", 0.13, step, r, lod == 0, DIRT, hs, pave)
    _ribbon(m, LANE2, 2.2, "gravel", "#c6bca6", 0.13, step, r, lod == 0, DIRT, hs, pave)
    _ribbon(m, SPUR, 1.6, "gravel", "#c3b9a3", 0.13, step, r, lod == 0, DIRT, hs, pave)
    if lod == 0:
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)
        # ---- wear across the village yards
        yd = surfaces(cell).get("yard")
        if yd is not None and not yd.is_empty:
            for bx in WEAR_BOXES:
                for _ in range(9):
                    cx = r.uniform(*bx.bounds[0::2])
                    cy = r.uniform(*bx.bounds[1::2])
                    s = r.uniform(1.0, 2.6)
                    a = r.uniform(0, math.pi)
                    ca, sa = math.cos(a), math.sin(a)
                    q = [(cx + s * (dx * ca - dy * sa), cy + s * (dx * sa + dy * ca))
                         for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
                    p = shapely.Polygon(q).intersection(yd)
                    if p.is_empty or p.area < 0.5:
                        continue
                    m.drape(r.choice(("soil", "gravel")), p, 0.13, 2, r.choice(DIRT))


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot, s in (
        ("furniture/bench", -1837.0, -565.0, 95, 1.0),      # by the pond, facing the water
        ("furniture/container", -1852.0, -470.0, 15, 1.0),  # industrial plot
        ("furniture/trashbag", -1849.0, -468.0, 0, 1.0),
        ("furniture/trashbag", -1854.5, -472.0, 0, 1.0),
        ("trees/fruit", -1990.0, -454.0, 0, 0.95),
        ("trees/fruit", -1975.0, -452.0, 0, 0.85),
        ("trees/fruit", -1955.0, -445.0, 0, 1.0),
        ("trees/fruit", -1930.0, -458.0, 0, 0.9),
        ("trees/fruit", -1915.0, -455.0, 0, 0.85),
        ("trees/fruit", -1897.0, -457.0, 0, 0.95),
        ("trees/fruit", -1988.0, -425.0, 0, 0.9),           # Полски венец row
        ("trees/fruit", -1968.0, -436.5, 0, 1.0),     # gap south of w1212879707
        ("trees/fruit", -1942.0, -425.0, 0, 0.85),
        ("trees/fruit", -1925.0, -425.0, 0, 0.95),
        ("trees/fruit", -1905.0, -424.0, 0, 0.9),
        ("trees/fruit", -1960.0, -552.0, 0, 0.95),          # south cluster
        ("trees/fruit", -1935.0, -540.0, 0, 0.85),
        ("trees/fruit", -1893.0, -556.0, 0, 1.0),     # front yard toward Ливада
        ("trees/fruit", -1880.0, -525.0, 0, 0.9),
    ):
        yield n, x, y, float(ground(x, y)) + 0.06, rot + r.uniform(-8, 8), s * (0.95 + 0.1 * r.random())