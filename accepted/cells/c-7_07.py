"""c-7_07: the school yard of НСУ „София“ (two 4-floor wings and the gym), the back
lanes of the three old houses at the north-west, and the service court of the office.

Worn earth paths are laid only on yard / grass / bare ground (never on roads or in
buildings); benches, bins and the little playground stand where a person would put
them: along the path between the wings, under the trees at the gym.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box

_PATH = "#cfc8ba"           # worn-path tint: pale dust, like the ground module's unpaved paths

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway", "pavement", "path_paved", "parking")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "parking": 0.0}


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
    # ---- the school yard: worn paths between the two wings, the gym and the north road
    paths = [
        [(-3054, -16), (-3055, -34), (-3057, -46)],          # from the road into the court between the wings
        [(-3057, -46), (-3080, -49), (-3101, -51)],          # west to the gym
        [(-3055, -34), (-3042, -33), (-3040, -44)],          # east along the wing-2 facade
        [(-3057, -46), (-3062, -60), (-3070, -70)],          # south, to the play area and the sports grass
    ]
    for pts in paths:
        g = _strip(pts, 2.2).intersection(free)
        if not g.is_empty:
            m.drape("gravel", g, dz=.09, step=2, color=_PATH)
    # a concrete apron in front of the wing entrances (where the porch is)
    for r in ([(-3089, -24), (-3072, -22.6), (-3072, -26), (-3089, -27.4)],
              [(-3036, -19.5), (-3020, -18.2), (-3020, -21.6), (-3036, -22.9)]):
        g = _rb(r[0], r[2]).intersection(free)
        if not g.is_empty: m.drape("paving_slab", g, dz=.15, step=2)
    # ---- the three houses at the north-west: worn paths to the service lane
    for pts in ([(-3146, -167), (-3152, -164.5)],
                [(-3141, -167), (-3149, -162), (-3152.5, -161)],
                [(-3139, -182), (-3148, -176), (-3156, -175)]):
        g = _strip(pts, 1.5).intersection(free)
        if not g.is_empty: m.drape("gravel", g, dz=.09, step=2, color=_PATH)
    # ---- service court of the office: a gravel apron by the service door
    g = _rb((-3066, -108), (-3059, -104)).intersection(free)
    if not g.is_empty: m.drape("gravel", g, dz=.08, step=2)


def place(cell):
    sf, free = _site(cell)
    r = rng(cell, "yard")
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        if c is None or c in ("building", "cut", "carriageway", "tram_bed", "water", "cycleway"): return False
        return c in want if want is not None else c in ("yard", "grass", "bare")
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    # benches and bins along the court path, facing the wings
    for x, y, rot in [(-3070, -45.5, 90), (-3085, -47.5, 90), (-3052, -30, 180), (-3046, -40, 0)]:
        if ok(x, y, ("grass", "yard")):
            out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
    for x, y in [(-3056, -20), (-3058, -44), (-3100, -50), (-3041, -30)]:
        if ok(x, y, ("grass", "yard")):
            out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
    for x, y, rot in [(-3047, -21, 0), (-3049, -23, 0), (-3090, -25.5, 180)]:
        if ok(x, y, ("grass", "yard")):
            out.append(("furniture/bike_rack", x, y, z(x, y), rot, 1.0))
    # the little playground south of the gym, on the grass
    for name, x, y, rot in [("furniture/swing", -3112, -80, 90), ("furniture/slide", -3107, -82, 0),
                            ("furniture/climbing_frame", -3110, -86, 90), ("furniture/seesaw", -3105, -78, 90)]:
        if ok(x, y, ("grass", "yard")):
            out.append((name, x, y, z(x, y), rot, 1.0))
    # young trees planted in the court and at the gym
    for name, x, y, s in [("trees/lime", -3062, -34, .8), ("trees/maple", -3075, -60, .8),
                          ("trees/lime", -3096, -36, .8), ("trees/maple", -3045, -55, .7)]:
        if ok(x, y, ("grass", "yard")):
            out.append((name, x, y, z(x, y), r.uniform(0, 360), s))
    # house gardens: a shrub or two behind the worn paths
    for name, x, y, s in [("trees/shrub", -3145, -166, .8), ("trees/shrub", -3136, -165, .7),
                          ("trees/fruit", -3141, -180, .9), ("trees/shrub", -3150, -170, .6)]:
        if ok(x, y, ("grass", "yard", "bare")):
            out.append((name, x, y, z(x, y), r.uniform(0, 360), s))
    return out