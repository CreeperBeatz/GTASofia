"""c35_06 — middle of Geo Milev South (ж.к. Изток).

Details: a worn gravel link from the pavement to the south-west playground,
desire lines across the big panel-block yards, a bench row by the basketball
courts on the east edge, and seats near the recycling point by the path.
The court, its hoops and lines and the playground sand are drawn by the ground
modules; this file only adds what is missing.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

CELL = "c35_06"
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
    # ---- worn link: pavement (5253,-223)-(5291,-200) -> south-west playground
    _path(m, [(5258, -214), (5248, -211)], 1.6, "gravel", DIRT, cell, "#e7e3d9")
    # ---- desire lines across the big yards
    _spur(m, _b(cell, "w112078573"), (5309, -325), cell)      # long 4-floor block
    _spur(m, _b(cell, "w166204066"), (5327, -372), cell)      # block by the north edge
    _spur(m, _b(cell, "w207884572"), (5224, -372), cell)      # small block, north-west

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

    # ---- south-west playground (mapped surface, 5212-5250 / -230..-200)
    yield from put("swing", 5220, -214, 90, on=("playground", "yard"))
    yield from put("slide", 5229, -207, 180, on=("playground", "yard"))
    yield from put("climbing_frame", 5239, -214, 0, on=("playground", "yard"))
    yield from put("seesaw", 5222, -224, 45, on=("playground", "yard"))
    yield from put("spring_rider", 5231, -219, 200, on=("playground", "yard"))
    yield from put("spring_rider", 5243, -204, 20, on=("playground", "yard"))
    yield from put("bin_steel", 5246, -212, 0)
    yield from put("bench", 5247, -206, 180)
    yield from put("bench", 5214, -205, 0)

    # ---- basketball courts on the east edge: sideline bench row + bin
    yield from put("bench", 5375, -302, 0)
    yield from put("bench", 5377, -313, 0)
    yield from put("bin_steel", 5378, -307, 0)

    # ---- seat by the path near the recycling point
    yield from put("bench", 5283.5, -214.5, 45)