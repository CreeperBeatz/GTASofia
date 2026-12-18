"""c-20_07: Гробищен парк Горна баня (Gorna banya cemetery), the strip inside this cell.
The map gives the cemetery area, the entrance road ending at its NE corner and the service
roads inside (north edge, west side, an E-W pair and a new N-S run down the east side).
Roads are queried from the map data at build time (ks.roads), so the grave grid always
keeps clear of every mapped carriageway near the cell. This file adds what a real Sofia
cemetery looks like: gravel paths between the plots (the N-S ones 2 cm above the E-W ones
so crossings never z-fight), rows of headstones and grave beds avoiding every tree, road,
path, bench and the entrance, the entrance gate posts with a plain board beside the gate,
and benches and bins along the front path. No text invented (the sign atlas has no
cemetery wording); no landmarks, only ordinary details.
"""
import math
import shapely
from shapely.geometry import LineString, Polygon, Point
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces, cell_box
from ks import roads as RO

# ------------------------------------------------------------------ facts from the map data
CEM = Polygon([(-5865.7, -282.6), (-5711.4, -292.2), (-5698.5, -84.6), (-5852.7, -75.1)])
OFFICE = Polygon([(-5731.1, -91.4), (-5730.9, -84.8), (-5757.2, -84.0), (-5757.4, -90.5)])
HUT = Polygon([(-5782.5, -85.6), (-5774.3, -85.9), (-5774.1, -79.5), (-5782.2, -79.3)])
GATE = (-5706.5, -101.3)          # the entrance throat where the roads meet the cemetery
POSTS = ((-5705.0, -98.8), (-5708.2, -103.6))   # gate posts, both verified clear of the lanes
BOARD = (-5709.5, -104.3)         # plain weathered board by the gate, rot -34
PATHS = [  # gravel footpaths I lay: (polyline, width, dz) - N-S ones ride 2 cm over the E-W ones
    ([(-5708.5, -106.5), (-5721.0, -100.0), (-5740.0, -97.2), (-5760.0, -95.6), (-5777.5, -93.8)], 1.6, .09),
    ([(-5765.0, -96.8), (-5764.6, -123.0), (-5764.8, -150.5), (-5765.0, -174.0), (-5765.2, -193.5)], 1.8, .11),
    ([(-5738.0, -98.2), (-5737.6, -124.0), (-5737.8, -151.8), (-5738.0, -175.0), (-5738.2, -194.6)], 1.8, .11),
    ([(-5711.2, -105.6), (-5711.2, -125.0), (-5711.0, -153.2), (-5711.0, -177.0), (-5710.8, -197.6)], 1.8, .11),
    ([(-5776.5, -122.0), (-5740.0, -124.5), (-5708.0, -127.5)], 1.6, .09),
    ([(-5776.5, -172.5), (-5740.0, -175.2), (-5710.5, -178.1)], 1.6, .09),
]
SPOTS = [  # (module/name, x, y, rot) for place(); build() keeps every grave clear of these
    ("furniture/bench", -5735.0, -99.9, 90), ("furniture/bench", -5748.0, -99.8, 90),
    ("furniture/bench", -5727.0, -101.1, 90), ("furniture/bench", -5707.0, -107.6, 90),
    ("furniture/bin_steel", -5733.0, -92.2, 0), ("furniture/bin_steel", -5707.5, -103.8, 0),
    ("trees/thuja", -5763.2, -100.0, 0), ("trees/thuja", -5763.2, -140.0, 0),
    ("trees/thuja", -5763.2, -185.0, 0), ("trees/thuja", -5736.2, -100.0, 0),
    ("trees/thuja", -5736.2, -160.0, 0), ("trees/thuja", -5709.4, -102.5, 0),
    ("trees/thuja", -5709.4, -140.0, 0), ("trees/thuja", -5712.6, -188.0, 0),
    ("trees/thuja", -5790.0, -130.0, 0), ("trees/thuja", -5790.0, -180.0, 0),
    ("trees/fruit", -5750.0, -110.0, 0), ("trees/fruit", -5728.0, -135.0, 0),
    ("trees/fruit", -5713.5, -166.0, 0), ("trees/fruit", -5770.0, -160.0, 0),
    ("trees/fruit", -5745.0, -185.0, 0), ("trees/fruit", -5720.0, -115.0, 0),
    ("trees/fruit", -5713.0, -118.5, 0), ("trees/fruit", -5760.0, -190.0, 0),
    ("trees/shrub", -5762.0, -105.0, 0), ("trees/shrub", -5741.0, -127.0, 0),
    ("trees/shrub", -5714.0, -129.2, 0), ("trees/shrub", -5768.0, -155.0, 0),
    ("trees/shrub", -5742.0, -157.0, 0), ("trees/shrub", -5714.0, -158.0, 0),
    ("trees/shrub", -5762.0, -180.0, 0), ("trees/shrub", -5745.0, -182.0, 0),
    ("trees/shrub", -5716.0, -183.0, 0), ("trees/shrub", -5792.0, -140.0, 0),
    ("trees/shrub", -5792.0, -165.0, 0), ("trees/shrub", -5788.0, -110.0, 0),
]

