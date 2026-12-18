"""c42_09 - Hristo Smirnenski south slope: bl.53/54 slabs, towers 57/61, the hill park under bl.53.
Place details the generic modules leave empty: worn paths in the park, entrance walks and yard pads
between the slabs, a fenced flat's garden, clothes lines, benches and bins where people actually stand.
Every shape is clipped against building footprints and traffic lanes with shapely, so nothing
lands inside a house or on the carriageway even where the surface map is fuzzy."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "flowerbed": .06, "path_unpaved": .02, "parking": 0.0, "bare": 0.0}
_SF, _G = {}, {}

def _sf(cell):
    if cell not in _SF: _SF[cell] = surfaces(cell)
    return _SF[cell]

def _class(cell, x, y):
    for k, g in _sf(cell).items():
        if g is not None and g.contains(Point(x, y)): return k
    return None

def _guards(cell):
    """(lane, house) polygons exactly like the check builds them"""
    if cell not in _G:
        bx = D.cells[cell]["bounds"]; near = shapely.box(*bx).buffer(30)
        lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                  for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
                                 or [shapely.Point(1e7, 1e7)])
        hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
                               or [shapely.Point(1e7, 1e7)])
        shapely.prepare(lane); shapely.prepare(hs)
        _G[cell] = (lane, hs)
    return _G[cell]

def _free(cell, x, y):
    lane, hs = _guards(cell)
    p = Point(x, y)
    return not (hs.contains(p) or lane.contains(p))

def _clip(cell, g):
    """the part of g that is neither inside a building nor on a carriageway"""
    lane, hs = _guards(cell)
    out = g.difference(hs)
    if out.is_empty: return []
    out = out.difference(lane)
    parts = out.geoms if out.geom_type.startswith("Multi") else [out]
    return [p for p in parts if p.area > 1.5]

def _spot(cell, x, y, allow):
    """a standing spot on one of `allow` surface classes, out of buildings and traffic"""
    if not _free(cell, x, y): return None
    if _class(cell, x, y) not in allow: return None
    return x, y

def _z(cell, x, y):
    return float(ground(x, y)) + _DZ.get(_class(cell, x, y) or "", 0.0)

def _pad(m, cell, cx, cy, rad, mat="paving_slab", dz=.14, color="#b6b2a9", n=14, jitter=0.0):
    """round worn pad on the ground, clipped away from buildings and roads"""
    r = rng(cx, cy, "pad")
    ring = []
    for a in np.linspace(0, 2 * math.pi, n + 1)[:-1]:
        rr = rad * (1 + (r.uniform(-jitter, jitter) if jitter else 0))
        ring.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    for part in _clip(cell, Polygon(ring)):
        m.drape(mat, part, dz, 3, color)

def _walk(m, cell, pts, width=1.8, mat="paving_slab", dz=.15, color="#b6b2a9"):
    """paved walk: a buffered polyline draped on the ground, clipped off buildings and roads"""
    for part in _clip(cell, LineString(pts).buffer(width / 2, cap_style=2, join_style=2)):
        m.drape(mat, part, dz, 3, color)

def _trail(m, cell, pts, width=1.3):
    """worn dirt desire line over the grass"""
    for part in _clip(cell, LineString(pts).buffer(width / 2, cap_style=2, join_style=2)):
        m.drape("soil", part, .09, 3, "#b7a888")

def _clothesline(m, cell, a, b, r):
    """two steel poles and a sagging wire, a couple of sheets hanging"""
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    if not all(_free(cell, *p) for p in (a, b, mid)): return
    za, zb = float(ground(*a)), float(ground(*b))
    for (x, y), z in ((a, za), (b, zb)):
        m.tube("metal_dark", [(x, y, z), (x, y, z + 1.9)], .028, 5, color="#6b6e72")
    n = 5
    for k in range(n):
        t0, t1 = k / n, (k + 1) / n
        p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0, za + (zb - za) * t0 + 1.85 - .12 * math.sin(math.pi * t0))
        p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1, za + (zb - za) * t1 + 1.85 - .12 * math.sin(math.pi * t1))
        m.tube("metal", [p0, p1], .008, 4, color="#9aa0a4")
    for t, wd, col in ((.3, 1.0, "#c9d4da"), (.55, 1.3, "#e6dcc4"), (.75, .9, "#cf8f86")):
        if r.random() < .75:
            x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
            z = za + (zb - za) * t + 1.85 - .12 * math.sin(math.pi * t)
            nx, ny = -(b[1] - a[1]), b[0] - a[0]; L = math.hypot(nx, ny) or 1; nx, ny = nx / L * wd / 2, ny / L * wd / 2
            sx, sy = nx * .3, ny * .3                       # the sheet hangs a little out from the wire
            m.quad("fabric", (x - nx, y - ny, z), (x + nx, y + ny, z), (x + nx + sx, y + ny + sy, z - 1.05), (x - nx + sx, y - ny + sy, z - 1.05), color=col)

def _wire_fence(m, cell, ring):
    """low wire fence with steel posts around a flat's little garden"""
    if not all(_free(cell, x, y) for x, y in ring): return
    pts = list(ring) + [ring[0]]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        n = max(1, int(math.dist(a, b) / 2.2))
        for k in range(n + 1):
            t = k / n
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            z = float(ground(x, y))
            m.tube("metal_dark", [(x, y, z), (x, y, z + .95)], .022, 4, color="#6b6e72")
        for h in (.45, .9):
            m.tube("metal", [(a[0], a[1], float(ground(*a)) + h), (b[0], b[1], float(ground(*b)) + h)], .006, 4, color="#9aa0a4")

