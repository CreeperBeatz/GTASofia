"""c03_03 - Bъkston North: four 14-floor slab towers (бл.10/11/12/41) around a
playground, a fitness corner to the south, the finished-but-still-fenced Mirat
site on Ген. Суворов, small retail on Т. Каблешков.
Details: worn dirt paths between the towers, playground and fitness corner,
site hoarding round the finished building, a few extra benches and bike racks.
All coordinates are metres in the cell box [-1200,-1000,-1000,-800]."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from ks import Mesh, D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ helpers
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "parking": 0.0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "yard")

def _surface(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt): return k
    return None

def _worn(m, sf, pts, width=1.7):
    """dirt footpath: 2 m steps, pieces that fall in a traffic lane are dropped"""
    run = []
    def flush():
        nonlocal run
        if len(run) > 1:
            m.ribbon("soil", run, width, lambda xs, ys: ground(xs, ys) + 0.085, color="#8c98c0")
        run = []
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int(round(math.dist(a, b) / 2.0)))
        for k in range(n + 1):
            t = k / n
            p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            c = _surface(sf, *p)
            if R.in_lane(*p, margin=.2) or c in ("building", "carriageway", "water", "cut"):
                flush()
            elif not run or math.dist(run[-1], p) > .05:
                run.append(p)
    flush()

def _hoard(m, ring, h=2.2, gate=()):
    """construction hoarding: sheet panels between steel posts, gate = skipped segments"""
    r = list(ring)
    if math.dist(r[0], r[-1]) > 1e-6: r = r + [r[0]]
    rr = rng("c03_03", "hoard")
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
def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)
    r = rng("c03_03", "cell")

    # worn paths: бл.11 -> playground, playground -> бл.10, -> fitness corner
    _worn(m, sf, [(-1082.0, -917.0), (-1076.0, -921.5), (-1070.0, -926.5), (-1065.0, -930.5)])
    _worn(m, sf, [(-1043.5, -926.0), (-1041.0, -915.0), (-1039.0, -906.0), (-1037.5, -899.5)])
    _worn(m, sf, [(-1049.0, -955.0), (-1048.0, -961.0), (-1046.5, -966.5)], width=1.5)
    # retail front on Т. Каблешков side
    _worn(m, sf, [(-1026.5, -932.0), (-1025.0, -922.0), (-1024.0, -912.0), (-1024.5, -903.0)], width=1.5)
    # бл.41 -> office, along the grass belt
    _worn(m, sf, [(-1120.0, -872.5), (-1108.0, -869.0), (-1096.0, -866.5), (-1084.0, -864.0)], width=1.5)

    # the finished Mirat building still stands inside its site hoarding
    # ring keeps clear of the Mirat building and of m168 (the little utility block at
    # its north edge); the west edge runs down the corridor between m168 and the
    # service road that parallels the building's north-west wall
    _hoard(m, [(-1173.1, -918.7), (-1155.6, -929.1), (-1132.3, -897.1), (-1131.5, -889.0),
               (-1142.2, -884.8), (-1148.5, -886.8), (-1152.0, -889.5)], h=2.2, gate=(4,))

    # clothes lines in the gap between бл.11 and the playground edge
    _clothes(m, (-1070.5, -919.5), (-1066.5, -922.5))
    _clothes(m, (-1078.0, -955.5), (-1073.0, -957.0))

    # small paved apron + planter by the retail entrance
    m.drape("paving_slab", Polygon([(-1027.5, -916), (-1023.5, -916), (-1023.5, -908), (-1027.5, -908)]), .135, step=2)
    m.box("concrete", (-1029.0, -912.0, float(ground(-1029, -912)) + .25), (1.2, 1.2, .5), 12, color="#9d968a", bottom=False)
    m.drape("grass", Polygon([(-1029.5, -912.5), (-1028.5, -912.5), (-1028.5, -911.5), (-1029.5, -911.5)]), .52, step=2)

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
    # playground (w991668410): equipment set into the soft surface
    add("furniture/swing", -1063.0, -941.0, 20)
    add("furniture/slide", -1056.0, -946.0, 205)
    add("furniture/climbing_frame", -1060.0, -928.0, 20)
    add("furniture/seesaw", -1052.0, -925.0, 65)
    add("furniture/spring_rider", -1047.5, -933.0, 140)
    add("furniture/spring_rider", -1061.0, -918.5, 300, .9)
    # fitness corner (w1205579197): one bench and a bin beside it
    add("furniture/bench", -1040.0, -970.0, 180)
    add("furniture/bin_steel", -1041.5, -967.5, 0)
    # extra benches where the towers meet the paths (not at the 17 existing ones)
    add("furniture/bench_iron", -1117.0, -874.0, 90)     # бл.41 entrance
    add("furniture/bench_iron", -1035.0, -901.0, 250)    # бл.10 south-west corner
    add("furniture/bike_rack", -1027.0, -905.5, 90)      # retail front
    add("furniture/bike_rack", -1079.0, -918.5, 0)       # бл.11 entrance
    return out