"""c-5_09 - school complex, shop row, warehouses, new 6-floor block, two building sites.

Ground details: worn gravel paths between the mapped stops and the buildings,
a paved forecourt for the shop row, an entrance path for the new apartments,
and a sheet-metal construction fence with a cabin on the big building site.
"""
import math
import numpy as np
from shapely import Polygon, LineString, Point, box
from shapely.ops import nearest_points
from ks import D, ground, rng

ROAD_KINDS = ("residential", "tertiary", "service", "unclassified")

# ---- named sizes
PATH_W = 2.4          # worn gravel path
FENCE_H = 2.05        # construction sheet fence
PANEL_W = 2.6         # one sheet
SHOP_APRON = 6.5      # depth of the shop-row forecourt

# key map facts (rings straight from the data, see ks info)
SCHOOL = [(-2726.6, 235.3), (-2723.7, 218.3), (-2680.6, 225.7), (-2683.5, 242.7)]   # w167324532
SHOPS = [(-2731.6, 300.8), (-2730.3, 293.0), (-2693.2, 299.2), (-2694.5, 307.0)]    # w167324001
MODERN = [(-2790.9, 390.7), (-2786.1, 375.7), (-2757.3, 384.9), (-2762.1, 399.9)]   # w863281984
SITE = [(-2747.08, 340.55), (-2682.07, 362.36), (-2684.83, 371.68), (-2686.52, 376.57),
        (-2668.76, 381.54), (-2664.99, 382.82), (-2657.13, 386.29), (-2654.41, 386.96),
        (-2652.28, 390.97), (-2656.97, 405.25), (-2682.7, 398.02), (-2709.82, 391.4),
        (-2737.05, 385.42), (-2741.21, 367.31)]                                     # w1448033358


def _roads(cell):
    return [(r, LineString(r["pts"])) for r in D.in_cell("roads", cell) if r["kind"] in ROAD_KINDS]


def _near_road(rl, x, y):
    best, bd = None, 1e18
    for r, g in rl:
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd: bd, best = d, (q.x, q.y)
    return best


def _far_from_roads(rl, pt, need=2.6):
    pt = (float(pt[0]), float(pt[1]))
    return all(math.dist(pt, (lambda q: (q.x, q.y))(nearest_points(Point(*pt), g)[1])) > need for _, g in rl)


def _edge_point(ring, i, t, off):
    """point off= metres outside edge i of a CCW ring, at fraction t along it; + outward angle"""
    p, q = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
    d = q - p; L = float(np.hypot(*d)); d = d / L
    n = np.array([d[1], -d[0]])
    cen = np.mean(ring, axis=0); mid = p + d * L / 2
    if float(np.dot(n, mid - cen)) < 0: n = -n
    pt = p + d * L * t + n * off
    return (float(pt[0]), float(pt[1])), math.degrees(math.atan2(n[1], n[0]))


def _g(x, y, dz=0.0):
    return float(ground(x, y)) + dz


