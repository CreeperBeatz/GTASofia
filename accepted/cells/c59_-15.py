"""c59_-15, Gorublyane North: a self-built suburb on Pavel Krasov / Shindra / B.N. Kovachev /
Hancheto. Old village houses (1954-85) with deep yards, garage rows, small shops. The generic
modules leave the plots as open lawn; here the plots get what every Bulgarian suburb has:
low front fences with a gate and a gravel drive, clothes lines, two little truck gardens on
the open corners, and worn earth where people actually walk.

build(cell, m, lod): lod 0 fences/gardens (<= 30k tris), lod 1 nothing.
place(cell): a few shrubs by gates.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, box as sbox
from ks import D, Wall, ground, rng, surfaces, cell_box
import ks.roads as RO

# ---- named sizes (metres)
FENCE_H = {"bars": 1.15, "plank": 1.5, "wall": 0.9, "wire": 1.25}
POST_STEP = 2.4           # between concrete posts
GATE_W = 3.0              # drive gate
GATE_POST = 0.16
DRIVE_W = 3.2             # gravel drive width
FENCE_SET = 0.35          # fence stands this far outside the pavement / road edge
YARD_MIN = 2.5            # need this much room between house and road to fence
YARD_MAX = 26.0
CLOTH = 2.2               # clothes-line pole height
PLOT = (14.0, 9.0)        # truck garden size (long, short)

POST_COL = "#a5a199"      # concrete post
BAR_COLS = ["#6d7073", "#7c6a54", "#5e6970", "#8b8274"]
PLANK_COLS = ["#a08a68", "#96826a", "#ab9573", "#8f7c62"]
WALL_COLS = ["#d8cfb8", "#cfc6ae", "#e0d6c0", "#c9bfa8"]
WIRE_COL = "#77716a"
GRAVEL = "#b9b3a6"
SOIL_TINT = ("#d9d4cc", "#cfc9c0")          # very light tints: soil keeps its natural russet, just muted
CROP_COL = "#b3bf9f"                        # light tint over the grass texture: dusty vegetable rows
RIDGE = "#6d5c48"


def _ccw(r):
    a = sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))
    return r if a > 0 else r[::-1]


def _front_edge(b):
    """(p, q, outward unit normal, length, road_dist) of the edge that faces the nearest street."""
    es = [e for e in b["edges"] if e.get("road") and e.get("road_dist")]
    if not es: return None
    e = min(es, key=lambda e: e["road_dist"])
    R = _ccw(b["ring"]); i = e["i"] % len(R)
    p, q = np.asarray(R[i], float), np.asarray(R[(i + 1) % len(R)], float)
    d = q - p; L = float(np.hypot(*d))
    if L < 1.2: return None
    n = np.array([d[1], -d[0]]) / L
    c = np.asarray(b["centre"], float)[:2]
    mid = (p + q) / 2
    if np.linalg.norm(mid + n - c) < np.linalg.norm(mid - c): n = -n     # outward
    return p, q, n, L, e["road_dist"]


def _scan(mid, n, hard, t0=.3, t1=YARD_MAX, step=.4):
    """First transition of the hard strip (pavement+carriageway) along n from mid:
    ('in', t) hard starts ahead, ('out', t) hard ends ahead, None if no change."""
    prev = None; t = t0
    while t <= t1:
        h = hard.contains(Point(*(mid + n * t)))
        if prev is not None and h != prev: return ("in" if h else "out"), t - step / 2
        prev = h; t += step
    return None


def _plot_fences(b, hard, lane, built, bx):
    """Fence runs for one building: a list of (p1, p2) 2D points, each a straight segment that
    stays out of the road, the pavements and every building. The gate goes at the middle of the
    whole front, if a run covers it."""
    fe = _front_edge(b)
    if not fe: return None, None, None, None
    p, q, n, L, rd = fe
    d = (q - p) / L
    mid = (p + q) / 2
    # robust offset: scan at five places along the edge, take the median
    ts = []
    for s in (.1, .3, .5, .7, .9):
        m2 = p + d * (L * s)
        h0 = hard.contains(Point(*(m2 + n * .3)))
        res = _scan(m2, n, hard, .3, 8 if h0 else YARD_MAX)
        if res is None: continue
        kind, t = res
        if h0:
            if kind != "out": continue
            ts.append(t + FENCE_SET)
        else:
            if kind != "in": continue
            ts.append(t - FENCE_SET)
    if len(ts) < 3: return None, None, None, None
    t = float(np.median(ts))
    if not (YARD_MIN <= t <= 16.0): return None, None, None, None
    # ends of the line, extended past the corners but pulled back out of road and neighbours
    gate_pt = p + d * (L / 2) + n * t
    def ok(pt):
        if hard.contains(Point(*pt)) or lane.contains(Point(*pt)): return False
        return not any(g.buffer(-.3).contains(Point(*pt)) for _, g in built)
    runs = []
    cur = None
    for k in range(int(L / .8) + 1):
        s = min(k * .8, L)
        pt = p + d * s + n * t
        if ok(pt):
            if cur is None: cur = [s, s]
            else: cur[1] = s
        else:
            if cur and cur[1] - cur[0] >= 2.5: runs.append(cur)
            cur = None
    if cur and cur[1] - cur[0] >= 2.5: runs.append(cur)
    if not runs: return None, None, None, None
    # grow each run a little where there is room (past the house corners)
    out = []
    for s0, s1 in runs:
        while s0 > -1.4 and ok(p + d * (s0 - .3) + n * t): s0 -= .3
        while s1 < L + 1.4 and ok(p + d * (s1 + .3) + n * t): s1 += .3
        a = p + d * s0 + n * t; c = q + d * (s1 - L) + n * t
        lo, hi = np.asarray(bx[:2], float), np.asarray(bx[2:], float)
        if min(a[0], c[0]) < lo[0] + 1 or max(a[0], c[0]) > hi[0] - 1 or \
           min(a[1], c[1]) < lo[1] + 1 or max(a[1], c[1]) > hi[1] - 1: continue
        out.append((a, c))
    if not out: return None, None, None, None
    return out, gate_pt, n, t


def _fence_run(m, a, b, kind, r, gate=None):
    """One straight fence from a to b, optionally with a gate gap at absolute distance `gate`
    along a->b; a, b are 2D points."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    u = b - a; L = float(np.hypot(*u))
    if L < 1.5: return
    u = u / L
    h = FENCE_H[kind]
    segs = [(0.0, L)]
    if gate is not None and .4 < gate < L - .4:
        g0, g1 = gate - GATE_W / 2, gate + GATE_W / 2
        segs = [(0.0, g0), (g1, L)]
    posts = []
    for s0, s1 in segs:
        k = max(1, round((s1 - s0) / POST_STEP))
        posts += [s0 + (s1 - s0) * j / k for j in range(k + 1)]
    if len(segs) == 2: posts += [segs[0][1] - .1, segs[1][0] + .1]
    for s in sorted(set(round(s, 2) for s in posts)):
        pt = a + u * s
        zg = ground(pt[0], pt[1])
        m.box("concrete", (pt[0], pt[1], zg + (h + .12) / 2), (GATE_POST, GATE_POST, h + .12),
              math.degrees(math.atan2(u[1], u[0])), POST_COL, bottom=False)
    if kind == "bars":
        c = r.choice(BAR_COLS)
        for s0, s1 in segs:
            pt, qt = a + u * s0, a + u * s1
            zg, zq = ground(*pt), ground(*qt)
            for hh in (.18, h - .06):
                m.tube("metal", [(pt[0], pt[1], zg + hh), (qt[0], qt[1], zq + hh)], .016, 4, c)
            s = s0 + .16
            v = np.array([-u[1], u[0]]) * .007
            while s < s1 - .1:
                pt = a + u * s; zg = ground(pt[0], pt[1])
                m.quad("metal", (pt[0] - v[0], pt[1] - v[1], zg + .16), (pt[0] + v[0], pt[1] + v[1], zg + .16),
                       (pt[0] + v[0], pt[1] + v[1], zg + h - .04), (pt[0] - v[0], pt[1] - v[1], zg + h - .04), c)
                s += .32
    elif kind == "plank":
        c = r.choice(PLANK_COLS)
        for s0, s1 in segs:
            pt, qt = a + u * s0, a + u * s1
            z0, z1 = ground(*pt), ground(*qt)
            for k in range(4):
                v0 = .12 + k * .34; v1 = v0 + .30
                m.quad("wood", (pt[0], pt[1], z0 + v0), (qt[0], qt[1], z1 + v0),
                       (qt[0], qt[1], z1 + v1), (pt[0], pt[1], z0 + v1), c)
    elif kind == "wall":
        c = r.choice(WALL_COLS)
        for s0, s1 in segs:
            pt, qt = a + u * s0, a + u * s1
            zg = (ground(*pt) + ground(*qt)) / 2
            Ls = s1 - s0
            w = Wall(pt, qt, zg, zg + h)
            m.block("plaster", w, 0, 0, Ls, h, -.11, .11, c)
            m.block("concrete", w, 0, h, Ls, .07, -.17, .17, "#b3aea4")
    elif kind == "wire":
        for s0, s1 in segs:
            pt, qt = a + u * s0, a + u * s1
            z0, z1 = ground(*pt), ground(*qt)
            for hh in (.45, .82, h - .05):
                m.tube("metal_dark", [(pt[0], pt[1], z0 + hh), (qt[0], qt[1], z1 + hh)], .011, 3, WIRE_COL)