def build(cell, m, lod):
    if cell != "c42_09": return
    r = rng(cell, "details")
    if lod > 0:
        return
    # ---- the hill park under bl.53: one winding worn path down the slope, west of the small slab
    top = (6721, 282)
    trail = [top, (6716, 274), (6711, 270), (6707, 264), (6706, 254), (6706, 244), (6707, 234), (6708, 224), (6710, 214)]
    _trail(m, cell, trail, 1.5)
    # short branch from the path head to the bl.53 stairdoors / paved walk
    _trail(m, cell, [(6721, 282), (6727, 277), (6733, 272)], 1.0)
    # ---- entrance walks and yard pads between the slabs
    # bl.53: stairdoors at (6739.2,198.1) (6747.8,214.7) (6756.3,231.1) (6764.6,247);
    # the walk runs 4 m out from them on the park side of the slab
    _walk(m, cell, [(6735.7, 200.0), (6744.3, 216.6), (6752.8, 233.0), (6761.1, 248.9)], 2.0)
    for e, o in (((6739.4, 199.0), (6735.7, 200.0)), ((6747.8, 214.7), (6744.3, 216.6)),
                 ((6756.3, 231.1), (6752.8, 233.0)), ((6764.6, 247.0), (6761.1, 248.9))):
        _walk(m, cell, [e, o], 1.4)
    # bl.54: stairdoors at (6749.8,277.9) (6766.8,269.1)
    _walk(m, cell, [(6750, 279), (6755, 276), (6759, 273.5), (6763, 271.5), (6766, 270)], 1.6)
    _pad(m, cell, 6751, 256, 3.5, jitter=.12)               # the yard between bl.53 and bl.54
    _pad(m, cell, 6714.5, 340.5, 2.5, jitter=.15)           # tower 57 stair door
    _pad(m, cell, 6656, 304, 2.5, jitter=.15)               # tower 61 stair door
    _pad(m, cell, 6783, 391, 3.5, jitter=.1)                # bus stop on the bare corner
    # ---- a flat's little fenced garden in the yard, with a bench
    garden = [(6757.0, 255.0), (6760.5, 254.5), (6760.0, 258.0), (6757.5, 258.5)]
    _wire_fence(m, cell, garden)
    # ---- clothes lines between the blocks, out of the walks
    _clothesline(m, cell, (6755, 247), (6762, 251), r)
    _clothesline(m, cell, (6748, 240), (6755, 244), r)

def place(cell):
    if cell != "c42_09": return
    allow = ("pavement", "path_paved", "grass", "yard", "wood", "bare", "parking", "path_unpaved")
    spots = [
        # name, x, y, rot (deg, way the bench looks)
        ("furniture/bench", 6719.5, 279.5, 215),        # park top, looking down the slope
        ("furniture/bench_iron", 6709, 243, 150),       # park middle under the trees
        ("furniture/bench", 6759, 238, 305),            # by the bl.53 walk
        ("furniture/bench", 6714, 341, 95),             # tower 57 door
        ("furniture/bench", 6655, 303, 60),             # tower 61 door
        ("furniture/bench_iron", 6779.5, 391.5, 265),   # bus stop, facing the road
        ("furniture/bench", 6758.8, 256.6, 180),        # the fenced garden
        ("furniture/bin_steel", 6783, 390.5, 0),
        ("furniture/bin_steel", 6763, 250, 0),
        ("furniture/bin_steel", 6716, 340, 0),
        ("furniture/container_green", 6755.5, 252, 20),
        ("trees/thuja", 6757.4, 255.3, 0),
        ("trees/shrub", 6759.9, 255.2, 0),
        ("trees/shrub_b", 6759.7, 257.7, 0),
    ]
    for name, x, y, rot in spots:
        s = _spot(cell, x, y, allow)
        if s is None: continue
        scale = 1.0
        if name.startswith("trees/"):
            scale = {"trees/thuja": .7, "trees/shrub": .8, "trees/shrub_b": .8}[name]
        yield name, s[0], s[1], _z(cell, s[0], s[1]), rot, scale