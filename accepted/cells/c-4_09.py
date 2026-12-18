"""c-4_09 - plant nursery with two greenhouses, post-2000 apartments, an office and a florist.

Ground details: gravel works-paths from the service road into the greenhouse yard,
a post-and-wire fence with a gate, a water tank and a tool shed, paved entrance
paths for the apartment blocks, and a small forecourt for the florist.
"""
import math
import numpy as np
from shapely import Polygon, LineString, Point, box
import shapely
from shapely.ops import nearest_points
from ks import D, ground, rng

ROAD_KINDS = ("residential", "tertiary", "service", "unclassified")

# ---- named sizes
PATH_W = 2.6          # works path
FENCE_W, FENCE_E, FENCE_S = -2607.5, -2559.5, 264.5   # greenhouse yard x0,x1,y0
FENCE_E_N, GATE_Y0, GATE_Y1 = 309.5, 288.0, 292.5     # fence top y, gate gap on east side
POST_STEP = 3.0
WIRE_Z = (.55, 1.0, 1.45)

NURSERY = [(-2593.0, 270.0), (-2584.5, 273.3), (-2593.9, 297.2), (-2602.4, 293.8)]   # w167324193
GREEN2 = [(-2581.1, 289.2), (-2561.5, 296.6), (-2565.7, 307.6), (-2585.3, 300.3)]    # w167324236
FLORIST = [(-2599.0, 298.3), (-2568.8, 309.5), (-2571.7, 317.2), (-2587.1, 311.5), (-2588.9, 316.3), (-2603.7, 310.8)]

# buildings that get a paved entrance path from their nearest road
PAVED_ENTRY = ("w174921011", "w868637299", "w167324807", "w600859578", "w174921000")


def _roads(cell):
    return [(r, LineString(r["pts"])) for r in D.in_cell("roads", cell) if r["kind"] in ROAD_KINDS]


def _g(x, y, dz=0.0):
    return float(ground(x, y)) + dz


def _entrance(cell, m, bid, rl, mat, dz, width):
    """short paved strip from the kerb of the nearest road to the closest wall"""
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
    if L - rw / 2 < 1.5: return None
    v /= L
    s = (qx + v[0] * (rw / 2 + .15), qy + v[1] * (rw / 2 + .15))
    e = (qx + v[0] * (L - .3), qy + v[1] * (L - .3))
    m.ribbon( mat, [s, e], width, lambda xs, ys: ground(np.asarray(xs), np.asarray(ys)) + dz)
    return e


