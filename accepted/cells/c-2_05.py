"""Cell c-2_05 (Ovcha kupel South middle): worn paving through the blk.14
courtyard with clothes lines, the dusty Ливада village lane with fruit trees,
a concrete deck around the 22 m2 pool, site fences and material piles around
the two construction plots.  Nothing in a traffic lane or inside a building."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, surfaces
from ground import barriers as BR

FENCE_H = 2.0
FLAT_COL = {"bars": "#84898e", "sheet": "#787f85", "mesh": "#9aa0a4", "picket": "#8fae94"}
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
DIRT = ("#b0a48e", "#a89c86", "#cfc4ac", "#9d9480", "#c3b7a0")

# blk.14 courtyard: between бл.14 (w167323494) and the low block (w1277916509)
COURT = [(-2129, -504), (-2123, -502), (-2118, -500), (-2114, -497), (-2111, -494)]
# Ливада village lane between the house front yards and the road
VILLAGE = [(-2148, -577), (-2136, -575), (-2124, -573), (-2110, -570), (-2098, -568),
           (-2088, -562), (-2082, -556), (-2076, -562), (-2070, -570), (-2062, -577),
           (-2052, -573), (-2042, -569), (-2032, -570), (-2024, -572), (-2016, -576)]
# worn pours inside these mapped surfaces' bounding boxes
WEAR_BOXES = [sbox(-2131, -461, -2100, -438)]
CLOTHESLINES = [
    ((-2124, -505), (-2119.5, -504)),      # blk.14 court
    ((-2098, -571), (-2093, -570)),        # Ливада 4 front yard
    ((-2085, -556), (-2081, -554.5)),      # by the small house
    ((-2013, -577.5), (-2008.5, -577)),    # Ливада front yard by the cell edge
]
# construction site w1205866160 (three sides fenced, east stays open; the north
# side is mostly wall of the old utility building w1205866158 on the plot edge)
SITE1 = [[(-2031, -540.8), (-2025, -495.1)],          # west
         [(-2031, -540.8), (-2000, -544.8)],          # south (clipped at the cell edge)
         [(-2025, -495.1), (-2000, -498.3)]]          # north
# construction site w1382067667 long strip: fenced south / east / west inside the
# cell, open where the plot continues over the cell edge to the north
SITE2 = [[(-2104.8, -441.5), (-2097, -429.1)],        # east
         [(-2124, -440.2), (-2104.8, -441.5)],        # south
         [(-2131.4, -400), (-2124, -440.2)]]          # west (along the plot edge)
# 66. СУ yard: the school ring continues into this cell; c-3_05 fences its part
SCHOOL_RING = [(-2223.7, -490.6), (-2253.1, -480.5), (-2364.9, -511.3), (-2365.4, -515.0),
               (-2349.0, -546.5), (-2350.0, -552.6), (-2306.9, -540.5), (-2304.4, -557.9),
               (-2190.6, -545.6), (-2131.0, -472.0), (-2140.3, -469.2), (-2223.7, -490.6)]
POOL = [(-2017.0, -552.4), (-2015.4, -548.8), (-2019.0, -547.5), (-2020.1, -551.3)]


def _lane(cell):
    from ks import roads as RO
    bx = D.cells[cell]["bounds"]
    near = sbox(*bx).buffer(30)
    gs = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in RO.drivable()
          if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
    return shapely.union_all(gs) if gs else None


def _houses(cell):
    bx = D.cells[cell]["bounds"]
    return shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                              if b.poly().intersects(sbox(*bx).buffer(30))])


def _walls(cell):
    """Buildings grown by 0.5 m: fences stop short of the walls so no post touches one."""
    bx = D.cells[cell]["bounds"]
    gs = [b.poly() for b in D.buildings if b.poly().intersects(sbox(*bx).buffer(30))]
    return shapely.union_all(gs).buffer(0.5) if gs else None


def _pave(cell):
    """Union of the 0.13-dz classes (pavement, path_paved, cycleway, steps): a worn lane
    drapes at 0.13, so where the two meet, the pavement simply wins and cuts the lane."""
    sf = surfaces(cell)
    gs = [sf[k] for k in ("pavement", "path_paved", "cycleway", "steps")
          if sf.get(k) is not None and not sf[k].is_empty]
    return shapely.union_all(gs) if gs else None


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols, hs=None, cut=None):
    """A worn path: the ribbon itself (cut by lanes / buildings / paved surfaces), then pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    if cut is not None:
        g = g.difference(cut)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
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


def _fence(m, runs, kind, h, r, lod, blockers):
    for pts in runs:
        line = LineString(pts)
        free = line.difference(blockers) if blockers is not None else line
        geoms = free.geoms if hasattr(free, "geoms") else [free]
        for g in geoms:
            if g.geom_type != "LineString" or g.length < 1.0:
                continue
            n = max(2, int(g.length / BR.STEP))
            P = np.array([[g.interpolate(g.length * k / n).x, g.interpolate(g.length * k / n).y] for k in range(n + 1)])
            z = BR._gz(P)
            if lod:
                BR._faces(m, "flat", P, z, 0, h, FLAT_COL[kind])
            elif kind == "sheet":
                BR._sheet_fence(m, P, z, h, lod, r)
            elif kind == "mesh":
                BR._mesh_fence(m, P, z, h, lod, r)
            else:
                BR._bar_fence(m, P, z, h, lod, r)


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


