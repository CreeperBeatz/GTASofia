"""c02_-8: forest plot on the north edge of Boyana East with one service road,
a footway and a single industrial hall.
A gravel yard in front of the hall where the ground is not in the lane, a worn
path to the footway, parked vans and a couple of waste bags."""
import math
import shapely
from shapely.geometry import Point, LineString, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c02_-8"
BX = (-1400, -3200, -1200, -3000)
SURF_Z = {"pavement": .13, "path_paved": .13, "parking": .0, "carriageway": .0,
          "grass": .06, "yard": .06, "wood": .06, "bare": .0, "soil": .0, "gravel": .0,
          "path_unpaved": .02, "industrial": .0}

def _nets(cell):
    S = surfaces(cell)
    bld = S.get("building")
    if bld is None: bld = shapely.Polygon()
    roads = [r for r in R.drivable() if R.line(r).intersects(shapely.box(*BX).buffer(40))
             and not r.get("tunnel") and not r.get("bridge")]
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 + 0.3, cap_style=2) for r in roads]) \
        if roads else shapely.Polygon()
    return S, bld, lane

def _cls(S, x, y):
    for k, g in S.items():
        if g.contains(Point(x, y)): return k
    return "grass"

def _z(S, x, y):
    return ground(x, y) + SURF_Z.get(_cls(S, x, y), .06)

def _free(x, y, bld, lane, m=0.4):
    p = Point(x, y)
    return (not bld.contains(p)) and (not lane.contains(p)) and (not R.in_lane(x, y, m))

def _shrub(m, x, y, z, r):
    """three crossed leaf cards: a little bush"""
    for a in (0, 60, 120):
        rad = math.radians(a + r.uniform(-12, 12))
        dx, dy = 0.30 * math.cos(rad), 0.30 * math.sin(rad)
        h = 0.55 + r.uniform(0.0, 0.2)
        m.quad("leaf", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h),
               uv=[(0, 0), (1, 0), (1, 1), (0, 1)])

def _ground_poly(m, g, dz, mat, color=None):
    if g is None or g.is_empty: return
    for q in ([g] if g.geom_type == "Polygon" else getattr(g, "geoms", [])):
        if q.geom_type == "Polygon" and q.area > 0.05:
            m.drape(mat, q, dz, 2.0, color)

def build(cell, m, lod):
    if lod > 0: return
    r = rng(cell, "details")
    S, bld, lane = _nets(cell)
    keep = SBox(*BX)
    hall = D.by_id["w332208042"]
    hp = shapely.Polygon(hall["ring"])

    # ---- gravel yard hugging the hall, minus the driving lane
    apron = hp.buffer(3.5).intersection(keep).difference(lane).difference(bld)
    _ground_poly(m, apron, 0.10, "gravel", "#b6ad9c")

    # ---- worn path from the yard towards the bench on the footway
    worn = LineString([(-1322, -3102), (-1324, -3120), (-1326, -3140), (-1326.6, -3156)]).buffer(0.5, cap_style=2)
    worn = worn.intersection(keep).difference(bld).difference(lane)
    _ground_poly(m, worn, 0.09, "soil", "#b0aba2")

    # ---- scattered undergrowth so the plantation rows do not read as an orchard
    for (x, y) in [(-1352, -3122), (-1338, -3146), (-1362, -3172), (-1344, -3186),
                   (-1372, -3138), (-1330, -3180), (-1366, -3196), (-1350, -3160)]:
        if not (_free(x, y, bld, lane, 1.0) and _cls(S, x, y) in ("wood", "grass")): continue
        z = ground(x, y) + 0.06
        _shrub(m, x, y, z, r)
        if r.random() < 0.5:
            _shrub(m, x + 0.7, y - 0.4, z, r)

def place(cell):
    S, bld, lane = _nets(cell)
    for n, x, y, rot in [
        ("vehicles/ducato", -1330.0, -3070.0, 15.0),
        ("vehicles/hatch", -1324.0, -3068.0, 15.0),
        ("vehicles/wagon", -1318.0, -3072.0, 200.0),
        ("furniture/trashbag", -1322.0, -3096.0, 0.0),
        ("furniture/trashbag", -1319.5, -3095.0, 0.0),
        ("furniture/bin_steel", -1328.0, -3157.0, 0.0),
    ]:
        if not _free(x, y, bld, lane, 0.8): continue
        yield n, x, y, _z(S, x, y), rot, 1.0