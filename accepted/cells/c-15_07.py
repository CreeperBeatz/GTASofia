"""c-15_07 (Gorna banya NE, along Обзор / Вечерница): streets, front yards and driveways.

From the map data: a gravel driveway from the lane to most houses, worn dirt paths to the door,
low front-garden fences (metal posts + rails, or a masonry strip) with a gap where the driveway
crosses, concrete aprons at the garages, a paved forecourt at the corner shop and the apartment
block, garden fruit trees / thuja / spruce in the front and back yards, street trees on 646-та,
Роза, Мак, Обзор, Вечерница and Каменица (the data has no tree points at all here), bus stop
signs and a few cars parked in the front yards. lod1 keeps only the cheap ground drapes.
Standalone: no imports from other cell files.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as RO

CELL = "c-15_07"
X0, Y0, X1, Y1 = -4800.0, -200.0, -4600.0, 0.0
BOX = SBox(X0, Y0, X1, Y1)
NEAR = BOX.buffer(30)
STREET = ["646-та", "Роза", "Мак", "Обзор", "Вечерница", "Каменица"]   # streets that get street trees here
GARDEN_P = .45                                   # share of houses with garden trees

NOM = {"lime": 16.2, "ash": 15.8, "maple": 12.7, "ash_b": 13.0, "chestnut": 15.4, "birch": 14.4,
       "fruit": 5.5, "spruce": 18.2, "thuja": 5.8, "shrub": 2.0}
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13, "path_unpaved": .02,
      "grass": .06, "wood": .06, "playground": .06, "pitch": .06, "flowerbed": .06}
SKIP = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway", "pitch", "playground", "parking")
PAVK = ("pavement", "path_paved", "steps")

FENCE_C = ["#414b3e", "#6b6f66", "#7c5a44", "#3c4038", "#4a5248"]     # metal fencing, muted
WALL_C = ["#b0a894", "#a99d87", "#bcb4a0"]                            # low masonry
CARS = ["hatch", "logan", "wagon", "compact", "saloon", "punto"]
TREES = ["lime", "ash", "maple", "ash_b", "chestnut", "birch"]
TREES_W = [.30, .18, .20, .14, .10, .08]

_C = {}


def _roads():
    if "roads" not in _C:
        out = []
        for r in D.roads:
            if len(r.get("pts") or []) < 2 or r.get("bridge") or r.get("tunnel"): continue
            out.append((r, LineString([p[:2] for p in r["pts"]]), (r.get("tags") or {}).get("name") or r.get("name") or ""))
        _C["roads"] = out
    return _C["roads"]


def _near(mid, name):
    """Nearest record of road `name` to mid: (distance, record, line, name)."""
    best = None
    for r, ln, nm in _roads():
        if nm != name: continue
        d = ln.distance(Point(mid))
        if best is None or d < best[0]: best = (d, r, ln, nm)
    return best


def _near_any(x, y):
    best = None
    for r, ln, nm in _roads():
        d = ln.distance(Point(x, y))
        if best is None or d < best[0]: best = (d, r, ln, nm)
    return best


def _hs():
    if "hs" not in _C:
        ps = [b.poly() for b in D.buildings if b.poly().intersects(NEAR)]
        _C["hs"] = shapely.union_all(ps) if ps else Point(1e9, 1e9)
        shapely.prepare(_C["hs"])
    return _C["hs"]


def _uni(sf, keys):
    g = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
    return shapely.union_all(g) if g else None


def _house(b):
    return b["kind"] not in ("shed", "garage", "garages", "carport", "roof", "retail", "warehouse", "industrial", "construction", "kiosk")


def _flat(b):
    return b["kind"] == "apartments" or (b.get("cad") or {}).get("use") in (110, 120)


def front(b):
    """The edge closest to a road: dict with edge, record, q (road point), u (road->house), v (along street),
    mid (wall point), L (edge length), g (wall line to road edge), d (wall to road point), w2 (half width)."""
    cx, cy = b["centre"]
    best = None
    for e in b["edges"]:
        nm = e.get("road")
        if not nm or e.get("party", 0) > .5: continue
        ring = b["ring"]
        p, q = ring[e["i"] % len(ring)], ring[(e["i"] + 1) % len(ring)]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2); L = math.dist(p, q)
        nr = _near(mid, nm)
        if nr is None: continue
        g = nr[0] - nr[1]["width"] / 2
        key = (round(g, 1), -L)
        if best is None or key < best[0]: best = (key, e, nr, mid, L, g)
    if best is None: return None
    _, e, nr, mid, L, g = best
    ln = nr[2]
    qp = ln.interpolate(ln.project(Point(mid)))
    q = (qp.x, qp.y)
    dd = math.dist(mid, q) or 1.0
    u = ((mid[0] - q[0]) / dd, (mid[1] - q[1]) / dd)
    if (mid[0] - cx) * u[0] + (mid[1] - cy) * u[1] < 0:                    # sanity: u points away from the centroid
        u = (-u[0], -u[1]); q = (mid[0] - u[0] * dd, mid[1] - u[1] * dd)
    return {"e": e, "r": nr[1], "q": q, "u": u, "v": (-u[1], u[0]), "mid": mid, "L": L, "g": g, "d": dd, "w2": nr[1]["width"] / 2}


def _back_edge(b):
    """Edge farthest from any road: (mid, L, u outward, v)."""
    cx, cy = b["centre"]
    best = None
    for e in b["edges"]:
        ring = b["ring"]
        p, q = ring[e["i"] % len(ring)], ring[(e["i"] + 1) % len(ring)]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2); L = math.dist(p, q)
        if L < 3: continue
        d = min(ln.distance(Point(mid)) for (_, ln, _) in _roads())
        if best is None or d > best[0]: best = (d, mid, L)
    if best is None: return None
    _, mid, L = best
    u = (mid[0] - cx, mid[1] - cy); n = math.hypot(*u) or 1.0
    u = (u[0] / n, u[1] / n)
    return mid, L, u, (-u[1], u[0])


def _driveway(f):
    if not (1.3 < f["g"] < 11.3): return None
    u, v, mid, q, w2 = f["u"], f["v"], f["mid"], f["q"], f["w2"]
    a = (mid[0] + u[0] * .05, mid[1] + u[1] * .05)
    bpt = (q[0] + u[0] * (w2 + .35), q[1] + u[1] * (w2 + .35))
    hw = 1.4
    ring = [(a[0] - v[0] * hw, a[1] - v[1] * hw), (a[0] + v[0] * hw, a[1] + v[1] * hw),
            (bpt[0] + v[0] * hw, bpt[1] + v[1] * hw), (bpt[0] - v[0] * hw, bpt[1] - v[1] * hw)]
    return Polygon(ring).intersection(BOX.buffer(1.8))


def _off(f):
    t = f["r"].get("tags") or {}
    return 2.7 if t.get("sidewalk") in ("yes", "separate", "both") else 1.7


def _layout(b):
    """Deterministic per-building street furniture plan (used by both build() and place())."""
    r = rng(b["id"], "street")
    o = {"f": front(b) if _house(b) and not _flat(b) else None, "drv": None, "fence": False, "path": False, "ps": 0.0}
    f = o["f"]
    if f is None: return o
    if 1.3 < f["g"] < 11.3 and r.random() < .8: o["drv"] = _driveway(f)
    if f["g"] > 2.3 and r.random() < .5: o["fence"] = True
    if f["g"] > 1.15 and r.random() < .55:
        o["path"] = True
        o["ps"] = r.uniform(2.2, 3.4) * r.choice((-1, 1)) if o["drv"] is not None else r.uniform(-.3, .3) * f["L"]
    return o


def _pathpoly(f, o):
    u, v, mid = f["u"], f["v"], f["mid"]
    s = o["ps"]
    t_end = f["d"] - (f["w2"] + _off(f) + .25) if o["fence"] else f["d"] - (f["w2"] + .15)
    if t_end < .7: return None
    ax, ay = mid[0] + v[0] * s, mid[1] + v[1] * s
    hw = .55
    ring = [(ax + v[0] * hw, ay + v[1] * hw), (ax - v[0] * hw, ay - v[1] * hw),
            (ax - v[0] * hw - u[0] * t_end, ay - v[1] * hw - u[1] * t_end),
            (ax + v[0] * hw - u[0] * t_end, ay + v[1] * hw - u[1] * t_end)]
    return Polygon(ring).intersection(BOX.buffer(1.8))


def _apron(b, f):
    """(material, polygon, dz, color) for garages, shops and apartment blocks, or None."""
    if f is None or f["g"] < 0: return None
    k = b["kind"]; use = (b.get("cad") or {}).get("use")
    if _flat(b): mat, dz, col, want = "paving", .12, None, 2.0
    elif k == "retail" or use in (200, 210, 220): mat, dz, col, want = "paving", .12, None, 2.6
    elif k in ("shed", "garage", "garages", "carport", "roof") or use in (180, 470): mat, dz, col, want = "concrete", .05, "#b5b0a4", 1.6
    else: return None
    dep = max(.5, min(want, f["g"] + .15))
    u, v, mid, L = f["u"], f["v"], f["mid"], f["L"]
    hw = L / 2 + .5
    ring = [(mid[0] + v[0] * hw, mid[1] + v[1] * hw), (mid[0] - v[0] * hw, mid[1] - v[1] * hw),
            (mid[0] - v[0] * hw - u[0] * dep, mid[1] - v[1] * hw - u[1] * dep),
            (mid[0] + v[0] * hw - u[0] * dep, mid[1] + v[1] * hw - u[1] * dep)]
    return mat, Polygon(ring).intersection(BOX.buffer(1.8)), dz, col


def _fence(m, f, o, r):
    hs = _hs()
    off = _off(f)
    q, u, v = f["q"], f["u"], f["v"]
    base = (q[0] + u[0] * (f["w2"] + off), q[1] + u[1] * (f["w2"] + off))
    L = f["L"] / 2 + 1.0
    gap = 1.9 if o["drv"] is not None else 0.0
    if o["path"]: gap = max(gap, abs(o["ps"]) + .95)
    step = .5
    n = max(2, int(2 * L / step))
    pts = []
    for i in range(n + 1):
        s = -L + i * step
        x = base[0] + v[0] * s; y = base[1] + v[1] * s
        pts.append(X0 - 1.2 <= x <= X1 + 1.2 and Y0 - 1.2 <= y <= Y1 + 1.2 and abs(s) >= gap
                   and not RO.in_lane(x, y, .25) and hs.distance(Point(x, y)) > .4)
    runs, cur = [], []
    for i, ok in enumerate(pts):
        if ok:
            s = -L + i * step
            cur.append((base[0] + v[0] * s, base[1] + v[1] * s))
        elif len(cur) >= 3:
            runs.append(cur); cur = []
    if len(cur) >= 3: runs.append(cur)
    masonry = r.random() < .3
    col = r.choice(WALL_C) if masonry else r.choice(FENCE_C)
    ang = math.degrees(math.atan2(v[1], v[0]))
    for run in runs:
        if masonry:
            i = 0
            while i < len(run) - 1:
                j = min(i + 4, len(run) - 1)
                (x0, y0), (x1, y1) = run[i], run[j]
                mx, my = (x0 + x1) / 2, (y0 + y1) / 2
                m.box("concrete", (mx, my, ground(mx, my) + .27), (math.dist((x0, y0), (x1, y1)) + .04, .17, .54), rot=ang, color=col)
                i = j
        else:
            posts = run[::4]
            if posts[-1] is not run[-1]: posts.append(run[-1])
            for (x, y) in posts:
                m.box("metal", (x, y, ground(x, y) + .53), (.09, .09, 1.06), color=col)
            for h in (.55, .95):
                tp = [(x, y, ground(x, y) + h) for (x, y) in run[::2]]
                if len(tp) >= 2: m.tube("metal", tp, .022, 4, color=col)


def build(cell, m, lod):
    for b in D.in_cell("buildings", cell):
        o = _layout(b)
        f = o["f"]
        if o["drv"] is not None:
            m.drape("gravel", o["drv"], .04, 2.0)
        if o["path"]:
            p = _pathpoly(f, o)
            if p is not None and not p.is_empty: m.drape("soil", p, .03, 2.0)
        ap = _apron(b, front(b)) if (not _house(b) or _flat(b) or b["kind"] in ("shed", "garage", "garages", "carport", "roof") or (b.get("cad") or {}).get("use") in (180, 470, 200, 210, 220)) else None
        if ap is not None and not ap[1].is_empty:
            m.drape(ap[0], ap[1], ap[2], 2.0, color=ap[3])
        if lod == 0 and o["fence"]:
            _fence(m, f, o, rng(b["id"], "fence"))


# ------------------------------------------------------------------ place()
def _tree_ok(x, y, hs, EX, drvU, placed, dtrees, margin):
    if not (X0 - 1 <= x <= X1 + 1 and Y0 - 1 <= y <= Y1 + 1): return False
    if RO.in_lane(x, y, .4): return False
    pt = Point(x, y)
    if hs.distance(pt) < margin: return False
    if drvU is not None and drvU.distance(pt) < .8: return False
    if EX is not None and EX.contains(pt): return False
    for (px, py) in dtrees:
        if (px - x) ** 2 + (py - y) ** 2 < 16: return False
    for (px, py) in placed:
        if (px - x) ** 2 + (py - y) ** 2 < 25: return False
    return True


def _ang(ln, s):
    t1 = ln.interpolate(max(s - 1, 0)); t2 = ln.interpolate(min(s + 1, ln.length))
    return math.degrees(math.atan2(t2.y - t1.y, t2.x - t1.x))


def place(cell):
    out = []
    hs = _hs()
    sf = surfaces(cell)
    EX = _uni(sf, SKIP); PAV = _uni(sf, PAVK)
    dtrees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == cell]
    drvs = [o["drv"] for b in D.in_cell("buildings", cell) if (o := _layout(b))["drv"] is not None]
    drvU = shapely.union_all([d for d in drvs if d is not None and not d.is_empty]) if drvs else None
    if drvU is not None: shapely.prepare(drvU)
    placed = []

    def zt(x, y):
        return float(ground(x, y)) + (.13 if PAV is not None and PAV.contains(Point(x, y)) else 0.0)

    # ---- street trees along the named streets (and the unnamed lanes w >= 4)
    for rec, ln, n2 in _roads():
        if not ln.intersects(BOX): continue
        if n2 not in STREET and not (n2 == "" and (rec.get("width") or 0) >= 4): continue
        nm = n2 or "lane"
        cnt = max(1, int(ln.length / 11.5))
        for i in range(cnt):
            r = rng("a31", cell, nm, rec["id"], i)
            s = (i + .5) / cnt * ln.length + r.uniform(-2, 2)
            p = ln.interpolate(min(max(s, 0), ln.length))
            w2 = rec["width"] / 2
            side = 1 if i % 2 == 0 else -1                      # alternate sides so the row is not one-sided
            nx, ny = -(ln.interpolate(min(s + 1, ln.length)).y - ln.interpolate(max(s - 1, 0)).y), \
                     (ln.interpolate(min(s + 1, ln.length)).x - ln.interpolate(max(s - 1, 0)).x)
            nn = math.hypot(nx, ny) or 1.0
            x = p.x + (-ny / nn) * side * (w2 + 2.3); y = p.y + (nx / nn) * side * (w2 + 2.3)
            if not _tree_ok(x, y, hs, EX, drvU, placed, dtrees, 1.6): continue
            name = r.choices(TREES, TREES_W)[0]
            h = r.uniform(7.5, 11.5)
            out.append(("trees/" + name, x, y, zt(x, y), r.uniform(0, 360), h / NOM[name] * r.uniform(.95, 1.05)))
            placed.append((x, y))

    # ---- garden trees: front yards and back yards
    for b in D.in_cell("buildings", cell):
        if not _house(b): continue
        r = rng(b["id"], "garden")
        if r.random() > GARDEN_P: continue
        o = _layout(b)
        spots = []
        f = o["f"]
        if f is not None and f["g"] > 2.8:
            for _ in range(2 if r.random() < .4 else 1):
                s = r.uniform(-.38, .38) * f["L"]
                t = r.uniform(1.7, max(1.9, f["g"] - 1.0))
                spots.append((f["mid"][0] + f["v"][0] * s - f["u"][0] * t, f["mid"][1] + f["v"][1] * s - f["u"][1] * t))
        be = _back_edge(b)
        if be is not None and r.random() < .75:
            mid, L, u, v = be
            s = r.uniform(-.35, .35) * L; t = r.uniform(1.6, 4.2)
            spots.append((mid[0] + u[0] * t + v[0] * s, mid[1] + u[1] * t + v[1] * s))
        for (x, y) in spots:
            if not _tree_ok(x, y, hs, EX, drvU, placed, dtrees, 1.5): continue
            name = r.choices(["fruit", "thuja", "spruce", "shrub"], [.45, .22, .15, .18])[0]
            h = {"fruit": r.uniform(3.4, 5.2), "thuja": r.uniform(2.4, 4.2), "spruce": r.uniform(5.0, 9.0), "shrub": r.uniform(1.3, 2.3)}[name]
            out.append(("trees/" + name, x, y, zt(x, y), r.uniform(0, 360), h / NOM[name] * r.uniform(.92, 1.08)))
            placed.append((x, y))

    # ---- bus stops: a sign post (all four here have no shelter), a bin where the data says so
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell: continue
        x, y = p["x"], p["y"]
        d, rec, ln, nm = _near_any(x, y)
        if RO.in_lane(x, y, .05):
            q2 = RO.push_out(x, y, .8)
            if q2 is None: continue
            x, y = q2
            if RO.in_lane(x, y, .05): continue
        s = ln.project(Point(x, y))
        r = rng("a31", "bus", cell, p.get("ref") or x, y)
        out.append(("furniture/bus_sign", x, y, zt(x, y), _ang(ln, s) + 90, 1.0))
        if (p.get("tags") or {}).get("bin") == "yes":
            a = math.radians(_ang(ln, s))
            bx, by = x + 1.4 * math.cos(a), y + 1.4 * math.sin(a)
            if not RO.in_lane(bx, by, .05):
                out.append(("furniture/bin_steel", bx, by, zt(bx, by), r.uniform(0, 360), 1.0))

    # ---- the two apartment blocks get a bench and a bin at the front
    for b in D.in_cell("buildings", cell):
        if not _flat(b): continue
        f = front(b)
        if f is None or f["g"] < 2.0: continue
        r = rng(b["id"], "stop")
        s = r.uniform(1.6, min(4.0, f["L"] * .3)) * r.choice((-1, 1))
        t = min(f["g"] - .9, 2.6)
        x = f["mid"][0] + f["v"][0] * s - f["u"][0] * t; y = f["mid"][1] + f["v"][1] * s - f["u"][1] * t
        pt = Point(x, y)
        if RO.in_lane(x, y, .3) or hs.distance(pt) < 1.2 or (EX is not None and EX.contains(pt)): continue
        rot = math.degrees(math.atan2(-f["u"][1], -f["u"][0]))
        out.append(("furniture/bench", x, y, zt(x, y), rot, 1.0))
        out.append(("furniture/bin_steel", x + f["v"][0] * 1.7, y + f["v"][1] * 1.7, zt(x + f["v"][0] * 1.7, y + f["v"][1] * 1.7), r.uniform(0, 360), 1.0))

    # ---- a few cars parked in the front yards, beside the driveways
    ncar = 0
    for b in D.in_cell("buildings", cell):
        if ncar >= 4: break
        o = _layout(b)
        if o["drv"] is None: continue
        r = rng(b["id"], "car")
        if r.random() >= .3: continue
        f = o["f"]
        s = r.uniform(-3.2, 3.2)
        x = f["q"][0] + f["u"][0] * (f["w2"] + r.uniform(2.2, 3.4)) + f["v"][0] * s
        y = f["q"][1] + f["u"][1] * (f["w2"] + r.uniform(2.2, 3.4)) + f["v"][1] * s
        pt = Point(x, y)
        if not (X0 <= x <= X1 and Y0 <= y <= Y1) or RO.in_lane(x, y, .05) or hs.distance(pt) < 2.4: continue
        if EX is not None and EX.contains(pt): continue
        d, rec, ln, nm = _near_any(f["q"])
        ncar += 1
        out.append(("vehicles/" + CARS[int(r.random() * len(CARS)) % len(CARS)], x, y, ground(x, y) + .05,
                    _ang(ln, ln.project(Point(f["q"]))) + r.uniform(-6, 6), 1.0))
    return out