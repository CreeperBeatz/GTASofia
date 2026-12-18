"""c28_21 - the brick-co-op quarter between Панайот Волов, Христо Ковачев, Искър and Петра.

What the shared modules leave empty, filled here:
  - worn gravel paths that people actually cut through the block courtyards, from the
    stairwell doors to the pavement (and across the Кюлуците garden),
  - the garden itself: benches, a picnic table, bins, gravel ring around the big trees,
  - clothes lines strung across two courtyards,
  - the small fenced front gardens of the Черномен houses (wire on wooden posts, soil rows),
  - two groups of grey waste containers at the yard edges.
All heights from ground(x, y); nothing in a traffic lane or inside a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "grass": .06, "wood": .06, "playground": .06, "flowerbed": .06, "pitch": .06}
_CLOTH = ["#c8c2b4", "#a8b4bc", "#b09880", "#d0cbb8", "#8f9aa4", "#c2a8a0"]


def _site(cell):
    sf = surfaces(cell)
    cb = cell_box(cell)
    cache = {}

    def cls(x, y):
        k = round(x, 1), round(y, 1)
        if k in cache: return cache[k]
        pt = Point(x, y); c = None
        for kk in BLOCK:
            g = sf.get(kk)
            if g is not None and shapely.covers(g, pt): c = kk; break
        if c is None:
            for kk, g in sf.items():
                if kk not in BLOCK and g is not None and shapely.covers(g, pt): c = kk; break
        cache[k] = c
        return c

    bld = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                             if b.poly().intersects(cb)] or [sbox(1e7, 1e7, 1e7 + 1, 1e7 + 1)])

    def ok(x, y, margin=.8, rad=0.0):
        pt = Point(x, y)
        if not (cb.buffer(-margin).covers(pt) and cls(x, y) not in BLOCK
                and not shapely.covers(bld, pt)): return False
        if rad > 0:
            disc = pt.buffer(rad, quad_segs=6)
            if shapely.intersects(bld, disc): return False
        return True

    def z(x, y, c=None):
        return float(ground(x, y)) + _DZ.get(c if c is not None else cls(x, y), .0)

    return sf, cls, ok, z


def _edge_target(sf, x, y, wants, span=90.0):
    """nearest point of a surface of one of the classes `wants`, within span metres"""
    pt = Point(x, y); best, bd = None, span
    for k in wants:
        g = sf.get(k)
        if g is None: continue
        q = nearest_points(pt, g)[1]
        d = pt.distance(q)
        if d < bd: bd, best = d, (q.x, q.y)
    return best


def _worn(m, sf, ok, z, a, b, r, w=1.3):
    """one worn path: a, b nudged to free ground, slight sag in the middle, gravel"""
    if not ok(*a): a = R.push_out(a[0], a[1], .5) or a
    if not ok(*b): b = R.push_out(b[0], b[1], .5) or b
    if a is None or b is None: return
    L = math.dist(a, b)
    if L < 3 or L > 80: return
    bg = sf.get("building")
    if bg is not None and LineString([a, b]).intersects(bg): return
    n = max(2, int(L / 6))
    nx, ny = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
    pts = [a]
    for i in range(1, n):
        t = i / n; o = r.uniform(-1.2, 1.2) * min(1.0, L / 20)
        px, py = a[0] + (b[0] - a[0]) * t + nx * o, a[1] + (b[1] - a[1]) * t + ny * o
        if not ok(px, py, margin=.3): continue
        pts.append((px, py))
    pts.append(b)
    if R.in_lane(*pts[0], .3) or R.in_lane(*pts[-1], .3): return
    m.ribbon("gravel", pts, w, lambda xs, ys: ground(xs, ys) + .025, "#c6bfae")


def _clothes_line(m, ok, z, p, q, r, sf=None):
    """two posts and a sagging line with a few cloths between them"""
    if not ok(*p) or not ok(*q): return
    bg = sf.get("building") if sf is not None else None
    if bg is not None and LineString([p, q]).intersects(bg): return
    zg = max(z(*p), z(*q))
    m.tube("metal", [(p[0], p[1], z(*p)), (p[0], p[1], zg + 2.1)], .035, 5)
    m.tube("metal", [(q[0], q[1], z(*q)), (q[0], q[1], zg + 2.1)], .035, 5)
    top = zg + 2.0
    m.tube("metal_dark", [(p[0], p[1], top), ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, top - .18), (q[0], q[1], top)], .007, 4)
    L = math.dist(p, q)
    n = max(2, int(L / 1.6))
    for i in range(n):
        t = (i + .5) / n
        x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t
        zz = top - .18 * (1 - abs(2 * t - 1) ** 2)
        wd = r.uniform(.5, .9); h = r.uniform(.7, 1.2)
        m.quad("fabric", (x - wd / 2, y, zz), (x + wd / 2, y, zz), (x + wd / 2, y, zz - h), (x - wd / 2, y, zz - h), r.choice(_CLOTH))


def _garden(m, ok, z, rect, r):
    """a small front garden: wooden posts, two wires, dark soil rows inside"""
    (x0, y0), (x1, y1) = rect
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    if not all(ok(*c, margin=.3) for c in corners): return
    zz = [z(*c) for c in corners]
    base = max(zz)
    for (cx, cy), cz in zip(corners, zz):
        m.tube("wood", [(cx, cy, cz), (cx, cy, base + 1.05)], .035, 5)
    for h in (.45, .85):
        ring = [(x, y, base + h) for x, y in corners]
        m.tube("metal_dark", ring + ring[:1], .008, 4)
    # soil rows along the long side
    ax = abs(x1 - x0) >= abs(y1 - y0)
    ln, wd = (abs(x1 - x0), abs(y1 - y0)) if ax else (abs(y1 - y0), abs(x1 - x0))
    for i in range(max(1, int(wd / 1.2))):
        t = (i + .5) / max(1, int(wd / 1.2))
        if ax:
            a = (x0 + .4, y0 + wd * t - .18); b = (x1 - .4, y0 + wd * t + .18)
        else:
            a = (x0 + wd * t - .18, y0 + .4); b = (x0 + wd * t + .18, y1 - .4)
        m.drape("soil", Polygon([a, (b[0], a[1]), b, (a[0], b[1])]), .04, 2.0, "#6a5a44")


def build(cell, m, lod):
    if lod > 0: return
    sf, cls, ok, z = _site(cell)
    r = rng(cell, "cells")

    # ---- worn paths through the courtyards: from stairwell doors into the yard
    doors = []
    for b in D.buildings:
        if b.cell != cell or not b.get("entrances"): continue
        Rr = b.ring
        for e in b["entrances"]:
            i = e["edge"]; a = e["at"]
            p0, p1 = Rr[i], Rr[(i + 1) % len(Rr)]
            L = math.dist(p0, p1)
            if L < .1: continue
            t = min(max(a / L, 0), 1)
            x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            n = b.edges[i].get("normal") or (0, 0)
            dx, dy = x + n[0] * 1.6, y + n[1] * 1.6
            if not ok(dx, dy): continue
            doors.append((dx, dy, b.id))
    yg = sf.get("yard")
    yards = [g for g in shapely.get_parts(yg) if g.geom_type == "Polygon" and g.area > 250] if yg is not None else []
    for (dx, dy, bid) in doors:
        best, bd = None, 1e9
        for g in yards:
            q = nearest_points(Point(dx, dy), g)[1]
            d = Point(dx, dy).distance(q)
            if d < bd: bd, best = d, (q.x, q.y)
        if best is None: continue
        _worn(m, sf, ok, z, (dx, dy), best, rng(bid, "path"))

    # ---- the Кюлуците garden: a gravel ring where the trees stand, short links out
    gx, gy = 3824.0, 2738.0
    ring = [(gx + 10 * math.cos(a), gy + 8 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 13)]
    m.ribbon("gravel", ring, 1.6, lambda xs, ys: ground(xs, ys) + .03, "#c9c2b1")
    for a in (0.4, 2.2, 4.4):
        _worn(m, sf, ok, z, (gx + 10 * math.cos(a), gy + 8 * math.sin(a)),
              _edge_target(sf, gx + 14 * math.cos(a), gy + 12 * math.sin(a), ("pavement", "path_paved", "path_unpaved"), 60) or (gx, gy), r, 1.4)

    # ---- clothes lines across two courtyards
    _clothes_line(m, ok, z, (3877.0, 2742.0), (3889.0, 2744.5), rng(cell, "cl1"), sf)
    _clothes_line(m, ok, z, (3946.0, 2724.0), (3956.0, 2729.0), rng(cell, "cl2"), sf)
    _clothes_line(m, ok, z, (3884.0, 2637.0), (3893.0, 2641.0), rng(cell, "cl3"), sf)

    # ---- small fenced front gardens of the Черномен houses (west edge)
    for i, (x0, y0, x1, y1) in enumerate([(3801.5, 2599.5, 3808.0, 2608.0), (3817.0, 2608.0, 3823.0, 2617.0),
                                          (3800.5, 2628.0, 3806.0, 2636.5), (3820.0, 2680.0, 3826.5, 2688.0)]):
        _garden(m, ok, z, ((x0, y0), (x1, y1)), rng(cell, "gd", i))


def place(cell):
    sf, cls, ok, z = _site(cell)
    r = rng(cell, "props")

    # benches and bins in the garden, facing the ring path
    for i, (x, y, rot) in enumerate([(3826.5, 2712.0, 200), (3812.0, 2727.0, 20), (3821.0, 2735.5, 320)]):
        if not ok(x, y): continue
        yield "furniture/bench_iron" if i % 2 else "furniture/bench", x, y, z(x, y), rot + r.uniform(-6, 6), 1.0
    if ok(3819.0, 2712.5): yield "furniture/picnic_table", 3819.0, 2712.5, z(3819.0, 2712.5), r.uniform(0, 180), 1.0
    for (x, y) in [(3824.0, 2715.0), (3814.5, 2731.0)]:
        if ok(x, y): yield "furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0

    # bins and a bench at the two busiest courtyard corners
    for (x, y, rot) in [(3879.5, 2740.0, 90), (3949.0, 2726.5, 0)]:
        if not ok(x, y): continue
        yield "furniture/bench", x, y, z(x, y), rot, 1.0
        bx, by = x + 2.2, y + .4
        if ok(bx, by): yield "furniture/bin_steel", bx, by, z(bx, by), r.uniform(0, 360), 1.0

    # grey container groups at the yard edges (nothing mapped here)
    for (x, y, ang) in [(3876.0, 2748.5, 95), (3892.0, 2631.0, 10), (3970.0, 2646.0, 80)]:
        if not ok(x, y): continue
        q = R.push_out(x, y, 1.2) or (x, y)
        n = 2 if r.random() < .6 else 1
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for i in range(n):
            xx, yy = q[0] + ca * 1.7 * i, q[1] + sa * 1.7 * i
            if ok(xx, yy) and not R.in_lane(xx, yy, .3):
                yield "furniture/container" if r.random() < .8 else "furniture/container_green", xx, yy, z(xx, yy), ang + r.uniform(-4, 4), 1.0