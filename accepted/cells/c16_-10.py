"""c16_-10 - 1950s-60s villa row along Никола Крушкин-Чолака.

Single-storey houses with lime-washed plaster along the west side of the street, deeper
plots behind the first row. Like the neighbouring cells the generic modules leave the
plots empty, so this file draws what a resident's street really has: low plot fences
(wire on concrete posts, plank or hedge) with a low concrete kerb, parallel to the
road, a gate at every drive, gravel or slab drives crossing the pavement, worn dirt
paths to the front doors, clothes lines in the side yards, garden fruit trees and
shrubs, street lamps along the named street.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

HOUSE_KINDS = ("house", "detached", "semidetached_house", "bungalow")
POST_C = "#bdb5a7"          # weathered concrete fence post
WIRE_C = "#5b5e60"
PLANK = ["#8a6f52", "#7c6549", "#94795a", "#6f5a41"]
HEDGE_TINT = "#dcead0"      # light tint over the green leaf cards
GATE_W = 3.0

def _house(b):
    if b.kind in HOUSE_KINDS:
        return True
    return b.kind in ("yes", "apartments", "residential") and b.area >= 40 and (b.levels or 1) <= 3

def _road(name, pt):
    """The road an edge refers to: by name, else by kind (unnamed service/track roads)."""
    named = [r for r in D.roads if r["tags"].get("name") == name and len(r["pts"]) > 1]
    pool = named or [r for r in D.roads if r.get("kind") == name and len(r["pts"]) > 1]
    if not pool:
        return None
    return min(pool, key=lambda r: _line(r).distance(pt))

def _line(rd):
    return LineString([p[:2] for p in rd["pts"]])

def _frame(L, s):
    """point and unit direction of the road line at arclength s."""
    pa = L.interpolate(max(0.0, s - .5)); pb = L.interpolate(min(L.length, s + .5))
    a = np.array([pa.x, pa.y]); d = np.array([pb.x - pa.x, pb.y - pa.y]); n = np.linalg.norm(d)
    if n < 1e-6: return a, np.array([1.0, 0.0])
    return a, d / n

def build(cell, m, lod):
    if lod >= 1:
        return
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    clip = sbox(x0 + 1.0, y0 + 1.0, x1 - 1.0, y1 - 1.0)
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", [])
             if x0 - 25 < p["x"] < x1 + 25 and y0 - 25 < p["y"] < y1 + 25]
    # trunk radius only: a street tree must not cut the plot fence in two
    tcirc = shapely.union_all([Point(tx, ty).buffer(.35) for tx, ty in trees]) if trees else Point(1e9, 1e9)
    polys = {b["id"]: b.poly() for b in D.in_cell("buildings", cell)}
    obs_all = shapely.union_all([p for p in polys.values()])
    garages = [b for b in D.in_cell("buildings", cell) if b.kind == "garage"]

    for b in D.in_cell("buildings", cell):
        if not _house(b):
            continue
        r = rng(b.id, "plot")
        front = [e for e in b.edges if e.get("road") and e["party"] < .5]
        if not front:
            continue
        e = min(front, key=lambda k: k.get("road_dist", 99))
        c = Point(b.centre)
        rd = _road(e["road"], c)
        if rd is None:
            continue
        L = _line(rd)
        w = rd.get("width") or 6.0
        s0 = L.project(c)
        q, d = _frame(L, s0)
        nrm = np.array([-d[1], d[0]])
        if (np.array(c.coords[0]) - q) @ nrm < 0:
            nrm = -nrm
        # the fence goes into the front yard: between the road edge and the house,
        # never inside the plot polygon
        lo = w / 2 + .8
        hi = w / 2 + e.get("road_dist", 99) - 1.0
        if hi - lo < 1.0:
            continue
        dist = r.uniform(lo, min(hi, w / 2 + 3.2))
        for _ in range(8):                                  # keep the fence off the carriageway
            p = q + nrm * dist
            if not R.in_lane(p[0], p[1]):
                break
            dist = min(dist + .5, hi)
        else:
            continue
        half = e["len"] / 2 + r.uniform(1.5, 3.0)

        # ---- sample the plot front line, drop what is in a lane / in a building / in a tree
        ss, ok = [], []
        s = s0 - half
        while s <= s0 + half + 1e-6:
            p = q + d * ((s - s0)) + nrm * dist
            good = clip.contains(Point(p)) and not R.in_lane(p[0], p[1])
            if good:
                good = not (obs_all.buffer(.35).contains(Point(p)) or tcirc.contains(Point(p)))
            ss.append(s); ok.append(good)
            s += .5
        runs, run = [], []
        for s, g in zip(ss, ok):
            if g:
                run.append(s)
            elif run:
                runs.append(run); run = []
        if run:
            runs.append(run)
        runs = [rn for rn in runs if rn[-1] - rn[0] >= 2.5]
        if not runs:
            continue

        # ---- gate: at the garage if there is one near, else in front of the house
        gs = None
        near = [g for g in garages if Point(g.centre).distance(c) < 45]
        if near:
            gs = min(L.project(Point(g["centre"])) for g in near)
        if gs is None or not any(rn[0] <= gs <= rn[-1] for rn in runs):
            gs = s0
        for _ in range(6):                                  # move the gate off an obstacle
            p = q + nrm * dist + d * (gs - s0)
            if not R.in_lane(p[0], p[1]) and not obs_all.buffer(.35).contains(Point(p)) \
               and not tcirc.contains(Point(p)):
                break
            gs += 3.0
        else:
            gs = None

        def P(sv):
            p = q + nrm * dist + d * (sv - s0)
            return (float(p[0]), float(p[1]))

        # ---- fence
        ft = r.choice(["wire", "wire", "wire", "plank", "plank", "hedge"])
        for rn in runs:
            a, z = rn[0], rn[-1]
            if gs is not None and a < gs < z:
                segs = [(a, gs - GATE_W / 2), (gs + GATE_W / 2, z)]
            else:
                segs = [(a, z)]
            for sa, sb in segs:
                if sb - sa < 1.2:
                    continue
                pa, pb = P(sa), P(sb)
                ang = math.degrees(math.atan2(pb[1] - pa[1], pb[0] - pa[0]))
                ga, gb = ground(*pa), ground(*pb)
                # low concrete kerb along the fence line: reads at distance, keeps the
                # wire fence from looking like a thread
                m.box("concrete", ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2, max(ga, gb) + .12),
                      (sb - sa, .34, .30), ang, "#b3ab9c")
                if ft == "hedge":
                    n = max(1, int(round((sb - sa) / 1.2)))
                    for i in range(n):
                        u0, u1 = sa + (sb - sa) * i / n, sa + (sb - sa) * (i + 1) / n
                        p0, p1 = P(u0), P(u1)
                        zz = max(ground(*p0), ground(*p1))
                        m.quad("hedge", (p0[0], p0[1], zz - .05), (p1[0], p1[1], zz - .05),
                               (p1[0], p1[1], zz + 1.3), (p0[0], p0[1], zz + 1.3),
                               color=HEDGE_TINT, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
                else:
                    npst = max(2, int(math.ceil((sb - sa) / 2.4)) + 1)
                    for i in range(npst):
                        px, py = P(sa + (sb - sa) * i / (npst - 1))
                        m.box("concrete", (px, py, ground(px, py) + .55), (.12, .12, 1.30), ang, POST_C)
                    if ft == "wire":
                        for h in (.50, .80, 1.10):
                            pts = []
                            for u in np.linspace(sa, sb, max(2, int((sb - sa) / 2) + 1)):
                                px, py = P(u)
                                pts.append((px, py, ground(px, py) + h))
                            m.tube("metal_dark", pts, .013, sides=4, color=WIRE_C)
                    else:
                        col = r.choice(PLANK)
                        m.quad("wood", (pa[0], pa[1], ga + .1), (pb[0], pb[1], gb + .1),
                               (pb[0], pb[1], max(ga, gb) + 1.5), (pa[0], pa[1], max(ga, gb) + 1.5), color=col)

        # ---- door point on the front edge
        ring = b.ring
        i = e["i"]
        door = ((ring[i][0] + ring[(i + 1) % len(ring)][0]) / 2, (ring[i][1] + ring[(i + 1) % len(ring)][1]) / 2)
        ent = b.entrances
        if ent:
            k = ent[0]; ee = k["edge"]; ring2 = b.ring
            door = (ring2[ee][0] + (ring2[(ee + 1) % len(ring2)][0] - ring2[ee][0]) * k["at"] / max(1e-6, math.dist(ring2[ee], ring2[(ee + 1) % len(ring2)])),
                    ring2[ee][1] + (ring2[(ee + 1) % len(ring2)][1] - ring2[ee][1]) * k["at"] / max(1e-6, math.dist(ring2[ee], ring2[(ee + 1) % len(ring2)])))

        # ---- drive: from the road edge to the gate, then to the garage or the door
        if gs is not None:
            mat = r.choice(["gravel", "gravel", "paving_slab"])
            g1 = q + nrm * (w / 2 + .35) + d * (gs - s0)
            g2 = q + nrm * dist + d * (gs - s0)
            strip = LineString([(g1[0], g1[1]), (g2[0], g2[1])]).buffer(1.3, cap_style=2).intersection(clip)
            if not strip.is_empty:
                m.drape(mat, strip, .16, step=2.0)
            tgt = Point(near[0]["centre"]) if near else Point(door)
            inner = LineString([(g2[0], g2[1]), (tgt.x, tgt.y)]).buffer(1.2, cap_style=2).intersection(
                clip.difference(obs_all.buffer(-.2)))
            if not inner.is_empty:
                m.drape(mat, inner, .15, step=2.0)
            # ---- worn path from beside the gate to the door
            path0 = P(gs + 2.0) if gs + 2.0 < runs[-1][-1] else P(gs - 2.0)
            path = LineString([path0, door]).buffer(.45, cap_style=2).intersection(
                clip.difference(shapely.union_all([polys[k2] for k2 in polys])).buffer(-.15))
            if not path.is_empty:
                m.drape("soil", path, .10, step=2.0)

        # ---- clothes line in the side yard
        if r.random() < .35 and runs:
            rn = runs[0]
            u = rn[0] + (rn[-1] - rn[0]) * (.25 if r.random() < .5 else .75)
            p0 = q + nrm * (dist - 1.6) + d * (u - s0)
            p1 = p0 + d * 5.0
            if not R.in_lane(*p0) and not R.in_lane(*p1) and not obs_all.buffer(.3).contains(Point(p0)) \
               and not obs_all.buffer(.3).contains(Point(p1)):
                for pp in (p0, p1):
                    m.box("metal", (pp[0], pp[1], ground(pp[0], pp[1]) + .9), (.06, .06, 1.9), 0, "#8d9093")
                for h in (1.55, 1.8):
                    m.tube("metal", [(p0[0], p0[1], ground(*p0) + h), (p1[0], p1[1], ground(*p1) + h)],
                           .006, sides=4, color="#77797b")

def place(cell):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    sf = surfaces(cell)
    for g in sf.values():
        shapely.prepare(g)

    def cls(x, y):
        pt = Point(x, y)
        for k, g in sf.items():
            if g.contains(pt):
                return k
        return None

    trees = [(p["x"], p["y"]) for p in D.points.get("tree", [])
             if x0 - 25 < p["x"] < x1 + 25 and y0 - 25 < p["y"] < y1 + 25]

    # ---- street lamps along the named residential streets
    seen = []
    for rd in D.in_cell("roads", cell):
        if rd["kind"] not in ("residential", "unclassified", "tertiary") or not rd["tags"].get("name"):
            continue
        L = _line(rd)
        w = rd.get("width") or 6.0
        n = max(1, int(L.length // 40))
        for i in range(n + 1):
            s = 8 + i * (L.length - 16) / max(1, n)
            if s <= 0 or s >= L.length:
                continue
            q, d = _frame(L, s)
            nrm = np.array([-d[1], d[0]])
            for sgn in (1, -1):
                p = q + nrm * (w / 2 + 1.0) * sgn
                if R.in_lane(p[0], p[1]) or cls(p[0], p[1]) in ("building", "carriageway", None):
                    continue
                if any(abs(p[0] - sx) + abs(p[1] - sy) < 25 for sx, sy in seen):
                    continue
                seen.append((p[0], p[1]))
                rot = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
                yield "lights/lamp_conc", float(p[0]), float(p[1]), float(ground(p[0], p[1])), rot, 1.0
                break

    # ---- garden fruit trees and shrubs in the front yards
    for b in D.in_cell("buildings", cell):
        if not _house(b):
            continue
        r = rng(b.id, "garden")
        front = [e for e in b.edges if e.get("road") and e["party"] < .5]
        if not front:
            continue
        e = min(front, key=lambda k: k.get("road_dist", 99))
        c = Point(b.centre)
        rd = _road(e["road"], c)
        if rd is None:
            continue
        L = _line(rd); w = rd.get("width") or 6.0
        s0 = L.project(c)
        q, d = _frame(L, s0)
        nrm = np.array([-d[1], d[0]])
        if (np.array(c.coords[0]) - q) @ nrm < 0:
            nrm = -nrm
        for _ in range(3):
            off = w / 2 + r.uniform(3.5, 7.5)
            p = q + nrm * off + d * r.uniform(-6, 6)
            if R.in_lane(p[0], p[1]) or cls(p[0], p[1]) in ("building", "carriageway", None):
                continue
            if any(math.dist((p[0], p[1]), (tx, ty)) < 2.2 for tx, ty in trees):
                continue
            if r.random() < .6:
                yield "trees/fruit", float(p[0]), float(p[1]), float(ground(p[0], p[1])), r.uniform(0, 360), r.uniform(.55, .8)
            else:
                yield "trees/shrub", float(p[0]), float(p[1]), float(ground(p[0], p[1])), r.uniform(0, 360), r.uniform(.7, 1.0)
            break

    # ---- a bench by the footway where the green begins
    cands = []
    for yy in range(y0 + 6, y1 - 6, 5):
        for xx in range(x0 + 6, x1 - 6, 5):
            if cls(xx, yy) in ("pavement", "path_paved") and cls(xx, yy - 3) in ("grass", "yard"):
                nt = sum(1 for tx, ty in trees if math.dist((tx, ty), (xx, yy - 3)) < 8)
                if nt:
                    cands.append((nt, xx, yy - 3))
    cands.sort(key=lambda t: (-t[0], t[1], t[2]))
    used = []
    for nt, xx, yy in cands:
        if len(used) >= 2:
            break
        if any(math.dist((xx, yy), u) < 30 for u in used):
            continue
        if R.in_lane(xx, yy):
            continue
        used.append((xx, yy))
        yield "furniture/bench", float(xx), float(yy), float(ground(xx, yy)), 180.0, 1.0