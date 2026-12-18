"""c34_-2: the strip along бул. Д-р Г. М. Димитров - new flats of the 2000s, a 1970s brick
block with shops, the office block with the library branch, small retail pavilions and two
construction sites. What the generic modules leave empty here: the footpaths through the
courtyards and car parks, benches and bike racks at the stops and entrances, flower beds
by the shop fronts. Sizes in metres, heights from ground(x, y).
"""
import math

import shapely
from shapely.geometry import LineString, Point

from ks import D, ground, rng, surfaces
from ks import roads as R

DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "playground": .06,
      "parking": 0.0, "carriageway": 0.0, "tram_bed": 0.0, "bare": 0.0, "industrial": 0.0, "cut": 0.0}

_cache = {}


def _near(cell):
    if cell not in _cache:
        bx = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
        hs = []
        for b in D.buildings:
            try:
                p = b.poly()
            except Exception:
                continue
            if p is not None and shapely.intersects(bx, p):
                hs.append(p.buffer(-.3))
        _cache[cell] = (surfaces(cell), shapely.union_all(hs) if hs else shapely.Point(1e7, 1e7))
    return _cache[cell]


def _z(sf, x, y):
    for k in ("pavement", "path_paved", "cycleway", "steps", "playground", "wood", "grass", "yard", "parking", "carriageway"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return ground(x, y) + DZ[k]
    return ground(x, y)


def _free(hs, x, y, r=.3):
    if R.in_lane(x, y, r):
        return False
    return not hs.contains(Point(x, y))


def _push(hs, x, y):
    q = R.push_out(x, y, .6)
    if q and math.dist(q, (x, y)) < 3.5 and _free(hs, q[0], q[1]):
        return q
    return None


_M = None
_ALLOWED = None


def _worn(pts, w=1.6):
    """Desire line, clipped to the walkable ground so it never lies on asphalt."""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1).intersection(_ALLOWED)
    if g.is_empty or g.area < 1.0:
        return
    _M.drape("soil", g, .09, 2.0, color="#a99c8a")


def _bed(poly):
    """A flower bed: soil a step above the grass, kerb-less, edged with a low concrete strip."""
    _M.drape("soil", poly, .14, 1.5)
    ring = list(poly.exterior.coords)
    for i in range(len(ring) - 1):
        p, q = ring[i], ring[i + 1]
        _M.box("concrete", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, ground(*p) + .10),
               (math.hypot(q[0] - p[0], q[1] - p[1]) + .1, .12, .20),
               rot=math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))


def build(cell, m, lod):
    global _M
    if lod >= 1:            # near detail only; lod 1 keeps the budget for the buildings
        return
    _M = m
    sf, hs = _near(cell)
    global _ALLOWED
    _ALLOWED = shapely.union_all([sf[k] for k in ("grass", "yard", "wood") if sf.get(k) is not None and not sf[k].is_empty])
    r = rng(cell, "yard")

    # worn paths: shops -> bus stop, and the yard between the new blocks
    _worn([(5142, -1870), (5150, -1850), (5157, -1832), (5161, -1817)])
    _worn([(5128, -1935), (5135, -1920), (5140, -1905)], 1.2)
    _worn([(5128, -1935), (5120, -1925), (5112, -1916)], 1.2)

    # flower beds in front of the shop block and by the new flats on the boulevard
    for cx, cy, w, h in ((5094, -1888, 10, 2.2), (5136, -1866, 7, 2.0), (5062, -1822, 8, 2.0)):
        poly = shapely.geometry.box(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
        if all(_free(hs, x, y, .2) for x, y in poly.exterior.coords):
            _bed(poly)
            for i in range(5):                                   # shrubs in the bed
                x = cx - w / 2 + (i + .5) * w / 5
                y = cy + r.uniform(-h / 4, h / 4)
                _M.tube("bark", [(x, y, ground(x, y) + .14), (x, y, ground(x, y) + .5)], .03, 4)

    # a low kerb round the car park booth side, so the gravel does not spill onto the pavement
    poly = shapely.geometry.box(5168, -1826, 5176, -1820)
    if all(_free(hs, x, y, .2) for x, y in poly.exterior.coords):
        _bed(poly)


def place(cell):
    sf, hs = _near(cell)
    r = rng(cell, "place")

    def put(name, x, y, rot=None, scale=1.0, dz=0.0):
        if not _free(hs, x, y):
            q = _push(hs, x, y)
            if not q:
                return
            x, y = q
        yield name, x, y, _z(sf, x, y) + dz, (r.uniform(0, 360) if rot is None else rot), scale

    # benches: at the bus stop, by the shops, at the doors of the new blocks
    for x, y, rot in ((5158, -1818, 90), (5166, -1812, 270), (5095, -1884, 0), (5136, -1862, 180),
                      (5086, -1966, 0), (5062, -1820, 90), (5020, -1966, 45)):
        yield from put("furniture/bench_iron", x, y, rot)

    # bikes at the stop and at the shop fronts
    for x, y in ((5160, -1820), (5164, -1818), (5138, -1872), (5134, -1874), (5088, -1970), (5126, -1932)):
        yield from put("furniture/bike_rack", x, y)

    # bins where people stand: stop, shops, pavilions
    for x, y in ((5162, -1816), (5140, -1870), (5090, -1968), (5066, -1818)):
        yield from put("furniture/bin_steel", x, y)

    # shrubs fill the new flower beds
    for i in range(5):
        yield from put("trees/shrub", 5090 + i * 2.0, -1888, scale=.8)
    for i in range(4):
        yield from put("trees/shrub", 5134 + i * 1.7, -1866, scale=.75)
