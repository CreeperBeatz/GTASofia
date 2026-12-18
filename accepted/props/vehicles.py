"""Vehicles: parked cars, taxis and vans (real free models, see city/CREDITS.json, baked by tools/kit_car*.py into gen/assets/kit/car),
buses and trolleybuses at their stops, trams on the rails.
Cars stand where people in Sofia park: along the kerb of residential streets, half on the pavement where the street is narrow, in the bays of
car parks, a few in yards. Never in a lane, on a junction, crossing, bus stop, driveway, tram track or in a tree. Paint colours come from the
palette of the material and depend on the position, so one prop serves all colours (a colour given to kit.add() overrides the palette)."""
import math, functools
import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, kit, roads

# model -> share among parked cars
MIX = {"punto": 10, "compact": 10, "hatch": 13, "hatch5": 12, "logan": 7, "suzuki": 8, "saloon": 9, "merc": 8, "wagon": 9, "tucson": 9, "q7": 6, "minivan": 5, "vaz": 4, "ducato": 4, "taxi": 2}
TAXI = "#e3ab12"
def _mk(n):
    def f(m, lod):
        if n == "taxi":
            kit.add(m, "car/suzuki", lod, color=TAXI)
            if lod < 2: h = kit.info("car/suzuki")["size"][2]; m.box("flat", (-.1, 0, h + .05), (.17, .44, .12), color="#f1efe6", bottom=False)
        else: kit.add(m, "car/" + n, lod)
    return f
class _Props(dict):
    """Tiles built before 17 December still ask for the old names (estate_black ...): they get a new car until they are rebuilt."""
    OLD = {"hatch": "hatch", "saloon": "saloon", "estate": "wagon", "suv": "tucson", "old": "vaz", "van": "minivan", "taxi": "taxi"}
    def __missing__(s, n):
        k = s.OLD.get(n.split("_")[0]) if "_" in n else None
        if k is None: raise KeyError(n)
        return s["ducato" if n.startswith("van_delivery") else k]
PROPS = _Props({n: _mk(n) for n in MIX})
BUDGET = {n: (6000, 600, 44) for n in PROPS}
LOD = {n: (35, 120, 700) for n in PROPS}

# ------------------------------------------------------------------ buses, trolleybuses, trams
def _bus(m, lod, trolley=False):
    kit.add(m, "car/bus", lod, color="#d7c99c" if trolley else None); h = kit.info("car/bus")["size"][2]
    if trolley and lod < 2:
        m.box("metal", (-1.2, 0, h + .1), (2.6, 1.5, .24), color="#8f9498", bottom=False)
        for sy in (1, -1): m.tube("metal_dark", [(.9, sy * .33, h + .2), (-4.9, sy * .33, 5.55)], .03, 4 if lod == 0 else 3)
def _tram(m, lod):
    kit.add(m, "car/tram", lod)
    if lod == 0:
        h = 3.5
        for sy in (1, -1): m.tube("metal_dark", [(1.4, sy * .5, h + .1), (.2, sy * .55, 4.45), (1.5, sy * .5, 5.45)], .025, 4)
        m.box("metal_dark", (1.5, 0, 5.48), (.12, 1.5, .05), color="#26282a"); m.box("metal_dark", (1.0, 0, h + .1), (1.6, 1.3, .12), color="#4a4d50")
PROPS.update(bus=lambda m, lod: _bus(m, lod), trolley=lambda m, lod: _bus(m, lod, True), tram=_tram)
BUDGET.update(bus=(6000, 650, 60), trolley=(6000, 650, 60), tram=(6000, 650, 60)); LOD.update({n: (45, 160, 1200) for n in ("bus", "trolley", "tram")})
# ------------------------------------------------------------------ placement
L2, W2 = 2.2, .92                                                    # half a parking car
def _pick(r): return r.choices(list(MIX), list(MIX.values()))[0]
def _rect(x, y, a, l=L2, w=W2): return affinity.translate(affinity.rotate(SBox(-l, -w, l, w), math.degrees(a), origin=(0, 0)), x, y)

