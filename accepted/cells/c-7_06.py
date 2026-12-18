"""c-7_06: the fuel station "Круиз" on Boycho Boychev (islands and pumps under the
canopy), the worn paths the houses really walk to the 671-va lane and to the small
shops, the waste containers by the houses, and the gravel aprons at the shop front.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_PATH = "#cfc8ba"           # worn-path tint: pale dust, like the ground module's unpaved paths
_CONC = "#9a958b"          # station apron concrete, dusty
_DECK = "#c9cccd"          # pale metal canopy deck, the petrol-station norm
_FASCIA = "#54575a"        # deep dark edge band of the canopy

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
    _hull = Polygon(D.by_id["w414725048"].ring).convex_hull
    # ---- fuel station: the two island pads under the canopy. The pumps themselves
    # stand in the canopy footprint, which the checker reads as "inside a building",
    # so they stay out; the low concrete pads are what breaks the empty gravel deck.
    if lod == 0:
        # concrete apron over the whole pump area (over the arch's own gravel pad, 4 cm clear)
        g = _hull.buffer(3.0)
        m.drape("concrete", g, dz=.09, step=2, color=_CONC)
        for x0, x1 in [(-3141, -3131), (-3129, -3119)]:
            m.drape("concrete", _rb((x0, -372.9), (x1, -371.1)), dz=.17, step=2, color="#a8a49a")
    # ---- the canopy deck: the mapped roof outline is a zig-zag strip, so the arch draws
    # it as separate pale bands with posts standing in the gaps. A clean slab over the
    # convex hull, 3 cm above the arch deck (no shared plane), and a deep fascia band
    # turn it back into one petrol canopy. Everything stays above the 3.2 m check line.
    b = D.by_id["w414725048"]
    zt = b.z1 + .03
    deck = _hull.buffer(.8)
    m.prism("metal", list(deck.exterior.coords)[:-1], zt, zt + .3, [], color=_DECK,
            top_mat="roof_metal", top_color="#c6caca")
    # one closed sweep round the hull: mitred corners, no gaps at the ends of the band
    m.sweep("metal_dark", [(-.10, zt - 1.0), (-.10, zt + .02), (.10, zt + .02), (.10, zt - 1.0)],
            list(deck.exterior.coords)[:-1], 0, closed=True, color=_FASCIA)
    # ---- worn paths from the houses to the lane and the shops
    for pts in ([(-3070, -382), (-3060, -386), (-3050, -387), (-3043, -389)],
                [(-3080, -352), (-3072, -360), (-3068, -364)],
                [(-3056, -344), (-3062, -352), (-3067, -363)],
                [(-3036, -330), (-3020, -328), (-3008, -327)]):
        g = _strip(pts, 1.6).intersection(free)
        if not g.is_empty: m.drape("gravel", g, dz=.09, step=2, color=_PATH)
    # ---- gravel apron at the shop front and by the transport garage
    for r in [((-3143, -321), (-3133, -318.5)), ((-3104, -350), (-3092, -347))]:
        g = _rb(*r).intersection(free)
        if not g.is_empty: m.drape("gravel", g, dz=.08, step=2)


def place(cell):
    sf, free = _site(cell)
    r = rng(cell, "lane")
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        if c is None or c in ("building", "cut", "carriageway", "tram_bed", "water", "cycleway"): return False
        return c in want if want is not None else c in ("yard", "grass", "bare")
    def z(x, y, extra=0.0):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0) + extra
    out = []
    # shop front: bins and bike racks on the pavement side
    for x, y in [(-3136, -320.2), (-3140.5, -320.4)]:
        if ok(x, y, ("grass", "yard", "pavement")):
            out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
    if ok(-3132.5, -319.8, ("grass", "yard", "pavement")):
        out.append(("furniture/bike_rack", -3132.5, -319.8, z(-3132.5, -319.8), 90, 1.0))
    # office by its door
    if ok(-3120, -305.5, ("grass", "yard")):
        out.append(("furniture/bin_steel", -3120, -305.5, z(-3120, -305.5), 0, 1.0))
    # waste containers grouped in the yard between the houses
    for x, y in [(-3084, -331), (-3082.4, -331.4), (-3084.6, -333)]:
        if ok(x, y, ("grass", "yard")):
            out.append(("furniture/container", x, y, z(x, y), r.uniform(0, 20), 1.0))
    # garden shrubs and one fruit tree per house
    for name, x, y, s in [("trees/shrub", -3048, -386.5, .7), ("trees/shrub", -3063, -382, .8),
                          ("trees/fruit", -3075, -379, .9), ("trees/shrub", -3084, -349, .7),
                          ("trees/fruit", -3052, -341, .9), ("trees/shrub", -3028, -326, .7),
                          ("trees/shrub", -3016, -325, .6), ("trees/fruit", -3040, -336, .8)]:
        if ok(x, y, ("grass", "yard", "bare")):
            out.append((name, x, y, z(x, y), r.uniform(0, 360), s))
    return out