def _trees(cell):
    return [(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]

def _lane_roads(cell):
    """Every drivable centre line within 30 m of the cell, exactly as the checker sees them."""
    bx = D.cells[cell]["bounds"]
    near = shapely.box(*bx).buffer(30)
    out = []
    for r in RO.drivable():
        if r.get("tunnel") or r.get("bridge"): continue
        l = RO.line(r)
        if l.intersects(near): out.append((l, r["width"]))
    return out

def _clear(x, y, need, roads, polys=(), pts=()):
    """True where x, y keeps the given distance from every road edge, path, tree and building."""
    p = Point(x, y)
    for l, w in roads:
        if p.distance(l) - w / 2 < need: return False
    for line, w, _ in PATHS:
        if p.distance(LineString(line)) - w / 2 < need * .55: return False
    for tx, ty in pts:
        if math.hypot(tx - x, ty - y) < need * .75: return False
    for poly in polys:
        if poly.buffer(need * .4).contains(p): return False
    return True

# ------------------------------------------------------------------ the cemetery itself
HEAD = ["#cfd0ca", "#dcdcd4", "#c2c3bc", "#b4b5ae", "#c8c9c1", "#d4d5cd", "#9fa09a", "#8b8c86"]

def build(cell, m, lod):
    if lod > 0: return {}
    r = rng(cell, "cemetery")
    trees = _trees(cell)
    roads = _lane_roads(cell)
    # gravel paths
    for line, w, dz in PATHS:
        m.drape("gravel", LineString(line).buffer(w / 2, cap_style=2, join_style=1), dz, 3.0)
    # entrance: two concrete posts and a plain weathered board beside the gate
    for px, py in POSTS:
        zg = ground(px, py)
        m.box("concrete", (px, py, zg + .62), (.42, .42, 1.24), rot=20, color="#b6b2a6")
        m.box("concrete", (px, py, zg + 1.29), (.52, .52, .10), rot=20, color="#a8a49a")
    bx, by = BOARD
    zg = ground(bx, by)
    for ox in (-.75, .75):
        m.box("wood", (bx + ox * .82, by - ox * .57, zg + .55), (.09, .09, 1.1), rot=-34, color="#7d6c50")
    m.box("wood", (bx, by, zg + 1.28), (1.9, .07, .62), rot=-34, color="#8a7a5e")
    m.box("flat", (bx, by, zg + 1.28), (1.66, .09, .40), rot=-34, color="#d9d6ca", bottom=False)
    # rows of graves between the roads, keeping every tree, path, building and spot clear
    x = -5797.5
    while x <= -5702.0:
        y = -97.0
        while y >= -196.0:
            gx = x + (r.random() - .5) * .9
            gy = y + (r.random() - .5) * .9
            y -= 5.4
            if not CEM.buffer(-3.5).contains(Point(gx, gy)): continue
            if math.hypot(gx - GATE[0], gy - GATE[1]) < 6.0: continue
            if not _clear(gx, gy, 3.2, roads, polys=(OFFICE, HUT), pts=trees): continue
            if any(math.hypot(gx - sx, gy - sy) < 2.7 for _, sx, sy, _ in SPOTS): continue
            # grave bed: a low plot of turned earth, headstone at the north end
            bed = Polygon([(gx - .75, gy - 1.15), (gx + .75, gy - 1.15), (gx + .75, gy + 1.15), (gx - .75, gy + 1.15)])
            m.drape("soil", bed, .05, 2.0, color="#8f8778" if r.random() < .3 else None)
            hw = .50 + r.random() * .26
            hh = .48 + r.random() * .38
            rot = r.uniform(-8, 8)
            hx, hy = gx + (r.random() - .5) * .12, gy + .80
            m.box("stone", (hx, hy, ground(hx, hy) + hh / 2 + .04), (hw, .09, hh), rot=rot,
                  color=r.choice(HEAD), bottom=False)
            if r.random() < .12:                       # a few old crosses
                cz = ground(hx, hy) + hh + .04
                m.box("stone", (hx, hy, cz + .17), (.06, .06, .34), rot=rot, color=r.choice(HEAD), bottom=False)
                m.box("stone", (hx, hy, cz + .24), (.26, .06, .06), rot=rot, color=r.choice(HEAD), bottom=False)
        x += 2.35

def place(cell):
    r = rng(cell, "place")
    trees = _trees(cell)
    roads = _lane_roads(cell)
    out = []
    def ok(x, y, need=1.6):
        return _clear(x, y, need, roads, polys=(OFFICE, HUT), pts=trees)
    for name, x, y, rot in SPOTS:
        if not ok(x, y): continue
        out.append((name, x, y, ground(x, y), rot + r.uniform(-14, 14) if rot == 0 else rot,
                    r.uniform(.85, 1.15) if "trees" in name else 1.0))
    return out