def _drive(m, gate_pt, n, t):
    """Gravel drive across the front yard, from the house apron to the gate."""
    g0 = gate_pt - n * max(t - .5, .6)                # at the plinth apron
    g1 = gate_pt + n * .12                            # just past the fence
    w = DRIVE_W / 2
    u = np.array([-n[1], n[0]])
    ring = [g0 - u * w, g0 + u * w, g1 + u * w, g1 - u * w]
    m.drape("gravel", Polygon(ring), dz=.075, step=2, color=GRAVEL)


def _garden_clutter(m, b, n, t, r, built):
    """Clothes line with a sheet or two, in the side yard of one house."""
    c = np.asarray(b["centre"], float)[:2]
    u = np.array([-n[1], n[0]])
    for _ in range(4):
        spot = c + u * r.choice([-1, 1]) * r.uniform(3.5, 6.5) - n * r.uniform(t * .3, t * .65)
        if RO.in_lane(*spot) or any(g.contains(Point(*spot)) for _, g in built): continue
        if shapely.distance(Point(*spot), shapely.MultiPoint(list(map(tuple, _ccw(b["ring"]))))) < 1.2: continue
        a = spot - u * r.uniform(1.6, 2.4); bb = spot + u * r.uniform(1.6, 2.4)
        if any(g.contains(Point(*q)) for q in (a, bb) for _, g in built): continue
        za, zb = ground(*a) + CLOTH, ground(*bb) + CLOTH
        for pt, z in ((a, za), (bb, zb)):
            m.tube("metal", [(pt[0], pt[1], ground(*pt)), (pt[0], pt[1], z)], .028, 5, "#8b8f92")
        m.tube("metal_dark", [(a[0], a[1], za), ((a[0] + bb[0]) / 2, (a[1] + bb[1]) / 2, (za + zb) / 2 - .16),
                              (bb[0], bb[1], zb)], .006, 3, "#6a6e70")
        for k in range(r.randint(1, 3)):
            s = .3 + .4 * k
            x = a[0] + (bb[0] - a[0]) * s; y = a[1] + (bb[1] - a[1]) * s
            z = za + (zb - za) * s - .16
            col = r.choice(["#c8c4ba", "#aeb6ba", "#c4b8a4", "#93a0a8"])
            ll = r.uniform(.7, 1.0); v = u * .012
            m.quad("fabric", (x - v[0], y - v[1], z), (x + v[0], y + v[1], z),
                   (x + v[0], y + v[1], z - ll), (x - v[0], y - v[1], z - ll), col)
        return


