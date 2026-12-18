"""c-13_07: Park Gorna Banya with the memorial, the mineral-water factory with its
parking, the bath house by the steps, and the village houses on Ravnishte / Orekhovski dol.

The paved park paths, the steps and the 93 park trees already come from the data, so
this file only adds: the paved plaza around the memorial, small soil flowerbeds by the
steps and entrances, worn paths in the factory yard and at the house gates, plus the
park lamps the data has none of (only 5 steel poles near the plaza).
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway", "pavement",
          "path_paved", "parking", "pitch")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "parking": 0.0, "pitch": 0.0}


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    """surfaces + the polygon everything may stand on (yards, grass, bare ground, minus the roads)."""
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
    """a worn path of width w along the polyline"""
    return LineString(pts).buffer(w / 2, cap_style=2, join_style=2)


def build(cell, m, lod):
    if lod > 1: return
    sf, free = _site(cell)
    # ---- the memorial plaza: a round paved slab around the monument
    g = Point(-4216.5, -15.1).buffer(6.5, quad_segs=16).intersection(free)
    if not g.is_empty: m.drape("paving_slab", g, dz=.13, step=2)
    # small soil flowerbeds by the two step entrances and the drinking fountains
    for cx, cy, rr in [(-4242.5, -26.5, 1.8), (-4241.5, -16.5, 1.6), (-4257.5, -68.5, 1.6),
                       (-4260.5, -74.5, 1.4)]:
        g = Point(cx, cy).buffer(rr, quad_segs=12).intersection(free)
        if not g.is_empty: m.drape("soil", g, dz=.12, step=1.5)
    # ---- the factory yard: worn path from the parking round the NE corner of the hall
    for pts in ([(-4312, -13), (-4320, -15), (-4330, -18.5)],
                [(-4311, -12), (-4307, -18), (-4303, -25)]):
        g = _strip(pts, 2.0).intersection(free)
        if not g.is_empty:
            m.drape("soil", g, dz=.09, step=2)
    # ---- the little shop by Ravnishte: a paving apron at its door
    g = _rb((-4276, -186), (-4270, -180)).intersection(free)
    if not g.is_empty: m.drape("paving_slab", g, dz=.14, step=2)
    # ---- house gates on Ravnishte / Orekhovski dol: short worn paths
    for pts in ([(-4278, -166), (-4273, -162)],
                [(-4260, -146), (-4255, -142)],          # the winarna by Ravnishte 2
                [(-4352, -186), (-4349, -182)],
                [(-4266, -194), (-4264, -189)],
                [(-4280, -127), (-4276, -124)]):
        g = _strip(pts, 1.5).intersection(free)
        if not g.is_empty:
            m.drape("soil", g, dz=.09, step=2)


def place(cell):
    sf, free = _site(cell)
    r = rng(cell, "park")
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        if c is None or c in ("building", "cut", "carriageway", "tram_bed", "water",
                              "cycleway", "pitch"): return False
        return c in want if want is not None else c in ("yard", "grass", "bare")
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    # park lamps along the main path (the data has none between the steps and the memorial)
    for x, y in [(-4234, -18), (-4229, -38), (-4234, -60), (-4241, -85), (-4233, -110),
                 (-4244, -30), (-4243, -21)]:
        if ok(x, y, ("grass", "path_paved", "yard")):
            out.append(("lights/lamp_park", x, y, z(x, y), r.uniform(0, 360), 1.0))
    # an info board at the plaza, facing the monument
    if ok(-4211.5, -11.5, ("grass", "pavement", "path_paved", "yard")):
        out.append(("furniture/info_board", -4211.5, -11.5, z(-4211.5, -11.5), 250, 1.0))
    # bollards along the factory parking front
    for x in (-4311, -4308, -4305, -4302):
        if ok(x, -14.6, ("parking", "yard", "bare")):
            out.append(("furniture/bollard", x, -14.6, z(x, -14.6), 0, 1.0))
    # shrubs in the flowerbeds and along the park edges
    for name, x, y, s in [("trees/shrub", -4242.5, -26.5, 1.0), ("trees/shrub_b", -4243.4, -27.2, .9),
                          ("trees/shrub", -4241.5, -16.5, 1.0), ("trees/shrub_b", -4240.6, -17.1, .8),
                          ("trees/shrub", -4257.5, -68.5, 1.0), ("trees/shrub_b", -4258.4, -69.2, .9),
                          ("trees/shrub", -4260.5, -74.5, .9), ("trees/shrub_b", -4230, -24, .9),
                          ("trees/shrub_b", -4231.5, -55, .9), ("trees/shrub_b", -4225, -95, .9),
                          ("trees/shrub", -4247, -100, .9), ("trees/thuja", -4206, -95, .8)]:
        if ok(x, y, ("grass", "yard", "bare")):
            out.append((name, x, y, z(x, y), r.uniform(0, 360), s))
    return out
