"""c45_19 - old village streets north of the Kon'o voyvoda row: front gardens with
fences, worn paths to the doors, clothes lines in the yards, benches under the trees.
Standalone: no imports from other cells."""
import math
import numpy as np
from shapely.geometry import Point
from ks import D, ground, rng, kit, surfaces, cell_box
from ks import roads as R

BOX = None
SF = None
BP = []          # building polygons for collision checks

DZ = {"grass": .06, "yard": .06, "wood": .06, "bare": .02, "industrial": .02,
      "pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13, "parking": .0}
BAD = ("carriageway", "pavement", "building", "water", "steps", "path_paved", "path_unpaved")

METAL = ["#707a72", "#8a8f8c", "#6e7a72"]          # weathered tube fences
WOODC = ["#a8946f", "#9c8a6a", "#b09a76"]
POSTC = "#a8a49c"


def _init(cell):
    global BOX, SF, BP
    BOX = cell_box(cell)
    SF = list(surfaces(cell).items())
    BP = [(b, b.poly()) for b in D.in_cell("buildings", cell)]


def _cls(x, y):
    for c, g in SF:
        if g.contains(Point(x, y)):
            return c
    return "yard"


def _free(x, y, margin=0.0):
    """Is (x,y) inside the cell, out of the traffic lanes and out of buildings?"""
    if not (BOX.bounds[0] + margin <= x <= BOX.bounds[2] - margin and BOX.bounds[1] + margin <= y <= BOX.bounds[3] - margin):
        return False
    if R.in_lane(x, y):
        return False
    p = Point(x, y)
    return not any(g.buffer(margin).contains(p) for _, g in BP)


def _street_edge(b):
    """The edge that faces a street: smallest road_dist with party < .5."""
    best = None
    for e in b.get("edges") or []:
        rd = e.get("road_dist")
        if rd is None or e.get("party", 0) > .5:
            continue
        if best is None or rd < best["road_dist"]:
            best = e
    return best


def _arc(P):
    s = [0.0]
    for i in range(len(P) - 1):
        s.append(s[-1] + math.dist(P[i], P[i + 1]))
    return s


def _dd(P, z):
    o = [(P[0], z[0])]
    for p, zz in zip(P[1:], z[1:]):
        if math.dist(o[-1][0], p) > 1e-6:
            o.append((p, zz))
    return [a for a, _ in o], [b for _, b in o]


def _slice(P, z, u0, u1):
    """Points of the polyline between arc lengths u0 and u1, z interpolated."""
    if len(P) < 2:
        return list(P), list(z)
    s = _arc(P)
    out = []
    for i in range(len(P)):
        if u0 - 1e-6 <= s[i] <= u1 + 1e-6:
            out.append((P[i], z[i]))
    # add exact ends
    for u in (u0, u1):
        p, zz = _at(P, z, u)
        if not any(math.dist(p, a) < 1e-6 for a, _ in out):
            out.insert(0 if u == u0 else len(out), (p, zz))
    return _dd([o[0] for o in out], [o[1] for o in out])


def _at(P, z, u):
    s = _arc(P)
    u = min(max(u, 0), s[-1])
    i = max(0, len(s) - 2)
    for k in range(len(s) - 1):
        if s[k] <= u <= s[k + 1]:
            i = k
            break
    t = (u - s[i]) / max(s[i + 1] - s[i], 1e-9)
    return (P[i][0] + (P[i + 1][0] - P[i][0]) * t, P[i][1] + (P[i + 1][1] - P[i][1]) * t), z[i] + (z[i + 1] - z[i]) * t


def _runs(P, z, good):
    """Maximal runs of consecutive True in good."""
    out, cur = [], []
    for p, zz, g in zip(P, z, good):
        if g:
            cur.append((p, zz))
        else:
            if len(cur) > 1:
                out.append(cur)
            cur = []
    if len(cur) > 1:
        out.append(cur)
    return out


def _fence(m, P, z, style, r):
    if style == "hedge":
        kit.hedge(m, np.array(P), np.array(z) + .02, 1.0 + r.uniform(-.1, .1), 0, r, half=.32)
    elif style == "metal":
        col = r.choice(METAL)
        hgt = 1.0 + r.uniform(-.08, .15)
        nxt = 0.0
        acc = 0.0
        for i in range(len(P) - 1):
            seg = math.dist(P[i], P[i + 1])
            if seg < 1e-9:
                continue
            while nxt <= acc + seg:
                t = (nxt - acc) / seg
                x = P[i][0] + (P[i + 1][0] - P[i][0]) * t
                y = P[i][1] + (P[i + 1][1] - P[i][1]) * t
                zz = z[i] + (z[i + 1] - z[i]) * t
                m.box("metal", (x, y, zz + hgt / 2), (.09, .09, hgt), color=col)
                nxt += 2.2
            acc += seg
        m.tube("metal", [(x, y, zz + .58) for (x, y), zz in zip(P, z)], .025, 4, color=col)
        m.tube("metal", [(x, y, zz + hgt - .06) for (x, y), zz in zip(P, z)], .025, 4, color=col)
    elif style == "wire":
        nxt, acc = 0.0, 0.0
        for i in range(len(P) - 1):
            seg = math.dist(P[i], P[i + 1])
            if seg < 1e-9:
                continue
            while nxt <= acc + seg:
                t = (nxt - acc) / seg
                x = P[i][0] + (P[i + 1][0] - P[i][0]) * t
                y = P[i][1] + (P[i + 1][1] - P[i][1]) * t
                zz = z[i] + (z[i + 1] - z[i]) * t
                m.box("concrete", (x, y, zz + .6), (.12, .12, 1.2), color=POSTC)
                nxt += 3.0
            acc += seg
        for h in (.5, .85, 1.15):
            m.tube("metal", [(x, y, zz + h) for (x, y), zz in zip(P, z)], .008, 4, color="#8a8a8a")
    else:                                   # planks
        col = r.choice(WOODC)
        step = .42
        acc = 0.0
        for i in range(len(P) - 1):
            seg = math.dist(P[i], P[i + 1])
            t = step / 2 / max(seg, .01)
            while t < 1:
                x = P[i][0] + (P[i + 1][0] - P[i][0]) * t
                y = P[i][1] + (P[i + 1][1] - P[i][1]) * t
                zz = z[i] + (z[i + 1] - z[i]) * t
                h = .95 + r.uniform(-.12, .25)
                m.box("wood", (x, y, zz + h / 2), (.3, .05, h), rot=math.degrees(math.atan2(P[i + 1][1] - P[i][1], P[i + 1][0] - P[i][0])), color=col)
                t += step / max(seg, .01)
            acc += seg


def build(cell, m, lod):
    if lod > 0:
        return
    _init(cell)
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("house", "apartments", "yes") or b["levels"] > 3:
            continue
        e = _street_edge(b)
        if not e:
            continue
        r = rng(b["id"], "fence")
        p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
        n = e["normal"]
        off = 2.6
        P, z, good = [], [], []
        n_s = max(3, int(e["len"] / .6))
        for i in range(n_s + 1):
            t = i / n_s
            x = p[0] + (q[0] - p[0]) * t + n[0] * off
            y = p[1] + (q[1] - p[1]) * t + n[1] * off
            g = _free(x, y, .3) and _cls(x, y) not in BAD
            P.append((x, y))
            z.append(float(ground(x, y)) + DZ.get(_cls(x, y), .06))
            good.append(g)
        runs = [ru for ru in _runs(P, z, good) if math.dist(ru[0][0], ru[-1][0]) > 2.0]
        if not runs:
            continue
        runs.sort(key=lambda ru: math.dist(ru[0][0], ru[-1][0]), reverse=True)
        style = r.choice(["metal", "metal", "plank", "hedge", "wire"])
        Pp = [a for a, _ in runs[0]]
        zz = [v for _, v in runs[0]]
        s = _arc(Pp)
        L = s[-1]
        gate = (L / 2 - 1.2, L / 2 + 1.2)
        a1, z1 = _slice(Pp, zz, 0, gate[0])
        a2, z2 = _slice(Pp, zz, gate[1], L)
        if len(a1) > 1:
            _fence(m, a1, z1, style, r)
        if len(a2) > 1:
            _fence(m, a2, z2, style, r)
        # worn path from the gate to the door
        (gx, gy), _ = _at(Pp, zz, L / 2)
        dx = (p[0] + q[0]) / 2 + n[0] * .5
        dy = (p[1] + q[1]) / 2 + n[1] * .5
        if _free(gx, gy) and _free(dx, dy):
            m.ribbon("gravel", [(gx, gy), (dx, dy)], .8, lambda xs, ys: np.asarray(ground(xs, ys)) + .09, color="#d8d0be")
        # clothes line in the back yard of some houses
        if r.random() < .4:
            cx = b["centre"][0] - n[0] * 6.5
            cy = b["centre"][1] - n[1] * 6.5
            d = (-n[1], n[0])
            a = (cx - d[0] * 2, cy - d[1] * 2)
            b2 = (cx + d[0] * 2, cy + d[1] * 2)
            if _free(cx, cy, .5) and _free(*a, .3) and _free(*b2, .3):
                za, zb = float(ground(*a)) + .06, float(ground(*b2)) + .06
                m.box("wood", (a[0], a[1], za + 1.1), (.08, .08, 2.2), color=WOODC[0])
                m.box("wood", (b2[0], b2[1], zb + 1.1), (.08, .08, 2.2), color=WOODC[0])
                m.tube("metal", [(a[0], a[1], za + 2.1), (b2[0], b2[1], zb + 2.1)], .01, 4, color="#777777")
                if r.random() < .6:
                    t = .3 + r.random() * .4
                    mx = a[0] + (b2[0] - a[0]) * t
                    my = a[1] + (b2[1] - a[1]) * t
                    m.quad("fabric", (mx - .4, my, za + 2.05), (mx + .4, my, za + 2.05), (mx + .4, my, za + 1.1), (mx - .4, my, za + 1.1), color=r.choice(["#c8c2b4", "#a8b0b8", "#b8a8a0"]))


def place(cell):
    _init(cell)
    trees = [t for t in D.points.get("tree", []) if t["cell"] == cell]
    k = 0
    for t in trees[::4]:
        x, y = t["x"], t["y"] - 2.2
        if not _free(x, y, .2) or _cls(x, y) in ("pavement",):
            continue
        k += 1
        if k > 8:
            break
        yield "furniture/bench_iron", x, y, float(ground(x, y)) + .06, rng(x, y).choice([0, 90, 180, 270]), 1.0