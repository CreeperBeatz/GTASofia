"""c23_04 (old Bigla, south-west Lozenets): the garage colonies on the bare ground north of
Bigla street and south of it, the paved entry nook of the 4-floor wing, laundry lines between
the garages and the road, worn dirt paths where residents actually walk, benches under the
trees and cars nose-in at the garage doors.  All heights from ground(x, y); nothing in a
traffic lane, nothing inside a building, everything inside the cell box."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ helpers (self-contained)
_SFC = {}
_BOX = {}
_GROUNDY = ("yard", "grass", "bare", "path_unpaved")


def _classes(cell):
    if cell not in _SFC:
        sf = surfaces(cell)
        _SFC[cell] = {k: v for k, v in sf.items() if v is not None and not v.is_empty}
        _BOX[cell] = shapely.box(*D.cells[cell]["bounds"])
    return _SFC[cell], _BOX[cell]


def _free(cell, g):
    """Clip a designed area to what may be covered: open ground only, inside the cell box."""
    sf, box = _classes(cell)
    g = g.intersection(box)
    if g.is_empty:
        return None
    bad = shapely.union_all([v for k, v in sf.items() if k not in _GROUNDY])
    out = g.difference(bad)
    return out if not out.is_empty else None


def _ok(cell, x, y, pad=0.5):
    """A free standing spot: outside buildings, lanes, kerbs and mapped paths."""
    if R.in_lane(x, y, 0.25):
        return None
    sf, box = _classes(cell)
    if not box.contains(Point(x, y)):
        return None
    for k in ("building", "carriageway", "tram_bed", "steps", "parking", "pavement", "water", "path_paved"):
        v = sf.get(k)
        if v is not None and not v.is_empty and v.buffer(pad).contains(Point(x, y)):
            return None
    return ground(x, y) + 0.05


def _first_ok(cell, x, y, offs):
    for dx, dy in offs:
        xx, yy = x + dx, y + dy
        z = _ok(cell, xx, yy)
        if z is not None:
            return xx, yy, z
    return None


def _bld(cell, bid):
    for b in D.buildings:
        if b.id == bid:
            return shapely.Polygon(b.ring)
    return None


def _path(m, cell, pts, w, mat="soil", dz=0.025, step=2.0):
    """A worn path people actually take, laid a few cm over the ground."""
    g = _free(cell, LineString(pts).buffer(w / 2, cap_style=2, join_style=1))
    if g is not None:
        m.drape(mat, g, dz, step)


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "garages")
    # --- gravel courts around the garage colonies (2.6 m of working yard in front of the doors)
    court = None
    for bid, buf in (("m2293119337", 2.6), ("m2295819345", 2.6), ("m2297019350", 2.6),
                     ("m2300019349", 2.6), ("m2294219269", 2.6), ("w424922802", 2.6),
                     ("m2298919354", 2.0)):
        p = _bld(cell, bid)
        if p is None:
            continue
        court = p.buffer(buf, join_style=1) if court is None else court.union(p.buffer(buf, join_style=1))
    g = _free(cell, court)
    if g is not None:
        m.drape("gravel", g, 0.05, 3.0)
    # --- worn dirt paths: from Bigla street up to the garages, and between the rows south
    _path(m, cell, [(2928, -688.5), (2923, -687.5), (2921.6, -680), (2921.5, -671), (2922.6, -667.8), (2925.8, -666.8)], 1.6)
    _path(m, cell, [(2963, -688), (2963, -676), (2962.6, -666), (2962.3, -660.2)], 1.7)
    _path(m, cell, [(2954, -717), (2953.2, -723), (2951, -728.5), (2950.6, -730.2)], 1.6)
    _path(m, cell, [(2974.8, -775.8), (2969, -774), (2965, -773.6)], 1.5)
    # --- paved entry nook of the 4-floor wing (two staircases open onto it)
    nook = (shapely.Polygon([(2904.8, -753.9), (2933.6, -756.2), (2933.9, -753.0), (2905.0, -750.7)])
            .union(shapely.Polygon([(2930.7, -753.2), (2933.9, -753.0), (2934.3, -745.4), (2931.0, -745.2)])))
    g = _free(cell, nook)
    if g is not None:
        m.drape("paving", g, 0.06, 2.0)
    # --- laundry line in front of the small garage colony (two poles, one wire, two cloths)
    x0, y0, x1, y1 = 2928.3, -667.8, 2933.5, -667.6
    z0, z1 = ground(x0, y0), ground(x1, y1)
    for (x, y, z) in ((x0, y0, z0), (x1, y1, z1)):
        m.box("metal_dark", (x, y, z + 0.95), (0.06, 0.06, 1.9), 0.0)
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    L = math.hypot(x1 - x0, y1 - y0)
    zm = (z0 + z1) / 2
    m.box("metal_dark", ((x0 + x1) / 2, (y0 + y1) / 2, zm + 1.78), (L, 0.012, 0.012), ang)
    for t, w, h, col in ((0.28, 1.05, 0.85, "#a89f92"), (0.66, 0.8, 0.7, "#93a0a8")):
        cx = x0 + (x1 - x0) * t
        cy = y0 + (y1 - y0) * t
        m.box("fabric", (cx, cy, zm + 1.75 - h / 2 - 0.02), (w, 0.02, h), ang + r.uniform(-2.5, 2.5), color=col)


# ------------------------------------------------------------------ place
def place(cell):
    # --- benches under the trees: one by the north colony, one on the paved nook
    p = _first_ok(cell, 2938.6, -666.6, ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1)))
    if p:
        yield "furniture/bench_iron", p[0], p[1], p[2], 58.0, 1.0
    p = _first_ok(cell, 2926.5, -752.6, ((0, 0), (1, 0), (-1, 0), (0, -1)))
    if p:
        yield "furniture/bench", p[0], p[1], p[2], 180.0, 1.0
    # --- picnic table in the grass by the north colony
    p = _first_ok(cell, 2953.5, -649.5, ((0, 0), (1, 1), (-1, 1), (1, -1)))
    if p:
        yield "furniture/picnic_table", p[0], p[1], p[2], 30.0, 1.0
    # --- cars nose-in at the garage doors (north colony, south colony)
    for name, x, y in (("vehicles/hatch", 2966.5, -641.9), ("vehicles/punto", 2970.2, -641.8),
                       ("vehicles/logan", 2973.8, -642.2), ("vehicles/hatch", 2938.5, -735.2),
                       ("vehicles/wagon", 2943.5, -735.5)):
        p = _first_ok(cell, x, y, ((0, 0), (0, -1), (1, 0), (-1, 0)))
        if p:
            yield name, p[0], p[1], p[2], 90.0, 1.0