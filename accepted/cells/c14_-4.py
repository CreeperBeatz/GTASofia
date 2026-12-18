"""c14_-4 - Manastriski livadi North: the 2000s slab blocks on Тодор Джебаров
(бл.134/135/140/33/33А/122), the 1960 brick blk by Иван Василев Ненов with its
shops, the houses and the sports hall on Манфред Вьорнер, the garage court to
the south and the fenced gravel car park by Младежки проход.
Details: worn dirt paths from the block and house doors to the pavement, dirt
yards in the garage court, clothes lines behind the houses, container groups by
the service road, hoarding round the construction site on Иван Василев Ненов.
All coordinates are metres, cell box [1000,-2400,1200,-2200]."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString, MultiLineString
from ks import Mesh, D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ helpers
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "parking": 0.0, "yard": 0.06, "bare": 0.06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "pavement", "path_paved", "cycleway", "parking")

# the roads around and through the cell (centrelines; some run into neighbour cells)
ROADS = [
    [(1077.9, -2328.2), (1033.0, -2307.7)],                                              # Тодор Джебаров
    [(1081.9, -2322.4), (1077.9, -2328.2)],
    [(1019.5, -2335.7), (1033.0, -2307.7)],
    [(1000.8, -2373.1), (1019.5, -2335.7)],
    [(1033.0, -2307.7), (1042.3, -2267.5), (1043.2, -2263.8), (1046.8, -2246.1), (1047.0, -2244.0), (1048.0, -2233.3), (1048.2, -2230.9), (1051.5, -2194.4)],
    [(989.7, -2216.3), (994.7, -2218.3), (1048.2, -2230.9)],                             # Иван Василев Ненов
    [(1048.2, -2230.9), (1094.6, -2244.6), (1098.2, -2245.7), (1123.6, -2253.4), (1133.0, -2254.5)],
    [(1133.0, -2254.5), (1135.4, -2249.7), (1140.2, -2239.9), (1148.5, -2227.0), (1159.7, -2212.2), (1161.8, -2208.9), (1165.5, -2200.9)],   # Младежки проход
    [(1110.5, -2311.7), (1081.9, -2322.4)],                                              # Манфред Вьорнер
    [(1264.8, -2298.9), (1252.8, -2307.5), (1249.5, -2308.5), (1243.3, -2309.8), (1236.7, -2310.5), (1231.4, -2310.6), (1212.3, -2309.4), (1207.5, -2309.2), (1202.9, -2308.9), (1189.3, -2308.2), (1134.9, -2305.0), (1110.5, -2311.7)],
    [(1110.0, -2296.0), (1117.2, -2282.5), (1109.0, -2262.1), (1082.1, -2255.2)],        # service roads
    [(1082.1, -2255.2), (1046.8, -2246.1)],
    [(1110.5, -2367.8), (1170.0, -2381.9)],                                              # garage court
    [(1104.7, -2366.4), (1110.5, -2367.8)],
    [(1085.8, -2363.8), (1104.7, -2366.4)],
    [(1077.9, -2328.2), (1083.9, -2335.8), (1085.8, -2363.8), (1086.7, -2376.9), (1091.5, -2391.1), (1087.6, -2397.3)],
    [(1189.3, -2308.2), (1191.1, -2266.1)],
    [(1161.8, -2208.9), (1166.6, -2222.1), (1168.2, -2227.8), (1174.2, -2234.3), (1167.0, -2250.3), (1140.2, -2239.9)],
    [(1174.2, -2234.3), (1179.4, -2237.8), (1185.2, -2240.2), (1193.1, -2243.0)],
    [(1098.2, -2245.7), (1101.2, -2234.7)],
    [(1042.3, -2267.5), (1026.2, -2263.4)],
    [(1110.5, -2311.7), (1121.0, -2286.3)],
]
ROADL = MultiLineString(ROADS)

# doors that face a road within ~14 m (from the map data: facade point, road distance)
DOORS = [
    ((1125.1, -2374.4), 3.6),   # w174728447 Т. Джееров 47А
    ((1066.5, -2373.9), 11.0),  # w1201797508
    ((1154.2, -2364.8), 13.8),  # w174728404
    ((1088.7, -2345.6), 4.6),   # w174728418 43А
    ((1030.7, -2325.7), 6.3),   # бл.140
    ((1081.7, -2341.7), 3.2),
    ((1079.3, -2354.0), 7.2),
    ((1057.5, -2327.7), 8.6),
    ((1188.9, -2315.2), 7.5),   # w431094025
    ((1180.0, -2316.0), 8.9),   # w174728404 М. Вьорнер 24
    ((1127.5, -2314.9), 10.1),  # w174728481 М. Вьорнер 20
    ((1146.8, -2314.1), 9.0),   # sports hall
    ((1164.5, -2314.5), 8.3),   # w903892390
    ((1067.8, -2319.9), 3.8),   # бл.34
    ((1041.5, -2294.4), 5.9),   # бл.33А вх.В
    ((1048.6, -2309.7), 5.2),
    ((1028.5, -2295.4), 7.6),   # бл.135
    ((1026.0, -2267.7), 4.7),
    ((1109.8, -2294.7), 1.3),   # бл.33 service side
    ((1106.4, -2274.8), 8.3),
    ((1075.7, -2260.4), 7.2),
    ((1051.5, -2263.3), 8.6),
    ((1035.4, -2252.8), 10.4),  # бл.134
    ((1037.9, -2246.3), 9.2),
    ((1033.8, -2238.6), 11.4),
    ((1009.7, -2233.6), 12.0),
    ((1110.0, -2246.6), 3.1),   # 43А brick block, shops
    ((1123.0, -2248.9), 4.8),
    ((1134.4, -2236.9), 7.2),
    ((1073.5, -2234.7), 4.0),   # construction site on И. В. Ненов
    ((1014.2, -2219.3), 4.0),   # бл.122
    ((1192.7, -2278.0), 2.6),   # car repair "Маями 2"
]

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
    """two steel poles with two sagging lines between them"""
    za, zb = float(ground(*a)), float(ground(*b))
    for p, z in ((a, za), (b, zb)):
        m.tube("metal", [(*p, z), (*p, z + 2.3)], .035, sides=5, color="#6f7a80")
    for h in (1.75, 2.1):
        pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                za + (zb - za) * t + h - .18 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 6)]
        m.tube("metal_dark", pts, .012, sides=4, caps=False)

def _hoard(m, chain, h=2.2, gate=()):
    """construction hoarding: sheet panels between steel posts, gate = skipped segments"""
    rr = rng("c14_-4", "hoard")
    COL = ["#75838a", "#6d7f85", "#7c888e", "#68787e"]
    seg = 0
    for a, b in zip(chain[:-1], chain[1:]):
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

# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)

    # worn paths: every mapped door to the road it faces (the path stops at the
    # lane; on paved ground nothing is drawn)
    for (p, rd) in DOORS:
        near = ROADL.project(Point(*p))
        q = ROADL.interpolate(near)
        d = math.dist(p, (q.x, q.y))
        if d > rd + 4 or d < 2: continue                       # the mapped road is not in our list
        # stop 1.5 m short of the centre line
        k = max(0.0, (d - 1.5) / d)
        end = (p[0] + (q.x - p[0]) * k, p[1] + (q.y - p[1]) * k)
        _worn(m, sf, [p, ((p[0] + end[0]) / 2, (p[1] + end[1]) / 2), end], width=1.5)

    # dirt yards: the garage court between the houses and the court road
    _dirt(m, sf, Polygon([(1140.0, -2388.0), (1172.0, -2390.0), (1196.0, -2384.0), (1198.0, -2368.0), (1180.0, -2358.0), (1152.0, -2358.0), (1138.0, -2368.0)]))
    # and the yard of the small houses by the service road at the cell's south-west
    _dirt(m, sf, Polygon([(1050.0, -2392.0), (1078.0, -2390.0), (1084.0, -2376.0), (1072.0, -2366.0), (1052.0, -2368.0), (1046.0, -2380.0)]))

    # clothes lines behind the houses, in the gap to the garage-court road
    _clothes(m, (1155.0, -2370.5), (1159.5, -2371.5))
    _clothes(m, (1163.0, -2370.0), (1167.5, -2371.0), sheets=[(.5, 1.0, "#c8c4bc")])
    _clothes(m, (1169.0, -2371.0), (1173.5, -2372.0))

    # hoarding round the construction site on Иван Василев Ненов (w1254926676),
    # north and west faces, gate left open on the west face; kept 1 m clear of
    # the Тодор Джебаров lane
    _hoard(m, [(1102.2, -2216.4), (1054.2, -2202.0), (1053.1, -2227.3)], h=2.2, gate=(24,))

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
    # container groups by the service road, aligned with it
    add("furniture/container", 1104.8, -2273.8, 112)
    add("furniture/container_green", 1106.4, -2272.8, 112)
    add("furniture/trashbag", 1105.4, -2271.8, 0, .9)
    add("furniture/container", 1041.4, -2247.9, 85)
    add("furniture/trashbag", 1040.2, -2249.2, 0, .85)
    # benches: sports hall front, blk.122 by И. В. Ненов, blk.135 by the service road
    add("furniture/bench", 1145.0, -2311.8, 90)
    add("furniture/bench_iron", 1016.5, -2220.2, 270)
    add("furniture/bench_iron", 1029.5, -2268.8, 100)
    # bike rack at the blk.140 door on Т. Джееров
    add("furniture/bike_rack", 1033.5, -2323.0, 35)
    return out