def _pile(m, x, y, s, h, rot, mat, color, ground_z):
    m.box(mat, (x, y, ground_z + h / 2 - 0.05), (s[0], s[1], h), rot, color)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    lane = _lane(cell)
    hs = _houses(cell)
    walls = _walls(cell)
    blockers = shapely.union_all([g for g in (lane.buffer(0.3) if lane is not None else None, walls)
                                  if g is not None and not g.is_empty])

    # ---- blk.14 courtyard: worn paved ribbons
    pave = _pave(cell)
    _ribbon(m, COURT, 1.8, "paving_slab", "#c6c2b8", 0.13, 4 if lod == 0 else 16, r, lod == 0,
            ("#b2aea4", "#d6d2c8", "#a8a49a"), hs, pave)
    # ---- Ливада village lane
    _ribbon(m, VILLAGE, 2.4, "gravel", "#c3b9a3", 0.13, 4 if lod == 0 else 16, r, lod == 0, DIRT, hs, pave)
    # ---- worn pours on the mapped dirt path near Любляна 21А
    if lod == 0:
        for bx in WEAR_BOXES:
            _ribbon(m, [tuple(bx.bounds[:2]), tuple(bx.bounds[2:])], 2.0, "soil", "#c3b7a0", 0.13, 4, r, True, DIRT, hs, pave)
        # ---- pool deck
        pool = shapely.Polygon(POOL)
        deck = pool.buffer(1.3).difference(pool)
        m.drape("concrete", deck, 0.13, 2, "#b8b4ab")
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)
        # ---- construction site fences + material piles (in the open ground of the plots)
        _fence(m, SITE1, "sheet", FENCE_H, r, 0, blockers)
        _fence(m, SITE2, "mesh", FENCE_H, r, 0, blockers)
        gz = float(ground(-2026.7, -530.6))
        _pile(m, -2026.7, -530.6, (3.4, 2.2), 1.0, 40, "gravel", "#a89f8d", gz)
        m.drape("soil", sbox(-2030, -534, -2022, -527), 0.07, 2, "#a3937b")
        gz = float(ground(-2026.0, -537.0))
        _pile(m, -2026.0, -537.0, (1.15, 0.95), 0.14, 12, "wood", "#8a6f4d", gz)          # pallet
        _pile(m, -2026.0, -537.0, (1.0, 0.8), 0.72, 12, "brick", "#b0644a", gz + 0.12)    # brick stack
        gz = float(ground(-2128, -428))
        _pile(m, -2128, -428, (4.2, 2.8), 0.9, 30, "gravel", "#a89f8d", gz)
        m.drape("concrete", sbox(-2134, -422, -2128, -417), 0.10, 2, "#b5b1a8")       # foundation slab
    else:
        _fence(m, SITE1, "sheet", FENCE_H, r, 1, blockers)
        _fence(m, SITE2, "mesh", FENCE_H, r, 1, blockers)

    # ---- 66. СУ yard fence: the school ring inside this cell (c-3_05 fences its part)
    bx = D.cells[cell]["bounds"]
    ring = LineString(SCHOOL_RING).intersection(sbox(bx[0] + .15, bx[1] + .15, bx[2] - .15, bx[3] - .15))
    paths = [g for k in ("path_paved", "pavement")
             if (g := surfaces(cell).get(k)) is not None and not g.is_empty]
    pathg = shapely.union_all(paths).buffer(1.1) if paths else None
    for g in (ring.geoms if hasattr(ring, "geoms") else [ring]):
        if g.geom_type != "LineString" or g.length < 3:
            continue
        _fence(m, [list(g.coords)], "bars", 1.8, r, lod, blockers)
        # gates where a footway crosses the ring
        if not lod and pathg is not None:
            for hit in (g.intersection(pathg).geoms if hasattr(g.intersection(pathg), "geoms") else [g.intersection(pathg)]):
                if hit.is_empty or hit.length < 0.8:
                    continue
                c0 = hit.centroid
                p0 = g.interpolate(max(0, g.project(c0) - 1.2))
                p1 = g.interpolate(min(g.length, g.project(c0) + 1.2))
                BR._gate_leaf(m, c0.x, c0.y, float(ground(c0.x, c0.y)),
                              math.atan2(p1.y - p0.y, p1.x - p0.x), max(hit.length, 1.6), "metal", r, 0)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot, s in (
        ("furniture/bench", -2123.5, -503.0, 205, 1.0),     # blk.14 court
        ("furniture/bin_steel", -2120.5, -505.5, 30, 1.0),
        ("furniture/bench", -2022.8, -546.2, 205, 1.0),     # pool
        ("trees/fruit", -2095.0, -571.5, 0, 0.95),          # Ливада 4 yard
        ("trees/fruit", -2090.0, -568.0, 0, 0.85),
        ("trees/fruit", -2106.0, -571.0, 0, 1.0),
        ("trees/fruit", -2084.0, -556.5, 0, 0.9),           # by the small house
        ("trees/fruit", -2033.0, -577.5, 0, 0.95),          # Ливада 8 yard
        ("trees/fruit", -2031.5, -583.0, 0, 0.8),
        ("trees/fruit", -2143.0, -573.0, 0, 1.0),
        ("trees/fruit", -2135.0, -578.0, 0, 0.85),
    ):
        yield n, x, y, float(ground(x, y)) + 0.06, rot + r.uniform(-8, 8), s * (0.95 + 0.1 * r.random())