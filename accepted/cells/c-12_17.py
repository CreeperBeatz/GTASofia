"""c-12_17 (Suhodol East): the north end of the warehouse lane off Suhodolska.
Long single-storey sheds (hall / garage / one substation kiosk) along two 4 m service
roads, the rest grass with a tree grove. What the generic modules leave empty:
worn dirt trails from every door to the lane and door-to-door, a fenced substation
yard, tyre stacks and a gravel apron on the strip west of the big shed, parked work horses,
waste containers, a couple of lane lights. Colours stay dusty; nothing new is invented.
Standalone file: helpers are copied, never imported from another cell."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from ks import D, Wall, ground, rng, surfaces, cell_box
from ks import roads as R

BAD = ("building", "cut", "carriageway", "tram_bed", "water")

# ---------------------------------------------------------------- helpers
def _site(cell):
    rl = []
    for r in D.in_cell("roads", cell):
        pts = r.get("pts") or []
        if len(pts) > 1:
            rl.append((LineString([p[:2] for p in pts]), r.get("width") or 4.0))
    return {"sf": surfaces(cell), "rl": rl, "bs": D.in_cell("buildings", cell)}

def _cls(sf, x, y):
    pt = Point(x, y)
    for k in ("building", "cut", "carriageway", "tram_bed", "water"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in ("building", "cut", "carriageway", "tram_bed", "water") and g is not None and shapely.covers(g, pt): return k
    return None

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13, "path_unpaved": .02,
       "grass": .06, "wood": .06, "playground": .06, "pitch": .06, "flowerbed": .06,
       "industrial": .03, "yard": .05, "bare": .04, "parking": .02, "carriageway": .02}

def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "grass", .05)

def _door(b, rl):
    """Ring edge closest to any road: (mid, outward normal, angle deg, length)."""
    ring = b["ring"]; c = np.array(b["centre"], float); best = None
    for i in range(len(ring)):
        p = np.array(ring[i], float); q = np.array(ring[(i + 1) % len(ring)], float)
        L = float(np.hypot(*(q - p)))
        if L < 2.0: continue
        mid = (p + q) / 2
        d = min(line.distance(Point(mid)) for line, _ in rl) if rl else 99
        nrm = np.array([q[1] - p[1], p[0] - q[0]]); nrm /= np.linalg.norm(nrm)
        if float(np.dot(nrm, mid - c)) < 0: nrm = -nrm
        if best is None or d < best[0]:
            best = (d, mid, nrm, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])) % 180, L)
    return best

def _free(sf, x, y, margin=1.0):
    """True where a small object may stand: not on building/road/water, not in a lane."""
    if _cls(sf, x, y) in BAD: return False
    return not R.in_lane(x, y, margin)

def _clip(m, sf, cell, g, dz, step, what="soil"):
    """Clip a draped patch to this cell and off road and buildings, then drape it."""
    g = g.intersection(cell_box(cell))
    for k in ("carriageway", "building", "water", "tram_bed"):
        gg = sf.get(k)
        if gg is not None and not g.intersection(gg).is_empty:
            g = g.difference(gg)
    if g.is_empty: return
    for poly in getattr(g, "geoms", None) or [g]:
        if poly.geom_type == "Polygon" and poly.area > .8:
            m.drape(what, poly, dz, step)

def _wear(m, sf, cell, pts, w, r, step):
    """A worn dirt trail: buffered polyline, clipped off road, buildings and cell edge."""
    g = LineString(pts).buffer(w / 2, cap_style="round", join_style="round")
    _clip(m, sf, cell, g, .075, step)

def _trail(m, sf, cell, a, b, r, step, w=None):
    """One worn trail a->b with a lazy jog in the middle, as people actually walk."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < 2.5: return
    n = np.array([-d[1], d[0]]) / L
    k = max(2, int(L / 9))
    pts = [tuple(a)]
    for i in range(1, k):
        pts.append(tuple(a + d * (i / k) + n * r.uniform(-1.4, 1.4) * min(1.0, L / 25)))
    pts.append(tuple(b))
    _wear(m, sf, cell, pts, w or r.uniform(1.4, 2.1), r, step)