@functools.lru_cache(None)
def _tracks():
    g = shapely.union_all([LineString([p[:2] for p in t["pts"]]).buffer(1.75) for t in D.tram]) if len(D.tram) else Polygon(); shapely.prepare(g); return g
@functools.lru_cache(None)
def _arms():
    """Road id -> places along it where nobody may park: (from, to) in metres."""
    A = {}
    for j in roads.junctions():
        for a in j["arms"]: A.setdefault(a["road"], []).append((float(a["s"]) - float(a["clear"]) - 2.5, float(a["s"]) + float(a["clear"]) + 2.5))
    for x, y, _, w, i in roads.crossings(): s = roads.line(roads.by_id()[i]).project(Point(x, y)); A.setdefault(i, []).append((s - 6.5, s + 6.5))
    return A
@functools.lru_cache(None)
def _stops():
    P = [Point(p["x"], p["y"]) for p in D.points.get("bus_stop", [])]; return shapely.STRtree(P), P

_WALLS = []; BANK = 2.6                                               # river bank and parapet outside the water (gen/ground/areas.py)
def _walls():
    """Walls, fences, hedges and railings of the region."""
    if not _WALLS: L = [LineString([p[:2] for p in l["pts"]]) for l in D.lines if l["kind"].startswith(("barrier=", "man_made=embankment")) and len(l["pts"]) > 1]; _WALLS.append((shapely.STRtree(L), L))
    return _WALLS[0]

class _Cell:
    """What is in the way inside one cell."""
    def __init__(s, cell):
        s.cell = cell; s.b = D.cells[cell]["bounds"]; s.sf = surfaces(cell); g = lambda *k: shapely.union_all([s.sf[q] for q in k if s.sf.get(q) is not None] or [Polygon()])
        s.no = g("building", "cut", "tram_bed", "steps", "cycleway", "pitch", "playground", "flowerbed", "wood").buffer(.12).union(g("water").buffer(BANK)); s.pave = g("pavement", "path_paved"); s.park = g("parking"); [shapely.prepare(q) for q in (s.no, s.pave, s.park)]; s.put = []; x0, y0, x1, y1 = s.b
        P = [roads.push_out(p["x"], p["y"], .7) or (p["x"], p["y"]) for p in D.points.get("tree", []) if x0 - 5 < p["x"] < x1 + 5 and y0 - 5 < p["y"] < y1 + 5]
        for k in ("street_lamp", "light_pole", "pole", "bollard", "traffic_signals", "traffic_sign", "fire_hydrant", "street_cabinet", "bench", "billboard", "shelter", "recycling", "waste_disposal", "block", "parking_entrance", "gate", "lift_gate", "swing_gate", "subway_entrance"):
            r = 2.8 if k in ("parking_entrance", "gate", "lift_gate", "swing_gate", "subway_entrance", "recycling") else 1.6 if k in ("waste_disposal", "shelter") else .1
            for p in D.points.get(k, []):
                if x0 - 5 < p["x"] < x1 + 5 and y0 - 5 < p["y"] < y1 + 5: (P.append((p["x"], p["y"])) if r < .2 else s.put.append(Point(p["x"], p["y"]).buffer(r)))
        s.posts = shapely.points(np.array(P).reshape(-1, 2)); s.tree = shapely.STRtree(s.posts)
    def free(s, q, own=None, aisle=2.3):
        c = q.centroid; x0, y0, x1, y1 = s.b
        if not (x0 <= c.x < x1 and y0 <= c.y < y1) or s.no.intersects(q) or _tracks().intersects(q) or len(s.tree.query(q.buffer(.25), predicate="intersects")): return False
        if any(q.intersects(p) for p in s.put): return False
        if len(_walls()[0].query(q.buffer(.2), predicate="intersects")): return False
        R, L, T = roads._index()
        for i in T.query(q.buffer(4)):                                      # other roads, driveways included
            r = R[i][1]
            if r["id"] != own and not r["bridge"] and L[i].distance(q) < (min(r["width"] / 2 - .2, aisle) if r["kind"] == "service" else r["width"] / 2 + .1): return False
        return True
    def add(s, out, r, x, y, a, dz=None):
        q = _rect(x, y, a); s.put.append(q); n = _pick(r); out.append((n, x, y, ground(x, y) + (.12 if (s.pave.intersects(q) if dz is None else dz) else 0.), math.degrees(a), 1.0))

