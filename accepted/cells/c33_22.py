"""c33_22 — Hadzhi Dimitar, south edge: three ЕПЖС-БС 69 panel slabs (bl.113/115/118, 1980-82)
with the courtyards and service road between them, the old-village houses along Кочо Честименски
and Въстаник, the small park in the east and the car park by bl.113.

What the generic modules leave empty, filled here:
  * the two mapped playgrounds get a sand bed with a low kerb (no leisure=playground area exists),
    the swings/slides come from props/furniture in place();
  * worn dirt paths from the slab entrances to the service road and the playgrounds;
  * two clothes lines in the courtyard between bl.113 and bl.115;
  * park: two flowerbeds with kerbs, benches along the path loop, picnic tables, park lamps;
  * benches under the courtyard trees, shrub groups along the slab faces.
All geometry is inside the cell box; heights come from ground(x, y).
"""
import math
import numpy as np
from shapely.geometry import Polygon, Point
from ks import ground, rng, surfaces

# ---- sizes (m) ------------------------------------------------------------------
SAND_DZ = 0.06           # playground bed above terrain (same as the generic playground class)
KERB_H = 0.16
PATH_DZ = 0.025          # worn dirt path above the grass
PATH_W = 1.6
POLE_H = 2.3             # clothes-line poles
CLOTH = ["#e8e4da", "#b9c4cf", "#bd7f6d", "#d9c9a0", "#8fa3b8", "#e3d9c2"]   # faded sheets, one red towel

PLAY1 = (4802.55, 2967.33)     # mapped playground points
PLAY2 = (4880.63, 2961.36)


def _blob(cx, cy, rx, ry, seed, wob=.22, n=14, ang=0.0):
    """Wobbly ellipse, counter-clockwise."""
    r = rng(cx, cy, seed)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1.0 + r.uniform(-wob, wob)
        u, v = math.cos(a) * rx * k, math.sin(a) * ry * k
        pts.append((cx + u * math.cos(ang) - v * math.sin(ang), cy + u * math.sin(ang) + v * math.cos(ang)))
    return pts


def _bed(m, cx, cy, rx, ry, seed, mat, dz, tint=None, kerb=True, ang=0.0):
    ring = _blob(cx, cy, rx, ry, seed, ang=ang)
    m.drape(mat, Polygon(ring), dz, 3, tint)
    if kerb:
        m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, KERB_H), (-.05, KERB_H)], ring + [ring[0]],
                closed=True, z=lambda xs, ys: ground(xs, ys), caps=False)
    return ring


def _path(m, pts, w=PATH_W):
    """Worn dirt path: a ribbon of soil on the terrain."""
    m.ribbon("soil", pts, w, lambda xs, ys: ground(xs, ys) + PATH_DZ, color="#8d7c66")


def _clothesline(m, a, b, n_cloth=3, seed=0):
    """Two poles and a sagging line with laundry between them."""
    r = rng(*a, "line", seed)
    za, zb = ground(*a), ground(*b)
    for (p, z) in ((a, za), (b, zb)):
        m.box("metal_dark", (p[0], p[1], z + POLE_H / 2), (.07, .07, POLE_H), color="#3f4246")
    # sagging line: 5 points, sag 12 cm
    ts = np.linspace(0, 1, 5)
    line = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
             za + (zb - za) * t + POLE_H - .12 * math.sin(math.pi * t)) for t in ts]
    m.tube("metal_dark", line, .012, sides=4, color="#33363a")
    # laundry
    for i in range(n_cloth):
        t = .18 + .64 * (i + .5) / n_cloth + r.uniform(-.05, .05)
        x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
        zt = za + (zb - za) * t + POLE_H - .12 * math.sin(math.pi * t)
        w = r.uniform(.7, 1.1); h = r.uniform(.9, 1.4)
        ang = math.atan2(b[1] - a[1], b[0] - a[0]) + r.uniform(-.07, .07)
        col = CLOTH[int(r.random() * len(CLOTH))]
        m.box("fabric", (x, y, zt - h / 2 - .01), (w, .02, h), rot=math.degrees(ang), color=col)


