"""c45_18 - the industrial edge of the village: warehouses and a few houses left on
Стоян Попов, open ground crossed by worn footways, benches on the footway, one waste
container by the houses. Standalone: no imports from other cells."""
import math
import numpy as np
from shapely.geometry import Point
from ks import D, ground, rng, kit, surfaces, cell_box
from ks import roads as R

BOX = None
SF = None
BP = []

DZ = {"grass": .06, "yard": .06, "wood": .06, "bare": .02, "industrial": .02,
      "pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13, "parking": .0}
BAD = ("carriageway", "pavement", "building", "water", "steps", "path_paved", "path_unpaved")
METAL = ["#707a72", "#8a8f8c", "#6e7a72"]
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
    if not (BOX.bounds[0] + margin <= x <= BOX.bounds[2] - margin and BOX.bounds[1] + margin <= y <= BOX.bounds[3] - margin):
        return False
    if R.in_lane(x, y):
        return False
    p = Point(x, y)
    return not any(g.buffer(margin).contains(p) for _, g in BP)


def _street_edge(b, max_rd=30):
    best = None
    for e in b.get("edges") or []:
        rd = e.get("road_dist")
        if rd is None or rd > max_rd or e.get("party", 0) > .5:
            continue
        if best is None or rd < best["road_dist"]:
            best = e
    return best


def _arc(P):
    s = [0.0]
    for i in range(len(P) - 1):
        s.append(s[-1] + math.dist(P[i], P[i + 1]))
    return s


def _at(P, z, u):
    s = _arc(P)
    u = min(max(u, 0), s[-1])
    i = 0
    for k in range(len(s) - 1):
        if s[k] <= u <= s[k + 1]:
            i = k
            break
    t = (u - s[i]) / max(s[i + 1] - s[i], 1e-9)
    return (P[i][0] + (P[i + 1][0] - P[i][0]) * t, P[i][1] + (P[i + 1][1] - P[i][1]) * t), z[i] + (z[i + 1] - z[i]) * t


def _dd(P, z):
    o = [(P[0], z[0])]
    for p, zz in zip(P[1:], z[1:]):
        if math.dist(o[-1][0], p) > 1e-6:
            o.append((p, zz))
    return [a for a, _ in o], [b for _, b in o]


def _slice(P, z, u0, u1):
    if len(P) < 2:
        return list(P), list(z)
    s = _arc(P)
    out = []
    for i in range(len(P)):
        if u0 - 1e-6 <= s[i] <= u1 + 1e-6:
            out.append((P[i], z[i]))
    for u in (u0, u1):
        p, zz = _at(P, z, u)
        if not any(math.dist(p, a) < 1e-6 for a, _ in out):
            out.insert(0 if u == u0 else len(out), (p, zz))
    Pp, zz = _dd([o[0] for o in out], [o[1] for o in out])
    return Pp, zz


def _runs(P, z, good):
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
    else:
        col = r.choice(WOODC)
        step = .42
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


def _near_road(b):
    """Nearest road line and the point on it facing the house."""
    c = Point(b["centre"])
    best = None
    for rd in D.in_cell("roads", b["cell"]):
        if rd.get("bridge") or rd.get("tunnel"):
            continue
        for i in range(len(rd["pts"]) - 1):
            a, bb = rd["pts"][i], rd["pts"][i + 1]
            L = Point(a[0], a[1])
            import shapely
            ls = shapely.LineString([(a[0], a[1]), (bb[0], bb[1])])
            d = ls.distance(c)
            if best is None or d < best[0]:
                s = ls.project(c)
                p = ls.interpolate(s)
                best = (d, p, ls, rd)
    return best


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
        off = 2.2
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
        L = _arc(Pp)[-1]
        a1, z1 = _slice(Pp, zz, 0, L / 2 - 1.2)
        a2, z2 = _slice(Pp, zz, L / 2 + 1.2, L)
        if len(a1) > 1:
            _fence(m, a1, z1, style, r)
        if len(a2) > 1:
            _fence(m, a2, z2, style, r)
        # worn footway across the open ground from the nearest road to the door side
        nr = _near_road(b)
        if nr:
            d, pnt, ls, rd = nr
            if 3 < d < 70:
                nrm = np.array([b["centre"][0] - pnt.x, b["centre"][1] - pnt.y])
                nrm = nrm / (np.linalg.norm(nrm) or 1)
                x0 = pnt.x + nrm[0] * (rd.get("width", 2) / 2 + .4)
                y0 = pnt.y + nrm[1] * (rd.get("width", 2) / 2 + .4)
                x1 = b["centre"][0] - nrm[0] * 3
                y1 = b["centre"][1] - nrm[1] * 3
                # walk from the road towards the house; stop at the first obstacle,
                # keep the path only if it nearly reaches the house side
                Lp = math.dist((x0, y0), (x1, y1))
                n_s = max(3, int(Lp))
                t_ok = 0.0
                for t in np.linspace(0, 1, n_s):
                    xx, yy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                    if not _free(xx, yy, .25) or _cls(xx, yy) in ("carriageway", "building", "water", "steps"):
                        break
                    t_ok = t
                if t_ok * Lp > Lp - 3.0 and t_ok > .2:
                    xe, ye = x0 + (x1 - x0) * min(t_ok + .02, 1), y0 + (y1 - y0) * min(t_ok + .02, 1)
                    m.ribbon("gravel", [(x0, y0), (xe, ye)], 1.0,
                             lambda xs, ys: np.asarray(ground(xs, ys)) + .09, color="#d8d0be")


def place(cell):
    _init(cell)
    fw = [rd for rd in D.in_cell("roads", cell) if rd["kind"] == "footway"]
    k = 0
    for rd in fw:
        for i in range(len(rd["pts"]) - 1):
            a, b = rd["pts"][i], rd["pts"][i + 1]
            L = math.dist(a, b)
            for t in (.3, .7):
                x = a[0] + (b[0] - a[0]) * t + 1.6
                y = a[1] + (b[1] - a[1]) * t + 1.6
                if not _free(x, y, .4) or _cls(x, y) in BAD:
                    continue
                k += 1
                if k > 4:
                    return
                yield "furniture/bench_iron", x, y, float(ground(x, y)) + .02, 90, 1.0
    # one waste container by the houses, pushed out of the lanes
    for b in D.in_cell("buildings", cell):
        if b["kind"] in ("house", "apartments") and b["centre"][1] > 2140:
            x, y = b["centre"][0] + 6, b["centre"][1] - 6
            q = R.push_out(x, y)
            if q and _free(q[0], q[1], .5):
                yield "furniture/container_green", q[0], q[1], float(ground(*q)) + .06, 20, 1.0
            break