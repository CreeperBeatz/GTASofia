"""c45_12 — ж.к. Христо Смирненски: the 14-storey towers get paved entrance
plazas and a walk to the playground; the brick block of w1184230535 gets a
forecourt. The villa gardens on Боян Магесник are fenced by the shared ground
module (ground/barriers.py _gardens), so nothing is added here for them.
The playground equipment itself is placed by props/furniture (one set per record)."""
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c45_12"
PAV_DZ = .13                 # paved: same height as the pavement class
GRAV_DZ = .02

# entrance plaza of бл.10А, just outside its south wall. (The plaza of бл.10 would
# lie at y 787..796 — that is in the neighbouring cell c45_11, so it is not ours.)
PLAZAS = {"w166204857": (7264.0, 837.0, 7286.0, 846.4)}

_cache = {}


def _lanes():
    """Drivable lane polygons near this cell, so nothing is paved over a road."""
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
    """A flat paved/gravel pad that never covers a traffic lane or leaves the cell."""
    poly = poly.difference(_lanes())
    for o in _blds(): poly = poly.difference(o)
    poly = poly.intersection(shapely.box(*D.cells[CELL]["bounds"]).buffer(1.5))
    if poly.is_empty or poly.area < .5: return
    for g in shapely.get_parts(poly) if poly.geom_type == "GeometryCollection" else [poly]:
        if g.area >= .5: m.drape(mat, g, dz, 3, color)


def build(cell, m, lod):
    for rect in PLAZAS.values():
        _pad(m, shapely.box(*rect), "paving_slab", PAV_DZ)
    b = D.by_id["w1184230535"]                         # 7-storey brick block: small forecourt
    x0, y0, x1, y1 = b.poly().bounds
    _pad(m, shapely.box(x0 - 2, y0 - 2, x1 + 2, y1 + 2).difference(b.poly()), "paving_slab", PAV_DZ)
    # walk from the бл.10А plaza to the north-east gate of the playground
    _pad(m, LineString([(7284, 842), (7294, 836), (7299, 829)]).buffer(.8, cap_style=2), "paving_slab", PAV_DZ)


def _free(x, y):
    """True where a prop may stand: out of traffic lanes and out of buildings."""
    return not _lanes().contains(Point(x, y)) and not any(o.contains(Point(x, y)) for o in _blds())


_ZCLS = {"pavement": .13, "path_paved": .13, "cycleway": .13, "playground": .06,
         "grass": .06, "yard": .06, "wood": .06, "industrial": .06}


def _z(x, y):
    if "s" not in _cache: _cache["s"] = surfaces(CELL)
    for c, dz in _ZCLS.items():
        g = _cache["s"].get(c)
        if g is not None and g.contains(Point(x, y)): return ground(x, y) + dz
    return ground(x, y) + .06


def place(cell):
    r = rng(CELL, "c12detail")
    for x, y, rot in ((7278.6, 812.0, 0.0), (7299.0, 818.0, 180.0)):      # benches at the playground
        if _free(x, y):
            yield "furniture/bench_iron", x, y, _z(x, y), rot, .95 + .1 * r.random()
    x, y = 7290.5, 804.6                                                  # bin at the playground gate
    if _free(x, y):
        yield "furniture/bin_steel", x, y, _z(x, y), r.uniform(0, 360), 1.0
    for cx, cy in ((7341.0, 803.0), (7254.0, 850.0)):                     # waste containers by the towers
        for i in range(2):
            xx, yy = cx + 1.6 * i, cy
            if _free(xx, yy):
                yield "furniture/container", xx, yy, _z(xx, yy), r.uniform(-3, 3), 1.0
        tx, ty = cx + r.uniform(-1, 2), cy + r.uniform(-.9, .9)
        if _free(tx, ty):
            yield "furniture/trashbag", tx, ty, _z(tx, ty), r.uniform(0, 360), r.uniform(.8, 1.1)
    x, y = 7288.0, 843.5                                                  # postbox at the бл.10А plaza
    if _free(x, y):
        yield "furniture/postbox", x, y, _z(x, y), 90.0, 1.0