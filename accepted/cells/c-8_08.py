"""c-8_08: four blocks of 2000s flats, a 1933 house, a garage row and a car-repair block,
cut by the trunk road Бойчо Бойчев and two dirt streets.

The map gives houses and roads but no street furniture and no fence on the school plot
that pokes into the east edge: this file adds the bar fence round that plot, lamp posts
on the two dirt streets (the mapped poles are all elsewhere), and the seats, bins, bike
racks and waste containers the flats' entrances are missing. Stands alone: helpers copied.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box as SBox
from ks import D, ground, rng, surfaces, Wall
from ks import roads as R

CELL = "c-8_08"
BOX = (-3400, 0, -3200, 200)

FENCE_H = 1.75
FENCE_STEP = 2.5
BAR_W = .035
BAR_STEP = .35
FENCE_C = "#4b554d"
FENCE_POST = "#8f8b82"
YARD = ("grass", "yard", "wood", "bare", "playground", "pitch", "flowerbed", "path_unpaved")
FLATS = ("w381374168", "w442505607", "w175053401", "w175053459")
DIRT = ("w381374156", "w478464380")          # Харманлийско въстание, 648-ма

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

def _z(x, y): return float(ground(x, y)) + {"pavement": .13, "path_paved": .13, "grass": .06,
                                           "yard": .06, "wood": .06, "playground": .06}.get(_cls(x, y), 0.0)

def _runs(ring, step=FENCE_STEP):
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
            nx, ny = -dy / L * BAR_W, dx / L * BAR_W      # half bar width, across the run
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
    ring = None
    for a in D.areas:
        if a["id"] == "w1090009118": ring = a["ring"]
    if ring: _fence(m, _runs(ring), lod)

def place(cell):
    r = rng(CELL, "yard")
    # ---- lamp posts on the dirt streets, arm over the carriageway
    for rid in DIRT:
        rec = R.by_id().get(rid)
        if rec is None: continue
        g = LineString([p[:2] for p in rec["pts"]])
        b = SBox(*BOX)
        n = max(2, int(g.length / 32))
        for i in range(n):
            s = g.length * (i + .5) / n
            p = g.interpolate(s); q = g.interpolate(min(g.length, s + 1))
            dx, dy = q.x - p.x, q.y - p.y; L = math.hypot(dx, dy) or 1
            nx, ny = -dy / L, dx / L
            for side in (1, -1):
                for off in (rec["width"] / 2 + 1.6, rec["width"] / 2 + 2.6, rec["width"] / 2 + 3.6):
                    x, y = p.x + nx * side * off, p.y + ny * side * off
                    if not b.covers(Point(x, y)): continue
                    c = _cls(x, y)
                    if c not in YARD + ("pavement",) or R.in_lane(x, y, .5): continue
                    rot = math.degrees(math.atan2(p.y - y, p.x - x))     # arm towards the road
                    yield "lights/lamp_conc", x, y, _z(x, y), rot, 1.0
                    break
                else:
                    continue
                break
    # ---- seats, bins, bike racks and containers at the flats' entrances
    for bid in FLATS:
        b = D.by_id.get(bid)
        if b is None: continue
        R2 = b["ring"]; e = b.main_edge()
        w = Wall(R2[e["i"]], R2[(e["i"] + 1) % len(R2)], b.z0, b.z1)
        for k in (.3, .7):
            x, y = w.at(w.L * k, 0, 1.8)[:2]
            if _cls(x, y) in YARD + ("pavement",) and not R.in_lane(x, y, .5):
                yield "furniture/bench", x, y, _z(x, y), w.angle - 90, .95 + .1 * r.random()
        x, y = w.at(w.L * .5, 0, 1.3)[:2]
        if _cls(x, y) in YARD + ("pavement",) and not R.in_lane(x, y, .5):
            yield "furniture/bin_steel", x, y, _z(x, y), r.uniform(0, 360), 1.0
        x, y = w.at(w.L * .42, 0, 2.2)[:2]
        if _cls(x, y) in YARD + ("pavement",) and not R.in_lane(x, y, .5):
            yield "furniture/bike_rack", x, y, _z(x, y), w.angle, 1.0
    # waste containers at the yard corner of the biggest block
    b = D.by_id.get("w175053459")
    if b is not None:
        R2 = b["ring"]; e = b.main_edge()
        w = Wall(R2[e["i"]], R2[(e["i"] + 1) % len(R2)], b.z0, b.z1)
        x, y = w.at(w.L - 4, 0, 6.0)[:2]
        if _cls(x, y) in ("yard", "grass") and not R.in_lane(x, y, .8):
            yield "furniture/container", x, y, _z(x, y), w.angle + r.uniform(-6, 6), 1.0