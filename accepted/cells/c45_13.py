"""c45_13 — the railway-halt quarter: a paved forecourt and path in front of the
ЖП спирка building, a paving pad around the two InterSpeed kiosks, gravel working
yards in front of the workshop row and a forecourt for the Лотко 41 office."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c45_13"
PAV_DZ = .13
GRAV_DZ = .02
X1 = D.cells[CELL]["bounds"][2] - 1.5               # stay inside the cell

_cache = {}


def _lanes():
    if "lane" not in _cache:
        bx = shapely.box(*D.cells[CELL]["bounds"]).buffer(30)
        gs = [R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
              for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(bx)]
        _cache["lane"] = unary_union(gs) if gs else Polygon()
    return _cache["lane"]


def _blds():
    """Buildings that can clash with my geometry, this cell and the neighbours."""
    if "b" not in _cache:
        bx = shapely.box(*D.cells[CELL]["bounds"]).buffer(30)
        _cache["b"] = [b.poly() for b in D.buildings if b.poly().intersects(bx)]
    return _cache["b"]


def _near_road(x, y, want=999.0):
    """Closest point of the nearest drivable road to (x, y)."""
    best = (want, None, None)
    p = Point(x, y)
    for r in R.drivable():
        g = R.line(r)
        if p.distance(g) < best[0]:
            q = g.interpolate(g.project(p))
            best = (p.distance(g), q.x, q.y)
    return best


def _pad(m, poly, mat, dz, color=None):
    poly = poly.difference(_lanes())
    for o in _blds(): poly = poly.difference(o)
    poly = poly.intersection(shapely.box(*D.cells[CELL]["bounds"]).buffer(1.5))
    if poly.is_empty or poly.area < .5: return
    gs = shapely.get_parts(poly) if poly.geom_type == "GeometryCollection" else [poly]
    for g in gs:
        if g.area >= .5: m.drape(mat, g, dz, 3, color)


def build(cell, m, lod):
    lane, blds = _lanes(), _blds()
    # kiosks: paving pad around the two InterSpeed boxes, minus the boxes themselves
    pad = shapely.box(7206, 1006, 7238, 1034)
    for bid in ("w258881468", "w1099458637"):
        pad = pad.difference(D.by_id[bid].poly())
    _pad(m, pad, "paving_slab", PAV_DZ)
    # halt: forecourt on the road side plus a path down to it
    b = D.by_id["w301691209"]
    x0, y0, x1, y1 = b.poly().bounds
    d, rx, ry = _near_road(x1, (y0 + y1) / 2)
    fore = shapely.box(x1 - .2, y0 + 1, min(x1 + 10, X1), y1 - 1)
    _pad(m, fore, "paving_slab", PAV_DZ)
    if rx is not None:
        _pad(m, LineString([(x1 + 4, (y0 + y1) / 2), (rx, ry)]).buffer(.8, cap_style=2), "paving_slab", PAV_DZ)
    # workshop row: gravel working yard in front of the doors
    w = D.by_id["w412842584"].poly()
    _pad(m, shapely.box(7195, 1030, 7236, 1043).difference(w), "gravel", GRAV_DZ)
    # office forecourt
    o = D.by_id["w166204631"].poly()
    ox0, oy0, ox1, oy1 = o.bounds
    _pad(m, shapely.box(ox0, oy1 - .2, min(ox1 + 4, X1), oy1 + 10).difference(o), "paving_slab", PAV_DZ)


def _free(x, y):
    """True where a prop may stand: out of traffic lanes and out of buildings."""
    return not _lanes().contains(Point(x, y)) and not any(o.contains(Point(x, y)) for o in _blds())


_ZCLS = {"pavement": .13, "path_paved": .13, "playground": .06, "grass": .06,
         "yard": .06, "wood": .06, "industrial": .06}


def _z(x, y):
    if "s" not in _cache: _cache["s"] = surfaces(CELL)
    for c, dz in _ZCLS.items():
        g = _cache["s"].get(c)
        if g is not None and g.contains(Point(x, y)): return ground(x, y) + dz
    return ground(x, y) + .06


def place(cell):
    r = rng(CELL, "c13detail")
    lane = _lanes()
    x, y = 7250.0, 1163.0                                        # bench on the halt forecourt
    if not lane.contains(Point(x, y)):
        yield "furniture/bench_iron", x, y, _z(x, y), 180.0, 1.0
    if _free(7247.5, 1172.0):
        yield "furniture/bike_rack", 7247.5, 1172.0, _z(7247.5, 1172.0), 20.0, 1.0
    x, y = 7219.0, 1010.0                                        # kiosk front: bin and postbox
    if _free(x, y):
        yield "furniture/bin_steel", x, y, _z(x, y), r.uniform(0, 360), 1.0
    if _free(7235.5, 1012.0):
        yield "furniture/postbox", 7235.5, 1012.0, _z(7235.5, 1012.0), 0.0, 1.0
    for cx, cy in ((7237.0, 1056.0),):                           # skip bins in the workshop yard
        for i in range(2):
            xx, yy = cx + 1.6 * i, cy
            if not _free(xx, yy): continue
            yield "furniture/container", xx, yy, _z(xx, yy), r.uniform(-4, 4), 1.0
        tx, ty = cx + r.uniform(0, 2), cy + r.uniform(-.8, .8)
        if _free(tx, ty):
            yield "furniture/trashbag", tx, ty, _z(tx, ty), r.uniform(0, 360), r.uniform(.8, 1.1)
    for bx in (7378.0, 7384.0, 7390.0):                          # bollards across the office forecourt
        if _free(bx, 1045.0):
            yield "furniture/bollard", bx, 1045.0, _z(bx, 1045.0), 0.0, 1.0