def _policy(r, side):
    """(share of the kerb that is taken, distance of the car from the road line) for a side (1 left, -1 right) of a road, or None."""
    t = r["tags"]; w = r["width"]; k = r["kind"]; v = t.get("parking:" + ("left" if side > 0 else "right")) or t.get("parking:both")
    if v in ("no", "separate", "none") or r["bridge"] or r.get("tunnel") or k in ("motorway", "trunk", "motorway_link", "trunk_link", "primary_link") or t.get("service") in ("parking_aisle", "bus", "emergency_access", "drive-through") or t.get("access") in ("private", "no"): return None
    o = roads.park_offset(r)                                              # clear of every lane; more than w / 2 - 1: partly on the pavement
    if o is None or o > w / 2 + .95: return None
    half = max(w / 2 + .42, o); flat = o <= w / 2 - .95                     # flat: there is room on the carriageway
    if v in ("lane", "yes", "street_side"): return .8, (o if flat else half)
    if v in ("on_kerb", "half_on_kerb"): return .75, half
    if k in ("primary", "secondary"): return None
    if k in ("residential", "unclassified", "living_street"): return .62, (o if flat else half)
    if k == "tertiary": return (.4, half) if rng(r["id"], side, "t").random() < .45 else None
    return (.3, half) if k == "service" and w >= 3.4 and rng(r["id"], side, "s").random() < (.15 if t.get("service") == "driveway" else .35) else None

def _kerbs(C, out):
    R, L, T = roads._index()
    for i in sorted(T.query(SBox(*C.b).buffer(6))):
        r = R[i][1]; ln = L[i]
        if ln.length < 11: continue
        for side in (1, -1):
            pol = _policy(r, side)
            if not pol: continue
            fill, off = pol; bad = _arms().get(r["id"], []); p = roads.profile(r, 1.0); u = 3.2 + rng(r["id"], side).random() * 2; stops, SP = _stops(); gap = rng(r["id"], side, "gap")
            while u < p[-1, 5] - 3:
                rr = rng(r["id"], side, round(u, 1)); s = u; u += 5.15 + rr.random() * .9; full = fill + .25 * math.sin(s / 23. + gap.random() * .2 + i)
                if rr.random() > full or any(a - L2 < s < b + L2 for a, b in bad): continue
                q = [np.interp(s, p[:, 5], p[:, k]) for k in (0, 1, 3, 4)]; d = np.hypot(q[2], q[3]) or 1; dx, dy = q[2] / d, q[3] / d; x, y = q[0] - dy * side * off, q[1] + dx * side * off
                if not (C.b[0] <= x < C.b[2] and C.b[1] <= y < C.b[3]): continue
                j0, j1 = np.interp([s - 2, s + 2], p[:, 5], p[:, 0]), np.interp([s - 2, s + 2], p[:, 5], p[:, 1]); a = math.atan2(j1[1] - j1[0], j0[1] - j0[0])
                if len(stops.query(Point(x, y).buffer(13), predicate="intersects")): continue
                a += rr.gauss(0, .015); qn = _rect(x, y, a, L2 + .1, W2)
                if not C.free(qn, r["id"]): continue
                one = r["tags"].get("oneway") in ("yes", "1"); back = (side > 0 and not one) != (rr.random() < .12); C.add(out, rr, x, y, a + (math.pi if back else 0))

