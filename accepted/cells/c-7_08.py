"""c-7_08: the school yard of НСУ „София“ (area w1090009118) around the civic building w167325334.

The map gives the plot but no fence, no playground and no seats: a real school here is
walled off from the street with a dark bar fence (photo 109), the yard keeps its mapped
trees, and the equipment stands on the grass between them. This file adds the fence with
gates where the paths cross, a notice board on the yard wall, the playground and seats.
Stands alone: helpers copied, nothing imported from other cell files.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box as SBox
from ks import D, ground, rng, surfaces, Wall
from ks import roads as R
from signs import sign_uv

CELL = "c-7_08"
BOX = (-3200, 0, -3000, 200)

FENCE_H = 1.75          # bar fence: post height
FENCE_STEP = 2.5        # post spacing
BAR_W = .035            # half bar width (7 cm bars)
BAR_STEP = .35          # bar spacing
FENCE_C = "#4b554d"     # faded dark green bar fence
FENCE_POST = "#8f8b82"  # concrete posts
YARD = ("grass", "yard", "wood", "bare", "playground", "pitch", "flowerbed", "path_unpaved")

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

def _z(x, y, cls): return float(ground(x, y)) + {"pavement": .13, "path_paved": .13, "grass": .06,
                                                "yard": .06, "wood": .06, "playground": .06, "pitch": .06}.get(cls, 0.0)

def _runs(ring, step=FENCE_STEP):
    """Sampled plot boundary -> runs of fence: gaps where a path, road or building crosses."""
    b = SBox(*BOX)
    P = LineString(list(Polygon(ring).exterior.coords))
    n = max(8, int(P.length / step))
    pts = [P.interpolate(i / n, normalized=True) for i in range(n)]
    keep = [b.covers(p) and _cls(p.x, p.y) in YARD for p in pts]
    start = next((i for i, k in enumerate(keep) if not k), 0)      # cut the ring at a gap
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

def _plot_ring():
    for a in D.areas:
        if a["id"] == "w1090009118": return a["ring"]
    return None

def build(cell, m, lod):
    if lod >= 2: return
    ring = _plot_ring()
    if ring: _fence(m, _runs(ring), lod)
    if lod == 1: return
    # notice board on the yard wall of the school, above the entrance bay
    b = D.by_id.get("w167325334")
    if b is None: return
    R = b["ring"]; e = max((e for e in b["edges"] if e["party"] < .5), key=lambda e: e["len"])
    w = Wall(R[e["i"]], R[(e["i"] + 1) % len(R)], b.zg, b.z1)
    u0 = w.L * .5 - .6
    m.block("concrete", w, u0 - .06, .25, 1.32, 1.34, .02, .09, "#9aa0a4")
    m.quad("sign", w.at(u0, .35, .10), w.at(u0 + 1.2, .35, .10), w.at(u0 + 1.2, 1.5, .10), w.at(u0, 1.5, .10), uv=sign_uv("notice"))

def place(cell):
    r = rng(CELL, "yard")
    trees = [p for p in D.points.get("tree", []) if BOX[0] <= p["x"] <= BOX[2] and BOX[1] <= p["y"] <= BOX[3]]
    def free(x, y, d=3.5):
        if not (BOX[0] + 2 < x < BOX[2] - 2 and BOX[1] + 2 < y < BOX[3] - 2): return False
        if _cls(x, y) not in YARD: return False
        if R.in_lane(x, y, .5): return False
        return all((p["x"] - x) ** 2 + (p["y"] - y) ** 2 > d * d for p in trees)
    # playground between the trees of the yard, south of the school
    for name, cx, cy in (("climbing_frame", -3152, 26), ("slide", -3136, 21), ("seesaw", -3163, 33), ("spring_rider", -3144, 34)):
        for _ in range(14):
            x, y = cx + r.uniform(-6, 6), cy + r.uniform(-5, 5)
            if free(x, y, 4.0):
                yield "furniture/" + name, x, y, _z(x, y, _cls(x, y)), r.uniform(0, 360), 1.0
                break
    # seats and bins along the yard wall and at the gate
    b = D.by_id.get("w167325334")
    if b is not None:
        R2 = b["ring"]; e = max((e for e in b["edges"] if e["party"] < .5), key=lambda e: e["len"])
        w = Wall(R2[e["i"]], R2[(e["i"] + 1) % len(R2)], b.zg, b.zg)
        for k in (.18, .38, .62, .82):
            x, y = w.at(w.L * k, 0, 2.6)[:2]
            if free(x, y, 1.2): yield "furniture/bench", x, y, _z(x, y, _cls(x, y)), w.angle - 90, .95 + .1 * r.random()
        x, y = w.at(w.L * .5, 0, 1.6)[:2]
        if free(x, y, 1.0): yield "furniture/bin_steel", x, y, _z(x, y, _cls(x, y)), r.uniform(0, 360), 1.0
        x, y = w.at(w.L * .5 + 2.5, 0, 1.6)[:2]
        if free(x, y, 1.0): yield "furniture/bin_steel", x, y, _z(x, y, _cls(x, y)), r.uniform(0, 360), 1.0