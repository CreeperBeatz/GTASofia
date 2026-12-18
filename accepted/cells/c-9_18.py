"""c-9_18: the industrial fringe along Sukhodolska - a strip market, a brick
workshop, a warehouse, a big industrial hall, and three village houses behind it.
Cell details: worn dirt paths between the houses and to the doors, gravel
aprons on the two working buildings, a clothesline or two, and the one mapped
utility pole (nobody else renders D.points 'pole')."""
import math
import shapely
from shapely.geometry import LineString, box as SBox
from ks import ground, rng

_DZ = .06          # yard/grass surfaces stand here

# ------------------------------------------------------------------ helpers (cell files stand alone)
def _path(m, pts, w=1.5, mat="soil", dz=.09, step=2, color=None):
    m.drape(mat, LineString(pts).buffer(w / 2, join_style=1, cap_style=1), dz, step, color)

def _apron(m, x0, y0, x1, y1, dz=.11):
    """Gravel working apron, a couple of cm above the terrain apron under it."""
    m.drape("gravel", SBox(x0, y0, x1, y1), dz, 2)

def _fence(m, pts, h=1.3, color="#8a7358", rail="wood", post="wood"):
    pts = [tuple(map(float, p)) for p in pts]
    sp = []
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, round(L / 2.3))
        sp += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    sp.append(tuple(pts[-1]))
    for k, (x, y) in enumerate(sp):
        z = ground(x, y) + _DZ
        hh = h + (.28 if k in (0, len(sp) - 1) else 0)
        m.box(post, (x, y, z + hh / 2), (.09, .09, hh), color=color)
    for lv in (.42 * h, .80 * h):
        m.tube(rail, [(x, y, ground(x, y) + _DZ + lv) for x, y in sp], .03, 4, color)

def _clothesline(m, a, b, h=1.75, sag=.10):
    za = ground(*a) + _DZ + h; zb = ground(*b) + _DZ + h
    for p in (a, b):
        m.box("wood", (p[0], p[1], ground(*p) + _DZ + h / 2), (.07, .07, h), color="#7d6146")
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    m.tube("pvc", [(a[0], a[1], za), (mid[0], mid[1], (za + zb) / 2 - sag), (b[0], b[1], zb)], .012, 4)

def _utility_pole(m, x, y):
    """The one mapped pole: concrete-ish wooden pole, crossarm, transformer can."""
    z = ground(x, y)
    m.tube("wood", [(x, y, z - .3), (x, y, z + 8.8)], .13, 6, "#6f5b45")
    m.box("concrete", (x, y, z + 8.0), (1.7, .13, .13), color="#a9a49a")
    m.box("metal_dark", (x + .62, y, z + 7.42), (.44, .36, .62), color="#5d6165")
    m.box("metal_dark", (x - .62, y, z + 8.14), (.22, .16, .2), color="#5d6165")

# ------------------------------------------------------------------ layout
PATHS = [
    # house cluster: from the lane end past w542660298 towards w542660310 (gate gap at x -3588)
    ([(-3575.5, 2015.0), (-3577.0, 2022.0), (-3581.0, 2026.5), (-3588.0, 2028.6)], 1.5),
    # w542660308 doorstep from the east
    ([(-3569.0, 2036.5), (-3573.0, 2039.2)], 1.4),
    # industrial hall w167324018 -> down towards the houses
    ([(-3585.8, 2057.0), (-3589.5, 2052.0), (-3590.5, 2046.5)], 1.6),
    # brick workshop m1657922051: door -> south
    ([(-3421.0, 2041.5), (-3421.5, 2035.0), (-3424.0, 2030.0)], 1.5),
]

APRONS = [(-3595.6, 1998.4, -3581.4, 2011.2),     # warehouse w542660303
          (-3586.2, 2054.6, -3565.4, 2060.4)]     # industrial hall w167324018

