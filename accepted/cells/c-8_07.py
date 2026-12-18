"""c-8_07: hospital campus (two public blocks) beside the new children's hospital site.

The map leaves a bare construction strip on the west and an empty yard in front of the
stripped hospital block: a real campus here has a hoarding along the site, a paved
apron and a row of parking in front of the entrance, wheel stops at the kerb and a few
seats under the windows. This file adds those; the red cross and entrances come from
gen/arch/public.py. Stands alone: helpers copied, nothing imported from other cell files.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box as SBox
from ks import D, ground, rng, surfaces, Wall
from ks import roads as R

CELL = "c-8_07"
BOX = (-3400, -200, -3200, 0)

HOARD_H = 2.2           # construction hoarding: sheet panels on posts
HOARD_STEP = 3.0
HOARD_C = "#64707a"     # faded steel-blue sheet
HOARD_POST = "#8f8b82"
WS_STOP = (1.6, .25, .12)   # wheel stop: length, width, height
WS_OFF = 4.4                 # wheel-stop row: metres out from the hospital wall
CAR_OFF = 2.4                # parked car centre, noses to the wall
APRON = 3.0                 # paved apron in front of the entrance wall

SF = None
def _sf():
    global SF
    if SF is None: SF = surfaces(CELL)
    return SF

def _cls(x, y):
    sf = _sf(); pt = Point(x, y)
    for k in ("building", "cut", "carriageway", "tram_bed", "water"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k in ("building", "cut", "carriageway", "tram_bed", "water"): continue
        if g is not None and shapely.covers(g, pt): return k
    return None

def _z(x, y): return float(ground(x, y)) + {"pavement": .13, "path_paved": .13, "yard": .06,
                                           "grass": .06, "wood": .06, "bare": .0}.get(_cls(x, y), 0.0)

def _road_wall(bid, mind=6.0):
    """(Wall, edge record) of the facade of a building that faces a road."""
    b = D.by_id[bid]; R2 = b["ring"]
    cands = [e for e in b["edges"] if e["party"] < .5 and e.get("road_dist", 99) < mind]
    if not cands: return None, None
    e = min(cands, key=lambda e: e.get("road_dist", 99))
    return Wall(R2[e["i"]], R2[(e["i"] + 1) % len(R2)], b.z0, b.z1), e

FENCE_H = 1.75
FENCE_STEP = 2.5
BAR_W = .035
BAR_STEP = .35
FENCE_C = "#4b554d"
FENCE_POST = "#8f8b82"
YARD = ("grass", "yard", "wood", "bare", "playground", "pitch", "flowerbed", "path_unpaved")

def _runs(ring, step=FENCE_STEP):
    """Sampled plot boundary -> runs of fence inside this cell: gaps where paths or buildings cross."""
    b = SBox(*BOX)
    P = LineString(list(Polygon(ring).exterior.coords))
    n = max(8, int(P.length / step))
    pts = [P.interpolate(i / n, normalized=True) for i in range(n)]
    keep = [b.covers(p) and _cls(p.x, p.y) in YARD for p in pts]
    start = next((i for i, k in enumerate(keep) if not k), 0)
    out, cur = [], []
    for i in range(n):
        p = pts[(start + i) % n]
        if keep[(start + i) % n]:
            if not cur: cur = [(p.x, p.y)]
            elif math.dist(cur[-1], (p.x, p.y)) <= step * 1.6: cur.append((p.x, p.y))
            else:
                if len(cur) > 1: out.append(cur)
                cur = [(p.x, p.y)]
        elif len(cur) > 1:
            out.append(cur); cur = []
    if len(cur) > 1: out.append(cur)
    return out

def _fence(m, runs, lod):
    for run in runs:
        for p, q in zip(run, run[1:]):
            zp, zq = ground(*p), ground(*q)
            if lod == 1:
                m.quad("flat", (p[0], p[1], zp + .2), (q[0], q[1], zq + .2), (q[0], q[1], zq + FENCE_H - .1), (p[0], p[1], zp + FENCE_H - .1), color=FENCE_C)
                m.quad("flat", (p[0], p[1], zp + FENCE_H - .1), (q[0], q[1], zq + FENCE_H - .1), (q[0], q[1], zq + .2), (p[0], p[1], zp + .2), color=FENCE_C)
                continue
            ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
            # see-through bar fence (photo 109): thin bars both sides visible, posts + 2 rails
            dx, dy = q[0] - p[0], q[1] - p[1]
            L = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / L * BAR_W, dx / L * BAR_W
            nb = max(1, int(L / BAR_STEP))
            for i in range(nb):
                t0, t1 = L * i / nb, min(L, L * i / nb + BAR_W)
                x0, y0 = p[0] + dx * t0 / L, p[1] + dy * t0 / L
                x1, y1 = p[0] + dx * t1 / L, p[1] + dy * t1 / L
                z0 = zp + (zq - zp) * t0 / L
                z1 = zp + (zq - zp) * t1 / L
                a = (x0 - nx, y0 - ny, z0 + .15); b = (x1 - nx, y1 - ny, z1 + .15)
                c = (x1 + nx, y1 + ny, z1 + FENCE_H - .12); d = (x0 + nx, y0 + ny, z0 + FENCE_H - .12)
                m.quad("metal", a, b, c, d, color=FENCE_C)
                m.quad("metal", d, c, b, a, color=FENCE_C)
            m.box("concrete", (p[0], p[1], zp + FENCE_H / 2), (.09, .09, FENCE_H), ang, FENCE_POST)
            m.tube("metal", [(p[0], p[1], zp + FENCE_H - .05), (q[0], q[1], zq + FENCE_H - .05)], .03, 4, FENCE_C)
            m.tube("metal", [(p[0], p[1], zp + FENCE_H * .55), (q[0], q[1], zq + FENCE_H * .55)], .022, 4, FENCE_C)
        p = run[-1]; zp = ground(*p)
        if lod == 0: m.box("concrete", (p[0], p[1], zp + FENCE_H / 2), (.09, .09, FENCE_H), 0, FENCE_POST)

def build(cell, m, lod):
    if lod >= 2: return
    # ---- bar fence round the school plot where it pokes into this cell's SW corner
    ring = None
    for a in D.areas:
        if a["id"] == "w1090009118": ring = a["ring"]
    if ring: _fence(m, _runs(ring), lod)
    # ---- hoarding along the new-children's-hospital site on the west
    ring = None
    for a in D.areas:
        if a["id"] == "w1289050035": ring = a["ring"]
    if ring:
        P = LineString(list(Polygon(ring).exterior.coords)); b = SBox(*BOX)
        n = max(8, int(P.length / HOARD_STEP))
        pts = [P.interpolate(i / n, normalized=True) for i in range(n)]
        run = []
        for i in range(n + 1):
            p = pts[i % n]
            if b.covers(p) and _cls(p.x, p.y) not in ("building", "carriageway"):
                run.append((p.x, p.y))
            elif len(run) > 1:
                _hoard(m, run, lod); run = []
        if len(run) > 1: _hoard(m, run, lod)
    if lod == 1: return
    # ---- apron + wheel stops in front of the stripped hospital block
    w, e = _road_wall("w226217465")
    if w is not None and w.L > 6:
        cs = [w.at(u, 0, v) for u, v in ((0, .15), (w.L, .15), (w.L, APRON), (0, APRON))]
        q = [(p[0], p[1], float(ground(p[0], p[1])) + .13) for p in cs]
        # two-sided: the winding decides which side sees it, emit both
        m.quad("paving_slab", q[0], q[1], q[2], q[3])
        m.quad("paving_slab", q[3], q[2], q[1], q[0])
        for k in range(6):
            x, y = w.at(w.L * (k + .5) / 6, 0, WS_OFF)[:2]
            if R.in_lane(x, y, .2) or _cls(x, y) in ("building", "carriageway"): continue
            m.box("concrete", (x, y, float(ground(x, y)) + .06 + WS_STOP[2] / 2), WS_STOP, w.angle, "#a19d92")

def _hoard(m, run, lod):
    for p, q in zip(run, run[1:]):
        zp, zq = ground(*p), ground(*q)
        m.quad("metal" if lod == 0 else "flat", (p[0], p[1], zp + .1), (q[0], q[1], zq + .1),
               (q[0], q[1], zq + HOARD_H), (p[0], p[1], zp + HOARD_H), color=HOARD_C)
        m.quad("metal" if lod == 0 else "flat", (p[0], p[1], zp + HOARD_H), (q[0], q[1], zq + HOARD_H),
               (q[0], q[1], zq + .1), (p[0], p[1], zp + .1), color=HOARD_C)
        if lod == 0:
            ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
            m.box("concrete", (p[0], p[1], zp + HOARD_H / 2), (.1, .1, HOARD_H), ang, HOARD_POST)
    p = run[-1]; zp = ground(*p)
    if lod == 0: m.box("concrete", (p[0], p[1], zp + HOARD_H / 2), (.1, .1, HOARD_H), 0, HOARD_POST)

def place(cell):
    r = rng(CELL, "campus")
    w, e = _road_wall("w226217465")
    if w is not None and w.L > 6:
        # parked cars nose-to-wall between the wheel stops, a few bays left empty
        for k in (0, 1, 3, 4):
            x, y = w.at(w.L * (k + .5) / 6, 0, CAR_OFF)[:2]
            if R.in_lane(x, y, .4) or _cls(x, y) in ("building", "carriageway"): continue
            yield "vehicles/hatch", x, y, float(ground(x, y)) + .02, w.angle + 90 + r.uniform(-4, 4), 1.0
        # seats and a bin on the apron, in the empty bays
        x, y = w.at(w.L * 2.5 / 6, 0, 1.2)[:2]
        if not R.in_lane(x, y, .4) and _cls(x, y) not in ("building", "carriageway"):
            yield "furniture/bench", x, y, _z(x, y) + .13, w.angle - 90, 1.0
        x, y = w.at(w.L * 5.5 / 6, 0, .9)[:2]
        bx, by = w.at(w.L * 5.5 / 6, 0, .9 + 2.2)[:2]   # bin further out along the wall normal
        if not R.in_lane(x, y, .4) and not R.in_lane(bx, by, .4) \
                and _cls(bx, by) not in ("building", "carriageway"):
            yield "furniture/info_board", x, y, _z(x, y) + .13, w.angle - 90, 1.0
            yield "furniture/bin_steel", bx, by, _z(bx, by) + .13, r.uniform(0, 360), 1.0