"""c-3_11 (Кукуряк / 660-та / Акад. Никола Бобчев, Ovcha kupel north):
worn slab paths from the panel-block doors to the pavements, gravel tracks to the
old house doors of 660-та, clothes lines in the house yards, benches and bins by
the block entrances, waste containers behind the slabs."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

# blocks whose door gets a worn slab path to the pavement: (building, street it faces)
PATHS = [("w431692646", "Кукуряк"), ("w431692646", "Акад. Никола Бобчев"),
         ("w437363090", "Акад. Никола Бобчев"), ("w174967846", "Кукуряк"),
         ("w431692657", "Кукуряк"), ("w174967937", "Кукуряк"),
         ("w1241298413", "660-та"), ("w1125375841", "Кукуряк"), ("w1125375840", "Кукуряк")]
# small houses whose yard door gets a short track
HOUSE_PATHS = ["w431692655", "w431692643", "w431692651", "w431692649", "w174967842", "w431692654"]
# benches: (building, streets it may face)
BENCHES = [("w431692646", ("Кукуряк",)), ("w437363090", ("Акад. Никола Бобчев",)),
           ("w174967937", ("Кукуряк",)), ("w1241298413", ("660-та",))]
# bins by these doors (building, street)
BINS = [("w431692646", "Кукуряк"), ("w437363090", "Акад. Никола Бобчев"), ("w174967846", "Кукуряк")]
# waste container groups behind the slabs: (building, side normal flipped = back side)
CONTAINERS = ["w431692646", "w431692657", "w431692660"]
WALK = ("yard", "grass", "bare", "parking", "path_unpaved")     # ground a worn path may cross
CLOTH = ["#b7c3cc", "#d7b6ad", "#93a08e", "#c9c2b2", "#7d8fa3", "#c8b87f", "#a8b0bc", "#c2a878"]
MAX_LINES = 6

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

def _edge_point(b, road, r):
    """A point on the longest wall of b that faces `road`, with its outward normal."""
    cands = [e for e in b.edges if e.get("road") == road and e["len"] > 4 and e["party"] < .5]
    if not cands: return None
    e = max(cands, key=lambda e: e["len"])
    p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
    n = e["normal"]
    t = r.uniform(.35, .65)
    return p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, n

def _track(m, preps, inner, b, road, r, mat, width, maxl, dz, tint):
    """Worn track from the wall of b towards the street, stopped where the drive begins."""
    ep = _edge_point(b, road, r)
    if not ep: return
    sx, sy, n = ep
    pts, d = [(sx, sy)], 0.
    while d < maxl:
        x, y = sx + n[0] * (d + .7), sy + n[1] * (d + .7)
        if not inner.contains(Point(x, y)): break
        s = _surf(preps, x, y)
        if s not in WALK: break
        pts.append((x, y)); d += .7
    if len(pts) < 3: return
    line = LineString(pts)
    m.drape("gravel", line.buffer(width / 2 + .4, cap_style=1), dz - .025, 3., "#d8d2c6")
    m.drape(mat, line.buffer(width / 2, cap_style=1), dz, 2., tint)

def _line(m, x, y, ang, ln, r):
    """Two posts, one sagging wire, a few cloths."""
    dx, dy = math.cos(ang), math.sin(ang)
    ax, ay = x - dx * ln / 2, y - dy * ln / 2
    bx, by = x + dx * ln / 2, y + dy * ln / 2
    za, zb = ground(ax, ay), ground(bx, by)
    for px, py, pz in ((ax, ay, za), (bx, by, zb)):
        m.tube("metal_dark", [(px, py, pz - .05), (px, py, pz + 2.15)], .035, 5, "#4a4d50")
    H, sag = 2.05, .16
    def wz(t): return za + (zb - za) * t + H - sag * 4 * t * (1 - t)
    m.tube("metal_dark", [(ax + (bx - ax) * t / 6, ay + (by - ay) * t / 6, wz(t / 6)) for t in range(7)], .012, 4, "#55585c")
    for _ in range(r.randrange(2, 4)):
        t = r.uniform(.2, .8)
        px, py, z = ax + (bx - ax) * t, ay + (by - ay) * t, wz(t) - .03
        w, h = r.uniform(.7, 1.1), r.uniform(.55, .85)
        col = r.choice(CLOTH)
        a = (px - dx * w / 2, py - dy * w / 2, z); bq = (px + dx * w / 2, py + dy * w / 2, z)
        c = (bq[0], bq[1], z - h); d2 = (a[0], a[1], z - h)
        m.quad("fabric", a, bq, c, d2, color=col)

def _clothes_lines(m, preps, inner, hs):
    made = 0
    houses = [b for b in D.buildings if b.cell == "c-3_11" and b.levels <= 2 and (b.year_est or 9999) <= 1990]
    houses.sort(key=lambda b: rng(b.id, "ord").random())
    for b in houses:
        if made >= MAX_LINES: break
        edges = [e for e in b.edges if e["len"] > 7 and e["party"] < .5]
        edges.sort(key=lambda e: rng(b.id, e["i"], "edge").random())
        for e in edges:
            p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            n, ang = e["normal"], math.atan2(q[1] - p[1], q[0] - p[0])
            ln = min(6.5, e["len"] - 1.5)
            dx, dy = math.cos(ang), math.sin(ang)
            for off in (5.5, 7., 8.5):
                cx, cy = (p[0] + q[0]) / 2 + n[0] * off, (p[1] + q[1]) / 2 + n[1] * off
                pts = [(cx - dx * ln / 2, cy - dy * ln / 2), (cx, cy), (cx + dx * ln / 2, cy + dy * ln / 2)]
                good = all(inner.contains(Point(x, y)) and _surf(preps, x, y) in ("yard", "grass", "bare")
                           and not R.in_lane(x, y, .5) and all(g.distance(Point(x, y)) >= 2.2 for g in hs)
                           for x, y in pts)
                if good:
                    _line(m, cx, cy, ang, ln, rng(b.id, "line"))
                    made += 1
                    break
            else:
                continue
            break                                    # one line per house

def build(cell, m, lod):
    if lod: return
    preps, inner, hs = _ctx(cell)
    for bid, road in PATHS:
        b = D.by_id.get(bid)
        if b: _track(m, preps, inner, b, road, rng(bid, road, "track"), "paving_slab", 1.5, 14., .08, "#c9c4ba")
    for bid in HOUSE_PATHS:
        b = D.by_id.get(bid)
        if not b: continue
        roads = tuple(e["road"] for e in b.edges if e.get("road"))
        _track(m, preps, inner, b, roads[0] if roads else None, rng(bid, "htrack"), "soil", 1.1, 6., .06, "#cfc0a4")
    _clothes_lines(m, preps, inner, hs)

def place(cell):
    preps, inner, hs = _ctx(cell)
    def clear(x, y, margin, paved=False):
        if not inner.contains(Point(x, y)): return False
        s = _surf(preps, x, y)
        want = ("pavement", "path_paved") if paved else ("pavement", "path_paved", "grass", "yard", "path_unpaved")
        if s not in want: return False
        if R.in_lane(x, y, margin): return False
        return not any(g.distance(Point(x, y)) < 1.0 for g in hs)
    for bid, roads in BENCHES:
        b = D.by_id.get(bid)
        if not b: continue
        r = rng(bid, "bench")
        road = max(roads, key=lambda rd: max([e["len"] for e in b.edges if e.get("road") == rd] or [0]))
        ep = _edge_point(b, road, r)
        if not ep: continue
        sx, sy, n = ep
        for off in (2.0, 2.8, 3.6, 4.4, 5.5):
            x, y = sx + n[0] * off, sy + n[1] * off
            if not clear(x, y, .4, paved=True): continue
            ang = math.degrees(math.atan2(n[1], n[0]))          # sitter looks out to the street
            yield "furniture/bench_iron" if r.random() < .6 else "furniture/bench", x, y, ground(x, y) + .13, \
                  ang + r.uniform(-8, 8), r.uniform(.92, 1.05)
            break
    for bid, road in BINS:
        b = D.by_id.get(bid)
        if not b: continue
        r = rng(bid, "bin")
        ep = _edge_point(b, road, r)
        if not ep: continue
        sx, sy, n = ep
        for off in (1.8, 2.5, 3.2):
            for side in (-1, 1):
                tx, ty = -n[1] * side, n[0] * side
                x, y = sx + n[0] * off + tx * 1.6, sy + n[1] * off + ty * 1.6
                if clear(x, y, .35, paved=True):
                    yield "furniture/bin_steel", x, y, ground(x, y) + .13, r.uniform(0, 360), 1.
        # one is enough per door
    for bid in CONTAINERS:
        b = D.by_id.get(bid)
        if not b: continue
        r = rng(bid, "wd")
        # the back side: the longest wall that is NOT near a street
        cands = [e for e in b.edges if e["len"] > 8 and not e.get("road")]
        if not cands: continue
        e = max(cands, key=lambda e: e["len"])
        p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        n = e["normal"]
        cx, cy = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        for off in (4., 6., 8., 10.):
            x, y = cx + n[0] * off, cy + n[1] * off
            if not clear(x, y, .8): continue
            ang = math.degrees(math.atan2(n[1], n[0]))
            for i in range(2 if r.random() < .6 else 1):
                xx, yy = x - n[1] * 1.7 * i, y + n[0] * 1.7 * i
                if clear(xx, yy, .8):
                    yield "furniture/container_green" if r.random() < .2 else "furniture/container", \
                          xx, yy, ground(xx, yy) + .06, ang + r.uniform(-4, 4), 1.
            break