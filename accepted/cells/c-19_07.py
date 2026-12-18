"""c-19_07: the hillside villas along 747-ма and the paving-stones service climb.
Nine small buildings (1975-1998 houses, a garage row, a shed) on a steep slope with
125 mapped trees. The map gives roads and buildings but no yard detail, so this file
lays what is really there in places like this: worn gravel drives from the asphalt to
each door, a dirt verge where the street has no sidewalk, low concrete-post fences
between the lots, clothes lines, wood piles, and a few parked cars by the garage.
Nothing is moved: drives stay flat (dz 0.09) so they never stand in a traffic lane.
"""
import math
import shapely
from shapely.geometry import LineString, Polygon, Point
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces, cell_box

# ------------------------------------------------------------------ facts from the map data
ROADS = [  # (polyline, width) centre lines as mapped, including the neighbours' arms inside 30 m
    ([(-5481.1, -98.5), (-5453.7, -39.8), (-5446.8, -31.1), (-5431.2, -16.7), (-5418.9, -8.9)], 4.0),
    ([(-5406.6, -154.1), (-5435.6, -138.1), (-5451.9, -122.7), (-5469.8, -105.2), (-5481.1, -98.5),
      (-5512.4, -86.9)], 6.0),
    ([(-5512.4, -86.9), (-5538.6, -84.1), (-5559.1, -84.6), (-5577.0, -87.7), (-5591.9, -93.9),
      (-5604.8, -103.4)], 6.0),
    ([(-5401.3, -42.3), (-5389.2, -75.8), (-5389.5, -90.4), (-5362.6, -161.4)], 4.0),
    ([(-5323.1, -174.4), (-5339.4, -165.6), (-5352.8, -162.4), (-5362.6, -161.4), (-5390.4, -159.9),
      (-5406.6, -154.1)], 6.0),
    ([(-5326.8, -346.2), (-5325.8, -341.4), (-5326.5, -337.2), (-5331.7, -310.0), (-5334.1, -304.5),
      (-5338.1, -298.9), (-5427.5, -224.6)], 6.0),
]
DRIVES = [  # my gravel drives: (polyline, width)
    ([(-5434.8, -137.2), (-5431.0, -135.6), (-5429.0, -134.6)], 2.8),          # to the shed
    ([(-5481.1, -97.5), (-5483.5, -94.0), (-5485.0, -91.8)], 2.8),             # garage apron link
    ([(-5405.8, -152.8), (-5404.6, -140.0), (-5404.0, -128.0), (-5403.5, -122.5)], 2.8),  # to w441528603
    ([(-5436.2, -137.6), (-5439.0, -152.0), (-5440.8, -170.0), (-5440.0, -184.0), (-5438.8, -187.0)], 2.6),  # long drive south
    ([(-5400.6, -50.5), (-5404.0, -52.5), (-5406.5, -55.0)], 2.6),             # to w441528557
    ([(-5457.0, -47.0), (-5465.0, -46.0), (-5473.0, -45.0)], 2.6),             # to w441528572
    ([(-5431.2, -16.7), (-5430.0, -20.0), (-5429.6, -23.0)], 2.6),             # to w441528616
    ([(-5420.0, -9.5), (-5430.0, -11.0), (-5442.0, -12.5), (-5450.0, -13.5)], 3.0),  # to w441342218
    ([(-5448.0, -30.0), (-5458.0, -26.0), (-5468.0, -22.5), (-5476.0, -20.0), (-5482.0, -15.5)], 2.6),  # to w441528582
    ([(-5418.9, -8.9), (-5418.2, -5.0), (-5417.8, -0.9)], 3.0),                # continues into c-19_08
]
APRON = Polygon([(-5491.8, -91.8), (-5477.8, -91.8), (-5477.8, -86.2), (-5491.8, -86.2)])
VERGE = [(-5406.6, -149.8), (-5420.0, -141.5), (-5436.0, -133.8), (-5452.0, -118.5), (-5468.0, -101.5),
         (-5479.5, -94.8)]   # worn dirt shoulder on the north side of 747-ма (sidewalk: no)
FENCES = [  # low concrete-post fences with two rails, between the lots
    [(-5436.0, -135.8), (-5433.0, -134.6)],
    [(-5428.0, -133.8), (-5424.5, -132.4)],
    [(-5427.0, -127.0), (-5423.0, -125.5)],
    [(-5409.0, -112.0), (-5404.0, -110.5), (-5401.5, -112.0)],
    [(-5477.0, -84.0), (-5477.0, -78.0), (-5479.0, -74.0)],
    [(-5461.0, -46.5), (-5467.0, -43.5), (-5471.0, -41.5)],
    [(-5434.5, -22.5), (-5429.5, -21.3), (-5425.0, -22.0)],
]
LINES = [  # clothes lines: two wooden poles each
    ((-5423.0, -127.5), (-5420.0, -126.5)),
    ((-5436.0, -185.0), (-5432.0, -186.0)),
    ((-5414.5, -119.5), (-5412.5, -117.5)),
]
WOOD = [((-5424.0, -133.0), 25), ((-5444.5, -16.5), -15)]   # wood piles: (position, rot)

