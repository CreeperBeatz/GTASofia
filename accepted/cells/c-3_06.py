"""c-3_06 (Боряна / Маньово бърдо / Драгоман, Ovcha kupel south):
worn slab paths from the Боряна shop blocks to the pavement, gravel tracks to the
old house doors on Драгоман and Маньово бърдо, clothes lines, benches by the
supermarket and the bus shelter, a table in the yard behind Боряна 36."""
import math
import shapely
from shapely.geometry import Point, LineString, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as R

PATHS = [("w174766008", "Боряна"), ("w174767232", "Боряна"), ("w174767233", "Боряна"),
         ("w174767243", "Боряна"), ("w174765930", "Боряна"), ("w1307071978", "Маньово бърдо"),
         ("w437363127", "Маньово бърдо"), ("w174767231", "Маньово бърдо")]
HOUSE_PATHS = ["w437363111", "w437363102", "w174767236", "w174767237", "w174767239",
               "w437363100", "w437363084", "w174767235", "m1770419789", "w437363126", "w437363095"]
BENCHES = [("w174766008", ("Боряна",)), ("w174767232", ("Боряна",)), ("w174767233", ("Боряна",))]
WALK = ("yard", "grass", "bare", "parking", "path_unpaved")
CLOTH = ["#b7c3cc", "#d7b6ad", "#93a08e", "#c9c2b2", "#7d8fa3", "#c8b87f", "#a8b0bc", "#c2a878"]
MAX_LINES = 4

_C = {}
def _ctx(cell):
    c = _C.get(cell)
    if c is None:
        sf = surfaces(cell)
        preps = [(k, v) for k, v in sf.items() if v is not None and not v.is_empty]
        for _, g in preps: shapely.prepare(g)
        bx = SBox(*D.cells[cell]["bounds"])
        inner = bx.buffer(-2.5)
        hs = [b.poly() for b in D.buildings if bx.buffer(30).intersects(b.poly())]
        for g in hs: shapely.prepare(g)
        c = _C[cell] = (preps, inner, hs)
    return c

def _surf(preps, x, y):
    p = Point(x, y)
    for k, g in preps:
        if g.contains(p): return k
    return None

def _track(m, preps, inner, b, roads, r, mat, width, maxl, dz, tint=None):
    cands = [e for e in b.edges if e.get("road") in roads and e["len"] > 4]
    if not cands: return
    e = max(cands, key=lambda e: e["len"])
    p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
    n = e["normal"]
    t = r.uniform(.3, .7)
    sx, sy = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
    pts, d = [(sx, sy)], 0.
    while d < maxl:
        x, y = sx + n[0] * (d + .7), sy + n[1] * (d + .7)
        if not inner.contains(Point(x, y)) or _surf(preps, x, y) not in WALK: break
        pts.append((x, y)); d += .7
    if len(pts) < 3: return
    line = LineString(pts)
    m.drape("gravel", line.buffer(width / 2 + .4, cap_style=1), dz - .02, 3., "#d8d2c6")
    m.drape(mat, line.buffer(width / 2, cap_style=1), dz, 2., tint)

def _line(m, x, y, ang, ln, r):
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

def _clothes_lines(m, cell, preps, inner, hs):
    made = 0
    houses = [b for b in D.buildings if b.cell == cell and b.levels <= 2 and (b.year_est or 9999) <= 1985]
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
            break
    return made