def _fence(m, sf, a, b, r, gate=None, h=1.8):
    """Corrugated-sheet yard fence on concrete posts; gate = (t0, t1) fraction left open.
    Panels that would stand in a lane or inside a building are left out."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < 1.5: return
    u = d / L; n = max(1, int(L / 2.6)); seg = L / n
    for i in range(n + 1):
        p = a + d * (i / n)
        if R.in_lane(*p) or _cls(sf, *p) == "building": continue
        z = float(ground(*p))
        m.block("concrete", Wall(p, p + u * .001, z - .05, z + h + .12), 0, 0, .12, h + .17, -.06, .06, "#a19d93")
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        if gate and t0 + .5 / n > gate[0] and t0 < gate[1]: continue
        p, q = a + d * t0, a + d * t1
        mid = (p + q) / 2
        if R.in_lane(*mid) or _cls(sf, *mid) == "building": continue
        z = float(ground(*p))
        w = Wall(p, q, z - .02, z + h * r.uniform(.93, 1.0))
        col = r.choice(["#8a8f8c", "#77857b", "#8b8274", "#7d8083", "#96897a", "#7c6a54"])
        m.block("metal", w, .06, 0, w.L - .12, w.H, -.02, .02, col)
        if r.random() < .22:   # a rust-eaten panel
            m.block("metal_dark", w, w.L * .22, w.H * .12, w.L * .26, w.H * .42, .02, .03, "#6b5b4a")

def _tyres(m, x, y, n, r):
    z = float(ground(x, y))
    for k in range(n):
        m.revolve("rubber", [(.24, 0), (.37, .05), (.38, .12), (.24, .17)], (x + r.uniform(-.03, .03), y + r.uniform(-.03, .03), z + k * .16), 9, "#3b3a38")

# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod >= 2: return
    S = _site(cell); sf = S["sf"]; rl = S["rl"]
    r = rng(cell, "detail")
    step = 2.5 if lod == 0 else 9.0

    doors = {}
    for b in S["bs"]:
        dw = _door(b, rl)
        if dw: doors[b["id"]] = dw

    # worn trail from every door to the lane it faces
    for b in S["bs"]:
        dw = doors.get(b["id"])
        if not dw: continue
        d, mid, nrm, ang, L = dw
        if d > 60: continue
        line, w = min(rl, key=lambda t: t[0].distance(Point(mid)))
        s = line.project(Point(mid))
        edge = line.interpolate(max(0, min(line.length, s)))
        # pull the trail end back to the road edge
        v = np.array(mid) - np.array([edge.x, edge.y]); nv = np.hypot(*v)
        end = np.array([edge.x, edge.y]) + (v / nv) * (w / 2 + .3) if nv > .01 else np.array([edge.x, edge.y])
        _trail(m, sf, cell, mid + nrm * .5, end, r, step)

    # door-to-door trails across the yards (only where close)
    ids = [b["id"] for b in S["bs"] if b["id"] in doors]
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            a = np.array(doors[ids[i]][1]); b2 = np.array(doors[ids[j]][1])
            if 12 < np.hypot(*(b2 - a)) < 46 and r.random() < .6:
                _trail(m, sf, cell, a, b2, r, step, w=r.uniform(1.0, 1.6))

    if lod == 0:
        # fenced substation yard (w443475819, the 8 x 8 kiosk at the south end)
        cx, cy = -4089.0, 1818.0
        x0, x1, y0, y1 = cx - 7, cx + 7, cy - 6, cy + 6
        _fence(m, sf, (x0, y0), (x1, y0), r, gate=(.35, .65))      # south, gate to the lane
        _fence(m, sf, (x0, y0), (x0, y1), r)                       # west
        _fence(m, sf, (x1, y0), (x1, y1), r)                       # east
        _fence(m, sf, (x0, y1), (x1, y1), r)                       # north
        # worn trail from the lane to the substation gate
        _trail(m, sf, cell, (-4086.0, 1791.5), (-4089.0, 1811.5), r, step, w=1.5)
        # tyre stacks and a gravel apron on the free industrial strip west of the big shed
        from shapely.geometry import Polygon
        _clip(m, sf, cell, Polygon([(-4199, 1809), (-4191, 1807.5), (-4190, 1816), (-4198, 1817.5)]), .07, 2.5, "gravel")
        _tyres(m, -4194.5, 1812.5, 3, r); _tyres(m, -4192.6, 1815.6, 2, r)
        # a second worn shortcut through the grove, from the lane branch to the big shed
        _trail(m, sf, cell, (-4116, 1928), (-4065, 1962), r, step, w=1.6)

# ---------------------------------------------------------------- place
_CARS = ["punto", "hatch", "logan", "wagon", "saloon", "compact", "tucson", "minivan", "ducato", "vaz", "merc", "suzuki", "hatch5"]

def place(cell):
    S = _site(cell); sf = S["sf"]; rl = S["rl"]
    r = rng(cell, "place")
    # cars in front of the doors, along the wall they face
    for b in S["bs"]:
        dw = _door(b, rl)
        if not dw: continue
        d, mid, nrm, ang, L = dw
        if d > 55: continue
        n = 1 if b["area"] < 400 else 2 if b["area"] < 1200 else 3
        if b["area"] < 150: n = 0
        for k in range(n):
            t = r.uniform(-.35, .35) * L
            off = r.uniform(3.4, 6.0)
            x, y = mid + np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))]) * t + nrm * off
            if _cls(sf, x, y) in ("building", "carriageway", "water", "cut"): continue
            if R.in_lane(x, y):
                p = R.push_out(x, y)
                if p is None: continue
                x, y = p
            yield "vehicles/" + r.choice(_CARS), round(x, 2), round(y, 2), round(_z(sf, x, y) + .02, 2), round(ang + (180 if r.random() < .5 else 0), 1), 1.0
    # waste containers at two sheds, bins and bags beside them
    big = [b for b in S["bs"] if b["area"] > 700]
    for b in big[:2]:
        dw = _door(b, rl)
        if not dw: continue
        d, mid, nrm, ang, L = dw
        side = 1 if r.random() < .5 else -1
        x, y = mid + np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))]) * side * L * .42 + nrm * 2.6
        if _cls(sf, x, y) in ("building", "carriageway", "water") or R.in_lane(x, y): continue
        yield "furniture/container" if r.random() < .6 else "furniture/container_green", round(x, 2), round(y, 2), round(_z(sf, x, y), 2), round(ang, 1), 1.0
        for k in range(r.randint(1, 2)):
            tx, ty = x + r.uniform(-1.6, 1.6), y + nrm[1] * 0 + r.uniform(-1.6, 1.6)
            if _cls(sf, tx, ty) not in ("building", "carriageway", "water") and not R.in_lane(tx, ty):
                yield "furniture/trashbag", round(tx, 2), round(ty, 2), round(_z(sf, tx, ty), 2), round(r.uniform(0, 360), 1), r.uniform(.8, 1.2)
    for k in range(3):
        x, y = r.uniform(-4195, -4005), r.uniform(1805, 1995)
        c = _cls(sf, x, y)
        if c in ("building", "carriageway", "water", "cut") or R.in_lane(x, y): continue
        yield "furniture/bin_steel", round(x, 2), round(y, 2), round(_z(sf, x, y), 2), round(r.uniform(0, 360), 1), 1.0
    # lane lights along the roads, on the free side, never two within 35 m
    lit = []
    for line, w in rl:
        for i in range(max(2, int(line.length / 55))):
            if len(lit) >= 5: break
            s = line.length * (i + .5) / max(2, int(line.length / 55))
            p = line.interpolate(s); t0 = line.interpolate(max(0, s - 1)); t1 = line.interpolate(min(line.length, s + 1))
            dx, dy = t1.x - t0.x, t1.y - t0.y; nl = math.hypot(dx, dy) or 1
            nx, ny = -dy / nl, dx / nl
            for side in (1, -1):
                x, y = p.x + nx * side * (w / 2 + 1.7), p.y + ny * side * (w / 2 + 1.7)
                c = _cls(sf, x, y)
                if c in ("building", "carriageway", "water", "cut") or R.in_lane(x, y): continue
                if any(math.hypot(x - a, y - b) < 35 for a, b in lit): continue
                z = float(ground(x, y)) + (.13 if c == "pavement" else .04)
                yield "lights/lamp_conc" if r.random() < .5 else "lights/lamp_steel", round(x, 2), round(y, 2), round(z, 2), round(math.degrees(math.atan2(-ny * side, -nx * side)), 1), 1.0
                lit.append((x, y))
                break
    # hydrant and info board by the lane, small cabinets just outside the substation fence
    for key, x, y, rot in (("furniture/hydrant", -4096.5, 1826.0, 0.0),
                           ("furniture/info_board", -4128.0, 1961.0, 215.0)):
        if _free(sf, x, y, 1.0):
            yield key, round(x, 2), round(y, 2), round(_z(sf, x, y), 2), rot, 1.0
    for k in range(2):
        x, y = -4079.5 + k * 2.6, 1816.0
        if _free(sf, x, y, .8):
            yield "furniture/cabinet_s", round(x, 2), round(y, 2), round(_z(sf, x, y), 2), 90.0, 1.0