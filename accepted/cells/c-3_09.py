"""c-3_09 - villa district north of Рождество, garages, the Art Café and Одрин маркет.

Ground details: a gravel forecourt for the garages, dirt paths from the villas
to the nearest road, paved entries for the two corner shops, and a small paved
terrace with café tables by the Art Café on Рождество 18.
"""
import math
import numpy as np
from shapely import Polygon, LineString, Point
from shapely.ops import nearest_points
from ks import D, ground, rng

ROAD_KINDS = ("residential", "tertiary", "service", "unclassified")

# ---- named sizes
PATH_W = 2.2          # villa dirt path
GARAGE_APRON = 9.0    # depth of the garage forecourt

GARAGES = [(-2371.9, 286.8), (-2377.1, 284.8), (-2368.3, 262.6), (-2363.1, 264.7)]   # w600859585
CAFE = [(-2329.7, 332.9), (-2329.0, 327.4), (-2334.6, 326.7), (-2333.0, 315.6), (-2329.0, 312.6),
        (-2296.5, 317.1), (-2297.5, 324.0), (-2291.4, 324.8), (-2291.8, 327.1), (-2285.7, 327.9),
        (-2288.2, 345.8), (-2307.1, 343.2), (-2306.1, 336.2)]                        # w167324163

# villas that get a worn dirt path to the road
VILLAS = ("w312687545", "w437357746", "w437357744", "w174920904", "w1334804878")
# shops that get a paved entry
PAVED_ENTRY = ("w312687573", "w312687597", "w312687601")


def _roads(cell):
    return [(r, LineString(r["pts"])) for r in D.in_cell("roads", cell) if r["kind"] in ROAD_KINDS]


def _g(x, y, dz=0.0):
    return float(ground(x, y)) + dz


def _edge_point(ring, i, t, off):
    """point off= metres outside edge i of a CCW ring at fraction t; + outward angle (deg)"""
    p, q = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
    d = q - p; L = float(np.hypot(*d)); d = d / L
    n = np.array([d[1], -d[0]])
    cen = np.mean(ring, axis=0); mid = p + d * L / 2
    if float(np.dot(n, mid - cen)) < 0: n = -n
    pt = p + d * L * t + n * off
    return (float(pt[0]), float(pt[1])), math.degrees(math.atan2(n[1], n[0]))


def _path_to_road(cell, m, bid, rl, mat, dz, width):
    """strip from the kerb of the nearest road to the closest wall of the building"""
    poly = Polygon(D.by_id[bid]["ring"])
    cx, cy = poly.centroid.x, poly.centroid.y
    best, bd = None, 1e18
    for r, g in rl:
        q = nearest_points(Point(cx, cy), g)[1]
        d = (q.x - cx) ** 2 + (q.y - cy) ** 2
        if d < bd: bd, best = d, (q.x, q.y, r["width"])
    if best is None: return None
    qx, qy, rw = best
    pb = nearest_points(Point(qx, qy), poly.exterior)[1]
    v = np.array([pb.x - qx, pb.y - qy]); L = float(np.hypot(*v))
    if L - rw / 2 < 1.2: return None
    v /= L
    s = (qx + v[0] * (rw / 2 + .15), qy + v[1] * (rw / 2 + .15))
    e = (qx + v[0] * (L - .3), qy + v[1] * (L - .3))
    m.ribbon( mat, [s, e], width, lambda xs, ys: ground(np.asarray(xs), np.asarray(ys)) + dz)
    return (e, math.degrees(math.atan2(-v[1], -v[0])))


def build(cell, m, lod):
    if lod: return
    rl = _roads(cell)
    r = rng(cell, "cells")
    zsoil = lambda xs, ys: ground(np.asarray(xs), np.asarray(ys)) + 0.09
    zpave = lambda xs, ys: ground(np.asarray(xs), np.asarray(ys)) + 0.15

    # ---- gravel forecourt for the garages (doors face the service road, east side)
    p, q = np.array(GARAGES[3]), np.array(GARAGES[0])           # east face
    d = q - p; L = float(np.hypot(*d)); d /= L
    n = np.array([d[1], -d[0]])
    if n[0] < 0: n = -n
    apron = Polygon([p, q, q + n * GARAGE_APRON, p + n * GARAGE_APRON])
    for rr, g in rl: apron = apron.difference(g.buffer(2.3))
    if not apron.is_empty: m.drape( "gravel", apron, dz=0.09, step=4)

    # ---- worn dirt paths from the villas to the road
    for bid in VILLAS:
        _path_to_road(cell, m, bid, rl, "soil", .09, PATH_W)
    # paved entries for the corner shops
    for bid in PAVED_ENTRY:
        _path_to_road(cell, m, bid, rl, "paving", .15, 2.8)

    # ---- Art Café: paved terrace on the west side, clipped clear of the building
    terr = Polygon([(-2341.0, 330.0), (-2332.5, 328.0), (-2330.5, 316.5), (-2339.5, 318.0)])
    terr = terr.difference(Polygon(CAFE).buffer(.4))
    if not terr.is_empty: m.drape( "paving_slab", terr, dz=0.15, step=4)

    # ---- small paved landing where the market door meets Рождество (4 m from the kerb)
    lp = Polygon([(-2322.0, 226.0), (-2317.0, 228.8), (-2319.0, 232.2), (-2324.0, 229.4)])
    m.drape( "paving_slab", lp, dz=0.15, step=4)


def place(cell):
    rl = _roads(cell)
    r = rng(cell, "place")
    out = []
    # café tables on the terrace
    for (x, y, a) in ((-2336.5, 325.5, 15), (-2334.8, 320.5, 80), (-2337.8, 320.0, 140)):
        out.append(("furniture/picnic_table", x, y, _g(x, y, .15), a + r.uniform(-10, 10), .8))
    out.append(("furniture/bin_steel", -2333.0, 329.5, _g(-2333.0, 329.5, .06), 40.0, 1.0))
    # market: bikes and a bin by the landing, clear of the doorway
    out.append(("furniture/bike_rack", -2321.0, 231.5, _g(-2321.0, 231.5, .15), 55.0, 1.0))
    out.append(("furniture/bin_steel", -2316.5, 225.0, _g(-2316.5, 225.0, .06), 100.0, 1.0))
    # a bench by the 3-floor brick on the corner, facing the street
    (x, y), a = _edge_point([(-2338.9, 234.4), (-2330.5, 219.3), (-2319.1, 225.7), (-2327.5, 240.7)], 0, .5, 2.5)
    out.append(("furniture/bench", x, y, _g(x, y, .06), a + r.uniform(-6, 6), 1.0))
    # bins and a container behind the garages (doors face the service road east)
    out.append(("furniture/bin_steel", -2366.0, 260.0, _g(-2366.0, 260.0, .06), 120.0, 1.0))
    out.append(("furniture/container", -2374.0, 289.0, _g(-2374.0, 289.0, .06), 115.0, 1.0))
    yield from out