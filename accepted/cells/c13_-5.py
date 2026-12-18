"""c13_-5 - Manastriski livadi North-West: the old village edge (blk.187А by the
allotment gardens and the fenced playground), blk.51А on Тодор Джебаров, the dirt
track east into the two new construction sites, and the Флора service road.
Details: worn dirt paths block -> playground -> pitch, allotment beds and a line
of soil along the gardens, hoarding round the construction plot by the track,
playground equipment, benches and bins.
All coordinates are metres, cell box [800,-2600,1000,-2400]."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import Mesh, D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ helpers
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "parking": 0.0, "yard": 0.06, "bare": 0.06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "pavement", "path_paved", "cycleway", "parking")

def _surface(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, pt): return k
    return None

def _ok(sf, x, y, margin=.2):
    c = _surface(sf, x, y)
    if c in _BLOCK or R.in_lane(x, y, margin): return False
    return True

def _worn(m, sf, pts, width=1.6):
    """dirt footpath: 2 m steps, pieces that fall in a traffic lane or on a paved
    surface are dropped (a worn path shows on grass and dirt only)"""
    run = []
    def flush():
        nonlocal run
        if len(run) > 1:
            m.ribbon("soil", run, width, lambda xs, ys: ground(xs, ys) + 0.085)
        run = []
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int(round(math.dist(a, b) / 2.0)))
        for k in range(n + 1):
            t = k / n
            p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            if not _ok(sf, *p): flush()
            elif not run or math.dist(run[-1], p) > .05:
                run.append(p)
    flush()

def _dirt(m, sf, poly, dz=.075):
    """worn dirt patch: the polygon clipped to grass/yard/bare so it never lands
    on a road or inside a building"""
    allowed = shapely.union_all([g for k, g in sf.items() if k in ("grass", "yard", "bare") and g is not None and not g.is_empty])
    q = shapely.intersection(poly, allowed)
    for g in shapely.get_parts(q) if q.geom_type.startswith("Multi") else ([q] if not q.is_empty else []):
        if g.geom_type == "Polygon" and g.area > 1.5:
            m.drape("soil", g, dz, step=2)

def _hoard(m, ring, h=2.2, gate=()):
    """construction hoarding: sheet panels between steel posts, gate = skipped segments"""
    r = list(ring)
    if math.dist(r[0], r[-1]) > 1e-6: r = r + [r[0]]
    rr = rng("c13_-5", "hoard")
    COL = ["#75838a", "#6d7f85", "#7c888e", "#68787e"]
    seg = 0
    for a, b in zip(r[:-1], r[1:]):
        n = max(1, int(round(math.dist(a, b) / 2.5)))
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            px, py = a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0
            qx, qy = a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1
            mx, my = (px + qx) / 2, (py + qy) / 2
            z = float(ground(mx, my))
            if seg not in gate:
                m.box("metal", (mx, my, z + h / 2), (math.dist((px, py), (qx, qy)), .05, h), ang,
                      color=rr.choice(COL), bottom=False)
            m.box("metal_dark", (px, py, z + (h + .15) / 2), (.09, .09, h + .15), 0, bottom=False)
            seg += 1

def _clothes(m, a, b):
    """two steel poles with two sagging lines between them"""
    za, zb = float(ground(*a)), float(ground(*b))
    for p, z in ((a, za), (b, zb)):
        m.tube("metal", [(*p, z), (*p, z + 2.3)], .035, sides=5, color="#6f7a80")
    for h in (1.75, 2.1):
        pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                za + (zb - za) * t + h - .18 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 6)]
        m.tube("metal_dark", pts, .012, sides=4, caps=False)

# ------------------------------------------------------------------ build
# the playground (w1209118012), fenced; the pitch south of it; the allotment
# gardens strip east; blk.187А at the crossroads by Флора
GARDEN = Polygon([(821.3, -2453.2), (825.0, -2455.6), (836.0, -2431.8), (832.0, -2431.2), (831.4, -2435.0), (827.5, -2443.2)])
PLAY = Polygon([(827.5, -2458.0), (820.8, -2454.2), (816.0, -2462.6), (822.7, -2466.4)])
SITE159 = [(960.3, -2438.9), (953.4, -2447.1), (942.1, -2475.6), (943.3, -2478.8), (984.4, -2490.1), (993.3, -2465.6), (980.1, -2461.8), (985.9, -2447.2)]

def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)
    r = rng("c13_-5", "cell")

    # worn paths: blk.187А -> playground gate, playground -> pitch, block -> bench/pitch
    _worn(m, sf, [(812.0, -2437.0), (814.5, -2443.0), (817.5, -2449.0), (820.0, -2453.5)])
    _worn(m, sf, [(817.0, -2464.0), (815.8, -2468.0), (814.0, -2473.0)], width=1.4)
    _worn(m, sf, [(807.5, -2437.0), (806.5, -2444.0), (807.0, -2451.0), (808.0, -2455.0)], width=1.4)
    # along the allotment gardens, block side to the far end
    _worn(m, sf, [(823.0, -2450.0), (826.0, -2444.0), (829.0, -2437.0), (832.0, -2432.5)], width=1.2)
    # blk.51А on Тодор Джебаров: door to the pavement
    _worn(m, sf, [(975.0, -2421.0), (971.5, -2417.5), (968.0, -2414.0)], width=1.5)

    # dirt aprons: in front of blk.187А and along the village track
    _dirt(m, sf, Polygon([(802.0, -2442.0), (820.0, -2444.0), (822.0, -2438.0), (818.0, -2428.0), (804.0, -2426.0), (800.5, -2432.0)]))
    _dirt(m, sf, Polygon([(838.0, -2436.0), (856.0, -2433.0), (874.0, -2429.0), (890.0, -2429.5), (890.0, -2425.5), (872.0, -2425.0), (852.0, -2428.5), (838.5, -2431.5)]))

    # allotment beds: small soil plots inside the garden strip, kept clear of
    # the service road that runs along its west edge
    for i, (cx, cy) in enumerate([(825.8, -2446.9), (828.5, -2441.8), (831.3, -2436.6)]):
        ang = math.radians(62)
        w, d = 3.2, 1.8
        ca, sa = math.cos(ang), math.sin(ang)
        bed = Polygon([(cx + u * ca - v * sa, cy + u * sa + v * ca) for u, v in
                       [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]])
        _dirt(m, sf, bed, dz=.09)
        # a couple of stakes at the corners of every second bed
        if i % 2 == 0:
            for u, v in [(-w / 2, -d / 2), (w / 2, d / 2)]:
                x, y = cx + u * ca - v * sa, cy + u * sa + v * ca
                z = float(ground(x, y))
                m.tube("wood", [(x, y, z), (x, y, z + .8)], .03, sides=4, color="#7a6244")

    # clothes lines in the yard of blk.187А, south of the block, clear of the road
    _clothes(m, (811.0, -2446.0), (815.5, -2447.5))
    _clothes(m, (806.0, -2449.0), (810.5, -2450.5))

    # hoarding round the construction plot by the track (w1583412159). The
    # residential street w1254920420 runs along the site's west edge and
    # w301777156 dead-ends right against the south-west corner, so the
    # west/south-west side is chamfered ~2 m inside the plot; the gate is
    # left open mid-chamfer, facing the dead end of w301777156
    _hoard(m, [(960.34, -2438.87), (956.2, -2447.0), (950.5, -2477.5), (982.4, -2486.3),
               (984.4, -2490.1), (993.3, -2465.6), (980.1, -2461.8), (985.9, -2447.2)],
           h=2.2, gate=(7,))

def place(cell):
    sf = surfaces(cell)
    def spot(x, y):
        c = _surface(sf, x, y)
        if c in _BLOCK or R.in_lane(x, y, .3): return None
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    def add(name, x, y, rot=0.0, sc=1.0):
        z = spot(x, y)
        if z is not None: out.append((name, x, y, round(z, 2), rot, sc))
    # playground equipment (w1209118012), set into the fenced asphalt surface
    add("furniture/swing", 821.0, -2457.5, 35)
    add("furniture/slide", 823.5, -2459.0, 210)
    add("furniture/climbing_frame", 820.0, -2462.5, 35)
    add("furniture/seesaw", 824.0, -2463.5, 120)
    add("furniture/spring_rider", 817.5, -2460.5, 300, .9)
    # bench and bin at the playground gate, facing the equipment
    add("furniture/bench", 815.0, -2452.0, 55)
    add("furniture/bin_steel", 813.8, -2452.4, 0)
    # a bench by the pitch, facing it
    add("furniture/bench_iron", 811.5, -2472.0, 115)
    add("furniture/bin_steel", 812.8, -2471.2, 0)
    # bin at the end of the allotment path
    add("furniture/bin_steel", 833.5, -2434.0, 0)
    # blk.51А entrance: bench and bike rack on the pavement side
    add("furniture/bench_iron", 974.0, -2419.5, 235)
    add("furniture/bike_rack", 976.5, -2418.0, 235)
    return out