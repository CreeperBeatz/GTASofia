"""c-3_10 (Акад. Никола Бобчев / Полк. Аврам Таджер, Ovcha kupel north):
the city edge - gravel tracks from the two old house doors to the lane, a worn footpath
from the car park gate to the pavement, a bench and a bin where the footpath meets the
tree group south of the road."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

HOUSE_PATHS = ["w312687550", "w312687529"]
WALK = ("yard", "grass", "bare", "parking", "path_unpaved")

_C = {}
def _ctx(cell):
    c = _C.get(cell)
    if c is None:
        sf = surfaces(cell)
        preps = [(k, v) for k, v in sf.items() if v is not None and not v.is_empty]
        for _, g in preps: shapely.prepare(g)
        inner = shapely.box(*D.cells[cell]["bounds"]).buffer(-2.5)
        hs = [b.poly() for b in D.buildings if shapely.box(*D.cells[cell]["bounds"]).buffer(30).intersects(b.poly())]
        for g in hs: shapely.prepare(g)
        c = _C[cell] = (preps, inner, hs)
    return c

def _surf(preps, x, y):
    p = Point(x, y)
    for k, g in preps:
        if g.contains(p): return k
    return None

def _track(m, preps, inner, x0, y0, nx, ny, width, maxl, dz, tint, mat="soil"):
    """Worn track starting at (x0, y0) walking along (nx, ny), stopped by what it meets."""
    pts, d = [(x0, y0)], 0.
    while d < maxl:
        x, y = x0 + nx * (d + .7), y0 + ny * (d + .7)
        if not inner.contains(Point(x, y)): break
        if _surf(preps, x, y) not in WALK: break
        pts.append((x, y)); d += .7
    if len(pts) < 3: return
    line = LineString(pts)
    m.drape("gravel", line.buffer(width / 2 + .35, cap_style=1), dz - .025, 3., "#d8d2c6")
    m.drape(mat, line.buffer(width / 2, cap_style=1), dz, 2., tint)

def build(cell, m, lod):
    if lod: return
    preps, inner, hs = _ctx(cell)
    # house doors: track from the wall towards the nearest named street
    for bid in HOUSE_PATHS:
        b = D.by_id.get(bid)
        if not b: continue
        cands = [e for e in b.edges if e.get("road") and e["len"] > 3]
        if not cands: continue
        e = max(cands, key=lambda e: e["len"])
        p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        n = e["normal"]
        t = rng(bid, "h").uniform(.35, .65)
        _track(m, preps, inner, p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t,
               n[0], n[1], 1.1, 10., .06, "#cfc0a4")
    # footpath from the car-park gate (-2214, 577) down to the pavement by Tadzhier
    _track(m, preps, inner, -2214.3, 576.5, -.55, -.84, 1.6, 16., .07, "#d3cec2", "gravel")

def place(cell):
    preps, inner, hs = _ctx(cell)
    def ok(x, y, margin=.4, want=("pavement", "path_paved", "grass", "yard", "path_unpaved")):
        if not inner.contains(Point(x, y)): return False
        if _surf(preps, x, y) not in want: return False
        if R.in_lane(x, y, margin): return False
        return not any(g.distance(Point(x, y)) < 1.0 for g in hs)
    # bench + bin by the car-park gate, on the pavement side of Tadzhier
    r = rng("c-3_10", "gate")
    for off in (3.2, 4.5, 6.0):
        x, y = -2214.3 + .6 * off, 577.4 - .8 * off
        if ok(x, y, .35):
            yield "furniture/bench_iron", x, y, ground(x, y) + .13, math.degrees(math.atan2(-.8, .6)) + r.uniform(-8, 8), 1.
            yield "furniture/bin_steel", x + 1.4, y - 1.0, ground(x + 1.4, y - 1.0) + .13, r.uniform(0, 360), 1.
            break
    # a bench where the footway meets the tree group south of the road
    for x, y, ang in ((-2247.5, 437.5, 12.), (-2252., 434., 30.)):
        if ok(x, y, .5):
            yield "furniture/bench", x, y, ground(x, y) + .06, ang + rng(x, y, "ba").uniform(-6, 6), 1.
            yield "furniture/bin_steel", x + 1.8, y + .8, ground(x + 1.8, y + .8) + .06, rng(x, y, "bb").uniform(0, 360), 1.
            break