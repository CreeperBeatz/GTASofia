"""c03_-9: Georgi Voyteh street with its village houses, the Магнолия complex of
five-floor slabs and a construction site on the east edge.
A paved court between the slabs, benches and a slide in its yard, a worn path
towards the site, a clothes line, a temporary fence around the construction plot."""
import math
import shapely
from shapely.geometry import Point, LineString, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c03_-9"
BX = (-1200, -3400, -1000, -3200)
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

def _ground_poly(m, g, dz, mat, color=None):
    if g is None or g.is_empty: return
    for q in ([g] if g.geom_type == "Polygon" else getattr(g, "geoms", [])):
        if q.geom_type == "Polygon" and q.area > 0.05:
            m.drape(mat, q, dz, 2.0, color)

def _shrub(m, x, y, z, r):
    """three crossed leaf cards: a little bush"""
    for a in (0, 60, 120):
        rad = math.radians(a + r.uniform(-12, 12))
        dx, dy = 0.30 * math.cos(rad), 0.30 * math.sin(rad)
        h = 0.55 + r.uniform(0.0, 0.2)
        m.quad("leaf", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h),
               uv=[(0, 0), (1, 0), (1, 1), (0, 1)])

def build(cell, m, lod):
    if lod > 0: return
    r = rng(cell, "details")
    S, bld, lane = _nets(cell)
    keep = SBox(*BX)

    # ---- paved court between the Магнолия slabs
    court = LineString([(-1204, -3226), (-1192, -3229), (-1178, -3227), (-1162, -3226),
                        (-1150, -3224), (-1141, -3221)]).buffer(0.8, cap_style=2)
    court = court.union(LineString([(-1160, -3226), (-1155, -3232), (-1152, -3240)]).buffer(0.7, cap_style=2))
    court = court.intersection(keep).difference(bld).difference(lane)
    _ground_poly(m, court, 0.13, "paving_slab", "#b9b4a8")

    # ---- worn path from the street towards the construction site
    worn = LineString([(-1013, -3345), (-1030, -3360), (-1045, -3375), (-1052, -3388)]).buffer(0.5, cap_style=2)
    worn = worn.intersection(keep).difference(bld).difference(lane)
    _ground_poly(m, worn, 0.09, "soil", "#b0aba2")

    # ---- clothes line in a Georgi Voyteh yard
    a, b = (-1085, -3362), (-1078, -3360)
    if _free(*a, bld, lane) and _free(*b, bld, lane):
        for (x, y) in (a, b):
            z = ground(x, y)
            m.tube("metal_dark", [(x, y, z), (x, y, z + 2.2)], 0.025, 5, "#666c72")
        za, zb = ground(*a), ground(*b)
        for h in (1.9, 1.5):
            m.tube("metal_dark", [(a[0], a[1], za + h), (b[0], b[1], zb + h)], 0.006, 4, "#7d8388")
        for t in (0.4, 0.75):
            x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t; z = za + (zb - za) * t
            m.quad("fabric", (x, y, z + 1.85), (x + 0.5, y, z + 1.85), (x + 0.48, y, z + 1.2), (x + 0.02, y, z + 1.2),
                   r.choice(["#d8d4c6", "#b9cf95"]))

    # ---- material heaps inside the construction plot (the shared plaster wall
    # already fences the street side; a second fence would double up)
    for (x, y, rr) in [(-1042, -3382, 1.6), (-1030, -3388, 1.2), (-1049, -3368, 1.0)]:
        heap = shapely.Point(x, y).buffer(rr, resolution=8)
        heap = heap.intersection(keep).difference(bld).difference(lane)
        _ground_poly(m, heap, 0.22, "gravel", "#a89f90")

    # ---- a few bushes softening the court
    for (x, y) in [(-1147, -3222), (-1145.5, -3223.8), (-1148.3, -3224.2), (-1144, -3226),
                   (-1166, -3222), (-1152, -3235), (-1149, -3238)]:
        if _free(x, y, bld, lane):
            _shrub(m, x, y, ground(x, y) + 0.13, r)


def place(cell):
    S, bld, lane = _nets(cell)
    for n, x, y, rot in [
        ("furniture/bench", -1155.0, -3222.0, 0.0),
        ("furniture/bench_iron", -1146.0, -3227.0, 90.0),
        ("furniture/picnic_table", -1150.0, -3225.0, 20.0),
        ("furniture/slide", -1141.0, -3230.0, 180.0),
        ("furniture/bin_steel", -1160.0, -3219.0, 0.0),
        ("furniture/container", -1196.0, -3231.0, 60.0),
    ]:
        if not _free(x, y, bld, lane, 0.8): continue
        yield n, x, y, _z(S, x, y), rot, 1.0