"""c51_-8: the БАН campus core by the metro stop "Комплекс на БАН" and бул. Цариградско шосе.
Three-storey stone institute in cross plan, a long warehouse, guard house; two ponds, a paved
square and a mapped car park (the generic vehicle module fills it - no cars here).
build(): two worn footpaths - from the campus road to the cross-plan door and from the
institute door to the road behind it.  place(): benches, bins and an info board by the
square, ponds and the metro entrance; bollards along the car park edge; waste containers
by the warehouse; three lamps on the campus spine road."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads

# ---- constants (metres) ---------------------------------------------------------
PATH_W = 1.3          # worn footpath width
PATH_DZ = 0.02        # unpaved path sits on the ground surface
CAR_HL, CAR_HW = 2.2, 0.92          # half length / half width of a parked car
CAR_OFF = 1.15        # car centre beyond the carriageway edge (w/2 + this)
LAMP_GAP = 2.5        # lamp pole distance from the road centre line
LAMP_STEP = 27.0
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
      "pitch": .06, "flowerbed": .06}
CARS = [("punto", 10), ("compact", 10), ("hatch", 13), ("hatch5", 12), ("logan", 7),
        ("suzuki", 8), ("saloon", 9), ("merc", 8), ("wagon", 9), ("tucson", 9),
        ("q7", 6), ("minivan", 5), ("vaz", 4)]
LIT = ("w1459896030",)              # campus spine, lit at night though OSM says nothing
PARK = ("w1459896031", "w1459896032")   # service roads where staff park on the verge
SF, ROADS = {}, {}


def _sf(cell):
    if cell not in SF: SF[cell] = surfaces(cell)
    return SF[cell]


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in ("building", "cut", "carriageway", "tram_bed", "water"):
        g = sf.get(k)
        if g is not None and g.covers(pt): return k
    for k, g in sf.items():
        if k not in ("building", "cut", "carriageway", "tram_bed", "water") and g is not None and g.covers(pt): return k
    return None


def _z(sf, x, y):
    return float(ground(x, y)) + DZ.get(_cls(sf, x, y), 0.0)


def _line(r):
    return LineString([p[:2] for p in r["pts"]])


def _road(cell, rid):
    if not ROADS:
        for r in D.roads: ROADS[r["id"]] = r
    return ROADS[rid]


def _walk(r, a, b, step=4.0, jit=.5):
    """a worn footpath: straight between door and road edge, wobbled a little"""
    ln = LineString([a, b]); n = max(2, int(ln.length / step)); r2 = rng(r, "walk"); pts = [a]
    for i in range(1, n):
        s = i / n; p = ln.interpolate(s)
        p1 = ln.interpolate(max(0.0, s - .06)); p2 = ln.interpolate(min(1.0, s + .06))
        dx, dy = p2.x - p1.x, p2.y - p1.y; d = math.hypot(dx, dy) or 1
        o = r2.uniform(-jit, jit)
        pts.append((p.x - dy / d * o, p.y + dx / d * o))
    pts.append(b); return pts


def _edge(ln, p, gap):
    """point on the road line, `gap` from its closest point to p, on p's side"""
    q = nearest_points(Point(p), ln)[1]
    dx, dy = p[0] - q.x, p[1] - q.y; d = math.hypot(dx, dy) or 1
    return (q.x + dx / d * gap, q.y + dy / d * gap)


def _paths(cell):
    """[(name, polyline)] worn footpaths: door -> edge of the service road"""
    out = []
    if cell == "c51_-8":
        out.append(("gate", _walk("gate", (8478, -3114), _edge(_line(_road(cell, "w1459896032")), (8478, -3114), 2.0))))
        out.append(("w167326654", _walk("w167326654", (8453, -3182), _edge(_line(_road(cell, "w1459896031")), (8453, -3182), 2.0))))
    return out


def build(cell, m, lod):
    for name, pts in _paths(cell):
        m.ribbon("soil", pts, PATH_W, lambda xs, ys: ground(xs, ys) + PATH_DZ)