def _truck_garden(m, cx, cy, ang, r, hard):
    """A little fenced vegetable plot: soil, ridges, post-and-wire fence."""
    L, W = PLOT
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    u = np.array([c, s]); v = np.array([-s, c])
    C = np.array([cx, cy], float)
    ring = [C + u * a + v * b for a, b in ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))]
    if any(hard.contains(Point(*p)) for p in ring): return
    zg = ground(cx, cy)
    m.prism("soil", [tuple(p) for p in ring], zg - .15, zg + .12, color=r.choice(SOIL_TINT))
    for k in range(4):                                       # ridges along the long side
        off = -W / 2 + (k + .5) * W / 4
        a = C + v * off - u * (L / 2 - .8); b = C + v * off + u * (L / 2 - .8)
        m.box("soil", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, ground(*a) + .22),
              (float(np.hypot(*(b - a))), .34, .2), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), RIDGE, bottom=False)
        s = .7                                              # little vegetable rows on each ridge
        while s < math.dist(a, b) - .7:
            pt = a + (b - a) * (s / math.dist(a, b)) + v * r.uniform(-.1, .1)
            if r.random() > .12:
                m.box("grass", (pt[0], pt[1], ground(*pt) + .36),
                      (r.uniform(.42, .62), r.uniform(.34, .48), r.uniform(.16, .26)),
                      math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) + r.uniform(-14, 14), CROP_COL, bottom=False)
            s += r.uniform(.8, 1.2)
    for i in range(4):                                       # low post + two wires
        a, b = ring[i], ring[(i + 1) % 4]
        k = max(1, round(math.dist(a, b) / 2.6))
        pts = []
        for j in range(k + 1):
            p = a + (b - a) * j / k
            zg = ground(*p)
            m.box("wood", (p[0], p[1], zg + .4), (.09, .09, .8), 0, "#9c8a6c", bottom=False)
            pts.append((p[0], p[1], zg))
        for j in range(k):
            for dz in (.72, .42):
                m.tube("metal_dark", [(pts[j][0], pts[j][1], pts[j][2] + dz),
                                      (pts[j + 1][0], pts[j + 1][1], pts[j + 1][2] + dz)], .009, 3, WIRE_COL)


