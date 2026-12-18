"""c-7_04, Karpuzitsa (Карпузица): low village-suburb cell.

What the map data leaves empty and a person from here would notice:
every plot has its own front yard with a fence or hedge (concrete panels,
wire on posts, sheet metal, low brick), a worn path from the door to the
gate, a clothes line in the yard; the 7-floor slab on Миле Попйорданов gets
a paved walk along its street face with bins and benches; the bus shelter on
Монтевидео stands at the mapped stop.  Heights always from ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, kit
from ks import roads as R

PLOT_KINDS = ("house", "detached", "semidetached_house", "bungalow", "yes", "apartments", "residential")
ROAD_KINDS = ("residential", "service", "tertiary", "unclassified", "living_street")
CONC = "#b0aca1"
PANEL = ["#b8b4a8", "#ada89b", "#c2beb2", "#a5a196"]
RUST = ["#8a5f43", "#7c6a54", "#6f7a70", "#8d8578", "#7f5638"]
WOOD = "#8a6f52"
BRICKW = "#a87e64"
HEDGE = "#4c5e37"


def _roads(cell):
    out = []
    for r in D.in_cell("roads", cell):
        if r.get("kind") in ROAD_KINDS and (r.get("width") or 6) <= 9:
            out.append(r)
    return out


def _proj(p, line):
    """foot of p on line, tangent of the line there, distance."""
    p = np.asarray(p[:2], float)
    s = line.project(Point(p))
    foot = line.interpolate(s)
    pts = np.array(line.coords)
    seg = np.hypot(*np.diff(pts, axis=0).T)
    acc = np.r_[0.0, np.cumsum(seg)]
    t = np.array([1.0, 0.0])
    for j in range(len(seg)):
        if acc[j + 1] >= s - 1e-9:
            t = (pts[j + 1] - pts[j]) / max(seg[j], 1e-9)
            break
    return np.array([foot.x, foot.y]), t, float(np.hypot(*(p - np.array([foot.x, foot.y]))))


def _door(b, target):
    """point on the building ring nearest to target."""
    best, bp = 1e9, None
    ring = b["ring"]
    for i in range(len(ring)):
        p, q = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
        d = q - p
        L2 = d @ d
        u = max(0.0, min(1.0, ((target - p) @ d) / L2)) if L2 > 0 else 0.0
        c = p + d * u
        dd = np.hypot(*(target - c))
        if dd < best:
            best, bp = dd, c
    return bp


def _post(m, x, y, h, mat, color, w=0.09):
    z = ground(x, y)
    m.box(mat, (x, y, z + h / 2 - 0.12), (w, w, h), 0.0, color)


def _rail(m, p, q, v, mat, color, t=0.05):
    z = ground(*p) + v
    z2 = ground(*q) + v
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    rot = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    m.box(mat, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (z + z2) / 2), (L, t, t), rot, color)


def build(cell, m, lod):
    if lod > 0:
        return
    r0 = rng(cell, "cell")
    S = surfaces(cell)
    pav, car = S.get("pavement"), S.get("carriageway")
    bx = D.cells[cell]["bounds"]
    hs_all = shapely.union_all([b.poly().buffer(-0.3) for b in D.in_cell("buildings", cell)])
    shapely.prepare(hs_all)
    ok = lambda x, y: bx[0] + 2.2 < x < bx[2] - 2.2 and bx[1] + 2.2 < y < bx[3] - 2.2 and not hs_all.contains(Point(x, y)) and not R.in_lane(x, y)
    roads = _roads(cell)
    lines = [(r, LineString(r["pts"])) for r in roads if (r.get("width") or 0) >= 5.0] or             [(r, LineString(r["pts"])) for r in roads]
    houses = [b for b in D.in_cell("buildings", cell)
              if b["levels"] <= 3 and b["kind"] in PLOT_KINDS and b["area"] >= 45]
    for b in houses:
        r = rng(b["id"], "plot")
        c = np.array(b["centre"][:2])
        best = None
        for road, ln in lines:
            foot, t, dist = _proj(c, ln)
            if best is None or dist < best[2]:
                best = (road, ln, dist, foot, t)
        road, ln, dist, foot, t = best
        if dist > 45:
            continue
        nrm = np.array([-t[1], t[0]])
        side = 1.0 if np.dot(c - foot, nrm) >= 0 else -1.0
        door = _door(b, foot)
        # --- worn path door -> gate, laid on the terrain
        d = (road.get("width") or 6) / 2 + 2.3
        fp = foot + nrm * side * d
        for _ in range(4):
            if pav is not None and pav.contains(Point(fp)):
                d += 0.7
                fp = foot + nrm * side * d
            else:
                break
        if (car is not None and car.contains(Point(fp))) or R.in_lane(fp[0], fp[1]):
            fp = foot + nrm * side * (d + 1.5)
            if R.in_lane(fp[0], fp[1]):
                continue
        # keep inside the cell, out of the buildings
        if not ok(fp[0], fp[1]):
            continue
        gate = np.array([fp[0] + t[0] * 0.0, fp[1] + t[1] * 0.0])
        # gate sits on the line in front of the door: project door on the fence line
        gate = foot + nrm * side * d + t * float(np.dot(c - foot, t))
        path = LineString([door, (door + gate) / 2 + nrm * side * 0.3, gate]).buffer(0.65, cap_style=2, join_style=2)
        if not any(hs.contains(Point(*door)) or hs.contains(Point(*gate)) for hs in (hs_all,)):
            m.drape("gravel", path, 0.05, 2.0, "#cfc8ba")
        # --- front yard fence, two halves with a gate gap
        hw = max(3.5, min(6.5, (b["box"][0] + b["box"][1]) / 4.0))
        style = r.choice(["panel", "wire", "sheet", "brick", "hedge"])
        col = r.choice(PANEL) if style == "panel" else (r.choice(RUST) if style == "sheet" else None)
        for sgn in (-1, 1):
            a0 = gate + t * sgn * 0.8
            a1 = gate + t * sgn * hw
            n_post = max(2, int(round(hw / 2.4)))
            posts = [a0 + (a1 - a0) * i / n_post for i in range(n_post + 1)]
            if style == "hedge":
                if not (bx[0] + 2 < a0[0] < bx[2] - 2 and bx[1] + 2 < a0[1] < bx[3] - 2):
                    a0 = a0 * 0.5 + gate * 0.5
                kit.hedge(m, np.array([a0, a1]), np.array([ground(*a0), ground(*a1)]), 1.1, 0, r)
                continue
            for p in posts:
                if not ok(p[0], p[1]):
                    continue
                _post(m, p[0], p[1], 1.5 if style != "brick" else 1.0,
                      "concrete" if style in ("panel", "wire") else "wood",
                      CONC if style in ("panel", "wire") else WOOD, 0.1 if style == "panel" else 0.08)
            for i in range(n_post):
                p, q = posts[i], posts[i + 1]
                if not ok((p[0] + q[0]) / 2, (p[1] + q[1]) / 2):
                    continue
                if style == "panel":
                    mid = (p + q) / 2
                    rot = math.degrees(math.atan2(t[1], t[0]))
                    z = ground(*mid)
                    m.box("concrete", (mid[0], mid[1], z + 0.72), (float(np.hypot(*(q - p))) - 0.12, 0.06, 1.44), rot, col)
                elif style == "sheet":
                    mid = (p + q) / 2
                    rot = math.degrees(math.atan2(t[1], t[0]))
                    z = ground(*mid)
                    m.box("metal", (mid[0], mid[1], z + 0.78), (float(np.hypot(*(q - p))) - 0.05, 0.04, 1.56), rot, col)
                elif style == "brick":
                    mid = (p + q) / 2
                    rot = math.degrees(math.atan2(t[1], t[0]))
                    z = ground(*mid)
                    m.box("brick", (mid[0], mid[1], z + 0.45), (float(np.hypot(*(q - p))) - 0.04, 0.24, 0.9), rot, BRICKW)
                else:
                    for v in (0.45, 0.95, 1.42):
                        _rail(m, p, q, v, "metal_dark", "#6b6f6c", 0.045)
        # --- a gate leaf in the gap, so the opening reads as a gate and not a hole
        if ok(gate[0], gate[1]):
            gt_mat = "wood" if style in ("brick", "hedge") else "metal_dark"
            gt_col = WOOD if gt_mat == "wood" else "#63676a"
            for v in (0.5, 1.0):
                _rail(m, gate - t * 0.75, gate + t * 0.75, v, gt_mat, gt_col, 0.05)
            for k in range(4):
                p = gate + t * (-0.6 + k * 0.4)
                _post(m, p[0], p[1], 1.15, gt_mat, gt_col, 0.05)
        # --- clothes line in the yard of some houses
        if r.random() < .5:
            cl = gate + nrm * side * (2.5 + r.random() * 2.0) + t * r.uniform(-2.0, 2.0)
            p2 = cl + t * 4.0
            if ok(cl[0], cl[1]) and ok(p2[0], p2[1]):
                    _post(m, cl[0], cl[1], 2.0, "wood", WOOD, 0.07)
                    _post(m, p2[0], p2[1], 2.0, "wood", WOOD, 0.07)
                    _rail(m, cl, p2, 1.85, "metal_dark", "#5a5e61", 0.045)
        # --- a small fenced garden bed by the door now and then
        if r.random() < .35:
            bed = door + nrm * side * 1.6 + t * r.uniform(-1.5, 1.5)
            if ok(bed[0], bed[1]) and ok(*(bed - t * 0.8)[:2]) and ok(*(bed + t * 0.8)[:2]):
                rot = math.degrees(math.atan2(t[1], t[0]))
                z = ground(*bed)
                m.box("soil", (bed[0], bed[1], z + 0.10), (2.4, 1.2, 0.2), rot, "#6b5a44")
                kit.hedge(m, np.array([bed - t * 0.8, bed, bed + t * 0.8]),
                          np.full(3, z), 0.55, 0, r)

    # --- paved walk along the street face of the 7-floor slab (Миле Попйорданов 20)
    slab = D.by_id.get("w176540870")
    if slab is not None:
        ring = slab["ring"]
        strips = []
        spoly = slab.poly()
        for i in range(len(ring)):
            p, q = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
            d = q - p
            L = np.hypot(*d)
            if L < 4:
                continue
            n = np.array([d[1], -d[0]]) / L
            mid = (p + q) / 2
            if spoly.contains(Point(*(mid + n * 1.0))):
                n = -n                               # make sure n points out of the building
            if n[1] < -0.5:                          # faces south: the street side
                a = mid + n * 1.1
                bb = mid + d + n * 1.1
                if all(ok(v[0], v[1]) for v in (a, (a + bb) / 2, bb)) and not hs_all.contains(Point(*(a + bb) / 2)):
                    strips.append(LineString([a, bb]).buffer(0.8, cap_style=2, join_style=2))
        for g in strips:
            m.drape("paving", g, 0.14, 2.0, "#c4c0b6")


def _z(x, y, pav):
    return ground(x, y) + (0.13 if pav is not None and pav.contains(Point(x, y)) else 0.0)


def place(cell):
    S = surfaces(cell)
    pav = S.get("pavement")
    # bus shelter + bin at the mapped stop on Монтевидео
    stops = [p for p in D.points.get("bus_stop", []) if p.get("cell") == cell]
    for st in stops:
        x, y = st["x"], st["y"]
        best = None
        for road in D.in_cell("roads", cell):
            ln = LineString(road["pts"])
            foot, t, dist = _proj(np.array([x, y]), ln)
            if best is None or dist < best[2]:
                best = (road, ln, dist, foot, t)
        road, ln, dist, foot, t = best
        nrm = np.array([-t[1], t[0]])
        side = 1.0 if np.dot(np.array([x, y]) - foot, nrm) >= 0 else -1.0
        sx, sy = x + nrm[0] * side * 1.6, y + nrm[1] * side * 1.6
        if R.in_lane(sx, sy) or (pav is not None and not pav.contains(Point(sx, sy))):
            sx, sy = x + nrm[0] * side * 2.6, y + nrm[1] * side * 2.6
        rot = math.degrees(math.atan2(-nrm[1] * side, -nrm[0] * side))
        yield "furniture/shelter", round(sx, 1), round(sy, 1), round(_z(sx, sy, pav), 2), round(rot, 1), 1.0
        bx_, by_ = sx + t[0] * 2.2, sy + t[1] * 2.2
        yield "furniture/bin_steel", round(bx_, 1), round(by_, 1), round(_z(bx_, by_, pav), 2), 0.0, 1.0
    # waste containers where the bins of a few plots collect
    for gx, gy, ang in ((-3150.0, -729.0, 200.0), (-3096.0, -703.0, 160.0), (-3126.0, -770.0, 250.0)):
        x, y = R.push_out(gx, gy) or (gx, gy)
        if R.in_lane(x, y):
            continue
        yield "furniture/container_green", round(x, 1), round(y, 1), round(_z(x, y, pav), 2), ang, 1.0
        yield "furniture/bin_steel", round(x + 1.0, 1), round(y + 0.4, 1), round(_z(x + 1.0, y + 0.4, pav), 2), ang + 90.0, 1.0
    # benches: slab courtyard, the stop, and the Букет street corner
    for bx_, by_, rot in ((-3152.0, -793.0, 90.0), (-3120.0, -794.0, 90.0),
                          (-3013.5, -651.0, 315.0), (-3086.0, -712.0, 20.0)):
        x, y = R.push_out(bx_, by_) or (bx_, by_)
        if R.in_lane(x, y):
            continue
        yield "furniture/bench_iron", round(x, 1), round(y, 1), round(_z(x, y, pav), 2), rot, 1.0
    # a bench and a bin by the restaurant corner, where people sit and dump bags
    for fx, fy, nm, rot in ((-3144.0, -742.0, "furniture/bench_iron", 200.0),
                            (-3141.5, -741.0, "furniture/bin_steel", 110.0)):
        x, y = R.push_out(fx, fy) or (fx, fy)
        if R.in_lane(x, y):
            continue
        yield nm, round(x, 1), round(y, 1), round(_z(x, y, pav), 2), rot, 1.0