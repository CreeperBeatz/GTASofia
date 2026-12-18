"""Streets and courtyards of c-18_16 (Suhodol centre): village houses along "Кирил Христов",
the service lane to the south and the west road. What the generic modules leave empty here:
- worn dirt paths from the pavement gate to every front door (the grass alone reads as a lawn,
  these yards are crossed on foot every day);
- low front garden fences (lime plaster wall, old plank fence or metal tube fence, one per
  family, with a gate gap where the path arrives);
- flowerbeds of geraniums and marigolds beside the front doors;
- clothes lines in the back yards, wood piles by the sheds;
- a gravel apron in front of the garage;
- benches and a bin under the big roadside trees, where the whole street sits in the evening.
Standalone file: no imports from other gen/cells or gen/landmarks.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, box
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-18_16"
PATH_DZ = .075                     # worn path sits just above the grass drape (.06)
FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]
CLOTH = ["#cfc9bd", "#aeb6c2", "#b8a48e", "#93a3ad", "#c2b0a0", "#8f9c8a"]   # sun-faded sheets
WOOD_C = ["#8a7458", "#7d6a50", "#94805f", "#6f5f48"]


def _dbl(m, mat, A, B, C, D, color=None):
    """Double-sided quad."""
    m.tri(mat, [A, B, C, A, C, D, C, B, A, D, C, A], None, color)


def _cls_at(S, x, y):
    """Ground class of the point, for the height a prop stands on."""
    for k in ("pavement", "path_paved", "steps"):
        g = S.get(k)
        if g is not None and g.contains(Point(x, y)): return k
    return "grass"


def _outside(S, x, y, pad=0.0):
    """True where nothing is built and no car drives."""
    if R.in_lane(x, y, .4): return False
    g = S.get("building")
    return g is None or not g.buffer(pad).contains(Point(x, y))


def _fence_line(m, r, a, b, kind, col):
    """One straight fence run a->b (2D). kind: wall | planks | tubes."""
    za = ground(*a) + .0; zb = ground(*b) + .0
    L = math.dist(a, b)
    n = max(1, int(L / 2.2))
    for i in range(n):
        p = np.asarray(a) + (np.asarray(b) - np.asarray(a)) * (i / n)
        q = np.asarray(a) + (np.asarray(b) - np.asarray(a)) * ((i + 1) / n)
        zp, zq = ground(*p), ground(*q)
        if kind == "wall":
            _dbl(m, "plaster", [p[0], p[1], zp + .0], [q[0], q[1], zq + .0],
                 [q[0], q[1], zq + .78], [p[0], p[1], zp + .78], col)
            _dbl(m, "concrete", [p[0], p[1], zp + .78], [q[0], q[1], zq + .78],
                 [q[0], q[1], zq + .86], [p[0], p[1], zp + .86], "#b3aea2")   # coping
        elif kind == "planks":
            _dbl(m, "wood", [p[0], p[1], zp + .05], [q[0], q[1], zq + .05],
                 [q[0], q[1], zq + 1.32], [p[0], p[1], zp + 1.32], col)
        else:
            m.tube("metal", [[p[0], p[1], zp + 1.05], [q[0], q[1], zq + 1.05]], .022, 5, "#787d80")
            m.tube("metal", [[p[0], p[1], zp + .55], [q[0], q[1], zq + .55]], .018, 5, "#787d80")
    # posts
    for i in range(n + 1):
        p = np.asarray(a) + (np.asarray(b) - np.asarray(a)) * (i / n)
        z = ground(*p)
        if kind == "tubes":
            m.box("metal", (p[0], p[1], z + .55), (.06, .06, 1.12), 0, "#6d7275")
        elif kind == "planks":
            m.box("wood", (p[0], p[1], z + .7), (.1, .1, 1.42), 0, "#6f5f48")


def build(cell, m, lod):
    if lod > 0: return
    S = surfaces(cell)
    boxc = cell_box(cell)
    roads = D.in_cell("roads", cell)
    blds = [b for b in D.buildings if b.cell == CELL]
    houses = [b for b in blds if b.kind in ("house", "yes", "apartments")]
    sheds = [b for b in blds if b.kind == "utility"]

    for b in houses:
        r = rng(b.id, "yard")
        me = b.main_edge()
        if not me: continue
        ring = list(b.ring)
        i = me["i"]
        p0, p1 = np.asarray(ring[i][:2], float), np.asarray(ring[(i + 1) % len(ring)][:2], float)
        wmid = (p0 + p1) / 2
        n = np.asarray(me["normal"], float); n = n / (np.linalg.norm(n) or 1)
        front = me.get("road") is not None and (me.get("road_dist") or 99) < 24

        # ---- worn path: from just off the pavement to the front door
        start = None
        if front:
            q = wmid + n * .8
            for step in np.arange(1.0, 42, .5):
                q = wmid + n * step
                if not boxc.contains(Point(q)): break
                if any(S.get(k) is not None and S[k].contains(Point(q)) for k in ("pavement", "path_paved")):
                    start = q - n * .9                        # on the grass, at the pavement edge
                    break
                if S.get("building") is not None and S["building"].buffer(.4).contains(Point(q)): break
        else:
            start = wmid + n * 6
        if start is not None and np.linalg.norm(start - wmid) > 2.0:
            pts = [start]
            d = wmid + n * .7 - start
            Ln = np.linalg.norm(d); u = d / Ln
            perp = np.array([-u[1], u[0]])
            k = 4
            for j in range(1, k):
                t = j / k
                pts.append(start + d * t + perp * r.uniform(-.55, .55) * math.sin(math.pi * t))
            pts.append(list(wmid + n * .7))
            m.ribbon("gravel", [tuple(p) for p in pts], r.uniform(1.0, 1.3),
                     lambda xs, ys: ground(xs, ys) + PATH_DZ, "#c9bfa9")

            # ---- front garden fence with a gate gap where the path arrives
            if r.random() < .55:
                fdir = perp                                  # along the street side
                fpos = start + (wmid - start) * r.uniform(.42, .6)
                halfw = min(13, max(5, math.dist(p0, p1) * 1.2))
                gap = .75
                kind = r.choice(["wall", "planks", "tubes", "planks", "wall"])
                col = r.choice(["#e6dcc4", "#d9cfae", "#cfc4ae"]) if kind == "wall" else r.choice(WOOD_C)
                for (s0, s1) in ((-halfw / 2, -gap / 2), (gap / 2, halfw / 2)):
                    A = fpos + fdir * s0; B = fpos + fdir * s1
                    if boxc.contains(Point(A)) and boxc.contains(Point(B)):
                        _fence_line(m, r, tuple(A), tuple(B), kind, col)

        # ---- flowerbed beside the door
        if front and r.random() < .55:
            along = (p1 - p0); La = np.linalg.norm(along); ua = along / La
            side = 1 if r.random() < .5 else -1
            c0 = wmid + ua * side * r.uniform(1.4, 2.6)
            bw, bd = 2.2, .85
            cA = c0 - ua * bw / 2 + n * .8; cB = c0 + ua * bw / 2 + n * .8
            cC = cB + n * bd; cD = cA + n * bd
            ringp = [cA, cB, cC, cD]
            if all(boxc.contains(Point(*p)) and _outside(S, *p, .2) for p in ringp):
                zs = [ground(*p) for p in ringp]
                for j in range(4):
                    k2 = (j + 1) % 4
                    m.tri("soil", [ringp[j][0], ringp[j][1], zs[j] + .07,
                                   ringp[k2][0], ringp[k2][1], zs[k2] + .07,
                                   (ringp[j][0] + ringp[k2][0]) / 2, (ringp[j][1] + ringp[k2][1]) / 2, min(zs[j], zs[k2]) + .07],
                          None, "#8a7a66")
                for _ in range(r.randint(9, 14)):
                    t1, t2 = r.random(), r.random()
                    cx = cA[0] + (cB[0] - cA[0]) * t1 + (cD[0] - cA[0]) * t2
                    cy = cA[1] + (cB[1] - cA[1]) * t1 + (cD[1] - cA[1]) * t2
                    cz = ground(cx, cy) + .07
                    w, h = r.uniform(.5, .8), r.uniform(.28, .46)
                    for rot in (0, math.pi / 2):
                        ca, sa = math.cos(rot), math.sin(rot)
                        dx, dy = ca * w / 2, sa * w / 2
                        _dbl(m, "plastic", (cx - dx, cy - dy, cz), (cx + dx, cy + dy, cz),
                             (cx + dx, cy + dy, cz + h), (cx - dx, cy - dy, cz + h), r.choice(FLOWERS))

        # ---- clothes line in the back yard
        if r.random() < .30 and (b.levels or 1) >= 2:
            back = -n
            c = wmid + back * r.uniform(6, 10)
            if _outside(S, c[0], c[1], 1.0) and boxc.buffer(-2).contains(Point(c)):
                u2 = np.array([back[1], -back[0]])
                Lh = r.uniform(4, 6)
                A, B = c - u2 * Lh / 2, c + u2 * Lh / 2
                for P in (A, B):
                    z = ground(*P)
                    m.tube("wood", [[P[0], P[1], z], [P[0], P[1], z + 2.2]], .05, 6, "#8a7458")
                zA, zB = ground(*A) + 2.15, ground(*B) + 2.15
                m.tube("rail", [[A[0], A[1], zA], [B[0], B[1], zB]], .012, 4, "#5c5f61")
                ncl = r.randint(3, 5)
                for j in range(ncl):
                    t = (j + 1) / (ncl + 1)
                    P = A + (B - A) * t
                    zz = ground(*P)
                    wl = r.uniform(.7, 1.1); hl = r.uniform(.8, 1.2)
                    nrm = np.array([-u2[1], u2[0]]) * .12
                    _dbl(m, "fabric", (P[0] - nrm[0], P[1] - nrm[1], zz + 2.1),
                         (P[0] + nrm[0], P[1] + nrm[1], zz + 2.1),
                         (P[0] + nrm[0] * 2, P[1] + nrm[1] * 2, zz + 2.1 - hl),
                         (P[0] - nrm[0] * 2, P[1] - nrm[1] * 2, zz + 2.1 - hl), r.choice(CLOTH))

    # ---- wood piles by the sheds
    for b in sheds:
        r = rng(b.id, "pile")
        if r.random() > .6: continue
        ring = list(b.ring); c = np.asarray(b.centre, float)
        # pick a side away from roads
        best = None
        for e in b.edges:
            if e.get("road") is None and (best is None or e["len"] > best["len"]): best = e
        if best is None: continue
        i = best["i"]
        p0, p1 = np.asarray(ring[i][:2], float), np.asarray(ring[(i + 1) % len(ring)][:2], float)
        nrm = np.asarray(best["normal"], float); nrm = nrm / (np.linalg.norm(nrm) or 1)
        c0 = (p0 + p1) / 2 + nrm * 1.6
        if not (_outside(S, c0[0], c0[1], .6) and boxc.buffer(-1.5).contains(Point(c0))): continue
        u2 = (p1 - p0) / (np.linalg.norm(p1 - p0) or 1)
        Ln = r.uniform(1.4, 2.4)
        for layer in range(r.randint(2, 4)):
            zz = ground(*c0) + .13 + layer * .24
            for k in range(r.randint(3, 5)):
                P = c0 + u2 * (k - 2) * .26 + np.array([-u2[1], u2[0]]) * r.uniform(-.03, .03)
                m.tube("wood", [[P[0] - u2[0] * Ln / 2, P[1] - u2[1] * Ln / 2, zz],
                                [P[0] + u2[0] * Ln / 2, P[1] + u2[1] * Ln / 2, zz]], .11, 6, r.choice(WOOD_C))

    # ---- gravel apron in front of the garage (w542500243)
    g = D.by_id.get("w542500243")
    if g is not None:
        ring = list(g.ring)
        best = max(g.edges, key=lambda e: (e.get("road_dist") is not None, e["len"]))
        i = best["i"]
        p0, p1 = np.asarray(ring[i][:2], float), np.asarray(ring[(i + 1) % len(ring)][:2], float)
        nrm = np.asarray(best["normal"], float); nrm = nrm / (np.linalg.norm(nrm) or 1)
        u2 = (p1 - p0) / (np.linalg.norm(p1 - p0) or 1)
        mid = (p0 + p1) / 2
        a = mid + u2 * 2.6 + nrm * .1; b2 = mid - u2 * 2.6 + nrm * .1
        c2 = mid - u2 * 2.6 + nrm * 4.2; d2 = mid + u2 * 2.6 + nrm * 4.2
        pad = [a, b2, c2, d2]
        if all(boxc.contains(Point(*p)) for p in pad):
            zs = [ground(*p) + .065 for p in pad]
            for j in range(4):
                k2 = (j + 1) % 4
                m.tri("gravel", [pad[j][0], pad[j][1], zs[j], pad[k2][0], pad[k2][1], zs[k2],
                                 (pad[j][0] + pad[k2][0]) / 2, (pad[j][1] + pad[k2][1]) / 2, min(zs[j], zs[k2])],
                      None, "#d5cec0")


def place(cell):
    """Benches and a bin under the big roadside trees."""
    S = surfaces(cell)
    boxc = cell_box(cell)
    kh = None
    for rd in D.in_cell("roads", cell):
        if rd.get("tags", {}).get("name") == "Кирил Христов":
            kh = LineString(rd["pts"])
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == CELL and (p.get("crown") or 0) >= 9]
    if kh is not None:
        trees.sort(key=lambda p: kh.project(Point(p["x"], p["y"])))
        trees = [p for p in trees if kh.distance(Point(p["x"], p["y"])) < 26]
        trees = trees[::max(1, len(trees) // 4)][:4]        # spread along the street, not one cluster
    for p in trees:
        x, y = p["x"], p["y"]
        if kh is not None:
            lp = kh.interpolate(kh.project(Point(x, y)))
            dx, dy = lp.x - x, lp.y - y
        else:
            dx, dy = 1, 0
        d = math.hypot(dx, dy) or 1
        bx, by = x + dx / d * 2.3, y + dy / d * 2.3
        if not (_outside(S, bx, by, .5) and boxc.contains(Point(bx, by))): continue
        cls = _cls_at(S, bx, by)
        z = ground(bx, by) + (.13 if cls in ("pavement", "path_paved") else .02)
        rot = math.degrees(math.atan2(-dy, -dx)) + 180       # seated person looks at the road
        yield "furniture/bench_iron", bx, by, z, rot, .95
        r = rng(round(x), round(y), "binhere")
        if r.random() < .75:
            ox, oy = bx - dy / d * 1.0, by + dx / d * 1.0    # beside the bench, away from the lane
            if _outside(S, ox, oy, .4):
                yield "furniture/bin_steel", ox, oy, ground(ox, oy) + .02, r.uniform(0, 360), 1.0