def _lots(C, out):
    """Bays: along the aisles of mapped car parks, otherwise double rows with 6 m between them."""
    if C.park.is_empty: return
    R, L, T = roads._index()
    for pi, g in enumerate(getattr(C.park, "geoms", [C.park])):
        if g.area < 22: continue
        in_ = g.buffer(.35); shapely.prepare(in_); B = []; lot = rng(round(g.centroid.x), round(g.centroid.y), "lot"); fill = lot.uniform(.5, .9)
        for i in T.query(g):
            r = R[i][1]
            if r["kind"] != "service" or not L[i].intersects(g) or L[i].intersection(g).length < 8: continue
            p = roads.profile(r, .5)
            for side in (1, -1):
                for s in np.arange(1.6, p[-1, 5] - 1.2, 2.5): q = [np.interp(s, p[:, 5], p[:, k]) for k in (0, 1, 3, 4)]; B.append((q[0] - q[3] * side * 5.35, q[1] + q[2] * side * 5.35, math.atan2(q[2] * side, -q[3] * side), r["id"]))
        mr = np.array(g.minimum_rotated_rectangle.exterior.coords)[:, :2]; e = np.diff(mr, axis=0)[:2]; l = np.hypot(*e.T); k = int(l.argmax()); U, V = l[k], l[1 - k]; u, v = e[k] / U, e[1 - k] / V; c = mr[:4].mean(0); na = len(B)
        if V < 3.9: B += [(*(c + u * a), math.atan2(u[1], u[0]), None) for a in np.arange(-U / 2 + 2.8, U / 2 - 2.5, 5.7)]
        else:
            rows = [0.] if V < 10.4 else []; b = -V / 2 + 2.7
            while V >= 10.4 and b < V / 2 - 2.3: rows.append(b); b += 11.1 if len(rows) % 2 else 5.1
            for b in rows: B += [(*(c + u * a + v * b), math.atan2(v[1], v[0]), None) for a in np.arange(-U / 2 + 1.5, U / 2 - 1.2, 2.5)]
        near = []
        for n, (x, y, a, own) in enumerate(B):
            if n >= na and near and min(math.dist((x, y), q) for q in near) < 7: continue                        # rows already follow the aisles here
            q = _rect(x, y, a, 2.25, .9)
            if not in_.contains(q) or not C.free(q.buffer(-.02), own, 2.6): continue
            if n < na: near.append((x, y))
            rr = rng(round(x, 1), round(y, 1), "bay")
            if rr.random() > fill: continue
            C.add(out, rr, x + rr.gauss(0, .06), y + rr.gauss(0, .06), a + (math.pi if rr.random() < .35 else 0) + rr.gauss(0, .02), 0)

def _yards(C, out):
    """A few cars between the blocks, next to the driveways."""
    R, L, T = roads._index(); g = C.sf.get("yard"); n = 0
    if g is None: return
    shapely.prepare(g)
    for i in sorted(T.query(SBox(*C.b))):
        r = R[i][1]
        if r["tags"].get("service") not in ("driveway", "alley") or r["tags"].get("access") in ("private", "no") and L[i].length < 15: continue
        p = roads.profile(r, 1.0)
        for s in np.arange(4, p[-1, 5] - 3, 2.7):
            for side in (1, -1):
                rr = rng(r["id"], side, round(s, 1), "yard")
                if rr.random() > .16: continue
                q = [np.interp(s, p[:, 5], p[:, k]) for k in (0, 1, 3, 4)]; o = r["width"] / 2 + 2.7; x, y = q[0] - q[3] * side * o, q[1] + q[2] * side * o; a = math.atan2(q[2] * side, -q[3] * side); t = _rect(x, y, a)
                if g.contains(t) and C.free(t, r["id"]) and n < 14: C.add(out, rr, x, y, a + (math.pi if rr.random() < .5 else 0), 0); n += 1

