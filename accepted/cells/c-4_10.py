"""c-4_10 (Кукуряк end / Бъдещ парк „Кукуряк“, Ovcha kupel north):
the wooded city edge. A worn slab path from the block door to the pavement, benches and
a bin where the footpaths meet the tree groups, nothing else - the park is not built yet."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

WALK = ("yard", "grass", "bare", "path_unpaved", "wood")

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
    # the block door: slab path from the wall facing Кукуряк down to the pavement
    b = D.by_id.get("w868637303")
    if b:
        cands = [e for e in b.edges if e.get("road") == "Кукуряк" and e["len"] > 6]
        if cands:
            e = max(cands, key=lambda e: e["len"])
            p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            n = e["normal"]
            t = rng("w868637303", "t").uniform(.4, .6)
            _track(m, preps, inner, p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t,
                   n[0], n[1], 1.5, 12., .08, "#c9c4ba", "paving_slab")

def place(cell):
    preps, inner, hs = _ctx(cell)
    def ok(x, y, margin=.4, want=("pavement", "path_paved", "grass", "yard", "path_unpaved", "wood")):
        if not inner.contains(Point(x, y)): return False
        if _surf(preps, x, y) not in want: return False
        if R.in_lane(x, y, margin): return False
        return not any(g.distance(Point(x, y)) < 1.0 for g in hs)
    # bench + bin by the block door, on the pavement
    b = D.by_id.get("w868637303")
    if b:
        cands = [e for e in b.edges if e.get("road") == "Кукуряк" and e["len"] > 6]
        if cands:
            e = max(cands, key=lambda e: e["len"])
            p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            n = e["normal"]
            for off in (2.2, 3.0, 4.0, 5.0):
                x, y = (p[0] + q[0]) / 2 + n[0] * off, (p[1] + q[1]) / 2 + n[1] * off
                if ok(x, y, .35, ("pavement", "path_paved", "grass")):
                    r = rng("w868637303", "bench")
                    yield "furniture/bench_iron", x, y, ground(x, y) + .13, math.degrees(math.atan2(n[1], n[0])) + r.uniform(-8, 8), 1.
                    yield "furniture/bin_steel", x + 1.6, y + 1.2, ground(x + 1.6, y + 1.2) + .13, r.uniform(0, 360), 1.
                    break
    # benches where the footpaths cross the tree groups (the "park" people already use)
    for x, y, ang in ((-2545., 507., 65.), (-2510., 531., 20.), (-2566., 512., 100.), (-2465., 536., 150.)):
        if ok(x, y, .6):
            r = rng(x, y, "parkbench")
            yield "furniture/bench", x, y, ground(x, y) + .06, ang + r.uniform(-10, 10), r.uniform(.92, 1.05)
            if rng(x, y, "bin").random() < .6:
                yield "furniture/bin_steel", x + 1.7, y + .6, ground(x + 1.7, y + .6) + .06, r.uniform(0, 360), 1.