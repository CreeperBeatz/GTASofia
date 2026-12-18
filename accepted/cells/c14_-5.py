"""c14_-5 - Manastriski livadi South: the last village houses along the gravel
roads (Мичман Тодор Саев, the unnamed tracks off Флора) and the 4-floor block
w174618039 by the main track.
Details: worn dirt paths house-to-house and house-to-road, dirt yards, clothes
lines with sheets, fruit trees in the yards, bins and a bench by the block.
All coordinates are metres, cell box [1000,-2600,1200,-2400]."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from ks import Mesh, D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ helpers
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "parking": 0.0, "yard": 0.06, "bare": 0.06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway", "parking")

def _surface(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, pt): return k
    return None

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
            c = _surface(sf, *p)
            if c in _BLOCK or R.in_lane(*p, .2): flush()
            elif not run or math.dist(run[-1], p) > .05:
                run.append(p)
    flush()

def _dirt(m, sf, poly, dz=.075):
    """worn dirt patch: the polygon clipped to grass/yard/bare"""
    allowed = shapely.union_all([g for k, g in sf.items() if k in ("grass", "yard", "bare") and g is not None and not g.is_empty])
    q = shapely.intersection(poly, allowed)
    parts = shapely.get_parts(q) if q.geom_type.startswith("Multi") else ([q] if not q.is_empty else [])
    for g in parts:
        if g.geom_type == "Polygon" and g.area > 1.5:
            m.drape("soil", g, dz, step=2)

def _clothes(m, a, b, sheets=()):
    """two steel poles with two sagging lines between them; sheets = (t, width,
    colour) hanging from the lower line"""
    za, zb = float(ground(*a)), float(ground(*b))
    for p, z in ((a, za), (b, zb)):
        m.tube("metal", [(*p, z), (*p, z + 2.3)], .035, sides=5, color="#6f7a80")
    for h in (1.75, 2.1):
        pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                za + (zb - za) * t + h - .18 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 6)]
        m.tube("metal_dark", pts, .012, sides=4, caps=False)
    for t, w, col in sheets:
        x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t + 1.75 - .18 * math.sin(math.pi * t)
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        m.box("fabric", (x, y, z - w / 2 + .05), (.04, w, w - .1), ang, color=col, bottom=False)

# ------------------------------------------------------------------ build
# house clusters: A by the main track (w174618039/-006/-031, the shed),
# B by the service road north-east, C along the north edge of the cell
def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)

    # --- cluster A: doors to the track, and a lane joining the houses
    _worn(m, sf, [(1109.0, -2549.0), (1109.0, -2543.0), (1108.5, -2537.5)])          # w174618039
    _worn(m, sf, [(1129.0, -2549.0), (1129.0, -2543.0)], width=1.4)                   # w174618006
    _worn(m, sf, [(1150.0, -2555.0), (1149.5, -2548.0)], width=1.4)                   # w174618031
    _worn(m, sf, [(1136.0, -2567.0), (1135.0, -2558.0), (1134.0, -2549.0), (1133.5, -2543.5)], width=1.3)   # the shed
    _worn(m, sf, [(1109.0, -2549.5), (1119.0, -2551.0), (1129.0, -2549.5)], width=1.2)  # lane between the doors
    # --- cluster B: houses to the service road
    _worn(m, sf, [(1136.0, -2458.0), (1133.0, -2465.0), (1131.0, -2470.0)], width=1.4)   # w431094029
    _worn(m, sf, [(1123.0, -2451.0), (1126.0, -2458.0), (1129.0, -2464.0)], width=1.3)   # w1286131306
    _worn(m, sf, [(1099.0, -2472.0), (1110.0, -2470.0), (1120.0, -2469.0), (1128.0, -2470.0)], width=1.3)  # w1286131305 to the road
    # --- cluster C: the village lane along the north edge, branches to the houses
    _worn(m, sf, [(1013.0, -2426.0), (1030.0, -2422.0), (1050.0, -2418.0), (1070.0, -2419.0), (1089.0, -2419.0), (1103.0, -2421.0), (1113.0, -2421.0)], width=1.5)
    _worn(m, sf, [(1089.0, -2419.0), (1084.0, -2412.0), (1080.0, -2405.5)], width=1.3)   # to the service road at the cell edge
    _worn(m, sf, [(1059.0, -2417.0), (1063.0, -2412.0), (1066.0, -2408.0)], width=1.3)   # w174734714
    _worn(m, sf, [(1001.0, -2405.0), (1006.0, -2415.0), (1010.0, -2424.0), (1013.0, -2427.5)], width=1.3)   # w431094037 / w174734737

    # --- dirt yards: worn ground between the houses of each cluster
    _dirt(m, sf, Polygon([(1100.0, -2572.0), (1128.0, -2570.0), (1152.0, -2566.0), (1156.0, -2552.0), (1140.0, -2545.0), (1112.0, -2546.0), (1100.0, -2552.0)]))
    _dirt(m, sf, Polygon([(1118.0, -2478.0), (1142.0, -2476.0), (1146.0, -2458.0), (1140.0, -2444.0), (1120.0, -2442.0), (1112.0, -2456.0), (1114.0, -2470.0)]))
    _dirt(m, sf, Polygon([(1002.0, -2432.0), (1032.0, -2428.0), (1062.0, -2422.0), (1092.0, -2424.0), (1112.0, -2426.0), (1114.0, -2414.0), (1084.0, -2410.0), (1050.0, -2412.0), (1020.0, -2416.0), (1002.0, -2420.0)]))

    # --- clothes lines with sheets: yards of clusters A and C, kept clear of
    # the buildings (the old poles by w174618039 stood inside it)
    _clothes(m, (1127.0, -2546.0), (1132.0, -2547.0), sheets=[(.3, 1.1, "#b7b1a3"), (.62, .9, "#9a8f86")])
    _clothes(m, (1141.0, -2548.0), (1145.5, -2549.5), sheets=[(.5, 1.0, "#a7aeb2")])
    _clothes(m, (1099.0, -2418.5), (1103.5, -2421.0), sheets=[(.35, 1.0, "#bcb4a2")])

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
    # cluster A: bench, bin and postbox on the pavement strip in front of the
    # block w174618039, facing the track
    add("furniture/bench", 1106.5, -2537.6, 90)
    add("furniture/bin_steel", 1108.8, -2537.9, 0)
    add("furniture/postbox", 1111.0, -2538.6, 90)
    # cluster B: bin at the lane end by the service road
    add("furniture/bin_steel", 1120.0, -2469.0, 0)
    # cluster C: a bench in the yard by the houses
    add("furniture/bench_iron", 1100.5, -2424.5, 90)
    # fruit trees in the yards (old village orchards)
    add("trees/fruit", 1140.0, -2547.5, 0, 1.0)
    add("trees/fruit", 1146.0, -2554.0, 0, .9)
    add("trees/fruit", 1078.0, -2417.0, 0, 1.0)
    add("trees/shrub_b", 1126.0, -2452.0, 0, 1.0)
    return out