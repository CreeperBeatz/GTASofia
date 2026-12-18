"""c02_-9: the old village edge of Boyana East (Ралевица / Кумата) and the two
gated complexes Еделвайс and Стела Бояна with their pool.
Worn paths through the village yards, a paved court through the complexes,
the pool deck with parasols, clothes lines, tyre planters, benches, bins."""
import math
import shapely
from shapely.geometry import Point, LineString, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c02_-9"
BX = (-1400, -3400, -1200, -3200)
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

    # ---- worn village path along the Ралевица / Кумата houses
    worn = LineString([(-1396, -3316), (-1391, -3298), (-1383, -3280), (-1375, -3262),
                       (-1366, -3248), (-1355, -3236), (-1345, -3224)]).buffer(0.55, cap_style=2)
    worn = worn.intersection(keep).difference(bld).difference(lane)
    _ground_poly(m, worn, 0.09, "soil", "#b0aba2")

    # ---- planted bush clusters on the open lawn between the complexes
    # (no worn spur: the lawn between two gated complexes is not walked)
    for (cx, cy) in [(-1282, -3294), (-1298, -3306)]:
        for (dx, dy) in [(0, 0), (0.8, 0.4), (-0.6, 0.7), (0.4, -0.8)]:
            x, y = cx + dx, cy + dy
            if _free(x, y, bld, lane, 0.8):
                _shrub(m, x, y, ground(x, y) + 0.06, r)

    # ---- paved court through Стела Бояна: gate -> the two brick blocks
    court = LineString([(-1202.6, -3274.9), (-1215, -3268), (-1230, -3258), (-1245, -3246),
                        (-1252, -3234), (-1255, -3226)]).buffer(0.9, cap_style=2)
    court = court.union(LineString([(-1245, -3246), (-1237, -3232), (-1236, -3222)]).buffer(0.8, cap_style=2))
    court = court.intersection(keep).difference(bld).difference(lane)
    _ground_poly(m, court, 0.13, "paving_slab", "#b9b4a8")

    # ---- pool deck in Еделвайс
    deck = SBox(-1243.2, -3371.2, -1219.8, -3351.8).difference(SBox(-1240.8, -3369.2, -1222.2, -3353.6))
    deck = deck.intersection(keep).difference(bld).difference(lane)
    _ground_poly(m, deck, 0.13, "paving_slab", "#c4beb0")

    # ---- parasols on the deck
    for (x, y) in [(-1228.5, -3351.5), (-1216.5, -3362.5)]:
        z = ground(x, y) + 0.13
        m.tube("metal", [(x, y, z), (x, y, z + 2.5)], 0.03, 6, "#8a8f94")
        m.revolve("fabric", [(0.02, 2.62), (1.5, 2.18), (1.52, 2.10)], (x, y, z), 10, r.choice(["#d8d2c2", "#c9b896"]))

    # ---- clothes lines in the village yards
    for (a, b) in [((-1374, -3262), (-1366, -3259)), ((-1352, -3386), (-1345, -3383))]:
        if not (_free(*a, bld, lane) and _free(*b, bld, lane)): continue
        for (x, y) in (a, b):
            z = ground(x, y)
            m.tube("metal_dark", [(x, y, z), (x, y, z + 2.2)], 0.025, 5, "#666c72")
        za, zb = ground(*a), ground(*b)
        for h in (1.9, 1.5):
            m.tube("metal_dark", [(a[0], a[1], za + h), (b[0], b[1], zb + h)], 0.006, 4, "#7d8388")
        for t in (0.35, 0.7):                                    # a couple of cloths
            x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t; z = za + (zb - za) * t
            m.quad("fabric", (x, y, z + 1.85), (x + 0.5, y, z + 1.85), (x + 0.48, y, z + 1.2), (x + 0.02, y, z + 1.2),
                   r.choice(["#d8d4c6", "#b9cf95", "#cf8f86"]))

    # ---- tyre planters with little bushes + low wire fence at a village garden
    gx, gy = -1372.0, -3256.0
    if _free(gx, gy, bld, lane):
        z = ground(gx, gy) + 0.06
        for (dx, dy) in [(0, 0), (0.9, 0.25), (1.8, 0.5)]:
            m.revolve("rubber", [(0.28, 0.0), (0.42, 0.06), (0.44, 0.16), (0.40, 0.24), (0.26, 0.28), (0.28, 0.0)],
                      (gx + dx, gy + dy, z), 10, r.choice(["#2b2d2f", "#3a3632", "#4a3f36"]))
            _shrub(m, gx + dx, gy + dy, z + 0.1, r)
        p0, p1 = (gx - 2.5, gy - 0.4), (gx + 2.6, gy + 0.7)
        if _free(*p0, bld, lane) and _free(*p1, bld, lane):
            for (x, y) in (p0, p1):
                zz = ground(x, y)
                m.tube("metal_dark", [(x, y, zz), (x, y, zz + 1.0)], 0.022, 5, "#666c72")
            for h in (0.55, 0.95):
                m.tube("metal", [(p0[0], p0[1], ground(*p0) + h), (p1[0], p1[1], ground(*p1) + h)], 0.005, 4, "#7d8388")


def place(cell):
    S, bld, lane = _nets(cell)
    for n, x, y, rot in [
        ("furniture/bench", -1380.0, -3306.0, 20.0),
        ("furniture/bench_iron", -1229.0, -3351.0, 115.0),
        ("furniture/bench_iron", -1216.0, -3361.0, 285.0),
        ("furniture/bench", -1349.0, -3384.0, 65.0),
        ("furniture/picnic_table", -1219.0, -3357.0, 15.0),
        ("furniture/container", -1210.0, -3280.0, 35.0),
        ("furniture/container", -1211.6, -3282.6, 35.0),
        ("furniture/bin_steel", -1208.6, -3282.0, 0.0),
        ("furniture/bin_steel", -1357.0, -3237.0, 0.0),
    ]:
        if not _free(x, y, bld, lane, 0.6): continue
        yield n, x, y, _z(S, x, y), rot, 1.0