"""c57_09 - open ground north of the workshop street: an old two-storey house and a small
kiosk hut at the end of a footpath that runs down the steps to the south. What the generic
modules leave empty: the worn dirt path from the top of the steps to the two doors (with a
branch to the hut), gravel door-yards in front of both, a bench and a bin where the path
leaves the steps, one lamp at the path head, and a work van and a small car parked by the
house and the hut.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# drape heights: above the terrain patches (.06), the grass surface (.06) and the concrete
# apron (.08), >= 2 cm between layers, below the 0.2 m lane threshold. Cool soil tint =
# dusty grey earth.
GZ, SZ = .13, .10
SOIL_T, GRAVEL_T = "#a4bcd2", "#d6d4ce"
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
       "wood": .06, "flowerbed": .06, "industrial": .05, "bare": .05, "parking": .05,
       "path_unpaved": .02}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_OPEN = ("yard", "industrial", "grass", "bare", "path_unpaved", "parking", "path_paved")
# worn dirt only on earthy surfaces: soil drapes must not stain the paved footways
_DIRT = ("yard", "industrial", "grass", "bare", "path_unpaved", "parking")


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def build(cell, m, lod):
    if lod > 0: return
    sf = surfaces(cell)
    allowed = shapely.union_all([sf[k] for k in _OPEN if k in sf]) if any(k in sf for k in _OPEN) else None
    if allowed is None: return
    dirt = shapely.union_all([sf[k] for k in _DIRT if k in sf]) if any(k in sf for k in _DIRT) else None

    def soil(g, step=2):
        g = g.intersection(dirt)
        if not g.is_empty and g.area > 1: m.drape("soil", g, SZ, step, SOIL_T)

    def gravel(g, step=2):
        g = g.intersection(allowed)
        if not g.is_empty and g.area > 2: m.drape("gravel", g, GZ, step, GRAVEL_T)

    def track(pts, w):
        return LineString(pts).buffer(w, cap_style=2, join_style=2)

    # ---- worn dirt path from the head of the steps to the house door, branch to the hut
    soil(track([(9633.0, 305.5), (9638.0, 309.0), (9645.0, 313.0), (9653.0, 317.0),
                (9659.0, 320.0), (9661.5, 322.0)], .85))
    soil(track([(9645.0, 313.0), (9648.0, 316.0), (9649.2, 319.5)], .7))
    # ---- gravel door-yards in front of the house and the hut
    gravel(Point(9661.0, 321.0).buffer(2.6, 16))
    gravel(Point(9649.0, 319.0).buffer(1.8, 14))
    # ---- scuff around the hut door and by the steps head
    soil(Point(9647.0, 317.5).buffer(1.4, 12))
    soil(Point(9633.5, 304.5).buffer(1.2, 12))


def place(cell):
    sf = surfaces(cell)
    bx = cell_box(cell)
    r = rng(cell, "props")
    out = []

    def ok(x, y):
        if not bx.buffer(-1.).contains(Point(x, y)): return False
        c = _cls(sf, x, y)
        if c in _BLOCK or c is None: return False
        if R.in_lane(x, y, .3): return False
        return True

    def put(name, x, y, rot, dz=None):
        c = _cls(sf, x, y)
        if c in _BLOCK or c is None:
            q = R.push_out(x, y, .55)
            if q is None or not ok(q[0], q[1]): return
            x, y = q; c = _cls(sf, x, y)
        if not ok(x, y): return
        out.append((name, x, y, float(ground(x, y)) + (dz if dz is not None else _DZ.get(c, 0.)), rot + r.uniform(-4, 4), 1.0))

    # ---- bench and bin where the path leaves the steps
    put("furniture/bench_iron", 9637.0, 307.5, 128)
    put("furniture/bin_steel", 9638.6, 308.6, 0)
    # ---- lamp at the path head by the steps
    put("lights/lamp_steel", 9631.0, 301.0, 205)
    # ---- a work van by the house, a small car by the hut
    put("vehicles/vaz", 9655.5, 316.5, 40)
    put("vehicles/punto", 9645.5, 315.5, 105)
    yield from out