FENCES = [
    # w542660298 yard: west + north, gate gap at x -3588 where the path comes in
    ([(-3592.2, 2011.5), (-3592.2, 2026.8)], 1.3, "#8f7859", "wood", "wood"),
    ([(-3592.2, 2026.8), (-3589.2, 2026.8)], 1.3, "#8f7859", "wood", "wood"),
    ([(-3586.8, 2026.8), (-3577.6, 2026.8)], 1.3, "#8f7859", "wood", "wood"),
]

LINES = [((-3583.5, 2029.6), (-3579.5, 2030.3)),
         ((-3570.5, 2044.0), (-3566.5, 2044.6))]

BEDS = [(-3584.5, 2010.4, -3581.5, 2011.6),      # flower beds by the house doors
        (-3580.0, 2034.2, -3577.0, 2035.4)]

def build(cell, m, lod):
    r = rng(cell, "fringe")
    for pts, w in PATHS:
        _path(m, pts, w=w, color=None if lod else r.choice([None, None, "#d8cdb8"]))
    if lod == 0:
        for x0, y0, x1, y1 in APRONS:
            _apron(m, x0, y0, x1, y1)
        for pts, h, col, rail, post in FENCES:
            _fence(m, pts, h, col, rail, post)
        for a, b in LINES:
            _clothesline(m, a, b, h=1.6 + .3 * r.random())
        for x0, y0, x1, y1 in BEDS:
            m.drape("soil", SBox(x0, y0, x1, y1), .12, 2, "#8a6c4e")
        _utility_pole(m, -3520.7, 2049.6)
    else:
        _utility_pole(m, -3520.7, 2049.6)

def place(cell):
    g = lambda x, y: ground(x, y) + _DZ
    # strip market w423231906: cars parked along the front (between kerb and the skewed south wall)
    yield "vehicles/punto", -3436.5, 1982.8, ground(-3436.5, 1982.8), 0.0, 1.0
    yield "vehicles/hatch", -3431.2, 1982.4, ground(-3431.2, 1982.4), 0.0, 1.0
    yield "vehicles/wagon", -3425.6, 1982.8, ground(-3425.6, 1982.8), 0.0, 1.0
    yield "furniture/bin_steel", -3415.4, 1989.8, g(-3415.4, 1989.8), 0.0, 1.0
    yield "furniture/container", -3414.2, 1994.5, g(-3414.2, 1994.5), 90.0, 1.0
    yield "furniture/container", -3414.2, 2001.5, g(-3414.2, 2001.5), 90.0, 1.0
    # brick workshop
    yield "vehicles/compact", -3418.5, 2038.6, ground(-3418.5, 2038.6), 0.0, 1.0
    yield "furniture/bin_steel", -3412.5, 2040.5, g(-3412.5, 2040.5), 0.0, 1.0
    # warehouse w542660303
    yield "vehicles/vaz", -3596.6, 2005.2, ground(-3596.6, 2005.2), 0.0, 1.0
    yield "furniture/trashbag", -3593.5, 2012.2, g(-3593.5, 2012.2), 0.0, 1.0
    # industrial hall w167324018: van at the apron, green container, bags
    yield "vehicles/ducato", -3577.0, 2057.4, ground(-3577.0, 2057.4), 90.0, 1.0
    yield "furniture/container_green", -3569.8, 2056.6, g(-3569.8, 2056.6), 0.0, 1.0
    yield "furniture/trashbag", -3586.5, 2059.5, g(-3586.5, 2059.5), 0.0, 1.0
    # street lamps: one west of the market front, one by the brick workshop
    yield "lights/lamp_conc", -3444.5, 1998.0, g(-3444.5, 1998.0), 90.0, 1.0
    yield "lights/lamp_conc", -3407.6, 2044.6, g(-3407.6, 2044.6), 270.0, 1.0
    # shrubs around the house cluster and the market
    for x, y in ((-3585.5, 2030.6), (-3576.5, 2033.5), (-3590.0, 2044.0), (-3574.0, 2046.5),
                 (-3576.5, 2013.0), (-3445.5, 1983.0), (-3423.5, 2033.5)):
        yield "trees/shrub", x, y, g(x, y), 0.0, 1.0