"""c49_12 - hillside village plots at the south-west edge: single-storey houses along
winding service roads. The generic modules leave the plots as open grass; here each house
gets the yard it really has: a low fence (wire / boards / concrete panels / hedge) with a
gate where the worn drive meets it, a kitchen garden, a clothes line, fruit trees and the
odd parked car. Sizes in metres, colours muted."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng

DRIVE = ("service", "unclassified", "residential", "living_street")
WALKK = ("track", "path")
POSTC = {"metal": "#6d7073", "wood": "#8a7a68", "concrete": "#a5a099"}
WOODC = ["#8a7a68", "#94836f", "#7d6e5c", "#9c8b76"]
PANELC = ["#b0aba1", "#a8a49a", "#b6b1a6"]
CLOTH = ["#e8e4da", "#b8c4cc", "#c9a8a0", "#7a8894", "#d9c9a8", "#a8b0a0"]
_C = {}


def _roads(cell):
    if cell not in _C:
        bx = D.cells[cell]["bounds"]
        z = SBox(bx[0] - 130, bx[1] - 130, bx[2] + 130, bx[3] + 130)
        out = []
        for r in D.roads:
            pts = r.get("pts") or []
            if len(pts) < 2 or r["kind"] not in DRIVE + WALKK: continue
            ls = LineString([p[:2] for p in pts])
            if ls.intersects(z): out.append((r, ls))
        _C[cell] = out
    return _C[cell]


def _nr(cell, x, y, maxd, kinds):
    P = Point(x, y); best = None
    for r, ls in _roads(cell):
        if r["kind"] not in kinds: continue
        d = ls.distance(P)
        if d <= maxd and (best is None or d < best[0]): best = (d, r, ls)
    return best


def _q2(m, mat, a, b, c, d, color=None):
    """vertical quad seen from both sides"""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, a, d, c, b, color)


def _resample(P, s):
    """points of the polyline every ~s metres, original vertices kept"""
    if len(P) < 2: return [tuple(p) for p in P]
    pts = [tuple(P[0])]; acc = 0.0; nxt = s
    for k in range(len(P) - 1):
        a, b = P[k], P[k + 1]
        Li = math.dist(a, b)
        if Li < 1e-9: continue
        while nxt <= acc + Li - 1e-9:
            t = (nxt - acc) / Li
            pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            nxt += s
        acc += Li
    pts.append(tuple(P[-1]))
    return pts


def _arcs(P):
    acc = [0.0]
    for i in range(len(P) - 1): acc.append(acc[-1] + math.dist(P[i], P[i + 1]))
    return acc


def _clip_seg(a, b, ibox):
    """part of segment a->b inside the box ibox, or None if too short"""
    inter = LineString([a, b]).intersection(ibox)
    parts = [g for g in shapely.get_parts(inter) if g.geom_type == "LineString" and g.length >= 1.2]
    if not parts: return None
    g = max(parts, key=lambda g: g.length)
    (x0, y0), (x1, y1) = g.coords[0], g.coords[-1]
    return [(x0, y0), (x1, y1)]


def _fence(m, pts, h, kind, r, gate=None, skip=None):
    """Fence along a 2D polyline. gate = (t0, t1) metres along the polyline left open. skip = geometry to avoid."""
    P = _resample(pts, 2.4)
    if len(P) < 2: return
    L = _arcs(P)
    if L[-1] < 1.0: return
    Z = [ground(x, y) for x, y in P]
    n = len(P) - 1
    ok = []
    for i in range(n):
        t = (L[i] + L[i + 1]) / 2
        if gate and gate[0] < t < gate[1]: ok.append(False); continue
        if skip and skip.intersects(LineString([P[i], P[i + 1]])): ok.append(False); continue
        ok.append(True)
    pmat = "wood" if kind == "board" else ("concrete" if kind == "panel" else "metal")
    for i, (x, y) in enumerate(P):
        adj = [ok[j] for j in (i - 1, i) if 0 <= j < n]
        if adj and not any(adj): continue
        if gate and gate[0] + .1 < L[i] < gate[1] - .1: continue
        if skip and skip.intersects(Point(x, y).buffer(.06)): continue
        m.box(pmat, (x, y, Z[i] + h / 2 - .12), (.07, .07, h + .24), 0, POSTC[pmat])
    if kind == "wire":
        for hh in (.4, .78, 1.16):
            for i in range(n):
                if not ok[i]: continue
                m.tube("rail", [(P[i][0], P[i][1], Z[i] + hh), (P[i + 1][0], P[i + 1][1], Z[i + 1] + hh)], .012, 4, "#74767a", caps=False)
    elif kind == "board":
        col = r.choice(WOODC)
        for i in range(n):
            if not ok[i]: continue
            for v0 in (.28, .66, 1.04):
                _q2(m, "wood", (P[i][0], P[i][1], Z[i] + v0), (P[i + 1][0], P[i + 1][1], Z[i + 1] + v0),
                    (P[i + 1][0], P[i + 1][1], Z[i + 1] + v0 + .2), (P[i][0], P[i][1], Z[i] + v0 + .2), col)
    elif kind == "panel":
        for i in range(n):
            if not ok[i]: continue
            ax, ay = P[i]; bx, by = P[i + 1]
            Li = math.dist((ax, ay), (bx, by)) or 1
            ux, uy = (bx - ax) / Li, (by - ay) / Li
            g0 = min(.06, Li * .12)
            p0 = (ax + ux * g0, ay + uy * g0); p1 = (bx - ux * g0, by - uy * g0)
            _q2(m, "concrete", (p0[0], p0[1], Z[i] + .1), (p1[0], p1[1], Z[i] + .1),
                (p1[0], p1[1], Z[i + 1] + h - .06), (p0[0], p0[1], Z[i] + h - .06), r.choice(PANELC))
    else:                                                                     # hedge
        for i in range(n):
            if not ok[i]: continue
            _q2uv(m, (P[i][0], P[i][1], Z[i]), (P[i + 1][0], P[i + 1][1], Z[i + 1]), 1.15)
    if gate:                                                                 # gate posts a bit thicker
        for t in gate:
            i = max(0, min(n - 1, int(np.searchsorted(np.array(L), t)) - 1))
            f = (t - L[i]) / max(1e-9, L[i + 1] - L[i])
            x = P[i][0] + (P[i + 1][0] - P[i][0]) * f; y = P[i][1] + (P[i + 1][1] - P[i][1]) * f
            if skip and skip.intersects(Point(x, y).buffer(.09)): continue
            m.box(pmat, (x, y, ground(x, y) + h / 2 - .1), (.1, .1, h + .3), 0, POSTC[pmat])


def _q2uv(m, p, q, h):
    """hedge card between two ground points, uv 0..1 over the card"""
    m.quad("hedge", (p[0], p[1], p[2]), (q[0], q[1], q[2]), (q[0], q[1], q[2] + h), (p[0], p[1], p[2] + h),
           "#cdd6c4", [(0, 0), (1, 0), (1, 1), (0, 1)])


def _drive(m, pts, width, mat="soil", clip=None):
    a, b = pts[0], pts[-1]
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    d = (b[0] - a[0], b[1] - a[1])
    L = math.hypot(*d) or 1
    c = (mid[0] - d[1] / L * .8, mid[1] + d[0] / L * .8)
    P = [a, c, b]
    if clip is not None and not clip.contains(Point(c)): P = [a, b]
    m.ribbon(mat, P, width, z=lambda xs, ys: ground(xs, ys) + .09)


def _clothes(m, x, y, ang, r):
    ca, sa = math.cos(ang), math.sin(ang)
    p0 = (x - ca * 2.6, y - sa * 2.6); p1 = (x + ca * 2.6, y + sa * 2.6)
    z0, z1 = ground(*p0), ground(*p1)
    for (px, py), pz in ((p0, z0), (p1, z1)):
        m.tube("wood", [(px, py, pz - .1), (px, py, pz + 1.85)], .045, 5, "#8a7a68")
    m.tube("rail", [(p0[0], p0[1], z0 + 1.8), (p1[0], p1[1], z1 + 1.8)], .01, 4, "#5b5c5e")
    nc = r.randint(2, 4)
    for j in range(nc):
        t = (j + .8) / (nc + .6)
        px = p0[0] + (p1[0] - p0[0]) * t; py = p0[1] + (p1[1] - p0[1]) * t
        tz = z0 + (z1 - z0) * t + 1.76
        w = .7 + r.random() * .5; hh = 1.0 + r.random() * .4
        _q2(m, "fabric", (px - ca * w / 2, py - sa * w / 2, tz), (px + ca * w / 2, py + sa * w / 2, tz),
            (px + ca * w / 2, py + sa * w / 2, tz - hh), (px - ca * w / 2, py - sa * w / 2, tz - hh), r.choice(CLOTH))


def _garden(m, ring, r):
    m.polygon("soil", ring, z=lambda xs, ys: ground(xs, ys) + .1)
    for i in range(len(ring)):
        _fence(m, [ring[i], ring[(i + 1) % len(ring)]], .8, "board" if r.random() < .6 else "wire", r)
    a, b = ring[0], ring[1]
    d = (b[0] - a[0], b[1] - a[1]); L = math.hypot(*d) or 1
    nx, ny = -d[1] / L, d[0] / L
    for k in (1, 2):
        o = k * .55
        p0 = (a[0] + nx * o + d[0] / L * .4, a[1] + ny * o + d[1] / L * .4)
        p1 = (b[0] + nx * o - d[0] / L * .4, b[1] + ny * o - d[1] / L * .4)
        m.ribbon("grass", [p0, p1], .4, z=lambda xs, ys: ground(xs, ys) + .16, color="#5c6b45")


def _pile(m, x, y, r):
    z = ground(x, y); rot = r.uniform(0, 180)
    m.box("wood", (x, y, z + .21), (1.3, .7, .42), rot, "#7a6a52")
    if r.random() < .6: m.box("wood", (x + .12, y + .05, z + .57), (1.05, .6, .3), rot + 9, "#8a7a62")


def _specs(cell):
    """one dict per building: plot rectangle, door, drive, decorations"""
    if "specs" in _C: return _C["specs"]
    bx = D.cells[cell]["bounds"]
    inbox = SBox(bx[0] - 1.6, bx[1] - 1.6, bx[2] + 1.6, bx[3] + 1.6)
    dbox = SBox(bx[0] - .6, bx[1] - .6, bx[2] + .6, bx[3] + .6)
    nb = shapely.union_all([Polygon([p[:2] for p in b["ring"]]).buffer(.4) for b in D.buildings
                            if abs(b["centre"][0] - (bx[0] + bx[2]) / 2) < 140 and abs(b["centre"][1] - (bx[1] + bx[3]) / 2) < 140])
    _C["nb"] = nb
    out = []
    for b in D.in_cell("buildings", cell):
        r = rng(b["id"], "yard")
        ring = [tuple(p[:2]) for p in b["ring"]]
        poly = Polygon(ring)
        c = poly.centroid; cx, cy = c.x, c.y
        me = b.main_edge() or {}
        di = me.get("i", 0) % len(ring)
        a2, b2 = ring[di], ring[(di + 1) % len(ring)]
        La = math.dist(a2, b2) or 1
        n = max(1, round(La / (3.4 + .8 * min(1, max(0, (b["area"] - 160) / 120)))))
        du = (n // 2) * (La / n) + (La / n - 1.0) / 2 + .5 if n >= 3 else La / 2
        door = (a2[0] + (b2[0] - a2[0]) * du / La, a2[1] + (b2[1] - a2[1]) * du / La)
        nx, ny = (b2[1] - a2[1]) / La, -(b2[0] - a2[0]) / La           # outward normal of the door edge
        nr = _nr(cell, cx, cy, 75, DRIVE) or _nr(cell, cx, cy, 50, WALKK)
        sp = {"id": b["id"], "kind": b.get("kind"), "c": (cx, cy), "ring": ring, "door": door, "nrm": (nx, ny),
              "fence": r.choice(["wire", "wire", "board", "board", "panel", "hedge"]),
              "clothes": r.random() < .5, "garden": r.random() < .45, "tree": r.random() < .6,
              "M": 4.5 + r.uniform(0, 2.5)}
        if nr:
            d, road, ls = nr
            s0 = ls.project(Point(door)); rp = ls.interpolate(s0)
            s1 = min(ls.length, s0 + .4); s2 = max(0, s0 - .4)
            q1, q2 = ls.interpolate(s1), ls.interpolate(s2)
            T = np.array([q1.x - q2.x, q1.y - q2.y]); T = T / (np.hypot(*T) or 1)
            N = np.array([-T[1], T[0]])
            ss = 1 if (rp.x - cx) * N[0] + (rp.y - cy) * N[1] > 0 else -1
            N = N * ss
            us = [(np.array(p) - np.array([cx, cy])) @ T for p in ring]
            vs = [(np.array(p) - np.array([cx, cy])) @ N for p in ring]
            u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
            M = sp["M"]; vR = (rp.x - cx) * N[0] + (rp.y - cy) * N[1]
            front = vR - (road["width"] / 2 + 1.6)
            has_front = (front > v1 + .8) if ss > 0 else (front < v0 - .8)
            vb = v0 - M if ss > 0 else v1 + M
            vf = min(v1 + M, front) if ss > 0 else max(v0 - M, front)
            if vf - vb < 3: vf, vb, has_front = v1 + M, v0 - M, False
            W = lambda u, v: (cx + T[0] * u + N[0] * v, cy + T[1] * u + N[1] * v)
            sp.update(T=(T[0], T[1]), N=(N[0], N[1]), plot=[W(u0 - M, vb), W(u1 + M, vb), W(u1 + M, vf), W(u0 - M, vf)],
                      has_front=has_front, vf=vf, vb=vb, u0=u0, u1=u1, road=road, rp=(rp.x, rp.y))
            # front fence that follows the road + drive to the door
            if has_front:
                off = road["width"] / 2 + 1.6
                ua, ub = u0 - M, u1 + M
                nu = max(2, math.ceil((ub - ua) / 3.0))
                fps = []
                for j in range(nu + 1):
                    q = W(ua + (ub - ua) * j / nu, vf)
                    rpj = ls.interpolate(ls.project(Point(q)))
                    vx, vy = cx - rpj.x, cy - rpj.y
                    nl = math.hypot(vx, vy) or 1
                    fps.append((rpj.x + vx / nl * off, rpj.y + vy / nl * off))
                sp["front_pts"] = fps
            dd = np.array(door) - np.array([rp.x, rp.y]); dd = dd / (np.hypot(*dd) or 1)
            pe = (rp.x + dd[0] * (road["width"] / 2 + .3), rp.y + dd[1] * (road["width"] / 2 + .3))
            for _ in range(24):                                       # slide toward the door until the drive fits the cell
                if dbox.contains(Point(pe)): break
                pe = (pe[0] + dd[0] * .2, pe[1] + dd[1] * .2)
            else:
                pe = None
            end = (door[0] + nx * .7, door[1] + ny * .7)
            if pe is not None and dbox.contains(Point(end)):
                d = math.dist(pe, door)
                sp["drive"] = [pe, end] if d < 55 else None
                sp["walk"] = None if d < 55 else [pe, end]
            else:
                sp["drive"] = None; sp["walk"] = None
        else:
            M = 8.0
            us = [p[0] - cx for p in ring]; vs = [p[1] - cy for p in ring]
            sp.update(plot=[(cx + min(us) - M, cy + min(vs) - M), (cx + max(us) + M, cy + min(vs) - M),
                            (cx + max(us) + M, cy + max(vs) + M), (cx + min(us) - M, cy + max(vs) + M)],
                      has_front=False, gate=None, u0=min(us), u1=max(us), vb=min(vs) - M, vf=max(vs) + M)
            nr2 = _nr(cell, cx, cy, 55, DRIVE + WALKK)
            if nr2:
                d, road, ls = nr2
                rp = ls.interpolate(ls.project(Point(cx, cy)))
                if dbox.contains(Point(rp.x, rp.y)): sp["walk"] = [(cx, cy), (rp.x, rp.y)]
        # decorations inside the plot
        if sp.get("plot"):
            (pa, pb, pc, pd) = sp["plot"]
            gpoly = Polygon(sp["plot"])
            sp["garden_ring"] = None
            if sp["garden"] and nr and "T" in sp:
                T, N = sp["T"], sp["N"]
                gu = sp["u0"] - sp["M"] + 2.0
                gv = (sp["vb"] + sp["vf"]) / 2
                gw = lambda u, v: (cx + T[0] * u + N[0] * v, cy + T[1] * u + N[1] * v)
                gr = [gw(gu - 1.5, gv - 2.2), gw(gu + 1.5, gv - 2.2), gw(gu + 1.5, gv + 2.2), gw(gu - 1.5, gv + 2.2)]
                gp = Polygon(gr)
                if gpoly.contains(gp) and not nb.intersects(gp) and not _lane(cell).intersects(gp.buffer(.6)) and poly.buffer(1.2).disjoint(gp):
                    sp["garden_ring"] = gr
            if sp["clothes"]:
                T, N = sp.get("T", (1, 0)), sp.get("N", (0, 1))
                ucv = (sp["vb"] + sp["vf"]) / 2
                cl = (cx + T[0] * r.uniform(sp["u0"], sp["u1"]) + N[0] * ucv,
                      cy + T[1] * r.uniform(sp["u0"], sp["u1"]) + N[1] * ucv)
                cp = Point(cl)
                if gpoly.contains(cp.buffer(.5)) and poly.buffer(1.6).distance(cp) > 1.2 and not nb.intersects(cp.buffer(.6)) and not (sp["garden_ring"] and Polygon(sp["garden_ring"]).distance(cp) < .8):
                    sp["clothes_at"] = cl
            if sp["tree"]:
                T, N = sp.get("T", (1, 0)), sp.get("N", (0, 1))
                tu = r.choice([sp["u0"] - 2.2, sp["u1"] + 2.2])
                tv = (sp["vb"] + sp["vf"]) / 2 + r.uniform(-3, 3)
                tp = Point(cx + T[0] * tu + N[0] * tv, cy + T[1] * tu + N[1] * tv)
                if gpoly.contains(tp.buffer(1.2)) and poly.buffer(1.5).distance(tp) > 1.0 and not nb.intersects(tp.buffer(.8)):
                    sp["tree_at"] = (tp.x, tp.y)
        out.append(sp)
    _C["specs"] = out
    return out


def _lane(cell):
    """traffic-lane polygons near the cell - same definition as the checker uses"""
    if "lane" not in _C:
        from ks import roads as RO
        bx = D.cells[cell]["bounds"]
        near = shapely.box(bx[0] - 30, bx[1] - 30, bx[2] + 30, bx[3] + 30)
        _C["lane"] = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                        for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
                                        and RO.line(r).intersects(near)])
    return _C["lane"]


def build(cell, m, lod):
    specs = _specs(cell)
    bx = D.cells[cell]["bounds"]
    inbox = SBox(bx[0] - 1.6, bx[1] - 1.6, bx[2] + 1.6, bx[3] + 1.6)
    dbox = SBox(bx[0] - .6, bx[1] - .6, bx[2] + .6, bx[3] + .6)
    nb = _C.get("nb")
    skipg = shapely.union_all([nb, _lane(cell)])
    for sp in specs:
        r = rng(sp["id"], "detail")
        if sp.get("drive"):
            _drive(m, sp["drive"], 2.3, clip=dbox)
        elif sp.get("walk"):
            _drive(m, sp["walk"], 1.4, clip=dbox)
        if lod: continue
        h = 1.5 if sp["fence"] != "hedge" else 1.2
        # yard fence
        if sp.get("plot") and sp["kind"] not in ("shed",):
            plot = sp["plot"]
            fp = [p for p in sp["front_pts"] if inbox.contains(Point(p))] if sp.get("has_front") and sp.get("front_pts") else None
            if fp and len(fp) < 2: fp = None
            for i in range(len(plot)):
                a, b = plot[i], plot[(i + 1) % len(plot)]
                if i == 2:
                    if fp:                                                       # front follows the road, gate at the door
                        door = Point(sp["door"])
                        k = int(np.argmin([math.dist(p, (door.x, door.y)) for p in fp]))
                        arcs = _arcs(fp)
                        _fence(m, fp, h, sp["fence"], r, (arcs[k] - 1.5, arcs[k] + 1.5), skipg)
                    continue
                if i == 1 and fp: b = fp[-1]
                if i == 3 and fp: a = fp[0]
                seg = _clip_seg(a, b, inbox)
                if seg is None: continue
                _fence(m, seg, h, sp["fence"], r, None, skipg)
        if sp.get("garden_ring") and all(inbox.contains(Point(p)) for p in sp["garden_ring"]):
            _garden(m, sp["garden_ring"], r)
        if sp.get("clothes_at"):
            T = sp.get("T", (1, 0))
            ang = math.atan2(T[1], T[0]) + .3
            x, y = sp["clothes_at"]
            ca, sa = math.cos(ang), math.sin(ang)
            p0 = (x - ca * 2.6, y - sa * 2.6); p1 = (x + ca * 2.6, y + sa * 2.6)
            if (inbox.contains(Point(p0)) and inbox.contains(Point(p1))
                    and not skipg.contains(Point(p0)) and not skipg.contains(Point(p1))):
                _clothes(m, x, y, ang, r)
        if sp["kind"] in ("shed", "utility") or (sp["kind"] == "yes" and b_area(sp) < 40):
            cx, cy = sp["c"]
            px, py = cx + r.uniform(-4, 4), cy + r.uniform(3, 6)
            if dbox.contains(Point(px, py)) and not skipg.intersects(Point(px, py).buffer(1.0)):
                _pile(m, px, py, r)


def b_area(sp):
    return Polygon(sp["ring"]).area


def place(cell):
    from ks import roads as R
    nb = _C.get("nb")
    bx = D.cells[cell]["bounds"]
    inbox = SBox(bx[0] - 1.6, bx[1] - 1.6, bx[2] + 1.6, bx[3] + 1.6)

    def free(x, y, pad=0.0):
        p = Point(x, y)
        return inbox.contains(p) and not R.in_lane(x, y) and not (nb is not None and nb.intersects(p.buffer(pad)))

    for sp in _specs(cell):
        r = rng(sp["id"], "place")
        if sp.get("tree_at"):
            x, y = sp["tree_at"]
            if free(x, y, .5):
                yield "trees/fruit", x, y, ground(x, y), r.uniform(0, 360), r.uniform(.7, 1.05)
        if sp.get("garden_ring"):
            g = sp["garden_ring"]
            for k in range(2):
                t = .3 + .4 * k
                x = g[0][0] + (g[1][0] - g[0][0]) * t; y = g[0][1] + (g[1][1] - g[0][1]) * t
                if free(x, y):
                    yield "trees/shrub", x, y, ground(x, y), 0, r.uniform(.6, 1.0)
        if sp["id"] in ("w477380363", "w477380257", "w477380351", "w477380256") and r.random() < .8:
            x = sp["c"][0] + r.uniform(-5, 5); y = sp["c"][1] + r.uniform(-6, 6)
            if _flat(x, y) and free(x, y, 1.2):
                yield r.choice(["vehicles/punto", "vehicles/hatch", "vehicles/wagon", "vehicles/logan"]), x, y, ground(x, y) + .02, r.uniform(0, 360), 1.0
    for sp in _specs(cell):
        if sp["kind"] in ("shed", "utility"):
            r = rng(sp["id"], "bag")
            if r.random() < .5:
                x = sp["c"][0] + r.uniform(-3, 3); y = sp["c"][1] + r.uniform(-3, 3)
                if free(x, y, .3):
                    yield "furniture/trashbag", x, y, ground(x, y), r.uniform(0, 360), r.uniform(.8, 1.1)


def _flat(x, y):
    zs = [ground(x + dx, y + dy) for dx, dy in ((0, 0), (2.2, 0), (-2.2, 0), (0, 2.2), (0, -2.2))]
    return max(zs) - min(zs) < .18