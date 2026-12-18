"""c-3_25: west end of bul. Д-р Дертлиев - bus stops and a parking court on the north side,
the fuel canopy and the brick shop-house at the crossroads, the grass strip and the forest
track south, and the power pylon standing in the wood at -2315, 3481.

All details are placed from the real surfaces; nothing stands in a lane, a building or the water.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box, kit

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06, "wood": .06,
       "yard": .06, "bare": .06, "parking": .0, "industrial": .06}
_GROUT = "#6d7073"          # galvanised lattice steel, a bit rusty in places


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "parking", "industrial"))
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


def _pole(m, x, y, h, mat, t=.08, color=None):
    m.box(mat, (x, y, ground(x, y) + h / 2), (t, t, h), color=color)


def _pylon(m, x, y, h=26.0, r=None):
    """a simple lattice power pylon: tapered 4-leg body, two cross-arms, no branding"""
    z = ground(x, y)
    rot = math.radians(28.0)
    ca, sa = math.cos(rot), math.sin(rot)
    lv = [0.0, .22, .45, .68, .86, 1.0]
    wb, wt = 3.6, 1.15
    def corner(i, t):
        w = wb + (wt - wb) * t
        sx, sy = ((1, 1), (1, -1), (-1, -1), (-1, 1))[i]
        u, v = sx * w / 2, sy * w / 2
        return (x + u * ca - v * sa, y + u * sa + v * ca, z + h * t)
    for b in range(len(lv) - 1):                                   # legs, band by band
        for i in range(4):
            m.tube("metal_dark", [corner(i, lv[b]), corner(i, lv[b + 1])], .07, 4, _GROUT)
    for t in lv[1:]:                                               # horizontal rings
        for i in range(4):
            m.tube("metal_dark", [corner(i, t), corner((i + 1) % 4, t)], .045, 4, _GROUT)
    for b in range(len(lv) - 1):                                   # one diagonal per face
        for i in range(4):
            a, c = (i, b), ((i + 1) % 4, b + 1)
            m.tube("metal_dark", [corner(*a), corner(*c)], .04, 4, _GROUT)
    for t, span in ((.68, 3.4), (.86, 2.7)):                       # cross-arms + insulator drops
        for s in (-1, 1):
            tip = (x + (-sa) * s * span, y + ca * s * span, z + h * t)
            root = (x, y, z + h * t)
            m.tube("metal_dark", [root, tip], .06, 4, _GROUT)
            m.tube("metal_dark", [(tip[0], tip[1], tip[2] - 1.1), tip], .03, 4, _GROUT)
    m.tube("metal_dark", [(x, y, z + h * .86), (x, y, z + h * 1.06)], .05, 4, _GROUT)


def _draped_path(m, free, pts, w=1.1, mat="gravel", dz=.085):
    """a worn footpath: drape the line's buffer over free ground only"""
    g = LineString(pts).buffer(w)
    g2 = g.intersection(free)
    if not g2.is_empty and g2.area > 6:
        m.drape(mat, g2, dz, 2.0)


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    box = cell_box(cell)
    r = rng(cell, "site")

    # ---- the pylon in the wood (mapped point, drawn by nothing else)
    _pylon(m, -2315.3, 3481.2, 26.0, r)

    # ---- worn paths: bus stop across the grass strip to the west, parking court to the sheds
    _draped_path(m, free, [(-2331.5, 3566.5), (-2352, 3571), (-2372, 3579), (-2392, 3588)])
    _draped_path(m, free, [(-2322, 3574), (-2296, 3580), (-2268, 3585), (-2246, 3588)], w=.9)
    # ---- short apron from the canopy to the service road so the pumps are not in the grass
    _draped_path(m, free, [(-2301, 3540), (-2296, 3548), (-2290, 3556)], w=1.6, dz=.08)


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    # benches at the two bus stops (shelter and bin come from the mapped points)
    for x, y, rot in [(-2306.8, 3556.2, 100), (-2327.5, 3565.6, 100)]:
        if ok(x, y, ("pavement", "path_paved", "grass", "yard")):
            out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
    # bins and a trashbag by the mapped waste disposal
    for x, y in [(-2243.0, 3574.0), (-2245.6, 3575.4)]:
        if ok(x, y):
            out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
    if ok(-2244.6, 3573.6, ("yard", "grass", "bare", "industrial")):
        out.append(("furniture/trashbag", -2244.6, 3573.6, z(-2244.6, 3573.6), 30, 1.0))
    # a bin by the kiosk at the crossroads
    if ok(-2276.5, 3520.6):
        out.append(("furniture/bin_steel", -2276.5, 3520.6, z(-2276.5, 3520.6), 0, 1.0))
    return out
