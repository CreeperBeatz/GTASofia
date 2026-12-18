"""c05_11 — Lagera West: a low warehouse-and-garage quarter between Житница and the
service roads. Cell detail: worn gravel trails along the road verges where feet and
fork-lifts have been, concrete street lamps, waste containers by the loading doors,
bins and a parked van or two. Nothing invented: only wear, light and refuse.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, cell_box, surfaces
from ks import roads as RO

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "yard": .06, "grass": .06, "wood": .06, "industrial": .04, "bare": .045,
       "parking": 0.0, "carriageway": 0.0, "tram_bed": 0.0, "water": 0.0}
_WALK = ("yard", "industrial", "grass", "bare", "wood", "parking")
_ORDER = ("water", "building", "tram_bed", "carriageway", "pavement", "path_paved",
          "cycleway", "parking", "yard", "industrial", "grass", "wood", "bare")
_CACHE = {}


def _ctx(cell):
    if cell not in _CACHE:
        sf = surfaces(cell)
        for g in sf.values():
            if g is not None: shapely.prepare(g)
        lanes = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                   for r in RO.drivable() if not r.get("tunnel") and not r.get("bridge")])
        shapely.prepare(lanes)
        near = cell_box(cell).buffer(30)
        hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)])
        shapely.prepare(hs)
        _CACHE[cell] = (sf, lanes, hs)
    return _CACHE[cell]


def _cls(x, y, sf):
    p = Point(x, y)
    for k in _ORDER:
        g = sf.get(k)
        if g is not None and shapely.contains(g, p): return k
    return None


def _z(x, y, sf):
    return ground(x, y) + _DZ.get(_cls(x, y, sf), .02)


def _segs(cell):
    """ drivable road pieces inside this cell, as (LineString, width) """
    bx = cell_box(cell); out = []
    for road in RO.drivable():
        if road.get("tunnel") or road.get("bridge"): continue
        seg = RO.line(road).intersection(bx)
        for g in getattr(seg, "geoms", [seg]):
            if g.geom_type == "LineString" and g.length > 8: out.append((g, road["width"]))
    return out


def _normal(ln, s):
    a, b = ln.interpolate(max(0., s - .6)), ln.interpolate(min(ln.length, s + .6))
    nx, ny = -(b.y - a.y), b.x - a.x
    L = math.hypot(nx, ny) or 1.0
    return nx / L, ny / L


def build(cell, m, lod):
    if lod: return                                    # the far view reads fine without trails
    sf, lanes, hs = _ctx(cell)
    bx = cell_box(cell).buffer(1.5)
    r = rng(cell, "wear")
    for ln, w in _segs(cell):
        for side in (1, -1):
            run = []
            n = max(3, int(ln.length / 2.5))
            for i in range(n + 1):
                s = ln.length * i / n
                p = ln.interpolate(s); nx, ny = _normal(ln, s)
                q = (p.x + nx * side * (w / 2 + 1.7), p.y + ny * side * (w / 2 + 1.7))
                if bx.contains(Point(*q)) and _cls(*q, sf) in _WALK and not lanes.contains(Point(*q)):
                    run.append(q)
                else:
                    if len(run) > 2: _trail(m, run, r)
                    run = []
            if len(run) > 2: _trail(m, run, r)


def _trail(m, run, r):
    if shapely.LineString(run).length < 5: return
    m.ribbon("gravel", run, r.uniform(1.1, 1.9), lambda xs, ys: ground(xs, ys) + .05)


def _frontage(cell, bx, sf, lanes, hs, min_area):
    """(x, y, wall_angle) beside the road-facing wall of each sizable building."""
    roads = [RO.line(rr) for rr in RO.drivable() if RO.line(rr).intersects(bx)]
    out = []
    for b in D.buildings:
        if b.cell != cell or b.area < min_area: continue
        ring = b.ring; cands = []
        for i in range(len(ring)):
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            if L < 6: continue
            nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L        # outward normal, ring is ccw
            mx, my = (p[0] + q[0]) / 2 + nx * 2.4, (p[1] + q[1]) / 2 + ny * 2.4
            pt = Point(mx, my)
            if not bx.contains(pt) or lanes.contains(pt) or hs.contains(pt): continue
            if _cls(mx, my, sf) in (None, "water", "carriageway", "building", "tram_bed"): continue
            d = min((ln.distance(pt) for ln in roads), default=99)
            cands.append((d, mx, my, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))))
        if cands:
            _, mx, my, ang = min(cands)
            out.append((b, mx, my, ang))
    return out


def place(cell):
    import ks.build as B
    sf, lanes, hs = _ctx(cell)
    bx = cell_box(cell).buffer(2.0)
    r = rng(cell, "detail")
    have = []
    for p in ("lights", "furniture", "vehicles"):
        try:
            for v in B.place(p, cell).values(): have += [(q[0], q[1]) for q in v]
        except Exception: pass
    def near(x, y, d): return any(math.hypot(x - a, y - b) < d for a, b in have)
    def free(x, y):
        pt = Point(x, y)
        return bx.contains(pt) and not lanes.contains(pt) and not hs.contains(pt)

    # ---- street lamps along the streets of this cell (the data has almost none here)
    for ln, w in _segs(cell):
        n = max(1, int(ln.length / 34))
        for i in range(n):
            s = (i + .5) * ln.length / n
            p = ln.interpolate(s); nx, ny = _normal(ln, s)
            side = 1 if i % 2 == 0 else -1
            x, y = p.x + nx * side * (w / 2 + 1.1), p.y + ny * side * (w / 2 + 1.1)
            if not free(x, y) or _cls(x, y, sf) in ("water", "building", "tram_bed") or near(x, y, 15): continue
            rot = math.degrees(math.atan2(p.y - y, p.x - x))       # arm reaches over the road
            yield ("lights/lamp_conc" if r.random() < .65 else "lights/lamp_steel"), \
                round(x, 1), round(y, 1), round(_z(x, y, sf), 2), round(rot + r.uniform(-3, 3)), 1.0

    # ---- waste containers beside the big halls, on the road side
    for b, mx, my, ang in _frontage(cell, bx, sf, lanes, hs, 300):
        if near(mx, my, 4): continue
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        n = 1 + (r.random() < .45)
        for i in range(int(n)):
            x, y = mx - ca * 1.7 * i, my - sa * 1.7 * i
            if not free(x, y): continue
            yield "furniture/container", round(x, 1), round(y, 1), round(_z(x, y, sf), 2), \
                round(ang + r.uniform(-4, 4), 0), 1.0
        have.append((mx, my))

    # ---- bins and a bike rack at the shop fronts
    for b, mx, my, ang in _frontage(cell, bx, sf, lanes, hs, 150):
        if b.kind not in ("retail", "yes", "commercial", "services"): continue
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for k, off in ((0, -3.0), (1, 3.0)):
            x, y = mx + ca * off, my + sa * off
            if free(x, y) and not near(x, y, 2.5):
                yield "furniture/bin_steel", round(x, 1), round(y, 1), round(_z(x, y, sf), 2), round(r.uniform(0, 360)), 1.0
        if r.random() < .7:
            x, y = mx + ca * 6.0, my + sa * 6.0
            if free(x, y) and not near(x, y, 3):
                yield "furniture/bike_rack", round(x, 1), round(y, 1), round(_z(x, y, sf), 2), round(ang, 0), 1.0

    # ---- a hydrant and a parked van or two on the verge
    segs = _segs(cell)
    if segs:
        ln, w = segs[0]
        p = ln.interpolate(4.0); nx, ny = _normal(ln, 4.0)
        x, y = p.x + nx * (w / 2 + .9), p.y + ny * (w / 2 + .9)
        if free(x, y) and not near(x, y, 3):
            yield "furniture/hydrant", round(x, 1), round(y, 1), round(_z(x, y, sf), 2), 0, 1.0
    for ln, w in segs:
        for i in range(max(1, int(ln.length / 50))):
            s = (i + .3) * ln.length / max(1, int(ln.length / 50))
            p = ln.interpolate(s); nx, ny = _normal(ln, s)
            side = 1 if r.random() < .5 else -1
            x, y = p.x + nx * side * (w / 2 + 1.6), p.y + ny * side * (w / 2 + 1.6)
            if not free(x, y) or _cls(x, y, sf) in ("water", "building", "tram_bed", "carriageway") or near(x, y, 7): continue
            kind, col = r.choice([("van_delivery", "white"), ("estate", "grey"), ("hatch", "silver"), ("estate", "black")])
            a, b2 = ln.interpolate(max(0., s - .5)), ln.interpolate(min(ln.length, s + .5))
            rot = math.degrees(math.atan2(b2.y - a.y, b2.x - a.x))
            yield f"vehicles/{kind}_{col}", round(x, 1), round(y, 1), round(_z(x, y, sf), 2), round(rot + r.uniform(-2, 2)), 1.0