def build(cell, m, lod):
    if lod > 0: return                              # nothing at distance
    sf = surfaces(cell)
    parts = [sf[k] for k in ("pavement", "carriageway") if sf.get(k) is not None and not sf[k].is_empty]
    hard = shapely.union_all(parts) if parts else Polygon(); shapely.prepare(hard)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in RO.drivable() if not r["tunnel"] and not r["bridge"]])
    shapely.prepare(lane)
    bx = cell_box(cell).bounds
    houses = [b for b in D.in_cell("buildings", cell)
              if b.get("kind") not in ("shed", "garage", "garages", "warehouse", "carport")]
    built = [(b["id"], Polygon(_ccw(b["ring"]))) for b in D.in_cell("buildings", cell)]
    fenced = 0
    for b in sorted(houses, key=lambda b: b["id"]):
        if fenced >= 26: break
        rr = rng(b["id"], "fence")
        runs, gate_pt, n, t = _plot_fences(b, hard, lane, built, bx)
        if not runs: continue
        kind = rr.choice(["bars", "bars", "bars", "plank", "wall", "wire"])
        gate_covered = False
        for a, c in runs:
            g = None
            u = np.asarray(c) - np.asarray(a); L = float(np.hypot(*u))
            if L > 1e-6 and gate_pt is not None:
                s = float(np.dot(np.asarray(gate_pt) - np.asarray(a), u / L))
                if .4 < s < L - .4:
                    g = s; gate_covered = True
            _fence_run(m, a, c, kind, rr, gate=g)
        if gate_covered: _drive(m, gate_pt, n, t)
        if rr.random() < .4: _garden_clutter(m, b, n, t, rr, built)
        fenced += 1
    # two little truck gardens on the open corners
    _truck_garden(m, 10166, -4584, 12, rng(cell, "g1"), hard)
    _truck_garden(m, 10181, -4405, 3, rng(cell, "g2"), hard)
    # worn earth from the bus stop towards the shops: the shortcut people take
    m.drape("soil", Polygon([(10060.6, -4432.8), (10061.8, -4432.4), (10057.6, -4424.2), (10056.4, -4424.6)]),
            dz=.07, step=2, color=rng(cell, "path").choice(SOIL_TINT))


def place(cell):
    """Shrubs by a few gates."""
    sf = surfaces(cell)
    parts = [sf[k] for k in ("pavement", "carriageway") if sf.get(k) is not None and not sf[k].is_empty]
    hard = shapely.union_all(parts) if parts else Polygon(); shapely.prepare(hard)
    bx = D.cells[cell]["bounds"]
    built = [Polygon(_ccw(b["ring"])) for b in D.in_cell("buildings", cell)]
    shapely.prepare(built[0]) if built else None
    r = rng(cell, "shrubs")
    for b in sorted([x for x in D.in_cell("buildings", cell) if x.get("kind") in ("house", "apartments")], key=lambda b: b["id"]):
        if r.random() > .35: continue
        fe = _front_edge(b)
        if not fe: continue
        p, q, n, L, rd = fe
        mid = (p + q) / 2
        side = r.choice([-1, 1])
        u = np.array([-n[1], n[0]])
        for k in (2.0, 4.2):
            pt = mid + u * side * r.uniform(k - .6, k + .6) + n * r.uniform(1.2, 2.2)
            if hard.contains(Point(*pt)) or RO.in_lane(*pt): continue
            if any(g.contains(Point(*pt)) for g in built): continue
            if pt[0] < bx[0] + 1.5 or pt[0] > bx[2] - 1.5 or pt[1] < bx[1] + 1.5 or pt[1] > bx[3] - 1.5: continue
            yield "trees/" + ("shrub" if r.random() < .7 else "shrub_b"), float(pt[0]), float(pt[1]), \
                float(ground(*pt) + .06), float(r.uniform(0, 360)), float(r.uniform(.7, 1.15))