def build(cell, m, lod):
    if lod: return                                   # nothing at distance
    rl = _roads(cell)
    r = rng(cell, "cells")
    zpath = lambda xs, ys: ground(np.asarray(xs), np.asarray(ys)) + 0.09

    # ---- worn gravel path: bus stop (ПГСС 1566) -> shop row -> school yard
    m.ribbon( "gravel", [(-2764.0, 279.0), (-2752.0, 282.0), (-2742.0, 285.0), (-2733.5, 289.0)],
             PATH_W, zpath)
    m.ribbon( "gravel", [(-2712.0, 298.0), (-2709.0, 285.0), (-2706.5, 268.0), (-2705.0, 252.0), (-2704.5, 241.0)],
             PATH_W, zpath)
    # short link school -> shop apron corner so the two do not float alone
    m.ribbon( "gravel", [(-2731.5, 292.0), (-2722.0, 295.0), (-2712.0, 298.0)], PATH_W * .8, zpath)

    # ---- paved forecourt along the shop row (front faces the service road to the north)
    p, q = np.array(SHOPS[3]), np.array(SHOPS[2])          # north face
    n = np.array([-(q - p)[1], (q - p)[0]]); n /= np.linalg.norm(n)
    if n[1] < 0: n = -n
    apron = Polygon([p, q, q + n * SHOP_APRON, p + n * SHOP_APRON])
    for rr, g in rl: apron = apron.difference(g.buffer(2.4))
    if not apron.is_empty: m.drape( "paving_slab", apron, dz=0.15, step=4)

    # ---- entrance path for the new 6-floor block (from Монтевидео to its SE corner)
    m.ribbon( "paving", [(-2751.5, 382.0), (-2755.0, 383.4), (-2758.0, 384.6)], PATH_W, 
             lambda xs, ys: ground(np.asarray(xs), np.asarray(ys)) + 0.15)
    m.drape( "paving_slab", Polygon([(-2759.5, 383.0), (-2756.0, 384.2), (-2757.0, 386.6), (-2760.5, 385.4)]), dz=0.15, step=4)

    # ---- construction site: sheet fence with a gate gap on the south edge.
    #  The site polygon reaches past the cell edge, so every run of sheets is
    #  clipped to a box just inside the cell bounds.
    gate_i, gate_u0, gate_u1 = 0, 24.0, 29.0              # gap where the service road arrives
    pal = ["#8fa3b0", "#b9bdc1", "#9db4c4", "#ccd0d3", "#7f96a6"]
    bx = D.cells[cell]["bounds"]
    inbox = box(bx[0] + .5, bx[1] + .5, bx[2] - .5, bx[3] - .5)
    for i in range(len(SITE)):
        clipped = LineString([SITE[i], SITE[(i + 1) % len(SITE)]]).intersection(inbox)
        if clipped.is_empty: continue
        parts = list(clipped.geoms) if clipped.geom_type == "MultiLineString" else [clipped]
        for ln in parts:
            cs = list(ln.coords)
            a0 = np.array(cs[0][:2]); b0 = np.array(cs[-1][:2])
            L = float(np.hypot(*(b0 - a0)))
            if L < .5: continue
            d = (b0 - a0) / L
            u = 0.0
            while u < L - 0.4:
                seg = min(PANEL_W, L - u)
                a, b = a0 + d * u, a0 + d * (u + seg)
                mid = (a + b) / 2
                if _far_from_roads(rl, mid, 2.6) and not (i == gate_i and u + seg > gate_u0 and u < gate_u1):
                    za, zb = _g(*a, .03), _g(*b, .03)
                    zt = _g(*mid, FENCE_H)
                    col = pal[int(r.random() * len(pal))]
                    m.quad( "flat", (*a, za), (*b, zb), (*b, zt), (*a, zt), color=col)
                    m.quad( "flat", (*b, za), (*a, za), (*a, zt), (*b, zt), color=col)
                    m.quad( "flat", (*a, zt), (*b, zt), (*b, zt + .06), (*a, zt + .06), color="#6d7276")
                    m.box( "metal_dark", (a[0], a[1], _g(*a, 1.05)), (.07, .07, 2.3), rot=math.degrees(math.atan2(d[1], d[0])))
                u += seg

    # site cabin near the SW corner, facing the gate
    cx, cy = -2736.0, 352.0
    ang = math.degrees(math.atan2(SITE[1][1] - SITE[0][1], SITE[1][0] - SITE[0][0]))
    m.box( "flat", (cx, cy, _g(cx, cy, 1.35)), (6.0, 2.5, 2.6), rot=ang, color="#b9c4cc")
    m.box( "flat", (cx, cy, _g(cx, cy, 2.72)), (6.3, 2.8, .14), rot=ang, color="#8b9298")
    # dirt tracks from the gate into the yard
    zsoil = lambda xs, ys: ground(np.asarray(xs), np.asarray(ys)) + 0.08
    m.ribbon( "soil", [(-2726.0, 351.0), (-2731.0, 352.0), (-2736.0, 353.0)], 4.0, zsoil)
    m.ribbon( "soil", [(-2726.5, 350.0), (-2712.0, 356.0), (-2700.0, 366.0), (-2692.0, 378.0)], 3.5, zsoil)
    # gravel apron just outside the gate where the service road ends
    m.drape( "gravel", Polygon([(-2729, 344), (-2722, 346), (-2723, 351), (-2730, 349)]), dz=0.09, step=4)


def place(cell):
    rl = _roads(cell)
    r = rng(cell, "place")
    out = []
    # benches on the school south face (edge 1->2), facing the yard
    for t in (.30, .68):
        (x, y), a = _edge_point(SCHOOL, 1, t, 1.7)
        out.append(("furniture/bench", x, y, _g(x, y, .06), a + r.uniform(-5, 5), 1.0))
    # bench + bin on the shop forecourt
    (x, y), a = _edge_point(SHOPS, 3, .35, 4.0)
    out.append(("furniture/bench_iron", x, y, _g(x, y, .15), a + r.uniform(-6, 6), 1.0))
    out.append(("furniture/bin_steel", x + 2.2, y + 1.2, _g(x + 2.2, y + 1.2, .06), r.uniform(0, 360), 1.0))
    # bins and bikes at the school north door (edge 3->0, near the middle)
    (x, y), a = _edge_point(SCHOOL, 3, .45, 2.0)
    out.append(("furniture/bin_steel", x, y, _g(x, y, .06), r.uniform(0, 360), 1.0))
    (x, y), a = _edge_point(SCHOOL, 3, .55, 2.2)
    out.append(("furniture/bike_rack", x, y, _g(x, y, .06), a + 90 + r.uniform(-8, 8), 1.0))
    # new apartments: bikes + bin by the entrance path
    out.append(("furniture/bike_rack", -2757.5, 383.0, _g(-2757.5, 383.0, .15), 105.0, 1.0))
    out.append(("furniture/bin_steel", -2759.0, 384.0, _g(-2759.0, 384.0, .06), 30.0, 1.0))
    yield from out