def _at_stops(C, out):
    """Buses and trolleybuses in the right lane at some of the stops."""
    R, L, T = roads._index(); sg = LineString
    for s in D.points.get("bus_stop", []):
        if s["cell"] != C.cell: continue
        rr = rng(round(s["x"], 1), round(s["y"], 1), "stop"); p = rr.random(); P = Point(s["x"], s["y"])
        if p > .5: continue
        c = [(L[i].distance(P), i) for i in T.query(P.buffer(14)) if R[i][1]["kind"] in ("primary", "secondary", "tertiary", "residential", "unclassified") and not R[i][1]["bridge"] and R[i][1]["width"] >= 5.5 and L[i].length > 16]
        if not c: continue
        _, i = min(c); r = R[i][1]; ln = L[i]; u = min(max(ln.project(P), 7.5), ln.length - 7.5); a, b = ln.interpolate(u - 5), ln.interpolate(u + 5); q = ln.interpolate(u); dx, dy = b.x - a.x, b.y - a.y; d = math.hypot(dx, dy)
        if d < 9.4: continue
        dx, dy = dx / d, dy / d; side = 1 if (P.x - q.x) * -dy + (P.y - q.y) * dx > 0 else -1; one = r["tags"].get("oneway") in ("yes", "1"); W = [w for w in roads.lanes(r)]
        if side > 0 and not one and len(W) < 2: continue
        o = max((w[0] for w in W), key=lambda w: w * side); o = side * min(abs(o), r["width"] / 2 - 1.4); x, y = q.x - dy * o, q.y + dx * o; ang = math.atan2(dy, dx) + (math.pi if side > 0 and not one else 0); t = _rect(x, y, ang, 6.1, 1.3)
        if _tracks().intersects(t) or C.no.intersects(t) or any(t.intersects(z) for z in C.put) or any(a0 + 2 < u < b0 - 2 for a0, b0 in _arms().get(r["id"], [])): continue
        C.put.append(t); out.append(("bus" if p < .34 else "trolley", x, y, float(np.interp(u, roads.profile(r, 1.)[:, 5], roads.profile(r, 1.)[:, 2])), math.degrees(ang), 1.0))

def _trams(C, out):
    """At most two per cell, on straight track, wheels on the rail head."""
    r = rng(C.cell, "tramplace"); n = 0; x0, y0, x1, y1 = C.b; inb = SBox(x0 + 2, y0 + 2, x1 - 2, y1 - 2); bed = C.sf.get("tram_bed")
    for t in D.tram:
        ln = LineString([p[:2] for p in t["pts"]]); L = ln.length
        if n >= 2 or L < 60 or not ln.intersects(inb) or r.random() > .55: continue
        for _ in range(6):
            s = L * (.15 + .7 * r.random()); a = ln.interpolate(s)
            if not inb.contains(a): continue
            p = [ln.interpolate(min(max(s + k, 0), L)) for k in (-14, 14, -6, 6)]; g = math.atan2(p[1].y - p[0].y, p[1].x - p[0].x); h = math.atan2(p[3].y - p[2].y, p[3].x - p[2].x)
            if abs(math.degrees(math.remainder(g - h, 2 * math.pi))) > 1.5: continue
            q = _rect(a.x, a.y, g, 13.2, 1.3)
            if any(q.intersects(z) for z in C.put): continue
            C.put.append(q); out.append(("tram", a.x, a.y, ground(a.x, a.y) + (.29 if bed is not None and bed.distance(a) < 1 else .09), math.degrees(g), 1.0)); n += 1; break

def place(cell):
    C = _Cell(cell); out = []; _at_stops(C, out); _trams(C, out); _lots(C, out); _kerbs(C, out); _yards(C, out)
    for o in out:
        if not roads.prop_blocks_lane("vehicles/" + o[0], o[1], o[2], o[4], o[5]): yield o                     # nothing stands in a driving lane