def build(cell, m, lod):
    if lod: return                      # lod 1: 2 500-triangle budget, nothing worth adding
    z = lambda xs, ys: ground(xs, ys)

    # ---- the two mapped playgrounds: sand bed + kerb -----------------------------
    _bed(m, PLAY2[0] - 2.6, PLAY2[1], 6.0, 4.4, "play2", "sand", SAND_DZ, "#dde2e0")
    _bed(m, PLAY1[0] + 2.4, PLAY1[1], 4.0, 3.1, "play1", "sand", SAND_DZ, "#d8dddb")
    # a couple of worn darker patches where everyone walks
    m.drape("sand", Polygon(_blob(PLAY2[0] - 3.5, PLAY2[1] + .6, 2.6, 1.6, "p2w", ang=.4)), SAND_DZ + .02, 3, "#cfd6d4")
    m.drape("sand", Polygon(_blob(PLAY1[0] + 1.6, PLAY1[1] - .4, 1.8, 1.2, "p1w", ang=.9)), SAND_DZ + .02, 3, "#ccd3d1")

    # ---- worn paths between the slabs, the service road and the playground -------
    _path(m, [(4863.0, 2950.0), (4868.5, 2954.5), (4873.5, 2958.5)])          # bl.113 -> playground
    _path(m, [(4883.5, 2963.5), (4887.5, 2967.5)])                            # playground -> service road
    _path(m, [(4875.5, 2956.0), (4882.0, 2946.0), (4888.5, 2937.0)])          # playground -> bl.115
    _path(m, [(4894.0, 2913.5), (4894.5, 2907.0)])                            # bl.115 -> Панайот Хитов
    _path(m, [(4806.5, 2963.5), (4810.0, 2959.0), (4813.0, 2956.5)])          # play1 -> footway/parking

    # ---- clothes lines in the courtyard east of bl.113 ---------------------------
    _clothesline(m, (4866.5, 2931.0), (4874.5, 2929.5), 3, 1)
    _clothesline(m, (4867.5, 2937.5), (4876.0, 2936.0), 2, 2)

    # ---- park flowerbeds (inside and beside the path loop) ------------------------
    for (cx, cy, rx, ry, sd) in ((4921.5, 2838.0, 2.9, 2.0, "fb1"), (4941.5, 2852.0, 2.0, 1.5, "fb2")):
        _bed(m, cx, cy, rx, ry, sd, "soil", .10, "#6f5a44", ang=.35)   # shrubs around them: see place()


def place(cell):
    z = lambda x, y: ground(x, y)
    r = rng(cell, "place")

    # ---- playground equipment (the mapped points, nothing else places them) -------
    for n, x, y, rot in (("furniture/slide", 4876.0, 2962.6, 205),
                         ("furniture/swing", 4881.6, 2962.0, 90),
                         ("furniture/climbing_frame", 4878.6, 2958.3, 0),
                         ("furniture/seesaw", 4880.6, 2957.6, 55)):
        yield n, x, y, z(x, y) + SAND_DZ, rot, 1.0
    for n, x, y, rot in (("furniture/swing", 4804.0, 2968.0, 0),
                         ("furniture/slide", 4807.2, 2965.8, 160)):
        yield n, x, y, z(x, y) + SAND_DZ, rot, .85

    # ---- benches: park path loop, courtyard trees, playgrounds --------------------
    for x, y, rot in ((4921.0, 2862.0, 90), (4934.0, 2845.0, 0), (4924.0, 2812.5, 180),
                      (4910.0, 2841.0, 180), (4930.0, 2878.0, 270),
                      (4868.0, 2952.0, 20), (4881.5, 2969.5, 130), (4872.0, 2958.0, 0),
                      (4808.6, 2963.6, 180), (4833.0, 2934.0, 270)):
        yield "furniture/bench_iron" if r.random() < .5 else "furniture/bench", x, y, z(x, y) + (.13 if _on_pavement(x, y) else .02), rot, .95 + .1 * r.random()

    # ---- picnic tables in the park ------------------------------------------------
    for x, y in ((4917.0, 2820.0), (4936.0, 2857.0)):
        yield "furniture/picnic_table", x, y, z(x, y) + .02, r.uniform(0, 180), 1.0

    # ---- park lamps on the path ---------------------------------------------------
    for x, y in ((4913.0, 2872.5), (4937.0, 2812.0)):
        yield "lights/lamp_park", x, y, z(x, y), r.uniform(0, 360), 1.0

    # ---- shrub groups: around the flowerbeds, along the slab faces ----------------
    for cx, cy, rx, ry in ((4921.5, 2838.0, 3.4, 2.5), (4941.5, 2852.0, 2.5, 2.0)):
        for i in range(6):
            a = 2 * math.pi * i / 6 + r.uniform(-.25, .25)
            x, y = cx + math.cos(a) * rx, cy + math.sin(a) * ry
            yield "trees/shrub" if r.random() < .6 else "trees/shrub_b", x, y, z(x, y), r.uniform(0, 360), .8 + .5 * r.random()
    for x, y in ((4886.6, 2922.0), (4886.2, 2927.5), (4864.5, 2926.0), (4865.0, 2941.0),
                 (4885.8, 2918.5)):
        yield "trees/shrub_b", x, y, z(x, y), r.uniform(0, 360), .9 + .4 * r.random()


_PAV = None
def _on_pavement(x, y):
    global _PAV
    if _PAV is None:
        _PAV = surfaces("c33_22").get("pavement")
    return _PAV is not None and _PAV.contains(Point(x, y))