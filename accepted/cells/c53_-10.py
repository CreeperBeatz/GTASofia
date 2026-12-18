"""c53_-10 - the office campus west of the boulevard (Ellipse Centre, the Capital Fort
site, car wash, one house): a paved entrance plaza and a footpath from the parking
entrance to the tower front, bus shelters at the two mapped stops (they get nothing
from the furniture module because the stops are mapped as kind "stop"), bollards
closing the parking entrance, benches on the plaza, bins by the stops, containers
at the back of the car wash and by the house."""
import math
import shapely
from shapely.geometry import Point
from shapely.ops import nearest_points
from ks import Mesh, ground, rng, surfaces, D, cell_box
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
HARD = ("pavement", "path_paved", "building", "carriageway", "steps", "tram_bed", "water")
PE = (8884.78, -3496.01)          # the mapped parking entrance
STOPS = [(8968.72, -3568.81), (8976.74, -3560.49)]


def _site(cell):
    sf = surfaces(cell)

    def cls(x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
        return None
    return sf, cls


_HS = {}
def _hs(cell):
    """Every building footprint near this cell (neighbours included), the way the
    checker sees them - geometry may not stand inside one of those."""
    if cell not in _HS:
        x0, y0, x1, y1 = cell_box(cell).bounds
        near = shapely.box(x0 - 30, y0 - 30, x1 + 30, y1 + 30)
        _HS[cell] = shapely.union_all(
            [b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
            or [shapely.Point(1e9, 1e9)])
    return _HS[cell]


def _free(hs, x, y, gap=.4):
    return shapely.distance(hs, Point(x, y)) > gap


def _stop_spot(sf, x, y):
    """Where a shelter can stand for a stop mapped at (x, y): on a pavement within
    13 m, pulled inside it and out of the traffic lanes. Returns (x, y, rot) or None."""
    bd, best, bp = 1e18, None, None
    for k in ("pavement", "path_paved"):
        g = sf.get(k)
        if g is None: continue
        for part in getattr(g, "geoms", [g]):
            if part.geom_type != "Polygon": continue
            q = nearest_points(Point(x, y), part)[1]
            d = (q.x - x) ** 2 + (q.y - y) ** 2
            if d < bd: bd, best, bp = d, q, part
    if best is None or bd > 169: return None
    tx, ty = bp.representative_point().coords[0]
    dx, dy = tx - best.x, ty - best.y
    n = math.hypot(dx, dy) or 1.0
    for off in (1.0, 0.6, 0.3):
        xx, yy = best.x + dx / n * off, best.y + dy / n * off
        if not bp.covers(Point(xx, yy)): continue
        if R.in_lane(xx, yy, .25): return None
        return xx, yy, math.degrees(math.atan2(y - yy, x - xx))   # open side +x to the road
    return None


def build(cell, m, lod):
    if lod: return                                    # only the near view gets the small stuff
    sf, cls = _site(cell)
    hard = shapely.union_all([sf[k] for k in HARD if sf.get(k) is not None and not sf[k].is_empty]) \
        if any(sf.get(k) is not None and not sf[k].is_empty for k in HARD) else None

    # ---- paved plaza and footpath from the parking entrance towards the tower front ----
    for pts, w in (((PE, (8890, -3490), (8898, -3489)), 3.2),
                   ((PE, (8878, -3498), (8870, -3500)), 2.0)):
        g = shapely.LineString(pts).buffer(w, cap_style=2, join_style=1)
        if hard is not None: g = g.difference(hard)
        if not g.is_empty and g.area > 4:
            m.drape("paving_slab", g, .13, 2.0)


def place(cell):
    sf, cls = _site(cell)
    hs = _hs(cell)
    out = []

    def add(name, x, y, rot=0.0):
        c = cls(x, y)
        if c in _BLOCK or not _free(hs, x, y, .3): return
        if R.in_lane(x, y, .35):
            q = R.push_out(x, y, .7)
            if q is None: return
            x, y = q
        z = ground(x, y) + _DZ.get(cls(x, y), .02)
        out.append((name, round(x, 2), round(y, 2), round(z, 2), round(rot, 1), 1.0))

    r = rng(cell, "place")
    # bus shelters at the two mapped stops; a sign pole where no pavement reaches
    for x, y in STOPS:
        sp = _stop_spot(sf, x, y)
        if sp:
            add("furniture/shelter", sp[0], sp[1], sp[2])
            add("furniture/bin_steel", sp[0] + 1.2, sp[1] + .4, r.uniform(0, 360))
        else:
            q = R.push_out(x, y, .8)
            if q: add("furniture/bus_sign", q[0], q[1],
                      math.degrees(math.atan2(y - q[1], x - q[0])))
    # bollards flanking the footpath at the parking entrance
    for x, y in ((8883.2, -3494.9), (8886.4, -3494.9)):
        add("furniture/bollard", x, y, 0)
    # benches on the plaza, looking at the tower
    for x, y, rot in ((8891.0, -3490.5, -90), (8885.5, -3493.0, -75)):
        add("furniture/bench_flat", x, y, rot + r.uniform(-6, 6))
    # waste containers at the back of the car wash and by the house
    for x, y, rot in ((8852.0, -3560.0, 0), (8927.0, -3592.0, 90)):
        add("furniture/container", x, y, rot + r.uniform(-4, 4))
    return out