def _rect(x, y, deg, hl=CAR_HL, hw=CAR_HW):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return Polygon([(x + u * hl * c - v * hw * s, y + u * hl * s + v * hw * c)
                    for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


def _obstacles(cell, bx):
    """what a car must not touch: buildings, trees, mapped points, fences, water, parking"""
    boxp = Polygon([(bx[0], bx[1]), (bx[2], bx[1]), (bx[2], bx[3]), (bx[0], bx[3])])
    b = [p.poly() for p in D.buildings if p.poly().intersects(boxp)]
    t = [Point(p["x"], p["y"]) for p in D.points.get("tree", []) if bx[0] - 6 < p["x"] < bx[2] + 6 and bx[1] - 6 < p["y"] < bx[3] + 6]
    keep = [Point(p["x"], p["y"]) for k in ("gate", "lift_gate", "swing_gate", "subway_entrance", "recycling",
                                            "waste_disposal", "bus_stop", "street_lamp", "light_pole")
            for p in D.points.get(k, []) if bx[0] - 8 < p["x"] < bx[2] + 8 and bx[1] - 8 < p["y"] < bx[3] + 8]
    f = [LineString([p[:2] for p in l["pts"]]) for l in D.in_cell("lines", cell) if l["kind"].startswith("barrier=")]
    wet = [Polygon(a["ring"], a["holes"]) for a in D.in_cell("areas", cell) if a["kind"] in ("natural=water", "amenity=parking")]
    return b, t, keep, f, wet


def _cars(cell, out, cap, avoid):
    bx = D.cells[cell]["bounds"]
    bp, tp, kp, fp, wp = _obstacles(cell, bx)
    pave = [_sf(cell).get(k) for k in ("pavement", "path_paved")]
    pave = [g for g in pave if g is not None]
    pl = [LineString(p) for _, p in _paths(cell)]
    n = 0
    for rid in PARK:
        r = _road(cell, rid); ln = _line(r)
        if ln.length < 20: continue
        for side in (1, -1):
            if rng(rid, side, "s").random() < .35: continue        # the generic kerb parking uses this side
            for s in np.arange(10, ln.length - 8, 7.5):
                if n >= cap: break
                rr = rng(rid, side, round(s, 1), "a10cars")
                if rr.random() > .55: continue
                q = ln.interpolate(s); q1 = ln.interpolate(max(0.0, s - 1)); q2 = ln.interpolate(min(ln.length, s + 1))
                dx, dy = q2.x - q1.x, q2.y - q1.y; d = math.hypot(dx, dy) or 1; dx, dy = dx / d, dy / d
                off = r["width"] / 2 + CAR_OFF
                x, y = q.x - dy * side * off, q.y + dx * side * off
                deg = math.degrees(math.atan2(dy, dx))
                if not (bx[0] + 1 < x < bx[2] - 1 and bx[1] + 1 < y < bx[3] - 1): continue
                if roads.blocks_lane(x, y, deg, CAR_HL, CAR_HW + .05): continue
                rect = _rect(x, y, deg)
                if any(g.intersects(rect) for g in bp): continue
                if any(p.distance(Point(x, y)) < 1.2 for p in tp): continue
                if any(p.distance(Point(x, y)) < 3.0 for p in kp): continue
                if any(g.distance(rect) < .4 for g in fp): continue
                if any(g.intersects(rect) for g in wp): continue
                if any(g.distance(rect) < 1.5 for g in pl): continue
                if any(math.hypot(x - ax, y - ay) < 1.6 for ax, ay in avoid): continue
                if any(rect.intersects(g) for g in out_rects): continue
                out_rects.append(rect)
                z = float(ground(x, y)) + (.12 if any(g.intersects(rect) for g in pave) else 0.)
                nm = rr.choices([c for c, _ in CARS], [w for _, w in CARS])[0]
                out.append(("vehicles/" + nm, x, y, z, deg + (180 if rr.random() < .5 else 0), 1.0))
                n += 1
    return out


out_rects = []


def _lamps(cell, out, rid, cap):
    bx = D.cells[cell]["bounds"]; r = _road(cell, rid); ln = _line(r)
    bp, tp, kp, fp, wp = _obstacles(cell, bx)
    n = 0; here = []
    for s in np.arange(12, ln.length - 12, LAMP_STEP):
        if n >= cap: break
        q = ln.interpolate(s)
        if not (bx[0] + 2 < q.x < bx[2] - 2 and bx[1] + 2 < q.y < bx[3] - 2): continue
        q1 = ln.interpolate(max(0.0, s - 1)); q2 = ln.interpolate(min(ln.length, s + 1))
        dx, dy = q2.x - q1.x, q2.y - q1.y; d = math.hypot(dx, dy) or 1; dx, dy = dx / d, dy / d
        for side in (1, -1):
            x, y = q.x - dy * side * LAMP_GAP, q.y + dx * side * LAMP_GAP
            if not (bx[0] + 1 < x < bx[2] - 1 and bx[1] + 1 < y < bx[3] - 1): continue
            if roads.in_lane(x, y, .2): continue
            if any(g.contains(Point(x, y)) for g in bp): continue
            if any(p.distance(Point(x, y)) < 1.4 for p in tp): continue
            if any(p.distance(Point(x, y)) < 2.0 for p in kp): continue
            out.append(("lights/lamp_steel", x, y, _z(_sf(cell), x, y), math.degrees(math.atan2(q.y - y, q.x - x)), 1.0))
            here.append((x, y)); n += 1
            break
    return here


def place(cell):
    out_rects.clear()
    out = []
    sf = _sf(cell)
    lamps = _lamps(cell, out, LIT[0], 3)
    _cars(cell, out, 8, lamps)
    # gate, ponds and metro: benches, bins, info board, bollards at the car park edge
    for nm, x, y, rot in (("furniture/bench", 8460, -3060, 0), ("furniture/bin_steel", 8458, -3057, 0),
                          ("furniture/bench", 8514, -3088, 0), ("furniture/bin_steel", 8512, -3084, 0),
                          ("furniture/info_board", 8583, -3103, -53), ("furniture/bin_steel", 8584, -3101, 0),
                          ("furniture/bollard", 8575.5, -3130, 0), ("furniture/bollard", 8575.5, -3136, 0),
                          ("furniture/bollard", 8575.5, -3142, 0), ("furniture/bollard", 8575.5, -3148, 0),
                          ("furniture/bike_rack", 8502, -3114, 90),
                          ("furniture/container_green", 8556, -3182, 0), ("furniture/container_green", 8556, -3187, 0)):
        if not roads.in_lane(x, y, .3) and not any(p.distance(Point(x, y)) < 3.0 for p in kp_pts(cell)):
            out.append((nm, x, y, _z(sf, x, y), rot, 1.0))
    return out


_KPT = {}


def kp_pts(cell):
    if cell not in _KPT:
        bx = D.cells[cell]["bounds"]
        _KPT[cell] = [Point(p["x"], p["y"]) for k in ("gate", "lift_gate", "swing_gate", "subway_entrance")
                      for p in D.points.get(k, []) if bx[0] - 8 < p["x"] < bx[2] + 8 and bx[1] - 8 < p["y"] < bx[3] + 8]
    return _KPT[cell]