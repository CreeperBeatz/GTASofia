"""c-8_06: the polyclinic "УСБАЛО Проф. Бойчо Бойчев" and its forecourt: a paved walk
from the car park to the entrance, flower boxes at the facade, benches and bins under
the window of the waiting hall, a paved court in the entrance pocket, and the gravel
aprons in front of the two warehouse halls on the south lane.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway", "pavement", "path_paved", "parking")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "parking": 0.0}


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("industrial",))
    free = U(("yard", "grass", "bare")).difference(blocked).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _rb(a, b):
    """box from two corner points"""
    return sbox(a[0], a[1], b[0], b[1])


def _strip(pts, w):
    return LineString(pts).buffer(w / 2, cap_style=2, join_style=2)


def build(cell, m, lod):
    if lod > 1: return
    sf, free = _site(cell)
    # ---- paved forecourt: car park -> clinic, and a walk along the south facade
    walks = [
        [(-3380, -266), (-3381, -282), (-3380, -294)],       # from the parking to the facade
        [(-3406, -294.5), (-3356, -293.5)],                   # along the clinic front
    ]
    for pts in walks:
        g = _strip(pts, 3.0).intersection(free)
        if not g.is_empty: m.drape("paving_slab", g, dz=.15, step=2)
    # ---- the entrance pocket court (inside the U, by the porch)
    g = _rb((-3399, -330.5), (-3383.5, -317)).intersection(free)
    if not g.is_empty: m.drape("paving_slab", g, dz=.15, step=2)
    # ---- flower boxes at the facade, a little above the paving
    for r in [((-3398, -295.5), (-3390, -292.8)), ((-3370, -295.2), (-3362, -292.5))]:
        g = _rb(*r).intersection(free)
        if not g.is_empty: m.drape("soil", g, dz=.18, step=2)
    # ---- concrete apron along the blank side walls of the 2011 office block:
    # a splash strip so the long plaster wall does not grow straight out of the grass
    for a, b2 in [((-3262.47, -322.79), (-3245.71, -349.21)), ((-3230.16, -339.4), (-3246.92, -312.99))]:
        g = _strip([a, b2], 1.6).intersection(free)
        if not g.is_empty: m.drape("concrete", g, dz=.12, step=2, color="#a5a094")
    # ---- gravel aprons in front of the warehouse halls
    for r in [((-3284, -252.5), (-3258, -249)), ((-3342, -222.5), (-3318, -219))]:
        g = _rb(*r).intersection(free)
        if not g.is_empty: m.drape("gravel", g, dz=.08, step=2)


def place(cell):
    sf, free = _site(cell)
    r = rng(cell, "forecourt")
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        if c is None or c in ("building", "cut", "carriageway", "tram_bed", "water", "cycleway"): return False
        return c in want if want is not None else c in ("yard", "grass", "bare")
    def z(x, y, extra=0.0):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0) + extra
    out = []
    # benches facing the parking, bins and a bike rack by the walk
    for x, y, rot in [(-3394, -293.2, 270), (-3376, -293.0, 270), (-3392, -322, 90)]:
        if ok(x, y, ("grass", "yard")):
            out.append(("furniture/bench", x, y, z(x, y, .09), rot, 1.0))
    for x, y in [(-3388, -293.2), (-3370, -293.0), (-3386, -319), (-3357, -292.5)]:
        if ok(x, y, ("grass", "yard")):
            out.append(("furniture/bin_steel", x, y, z(x, y, .09), 0, 1.0))
    if ok(-3383.5, -293, ("grass", "yard")):
        out.append(("furniture/bike_rack", -3383.5, -293, z(-3383.5, -293, .09), 90, 1.0))
    # bollards keeping cars off the forecourt, with a gap where the walk meets the parking
    x = -3410
    while x <= -3356:
        if not (-3384 < x < -3377) and ok(x, -270.5, ("grass", "yard", "bare")):
            out.append(("furniture/bollard", x, -270.5, z(x, -270.5), 0, 1.0))
        x += 3.5
    # shrubs in the flower boxes (the boxes sit 20 cm above the ground here);
    # jittered so the row does not read as a hedge of identical balls
    for x, y in [(-3396, -294), (-3393, -294.2), (-3391, -293.8), (-3368, -294), (-3365, -293.9), (-3363, -293.6)]:
        x += r.uniform(-.5, .5); y += r.uniform(-.35, .35)
        if ok(x, y, ("grass", "yard")):
            out.append(("trees/shrub", x, y, z(x, y, .12), r.uniform(0, 360), r.uniform(.6, .9)))
    # street trees along the forecourt and the parking
    for name, x, y, s in [("trees/lime", -3404, -272, .9), ("trees/lime", -3362, -271, .9),
                          ("trees/maple", -3390, -305, .8), ("trees/lime", -3349, -288, .8)]:
        if ok(x, y, ("grass", "yard")):
            out.append((name, x, y, z(x, y), r.uniform(0, 360), s))
    return out