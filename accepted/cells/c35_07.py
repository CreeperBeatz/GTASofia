"""c35_07 — north half of Geo Milev South (ж.к. Изток).

Details: the tower-49 / playground corner gets its play equipment and a worn
spur, the broadleaved wood on the north-west gets benches, a picnic clearing
and a footpath into the trees, the Institute of Biodiversity frontage a low
hedge with seats and a bin, and the small playground by the south edge a
seesaw and a spring rider.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

CELL = "c35_07"
BX = cell_box(CELL)
DIRT = 0.08                    # worn dirt drapes this far above the terrain (grass is .06)
FURN = "furniture/"
_PAVED = ("pavement", "path_paved", "path_unpaved", "steps", "cycleway")
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}

# ---------------------------------------------------------------- helpers
_C = {}
def _ctx(cell):
    if cell not in _C:
        sf = surfaces(cell)
        blds = [b.poly() for b in D.buildings if b["cell"] == cell]
        lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                  for r in RO.drivable() if not r["tunnel"] and not r["bridge"]])
        _C[cell] = sf, blds, lane
    return _C[cell]

def _b(cell, bid):
    return next(b.poly() for b in D.buildings if b["id"] == bid)

def _ok(x, y, cell, m=.3):
    _, blds, lane = _ctx(cell)
    p = Point(x, y)
    if not BX.buffer(-.5).covers(p) or lane.buffer(m).covers(p): return False
    return not any(b.buffer(.4).covers(p) for b in blds)

def _z(x, y, cell):
    sf, _, _ = _ctx(cell)
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, p): return None
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, p):
            return float(ground(x, y)) + _DZ.get(k, .06)
    return float(ground(x, y)) + .06

def _path(m, pts, w, mat, dz, cell, col):
    sf, blds, lane = _ctx(cell)
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    g = g.difference(shapely.union_all([lane, *blds, *(sf[k] for k in _PAVED if k in sf)]))
    for q in shapely.get_parts(g):
        if q.geom_type == "Polygon" and q.area > .5:
            m.drape(mat, q, dz, 2.0, col)

def _spur(m, bpoly, target, cell, w=1.5, col="#e7e3d9"):
    a = nearest_points(Point(target), bpoly)[1]
    c = bpoly.centroid
    ux, uy = a.x - c.x, a.y - c.y; n = math.hypot(ux, uy) or 1
    _path(m, [(a.x + ux / n * 1.2, a.y + uy / n * 1.2), target], w, "gravel", DIRT, cell, col)

# ---------------------------------------------------------------- geometry
def build(cell, m, lod):
    if lod: return                                   # near view only
    # ---- spur from бл. 49 towards the playground / paved path
    _spur(m, _b(cell, "w112078568"), (5323, -63), cell)
    # ---- spur from the twin tower 50 towards the paved path east of it
    _spur(m, _b(cell, "w112078590"), (5290, -85), cell)
    # ---- footpath curving into the wood from the unpaved path by the crossing
    _path(m, [(5285, -30), (5296, -39), (5306, -32)], 1.4, "gravel", DIRT, cell, "#e0dbcf")

    # ---- low hedge along the Institute of Biodiversity frontage (west face)
    inst = _b(cell, "w112078624")
    _, blds, lane = _ctx(cell)
    x0 = inst.bounds[0] - 2.2                         # 2.2 m off the wall
    y = inst.bounds[1] + 1.0
    while y < inst.bounds[3] - 1.0:
        cx, cy = x0, y + .7
        if not lane.buffer(.8).covers(Point(cx, cy)) and _z(cx, cy, cell) is not None:
            z = ground(cx, cy)
            m.box("hedge", (cx, cy, z + .42), (.7, 1.5, .95), color="#55603f")
        y += 1.6

# ---------------------------------------------------------------- props
def place(cell):
    def put(name, x, y, rot, scale=1.0, m=.3, on=None):
        if not _ok(x, y, cell, m): return
        z = _z(x, y, cell)
        if z is None: return
        if on is not None:
            sf, _, _ = _ctx(cell)
            if not any(k in sf and shapely.covers(sf[k], Point(x, y)) for k in on): return
        yield FURN + name, x, y, z, float(rot), scale

    # ---- playground by бл. 49 (mapped surface, 5319-5339 / -74..-54)
    yield from put("swing", 5324, -60, 90, on=("playground", "grass"))
    yield from put("slide", 5330, -68, 180, on=("playground", "grass"))
    yield from put("climbing_frame", 5335, -60, 0, on=("playground", "grass"))
    yield from put("spring_rider", 5327, -57, 200, on=("playground", "grass"))

    # ---- small playground by the south edge
    yield from put("seesaw", 5231, -196, 60, on=("playground", "yard"))
    yield from put("spring_rider", 5226, -196, 200, on=("playground", "yard"))

    # ---- wood edge: benches facing the trees, picnic tables on the path
    yield from put("bench", 5316, -64, 180)
    yield from put("bench", 5313, -30, 170)
    yield from put("picnic_table", 5305, -20, 30, on=("wood", "path_unpaved", "grass"))
    yield from put("picnic_table", 5310, -15, 100, on=("wood", "path_unpaved", "grass"))

    # ---- tower 49 entrance + recycling point + institute frontage
    yield from put("bench", 5327, -49, 90)
    yield from put("bin_steel", 5329, -50, 0)
    yield from put("bench", 5372, -193, 45)
    yield from put("bench", 5381, -56, 90)
    yield from put("bin_steel", 5377, -50, 0)