def build(cell, m, lod):
    if lod: return
    rl = _roads(cell)
    r = rng(cell, "cells")
    zg = lambda dz: (lambda xs, ys: ground(np.asarray(xs), np.asarray(ys)) + dz)

    # ---- gravel works-paths from the service road into the greenhouse yard
    m.ribbon( "gravel", [(-2550.0, 297.0), (-2556.0, 293.0), (FENCE_E + .1, 290.3)], PATH_W, zg(.09))
    m.ribbon( "gravel", [(-2539.2, 273.9), (-2547.0, 277.0), (-2554.0, 283.0), (-2556.5, 288.0), (FENCE_E + .1, 290.0)], PATH_W, zg(.09))
    # yard path between the two greenhouses
    m.ribbon( "gravel", [(-2556.5, 289.0), (-2566.0, 285.0), (-2576.0, 283.0), (-2584.0, 279.0)], PATH_W * .8, zg(.09))

    # ---- post-and-wire fence around the greenhouse yard facing the service road.
    #  East side full with a gate; the north stub only reaches from the corner of
    #  the florist building (its east wall at x=-2568.8) to the fence - further
    #  west the greenhouses and shops stand right up to the yard.
    sides = [((FENCE_E, FENCE_S), (FENCE_E, GATE_Y0)),                 # east lower
             ((FENCE_E, GATE_Y1), (FENCE_E, FENCE_E_N)),               # east upper
             ((-2568.5, FENCE_E_N), (FENCE_E, FENCE_E_N)),             # north stub
             ((-2600.0, FENCE_S), (FENCE_E, FENCE_S))]                 # south stub
    for (x0, y0), (x1, y1) in sides:
        L = math.hypot(x1 - x0, y1 - y0); n = max(1, round(L / POST_STEP))
        pts = [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1)]
        for (px, py) in pts:                                                    # posts
            m.box( "wood", (px, py, _g(px, py, .55)), (.09, .09, 1.7),
                  color="#7d6547" if r.random() < .5 else "#8a7250")
        for wz in WIRE_Z:                                                        # wires
            m.tube( "metal_dark", [(px, py, _g(px, py, wz)) for px, py in pts], .016, sides=4, caps=False)

    # ---- water tank on a concrete pad, and a tool shed in the yard
    tx, ty = -2571.0, 284.0
    m.box( "concrete", (tx, ty, _g(tx, ty, .10)), (3.4, 3.4, .22))
    m.revolve( "metal", [(.0, .2), (1.4, .2), (1.4, 2.5), (1.25, 2.72), (.5, 2.86), (.0, 2.88)],
              (tx, ty, _g(tx, ty, 0)), sides=14, color="#70787e")
    sx, sy = -2579.0, 271.0
    m.box( "wood", (sx, sy, _g(sx, sy, 1.15)), (3.2, 2.4, 2.3), rot=8, color="#8a6b48")
    m.box( "roof_metal", (sx, sy, _g(sx, sy, 2.38)), (3.5, 2.7, .14), rot=8, color="#7a5f52")

    # ---- paved entrance paths for the apartment blocks and the office
    for bid in PAVED_ENTRY:
        _entrance(cell, m, bid, rl, "paving", .15, 2.5)

    # ---- florist forecourt on the shop front (south face), with plant boxes.
    #  The second greenhouse stands right in front of part of this wall, so the
    #  apron is cut back to the open ground and the boxes go where there is room.
    near = box(*D.cells[cell]["bounds"]).buffer(30)
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])
    p, q = np.array(FLORIST[0]), np.array(FLORIST[1])
    d = q - p; L = float(np.hypot(*d)); d /= L
    n = np.array([d[1], -d[0]])
    if n[1] > 0: n = -n
    apron = Polygon([p, q, q + n * 5.0, p + n * 5.0]).difference(hs)
    for rr, g in rl: apron = apron.difference(g.buffer(2.4))
    if not apron.is_empty: m.drape( "paving_slab", apron, dz=0.15, step=4)
    ts = [t for t in np.arange(.08, .95, .04)
          if not hs.buffer(.7).contains(Point(*(p + d * L * t + n * 4.2)))]
    step = max(1, len(ts) // 4)
    for t in ts[::step][:4]:                                                       # boxes where the yard is open
        bx, by = p + d * L * t + n * 4.2
        j = r.uniform(-.12, .12)
        m.box( "wood", (bx, by, _g(bx, by, .3)), (.85, .85, .55), rot=j * 57, color="#6e573d")
        m.box( "leaf", (bx, by, _g(bx, by, .62)), (.7, .7, .18), rot=j * 57, color="#4e6b3a")


def place(cell):
    r = rng(cell, "place")
    out = []
    # bins: two by the corner shop, one beside the greenhouse gate, one where
    # the service road turns - all clear of the lanes and doorways
    for (x, y, a) in ((-2610.0, 303.5, 15), (-2603.0, 303.5, -20),
                      (-2556.5, 293.0, 80), (-2598.0, 322.5, 200)):
        out.append(("furniture/bin_steel", x, y, _g(x, y, .06), a + r.uniform(-12, 12), 1.0))
    # benches: one by the corner shop facing south, one by the gate
    out.append(("furniture/bench", -2604.0, 303.2, _g(-2604.0, 303.2, .06), 190.0 + r.uniform(-6, 6), 1.0))
    out.append(("furniture/bench_iron", -2555.0, 287.0, _g(-2555.0, 287.0, .15), 95.0, 1.0))
    # bikes by the shop and by the gate
    out.append(("furniture/bike_rack", -2612.0, 304.0, _g(-2612.0, 304.0, .06), 160.0, 1.0))
    out.append(("furniture/bike_rack", -2557.0, 295.5, _g(-2557.0, 295.5, .06), 70.0, 1.0))
    yield from out