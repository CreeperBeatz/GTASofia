"""c14_33 — Han Kubrat street, the canalised Vladayska, the two parks and the
139 panel block.

Place details the shared modules do not know about: worn gravel paths across the
park lawns, two small flowerbeds by the water and at the park gate, benches
facing the canal and standing under the park trees, bins at the bus stops and
park entrances. Everything is validated against lanes and buildings, so nothing
stands in the way of a car.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]
PATH_DZ = .09                  # the worn path rides 3 cm above the grass drape (+.06)
PATH_TINT = "#c9c4b8"          # dusty, pale: vertex colour can only darken the gravel
BED_DZ, BED_KERB = .05, .18
BED_R = 34                     # flower clumps per bed

# worn paths across the lawns: (polyline, width m)
PATHS = [
    ([(1082, 5058), (1102, 5049), (1124, 5043), (1146, 5040), (1166, 5044)], 1.8),   # south park, E-W
    ([(1062, 5070), (1084, 5066), (1104, 5068), (1122, 5074)], 1.4),                 # south bank to the bridge
    ([(1046, 5122), (1043, 5140), (1039, 5160), (1036, 5184)], 1.4),                 # north park, west side
    ([(1120, 5136), (1140, 5150), (1162, 5166), (1184, 5180)], 1.4),                 # north park, to the blocks
]
# flowerbeds: (cx, cy, r, squash, angle deg) — clipped to grass, so never in a road
BEDS = [
    (1030.0, 5116.5, 1.3, .5, 10),     # promenade strip west of the bridge
    (1150.0, 5052.0, 1.4, .6, -20),    # south park, at the end of the worn path
]
# benches: (x, y, rot facing +x=0 or None = face the nearest road, prop)
BENCHES = [
    (1070.0, 5126.0, -90, "furniture/bench_iron"),    # north pavement, facing the canal
    (1100.0, 5127.0, -90, "furniture/bench_iron"),
    (1160.0, 5131.0, -90, "furniture/bench"),
    (1008.0, 5111.0, -90, "furniture/bench"),         # west bus stop
    (1035.0, 5127.0, None, "furniture/bench"),        # north park
    (1078.0, 5150.0, None, "furniture/bench_iron"),
    (1122.0, 5138.0, None, "furniture/bench"),
    (1160.0, 5172.0, None, "furniture/bench"),
    (1123.0, 5072.0, None, "furniture/bench"),        # south bank road, by the water
    (1174.0, 5078.0, None, "furniture/bench"),
    (1122.0, 5046.0, None, "furniture/bench"),        # south park
    (1096.0, 5032.0, None, "furniture/bench_iron"),
    (1180.0, 5040.0, None, "furniture/bench"),
    (1093.0, 5012.0, 0, "furniture/picnic_table"),    # south park, by the playground
]
BINS = [
    (1104.0, 5124.0, 0, "furniture/bin_steel"),       # by the east bus stop
    (1010.0, 5111.5, 0, "furniture/bin_steel"),       # by the west bus stop
    (1084.0, 5055.0, 0, "furniture/bin_steel"),       # south park, where the path meets the paving
    (1041.0, 5128.0, 0, "furniture/bin_steel"),       # north park gate
]


# ---- helpers (copied, this file stands alone) --------------------------------

def blob(cx, cy, r, rr, n=11, wob=.5, sq=1.0, ang=0.0):
    """Soft noisy ellipse polygon."""
    a0 = rr.uniform(0, 2 * math.pi); ca, sa = math.cos(ang), math.sin(ang); pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        rad = r * (1 + wob * (rr.random() * 2 - 1))
        x, y = rad * math.cos(a), rad * math.sin(a) * sq
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return Polygon(pts)


def dbl(m, mat, A, B, C, D, color=None):
    """Double-sided quad."""
    m.tri(mat, [A, B, C, A, C, D, C, B, A, D, C, A], None, color)


def clump(m, x, y, z, w, h, color):
    """Two crossed double-sided quads: a coloured flower clump."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        dbl(m, "plastic", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


def hazards(cell):
    """(traffic lanes, buildings) the way the checker sees them."""
    near = cell_box(cell).buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                              and R.line(r).intersects(near)] or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b.poly().intersects(near)] or [shapely.Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(hs)
    return lane, hs


def site_z(x, y, S):
    """Ground z plus the drape height of the surface the point stands on."""
    p = Point(x, y)
    for k, dz in (("pavement", .13), ("path_paved", .13), ("steps", .13),
                  ("grass", .06), ("yard", .06), ("wood", .06), ("playground", .06), ("parking", 0.0)):
        g = S.get(k)
        if g is not None and not g.is_empty and g.contains(p):
            return ground(x, y) + dz
    return ground(x, y)


def bed(m, cell, cx, cy, r, sq, ang, rr, lod):
    """One small flowerbed: soil, low kerb ring, flower clumps."""
    g = blob(cx, cy, r, rr, n=13, wob=.22, sq=sq, ang=math.radians(ang)).intersection(cell_box(cell))
    if g.is_empty: return
    m.drape("soil", g, BED_DZ, 3)
    if lod: return
    m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, BED_KERB), (-.05, BED_KERB)],
            list(g.exterior.coords), closed=True, z=lambda xs, ys: ground(xs, ys), caps=False)
    inner = g.buffer(-.15)
    x0, y0, x1, y1 = inner.bounds
    for _ in range(BED_R):
        for _try in range(6):
            px, py = rr.uniform(x0, x1), rr.uniform(y0, y1)
            if inner.contains(Point(px, py)): break
        else: continue
        clump(m, px, py, ground(px, py) + BED_DZ, rr.uniform(.5, .9), rr.uniform(.22, .4), rr.choice(FLOWERS))


# ---- the cell ---------------------------------------------------------------

def build(cell, m, lod):
    S = surfaces(cell)
    rr = rng(cell, "detail")
    grass = S.get("grass")
    if grass is None or grass.is_empty: return
    cb = cell_box(cell)
    for pts, w in PATHS:
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(grass).intersection(cb)
        if g.is_empty or g.area < 2: continue
        m.drape("gravel", g, PATH_DZ, 6 if lod else 3, PATH_TINT)
    lane, hs = hazards(cell)
    for cx, cy, r, sq, ang in BEDS:
        if lane.contains(Point(cx, cy)) or hs.contains(Point(cx, cy)): continue
        bed(m, cell, cx, cy, r, sq, ang, rr, lod)


def place(cell):
    S = surfaces(cell)
    lane, hs = hazards(cell)
    near = cell_box(cell).buffer(30)
    rl = [R.line(r) for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    for x, y, rot, name in BENCHES + BINS:
        p = Point(x, y)
        if lane.contains(p) or hs.contains(p): continue
        if not any((S.get(k) is not None and not S.get(k).is_empty and S.get(k).contains(p))
                   for k in ("pavement", "path_paved", "grass", "yard", "playground")): continue
        if rot is None and rl:                         # face the nearest road
            ln = min(rl, key=lambda l: l.distance(p)); q = ln.interpolate(ln.project(p))
            rot = math.degrees(math.atan2(q.y - y, q.x - x))
        rot = 0.0 if rot is None else rot
        yield name, x, y, site_z(x, y, S), rot, 1.0