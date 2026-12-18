"""c-19_08: four villas on the bare hillside above Гробищен парк, with no mapped road at all.
The data puts the paving-stones service climb's end at (-5418.9, -8.9) just south of the
cell border and four houses (1950-1998) on the slope; everything between is grass. Real
places like this grow an unpaved track between the lots, so this file lays one: a worn
gravel track from the service road's end up past w441342221, west past the small shed
m1455720017 and on to w441342219, plus short spurs to each door. Low garden fences,
clothes lines and wood piles fill the yards; fruit trees and shrubs go in through place().
The track is flat (dz 0.09) so it never stands in a traffic lane.
"""
import math
import shapely
from shapely.geometry import LineString, Polygon, Point
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces, cell_box

# ------------------------------------------------------------------ facts from the map data
TRACK = [  # the unpaved lane: from the service road's end (just over the border) to w441342219
    (-5417.6, 0.9), (-5414.5, 2.5), (-5410.5, 7.0), (-5406.5, 9.5), (-5402.0, 10.5),
    (-5408.0, 13.0), (-5414.0, 14.5), (-5420.0, 13.0), (-5428.0, 11.5), (-5436.0, 11.8),
    (-5443.0, 11.3), (-5450.0, 13.0), (-5460.0, 16.0), (-5472.0, 19.0), (-5484.0, 21.5),
    (-5490.0, 22.8),
]
SPURS = [  # short drives to the doors
    [(-5410.5, 7.0), (-5413.0, 5.0)],                                   # to w441342222
    [(-5402.0, 10.5), (-5402.6, 11.3)],                                 # to w441342221
    [(-5443.0, 11.3), (-5443.4, 12.7)],                                 # to m1455720017
    [(-5490.0, 22.8), (-5486.8, 23.1)],                                 # to w441342219
]
FENCES = [  # low concrete-post fences with two rails, garden edges
    [(-5449.5, 16.0), (-5449.5, 21.0), (-5447.0, 24.0)],
    [(-5409.0, 19.0), (-5402.0, 21.0), (-5399.5, 25.0)],
]
LINES = [  # clothes lines: two wooden poles each
    ((-5427.0, 18.0), (-5422.0, 18.5)),
    ((-5404.0, 4.0), (-5400.8, 5.0)),
]
WOOD = [((-5445.8, 9.8), 20), ((-5482.5, 18.5), -15)]   # wood piles: (position, rot)

def _trees(cell):
    return [(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]

def _bldg_clear(x, y, need):
    """True where x, y keeps the given distance outside every nearby building footprint."""
    p = Point(x, y)
    for b in D.buildings:
        if abs(b["centre"][0] - x) < 60 and abs(b["centre"][1] - y) < 60:
            if b.poly().buffer(need).contains(p): return False
    return True

def build(cell, m, lod):
    if lod > 0: return {}
    dz = .09
    m.drape("gravel", LineString(TRACK).buffer(1.6, cap_style=2, join_style=1), dz, 3.0)
    for run in SPURS:
        m.drape("gravel", LineString(run).buffer(1.4, cap_style=2, join_style=1), dz, 3.0)
    # low fences: posts every ~2.8 m, two rails between the rest
    for run in FENCES:
        pts = []
        for i in range(len(run) - 1):
            a, b = run[i], run[i + 1]
            n = max(1, int(math.dist(a, b) / 2.8))
            for k in range(n):
                pts.append((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n))
        pts.append(run[-1])
        keep = [p for p in pts if _bldg_clear(*p, .4)]
        for px, py in keep:
            zg = ground(px, py)
            m.box("concrete", (px, py, zg + .52), (.12, .12, 1.04), color="#b0aca0")
        for i in range(len(keep) - 1):
            if math.dist(keep[i], keep[i + 1]) > 4.2: continue
            for h in (.52, .96):
                m.tube("metal", [(*keep[i], ground(*keep[i]) + h), (*keep[i + 1], ground(*keep[i + 1]) + h)],
                       .022, 4, color="#8f9494")
    # clothes lines and wood piles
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
    def ok(x, y):
        if not _bldg_clear(x, y, 1.2): return False
        for tx, ty in trees:
            if math.hypot(tx - x, ty - y) < 3.8: return False
        return True
    spots = [
        ("trees/fruit", -5436.0, 4.0, 0), ("trees/fruit", -5417.0, 19.5, 0),
        ("trees/fruit", -5434.0, 20.0, 0), ("trees/fruit", -5455.0, 9.0, 0),
        ("trees/fruit", -5489.0, 17.5, 0), ("trees/fruit", -5499.0, 20.5, 0),
        ("trees/shrub", -5409.0, 5.5, 0), ("trees/shrub", -5403.0, 15.0, 0),
        ("trees/shrub", -5412.0, 16.5, 0), ("trees/shrub", -5422.0, 15.5, 0),
        ("trees/shrub", -5432.0, 14.5, 0), ("trees/shrub", -5441.0, 14.0, 0),
        ("trees/shrub", -5452.0, 16.5, 0), ("trees/shrub", -5464.0, 19.0, 0),
        ("trees/shrub", -5476.0, 21.5, 0), ("trees/shrub", -5484.5, 19.0, 0),
        ("trees/thuja", -5425.0, 19.0, 0), ("trees/thuja", -5444.0, 8.0, 0),
        ("trees/thuja", -5483.0, 25.0, 0),
    ]
    for name, x, y, rot in spots:
        if not ok(x, y): continue
        out.append((name, x, y, ground(x, y), rot + r.uniform(-14, 14), r.uniform(.85, 1.15)))
    return out