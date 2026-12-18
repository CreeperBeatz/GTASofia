"""c10_02 (бул. България / бл. 24Е-53): worn dirt paths at the mapped entrances
and a worn footpath through the tree court between 52Е/53/Le Duc; benches and
bins where people stand."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, rng, ground, surfaces
from ks import roads as RO

CELL = "c10_02"


def _free(x, y, gap=.4):
    if RO.in_lane(x, y, gap): return False
    p = Point(x, y)
    for b in D.buildings:
        if b.poly().buffer(.2).contains(p): return False
    return True


def _z(x, y):
    sf = surfaces(CELL)
    for cls in ("pavement", "path_paved", "steps"):
        g = sf.get(cls)
        if g is not None and g.contains(Point(x, y)): return ground(x, y) + .13
    return ground(x, y) + .06


def _edge_pt(b, k, at, out=0.0):
    r = b["ring"]; p0, p1 = r[k], r[(k + 1) % len(r)]
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    x, y = p0[0] + (p1[0] - p0[0]) * at / L, p0[1] + (p1[1] - p0[1]) * at / L
    c = b.poly().centroid
    d = math.hypot(x - c.x, y - c.y) or 1
    return x + (x - c.x) / d * out, y + (y - c.y) / d * out


def build(cell, m, lod):
    if cell != CELL: return
    # worn strips at the mapped entrances (52Е, 53, the 13fl tower)
    for bid, k, at in (("w166216546", 3, 8.55), ("w313389169", 2, 8.0),
                       ("w1337246030", 6, 4.27), ("w1337246030", 6, 6.84)):
        x, y = _edge_pt(D.by_id[bid], k, at, 2.4)
        m.drape("soil", Point(x, y).buffer(1.6), .09, 4)   # grass is at .06, pavement .13
    # worn footpath through the tree court between 52Е / 53 / Le Duc
    m.drape("soil", LineString([(268, -1042), (284, -1036), (298, -1042), (303, -1052),
                                (292, -1056), (277, -1051)]).buffer(1.4), .09, 4)


def place(cell):
    if cell != CELL: return
    r = rng(CELL, "court")
    # benches at the entrances and by the retail pavilion
    for bid, k, at in (("w166216546", 3, 8.55), ("w313389169", 2, 8.0), ("w1337246030", 6, 5.5)):
        x, y = _edge_pt(D.by_id[bid], k, at, 3.2)
        if _free(x, y):
            c = D.by_id[bid].poly().centroid
            yield "furniture/bench_iron", x, y, _z(x, y), math.degrees(math.atan2(y - c.y, x - c.x)), 1.0
    x, y = 271, -1106          # Le Duc front door side
    if _free(x, y): yield "furniture/bench", x, y, _z(x, y), 90 + r.uniform(-6, 6), 1.0
    x, y = 388, -1129          # grandstand
    if _free(x, y): yield "furniture/bench_iron", x, y, _z(x, y), 180 + r.uniform(-6, 6), 1.0
    for x, y in ((273, -1044), (299, -1049), (244, -1103), (310, -1124)):
        if _free(x, y): yield "furniture/bin_steel", x, y, _z(x, y), 0, 1.0