def _trees(cell):
    return [(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]

def _edge_clear(x, y):
    """Metres of clear ground between x, y and the nearest asphalt edge."""
    p = Point(x, y)
    return min(p.distance(LineString(line)) - w / 2 for line, w in ROADS)

def _bldg_clear(x, y, need):
    """Distance outside every nearby building footprint."""
    p = Point(x, y)
    for b in D.buildings:
        if abs(b["centre"][0] - x) < 60 and abs(b["centre"][1] - y) < 60:
            if b.poly().buffer(need).contains(p): return False
    return True

# ------------------------------------------------------------------ the street and its yards
def build(cell, m, lod):
    if lod > 0: return {}
    r = rng(cell, "villas")
    dz = .09
    for line, w in DRIVES:
        m.drape("gravel", LineString(line).buffer(w / 2, cap_style=2, join_style=2), dz, 3.0)
    m.drape("gravel", APRON, dz, 4.0)
    m.drape("gravel", LineString(VERGE).buffer(.9, cap_style=2, join_style=2), dz, 3.0)
    # low fences: posts every ~2.8 m where there is room, two rails between the rest
    for run in FENCES:
        pts = []
        for i in range(len(run) - 1):
            a, b = run[i], run[i + 1]
            n = max(1, int(math.dist(a, b) / 2.8))
            for k in range(n):
                pts.append((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n))
        pts.append(run[-1])
        keep = [p for p in pts if _edge_clear(*p) >= 1.0 and _bldg_clear(*p, .4)]
        for px, py in keep:
            zg = ground(px, py)
            m.box("concrete", (px, py, zg + .52), (.12, .12, 1.04), color="#b0aca0")
        for i in range(len(keep) - 1):
            if math.dist(keep[i], keep[i + 1]) > 4.2: continue
            for h in (.52, .96):
                m.tube("metal", [(*keep[i], ground(*keep[i]) + h), (*keep[i + 1], ground(*keep[i + 1]) + h)],
                       .022, 4, color="#8f9494")
    # clothes lines and wood piles (only where no building footprint is in the way)
    for (ax, ay), (bx, by) in LINES:
        if not (_bldg_clear(ax, ay, .5) and _bldg_clear(bx, by, .5)): continue
        za, zb = ground(ax, ay), ground(bx, by)
        m.tube("wood", [(ax, ay, za), (ax, ay, za + 2.0)], .045, 5, color="#8a7658")
        m.tube("wood", [(bx, by, zb), (bx, by, zb + 2.0)], .045, 5, color="#8a7658")
        m.tube("metal", [(ax, ay, za + 1.85), (bx, by, zb + 1.85)], .008, 3, color="#c9c9c4")
    for (wx, wy), rot in WOOD:
        if not _bldg_clear(wx, wy, .8): continue
        zg = ground(wx, wy)
        for k in range(3):
            m.box("wood", (wx + (k % 2) * .1, wy, zg + .22 + (k // 2) * .42), (1.35, .85, .40), rot=rot + k * 3,
                  color="#7d6a4e" if k else "#8a7658")

def place(cell):
    r = rng(cell, "place")
    trees = _trees(cell)
    out = []
    def ok(x, y, need=1.6, bneed=1.2):
        if _edge_clear(x, y) < need: return False
        if not _bldg_clear(x, y, bneed): return False
        for tx, ty in trees:
            if math.hypot(tx - x, ty - y) < 3.8: return False
        return True
    spots = [
        ("trees/fruit", -5437.0, -127.0, 0), ("trees/fruit", -5426.0, -120.0, 0),
        ("trees/fruit", -5446.0, -183.0, 0), ("trees/fruit", -5435.0, -183.0, 0),
        ("trees/fruit", -5408.0, -108.0, 0), ("trees/fruit", -5476.0, -49.0, 0),
        ("trees/fruit", -5438.0, -25.0, 0),
        ("trees/shrub", -5410.0, -146.0, 0), ("trees/shrub", -5422.0, -139.0, 0),
        ("trees/shrub", -5438.0, -131.0, 0), ("trees/shrub", -5450.0, -120.0, 0),
        ("trees/shrub", -5462.0, -108.0, 0), ("trees/shrub", -5474.0, -97.0, 0),
        ("trees/shrub", -5404.0, -135.0, 0), ("trees/shrub", -5402.0, -125.0, 0),
        ("trees/shrub", -5444.0, -160.0, 0), ("trees/shrub", -5446.0, -175.0, 0),
        ("trees/shrub", -5460.0, -45.0, 0), ("trees/shrub", -5472.0, -40.0, 0),
        ("trees/thuja", -5488.0, -88.0, 0), ("trees/thuja", -5479.0, -92.5, 0),
        ("trees/thuja", -5403.0, -118.0, 0), ("trees/thuja", -5420.0, -30.0, 0),
        ("vehicles/hatch", -5488.0, -89.0, 100), ("vehicles/logan", -5483.5, -88.5, 95),
        ("vehicles/saloon", -5402.5, -119.0, 170),
    ]
    for name, x, y, rot in spots:
        veh = name.startswith("vehicles")
        if not ok(x, y, .4 if veh else 1.6, .4 if veh else 1.2): continue
        out.append((name, x, y, ground(x, y), rot + r.uniform(-10, 10) if rot == 0 else rot,
                    r.uniform(.85, 1.15) if name.startswith("trees") else 1.0))
    return out