def build(cell, m, lod):
    if lod: return
    preps, inner, hs = _ctx(cell)
    for bid, road in PATHS:
        b = D.by_id.get(bid)
        if b: _track(m, preps, inner, b, (road,), rng(bid, "track"), "paving_slab", 1.5, 11., .10, "#c9c4ba")
    names = tuple(r["tags"]["name"] for r in D.in_cell("roads", cell) if r.get("tags", {}).get("name"))
    for bid in HOUSE_PATHS:
        b = D.by_id.get(bid)
        if b: _track(m, preps, inner, b, names, rng(bid, "htrack"), "soil", 1.1, 5., .10, "#cfc0a4")
    _clothes_lines(m, cell, preps, inner, hs)
    # a worn square in front of the supermarket, Боряна 36
    b = D.by_id.get("w174766008")
    if b:
        r = rng("w174766008", "plaza")
        cands = [e for e in b.edges if e.get("road") == "Боряна" and e["len"] > 10]
        for e in cands:
            p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            n = e["normal"]
            sx, sy = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            x, y = sx + n[0] * 2.6, sy + n[1] * 2.6
            if _surf(preps, x, y) in WALK:
                g = LineString([(sx, sy), (x, y)]).buffer(e["len"] / 2 - 1, cap_style=1)
                m.drape("paving_slab", g.intersection(SBox(*D.cells[cell]["bounds"])), .09, 2., "#c6c1b6")
                break

def place(cell):
    preps, inner, hs = _ctx(cell)
    for bid, roads in BENCHES:
        b = D.by_id.get(bid)
        if not b: continue
        r = rng(bid, "bench")
        cands = [e for e in b.edges if e.get("road") in roads and e["len"] > 6]
        if not cands: continue
        e = max(cands, key=lambda e: e["len"])
        p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        n = e["normal"]
        for off in (1.6, 2.2, 2.8, 3.4, 4.2):
            x, y = (p[0] + q[0]) / 2 + n[0] * off, (p[1] + q[1]) / 2 + n[1] * off
            if not inner.contains(Point(x, y)): continue
            surf = _surf(preps, x, y)
            if surf not in ("pavement", "path_paved", "yard"): continue   # the shop blocks front onto their forecourt, not a pavement
            if R.in_lane(x, y, .4) or any(g.distance(Point(x, y)) < 1.2 for g in hs): continue
            yield "furniture/bench_iron" if r.random() < .5 else "furniture/bench", x, y, \
                  ground(x, y) + (.06 if surf == "yard" else .13), \
                  math.degrees(math.atan2(n[1], n[0])) + r.uniform(-6, 6), r.uniform(.92, 1.05)
            break
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell: continue
        r = rng(round(p["x"]), round(p["y"]), "stopbench")
        done = False
        for a in range(0, 360, 24):
            if done: break
            for off in (2.5, 3.5, 4.5):
                x = p["x"] + math.cos(math.radians(a)) * off
                y = p["y"] + math.sin(math.radians(a)) * off
                if not inner.contains(Point(x, y)): continue
                if _surf(preps, x, y) not in ("pavement", "path_paved"): continue
                if R.in_lane(x, y, .4): continue
                yield "furniture/bench_iron", x, y, ground(x, y) + .13, a + 90. + r.uniform(-8, 8), 1.
                done = True
                break
    # a table and a bench in the yard behind Боряна 36 / 32
    b = D.by_id.get("w174766008")
    if b:
        r = rng("w174766008", "yard")
        edges = [e for e in b.edges if e.get("road") in ("Маньово бърдо", "Народен герой")]
        edges.sort(key=lambda e: -e["len"])
        for e in edges[:3]:
            p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            n = e["normal"]
            for off in (9., 12., 15.):
                x, y = (p[0] + q[0]) / 2 + n[0] * off, (p[1] + q[1]) / 2 + n[1] * off
                if not inner.contains(Point(x, y)): continue
                if _surf(preps, x, y) not in ("yard", "grass"): continue
                if R.in_lane(x, y, .8) or any(g.distance(Point(x, y)) < 2.5 for g in hs): continue
                z = ground(x, y) + .06
                yield "furniture/picnic_table", x, y, z, r.uniform(0, 180), 1.
                a = r.uniform(0, 2 * math.pi)
                yield "furniture/bench", x + math.cos(a) * 2.2, y + math.sin(a) * 2.2, ground(x, y) + .06, math.degrees(a) + 180., 1.
                return