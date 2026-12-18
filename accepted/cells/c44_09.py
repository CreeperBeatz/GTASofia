"""c44_09 - Slatina: panel slabs bl.68/69/1A, the 14-storey tower, the brick and modern Слатина blocks
and the last old village houses by the restaurant. Place details the generic modules leave empty:
a small cafe terrace in front of the restaurant, worn entrance pads at the stairdoors, the village
lane between the old houses, and benches and bins around the two playgrounds."""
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
    if not _free(cell, x, y): return None
    if _class(cell, x, y) not in allow: return None
    return x, y

def _z(cell, x, y):
    return float(ground(x, y)) + _DZ.get(_class(cell, x, y) or "", 0.0)

def _pad(m, cell, cx, cy, rad, mat="paving_slab", dz=.14, color="#b6b2a9", n=14, jitter=0.0):
    r = rng(cx, cy, "pad")
    ring = []
    for a in np.linspace(0, 2 * math.pi, n + 1)[:-1]:
        rr = rad * (1 + (r.uniform(-jitter, jitter) if jitter else 0))
        ring.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    for part in _clip(cell, Polygon(ring)):
        m.drape(mat, part, dz, 3, color)

def _trail(m, cell, pts, width=1.3):
    """worn dirt desire line over the grass"""
    for part in _clip(cell, LineString(pts).buffer(width / 2, cap_style=2, join_style=2)):
        m.drape("soil", part, .09, 3, "#b7a888")

_PARASOL = ("#8a7f6a", "#6e7a82", "#8f5f50")   # dusty canvas, never bright

def _table_set(m, cell, x, y, rot, r):
    """one cafe table with two stools and a parasol, on the pavement in front of the restaurant"""
    ring2 = [(x + .75 * math.cos(a), y + .75 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]]
    if not all(_free(cell, *p) for p in ring2): return
    z = float(ground(x, y)) + .13
    a = math.radians(rot); C, S = math.cos(a), math.sin(a)
    m.box("wood", (x, y, z + .71), (.95, .95, .05), rot, "#8a7355")
    m.tube("metal_dark", [(x, y, z), (x, y, z + .69)], .03, 5, color="#6b6e72")
    for du in (-.95, .95):                                        # stools either side
        sx, sy = x + du * C, y + du * S
        m.box("wood", (sx, sy, z + .22), (.36, .36, .44), rot, "#7d6a4e")
    col = _PARASOL[int(r.uniform(0, 3)) % 3]
    m.tube("metal_dark", [(x, y, z), (x, y, z + 2.3)], .025, 5, color="#6b6e72")
    top = (x, y, z + 2.42); n = 8
    ring = [(x + 1.15 * math.cos(2 * math.pi * i / n), y + 1.15 * math.sin(2 * math.pi * i / n), z + 2.12) for i in range(n)]
    for i in range(n):
        m.tri("fabric", [top, ring[i], ring[(i + 1) % n]], color=col)

def build(cell, m, lod):
    if cell != "c44_09": return
    r = rng(cell, "details")
    if lod > 0:
        return
    # ---- cafe terrace on the pavement in front of the restaurant "Слатина" (south wall y~363)
    for x, y, rot in ((7006.0, 360.6, 10), (7008.6, 360.2, 80), (7011.2, 360.6, 160)):
        _table_set(m, cell, x, y, rot, r)
    # ---- worn entrance pads at the stairdoors
    _pad(m, cell, 7072, 273, 2.5, jitter=.12)               # bl.68 south face
    _pad(m, cell, 7130, 357, 3.0, jitter=.12)               # tower bl.16 south face
    _pad(m, cell, 7187, 285.5, 3.5, jitter=.15)             # bl.69 courtyard
    _pad(m, cell, 7180, 312, 3.0, jitter=.12)               # south of the 8-storey by the hill
    # ---- the village lane between the old houses, from the playground down to the restaurant front
    _trail(m, cell, [(7003.5, 349), (7006, 346.8), (7012, 346.2), (7018, 346.6)], 1.4)
    # ---- worn patch where the playground gates open onto the pavement
    _pad(m, cell, 7031.5, 336.5, 2.0, mat="soil", dz=.05, color="#b0a184", n=10, jitter=.2)

def place(cell):
    if cell != "c44_09": return
    allow = ("pavement", "path_paved", "grass", "yard", "wood", "bare", "parking", "path_unpaved", "playground")
    spots = [
        # name, x, y, rot (deg, way the piece looks)
        ("furniture/bench", 7003.0, 338.0, 180),            # playground 1, looking at the swings
        ("furniture/bench", 7002.5, 349.5, 0),
        ("furniture/bin_steel", 7006.0, 346.5, 0),
        ("furniture/bench", 7030.0, 337.5, 180),            # playground 2
        ("furniture/bench", 7033.5, 346.5, 0),
        ("furniture/bench", 7027.5, 342.0, 90),
        ("furniture/bin_steel", 7031.0, 348.5, 0),
        ("furniture/bench", 7127.0, 356.5, 180),            # tower bl.16 stairdoor
        ("furniture/bin_steel", 7133.0, 356.5, 0),
        ("furniture/bench", 7190.0, 286.0, 270),            # bl.69 courtyard
        ("furniture/bin_steel", 7184.0, 286.5, 0),
        ("furniture/bin_steel", 7186.0, 312.5, 0),
        ("furniture/bike_rack", 7004.5, 352.5, 90),         # by the village lane head
    ]
    for name, x, y, rot in spots:
        s = _spot(cell, x, y, allow)
        if s is None: continue
        yield name, s[0], s[1], _z(cell, s[0], s[1]), rot, 1.0