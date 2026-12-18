"""c45_14 — the garage cooperative on Georgi Sapov street: a paved apron all round
the long hall, gravel footpaths linking the garage rows, a forecourt for the brick
buildings, and the usual bins / containers / bollards where the crews park."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c45_14"
PAV_DZ = .13
GRAV_DZ = .02

# gravel footpaths between the garage rows (centre lines)
WALKS = ((( 7298, 1261), (7315, 1282), (7336, 1305)),
         (( 7286, 1332), (7286, 1352), (7295, 1372)),
         (( 7244, 1352), (7262, 1362), (7281, 1374)))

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


def _pad(m, poly, mat, dz, color=None):
    poly = poly.difference(_lanes())
    for o in _blds(): poly = poly.difference(o)
    poly = poly.intersection(shapely.box(*D.cells[CELL]["bounds"]).buffer(1.5))
    if poly.is_empty or poly.area < .5: return
    gs = shapely.get_parts(poly) if poly.geom_type == "GeometryCollection" else [poly]
    for g in gs:
        if g.area >= .5: m.drape(mat, g, dz, 3, color)


def _main_edge_strip(b, off, width):
    """Strip of ground `width` m wide, starting `off` m outside the wall that faces the street."""
    e = b.main_edge()
    ring = b["ring"]
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    nx, ny = e["normal"]
    a = (p[0] + nx * off, p[1] + ny * off)
    c = (q[0] + nx * off, q[1] + ny * off)
    d = (p[0] + nx * (off + width), p[1] + ny * (off + width))
    f = (q[0] + nx * (off + width), q[1] + ny * (off + width))
    return Polygon([a, c, f, d])


def build(cell, m, lod):
    hall = D.by_id["w166204699"].poly()
    apron = hall.buffer(3.5, join_style=1).difference(hall)
    for o in _blds():
        if not o.equals(hall): apron = apron.difference(o)
    _pad(m, apron, "paving_slab", PAV_DZ)
    for walk in WALKS:
        _pad(m, LineString(walk).buffer(.75, cap_style=2), "gravel", GRAV_DZ)
    b = D.by_id["w166204276"].poly()                            # brick buildings forecourt
    x0, y0, x1, y1 = b.bounds
    _pad(m, shapely.box(x0 - 2, y0 - 2, x1 + 2, y1 + 2).difference(b), "paving_slab", PAV_DZ)
    b = D.by_id["w1477729332"].poly()
    x0, y0, x1, y1 = b.bounds
    _pad(m, shapely.box(x0 - 2, y0 - 2, x1 + 2, y1 + 2).difference(b), "paving_slab", PAV_DZ)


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
    r = rng(CELL, "c14detail")
    lane = _lanes()
    hall = D.by_id["w166204699"]
    e = hall.main_edge()                                        # bollards along the hall apron
    ring = hall["ring"]
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    nx, ny = e["normal"]
    n = max(2, int(e["len"] / 6))
    for k in range(n + 1):
        t = k / n
        x = p[0] + (q[0] - p[0]) * t + nx * 2.6
        y = p[1] + (q[1] - p[1]) * t + ny * 2.6
        if lane.contains(Point(x, y)) or any(o.contains(Point(x, y)) for o in _blds()): continue
        yield "furniture/bollard", x, y, _z(x, y), 0.0, 1.0
    for cx, cy in ((7284.0, 1206.0), (7322.0, 1296.0)):         # waste containers at the hall
        if not _free(cx, cy): continue
        for i in range(2):
            xx, yy = cx + 1.6 * i, cy
            if not _free(xx, yy): continue
            yield "furniture/container", xx, yy, _z(xx, yy), r.uniform(-4, 4), 1.0
        tx, ty = cx + r.uniform(0, 2), cy + r.uniform(-.8, .8)
        if _free(tx, ty):
            yield "furniture/trashbag", tx, ty, _z(tx, ty), r.uniform(0, 360), r.uniform(.8, 1.1)
    x, y = 7291.0, 1308.5                                       # bin by the brick forecourt
    if _free(x, y):
        yield "furniture/bin_steel", x, y, _z(x, y), r.uniform(0, 360), 1.0
    x, y = 7319.0, 1266.0                                       # hydrant in the open yard
    if _free(x, y):
        yield "furniture/hydrant", x, y, _z(x, y), r.uniform(0, 360), 1.0