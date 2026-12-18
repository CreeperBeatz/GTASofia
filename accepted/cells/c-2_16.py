"""Cell c-2_16 (region r-1_1): old dense mahala on the hillside between Друган and Метохия.

Hand-placed details, all deterministic (rng keyed by CELL):
- worn soil paths along the long axis of every big back-yard gap,
- wooden power poles with sagging wires along the named streets,
- clotheslines with muted laundry in the back yards,
- low plank / wire / brick garden fences on street-facing free boundaries,
- place(): benches under the trees, bins at doorsteps, green waste containers, trash bags.

Nothing stands in a traffic lane and nothing is inside a building footprint.
Ground details sit at dz 0.085 (above the yard drape 0.06, below the pavement 0.13).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box

CELL = "c-2_16"

PATH_DZ = 0.085           # soil on top of yard drape (0.06), under pavement (0.13)
POLE_H = 5.3              # power pole height above ground
WIRE_SAG = 0.3
FENCE_H = 1.02            # plank fence height
CLOTH_H = (0.7, 1.15)     # hanging laundry length range
CLOTHES = ["#c8cdd2", "#b8a998", "#93a7b8", "#d6d0c2", "#8b9aa8",
           "#c2b8a4", "#a8b0a0", "#dcd8ce", "#b0bcc4", "#9c8f80"]
WOOD = "#6b5b45"          # weathered pole wood
PLANK = ["#8a7355", "#7d6a4e", "#93805f", "#6f5d45", "#87745a"]

_C = {}


def ctx():
    """Cell data, computed once per process (the region is fixed for the whole process)."""
    key = D.region
    if key not in _C:
        sf = surfaces(CELL)
        yards = sf.get("yard")
        near = cell_box(CELL).buffer(12)      # roads of neighbouring cells can cross the edge
        rlines = []
        for r in D.roads:
            if r["kind"] in ("residential", "service") and not r["bridge"] and not r["tunnel"]:
                L = LineString(r["pts"])
                if L.intersects(near):
                    rlines.append((L, float(r["width"])))
        bs = [b for b in D.in_cell("buildings", CELL)]
        bunion = unary_union([b.poly() for b in bs])
        trees = [t for t in D.points.get("tree", []) if t["cell"] == CELL]
        _C[key] = dict(sf=sf, yards=yards, rlines=rlines, bs=bs, bunion=bunion, trees=trees)
    return _C[key]


def _road_dist(p, C=None):
    C = C or ctx()
    return min((L.distance(Point(p)) for L, _ in C["rlines"]), default=99.0)


def _road_halfwidth(p, C=None):
    """Half the width of the widest road whose centreline is nearest (for lane clearance)."""
    C = C or ctx()
    w = max((rw for L, rw in C["rlines"] if L.distance(Point(p)) < rw), default=6.0)
    return w / 2


# ---------------------------------------------------------------- worn paths

def _runs_along(m, g2, d, rr, w=None, dz=PATH_DZ):
    """Worn soil ribbon through the interior of yard piece g2 along direction d."""
    mrr = g2.minimum_rotated_rectangle
    c = g2.representative_point()
    xy = np.array(mrr.exterior.coords)[:4]
    # length of the longest side of the rectangle ~ how far the gap reaches
    L = max(math.hypot(*(xy[(i + 1) % 4] - xy[i])) for i in range(4))
    n = max(6, int(L / 0.8))
    ts = np.linspace(-L * 0.45, L * 0.45, n)
    pts = np.column_stack([c.x + d[0] * ts, c.y + d[1] * ts])
    ok = np.array([g2.contains(Point(*p)) for p in pts])
    best, cur = [], []
    for k in range(n):
        if ok[k]:
            cur.append(k)
        elif cur:
            if len(cur) > len(best):
                best = cur
            cur = []
    if len(cur) > len(best):
        best = cur
    if len(best) < 4:
        return
    p = pts[best[0]:best[-1] + 1]
    if len(p) > 3:                       # slight bend so the path is not a ruler line
        mid = len(p) // 2
        off = np.array([-d[1], d[0]]) * rr.uniform(-0.45, 0.45)
        p = np.vstack([p[:mid], p[mid] + off, p[mid + 1:]])
    m.ribbon("soil", p, w or rr.uniform(0.9, 1.5), lambda xs, ys: ground(xs, ys) + dz)


def _paths(m, lod):
    C = ctx()
    y = C["yards"]
    if y is None or y.is_empty:
        return
    parts = sorted(list(y.geoms) if y.geom_type == "MultiPolygon" else [y], key=lambda p: -p.area)
    for i, g in enumerate(parts):
        if g.area < 35:
            continue
        inner = g.buffer(-1.15)
        if inner.is_empty:
            continue
        ig = sorted(list(inner.geoms) if inner.geom_type == "MultiPolygon" else [inner],
                    key=lambda p: -p.area)
        for q in ig[:2]:
            if q.area < 14:
                continue
            mrr = q.minimum_rotated_rectangle
            xy = np.array(mrr.exterior.coords)[:4]
            dirs = []
            for k in range(2):                       # the two distinct side directions
                v = xy[k + 1] - xy[k]
                v = v / np.linalg.norm(v)
                if not any(abs(float(v @ u)) > 0.98 for u in dirs):
                    dirs.append(v)
            _runs_along(m, q, dirs[0], rng(CELL, "path", i, q.area))
            if g.area > 600 and len(dirs) > 1:       # big open court gets a cross of paths
                _runs_along(m, q, dirs[1], rng(CELL, "pathx", i, q.area))


# ---------------------------------------------------------------- poles and wires

def _post(m, x, y, h, r, sides, color, mat="wood"):
    zt = ground(x, y)
    m.tube(mat, [(x, y, zt - 0.15), (x, y, zt + h)], r, sides=sides, color=color, caps=True)


def _poles(m):
    """Wooden power poles just outside the street edge, sagging wires between close neighbours."""
    C = ctx()
    named = [LineString(r["pts"]) for r in D.in_cell("roads", CELL)
             if r["kind"] == "residential" and (r.get("tags") or {}).get("name")]
    box = cell_box(CELL).buffer(-1.0)           # keep poles inside this cell
    poles = []                                  # (x, y, road index)
    for ri, L in enumerate(named):
        cs = np.array(L.coords)
        cum = np.r_[0, np.cumsum(np.hypot(*np.diff(cs, axis=0).T))]
        n = max(2, int(L.length / 24))
        for k in range(n + 1):
            s = min(L.length * k / n, L.length - 1e-6)
            p = L.interpolate(s)
            t = min(max(int(np.searchsorted(cum, s, side="right")) - 1, 0), len(cs) - 2)
            a, b = cs[t], cs[t + 1]
            d = b - a
            d = d / (np.linalg.norm(d) or 1)
            nrm = np.array([d[1], -d[0]])
            side = 1 if rng(CELL, "poleside", ri, k).random() < 0.5 else -1
            q = np.array([p.x, p.y]) + nrm * side * (_road_halfwidth((p.x, p.y), C) + 1.15)
            if not box.contains(Point(*q)):
                continue
            if C["bunion"].distance(Point(*q)) < 0.9:
                continue
            poles.append((float(q[0]), float(q[1]), ri))
    for x, y, ri in poles:
        zt = ground(x, y)
        m.tube("wood", [(x, y, zt - 0.2), (x, y, zt + POLE_H)], 0.085, sides=6, color=WOOD, caps=True)
    # wires between poles on the same street that are 12..48 m apart
    for i in range(len(poles) - 1):
        (x0, y0, r0), (x1, y1, r1) = poles[i], poles[i + 1]
        if r0 != r1:
            continue
        dist = math.hypot(x1 - x0, y1 - y0)
        if not 10 <= dist <= 60:
            continue
        za = ground(x0, y0) + POLE_H - 0.55
        zb = ground(x1, y1) + POLE_H - 0.55
        d = np.array([x1 - x0, y1 - y0]); d = d / np.linalg.norm(d)
        nrm = np.array([-d[1], d[0]])
        arm = math.degrees(math.atan2(nrm[1], nrm[0]))
        for x, y, zt in ((x0, y0, za), (x1, y1, zb)):
            m.box("wood", (x, y, zt + 0.1), (1.15, 0.09, 0.09), rot=arm, color=WOOD)
        for side in (-0.45, 0.45):
            ax, ay = x0 + nrm[0] * side, y0 + nrm[1] * side
            bx, by = x1 + nrm[0] * side, y1 + nrm[1] * side
            pts = [(ax + (bx - ax) * t, ay + (by - ay) * t,
                    za + (zb - za) * t - WIRE_SAG * 4 * t * (1 - t)) for t in np.linspace(0, 1, 7)]
            m.tube("metal_dark", pts, 0.012, sides=3, color="#3c3c40", caps=False)


# ---------------------------------------------------------------- clotheslines

def _laundry(m):
    C = ctx()
    y = C["yards"]
    if y is None or y.is_empty:
        return
    parts = sorted(list(y.geoms) if y.geom_type == "MultiPolygon" else [y], key=lambda p: -p.area)
    made = 0
    for i, g in enumerate(parts):
        if made >= 14 or g.area < 30:
            return
        rr = rng(CELL, "laundry", i)
        cx, cy = g.centroid.x, g.centroid.y
        for _try in range(12):
            if made >= 11:
                return
            ang = rr.uniform(0, math.pi)
            ln = rr.uniform(4.5, 7.0)
            d = np.array([math.cos(ang), math.sin(ang)])
            ox, oy = ((0, 0), (rr.uniform(-6, 6), rr.uniform(-6, 6)),
                      (rr.uniform(-9, 9), rr.uniform(-9, 9)))[_try % 3]
            px, py = cx + ox, cy + oy
            a = np.array([px, py]) - d * ln / 2
            b = np.array([px, py]) + d * ln / 2
            seg = LineString([a, b])
            ok = True
            for t in np.linspace(0, 1, 9):
                p = seg.interpolate(t * ln)
                if not g.buffer(0.3).covers(p):
                    ok = False; break
                if C["bunion"].distance(p) < 0.8:
                    ok = False; break
                if _road_dist((p.x, p.y), C) < _road_halfwidth((p.x, p.y), C) + 0.6:
                    ok = False; break
            if not ok:
                continue
            za = ground(a[0], a[1]) + 1.88
            zb = ground(b[0], b[1]) + 1.88
            _post(m, a[0], a[1], 1.98, 0.04, 4, "#7a6a52")
            _post(m, b[0], b[1], 1.98, 0.04, 4, "#7a6a52")
            pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                    za + (zb - za) * t - 0.16 * 4 * t * (1 - t)) for t in np.linspace(0, 1, 7)]
            m.tube("metal_dark", pts, 0.009, sides=3, color="#43434a", caps=False)
            nc = rr.randint(2, 4)
            for k in range(nc):
                t = min(max((k + 0.5 + rr.uniform(-0.18, 0.18)) / nc, 0.08), 0.92)
                zw = za + (zb - za) * t - 0.16 * 4 * t * (1 - t)
                wl = rr.uniform(0.55, 0.95)
                hl = rr.uniform(*CLOTH_H)
                ccx = a[0] + (b[0] - a[0]) * t
                ccy = a[1] + (b[1] - a[1]) * t
                u = d * wl / 2
                col = CLOTHES[rr.randint(0, len(CLOTHES) - 1)]
                m.quad("fabric", (ccx - u[0], ccy - u[1], zw), (ccx + u[0], ccy + u[1], zw),
                       (ccx + u[0], ccy + u[1], zw - hl), (ccx - u[0], ccy - u[1], zw - hl), color=col)
            made += 1


# ---------------------------------------------------------------- garden fences

def _fences(m):
    C = ctx()
    cand = []
    for b in C["bs"]:
        ring = b["ring"]
        for e in b["edges"]:
            if e["party"] >= 0.5 or e["len"] < 4.5:
                continue
            i = e["i"]
            p = np.array(ring[i][:2]); q = np.array(ring[(i + 1) % len(ring)][:2])
            n = np.array(e["normal"], float); n = n / np.linalg.norm(n)
            seg = LineString([p + n * 0.3, q + n * 0.3])
            if seg.intersects(C["bunion"].buffer(0.12)):
                continue
            if any(seg.distance(L) < w / 2 + 0.2 for L, w in C["rlines"]):
                continue
            cand.append((b["id"], seg))
    rr = rng(CELL, "fences")
    rr.shuffle(cand)
    for bid, seg in cand[:26]:
        r = rng(bid, "fence")
        a = np.array(seg.coords[0]); bpt = np.array(seg.coords[1])
        L = math.hypot(*(bpt - a))
        d = (bpt - a) / L
        nrm = np.array([-d[1], d[0]])
        nseg = max(1, int(round(L / 2.3)))
        kind = r.random()
        if kind < 0.45:                           # plank fence
            col = r.choice(PLANK)
            for k in range(nseg):
                p0 = a + d * L * k / nseg; p1 = a + d * L * (k + 1) / nseg
                z0 = ground(*p0); z1 = ground(*p1)
                h = FENCE_H + r.uniform(-0.05, 0.08)
                for s in (0.012, -0.012):
                    o = nrm * s
                    m.quad("wood",
                           (p0[0] + o[0], p0[1] + o[1], z0 + 0.03),
                           (p1[0] + o[0], p1[1] + o[1], z1 + 0.03),
                           (p1[0] + o[0], p1[1] + o[1], z1 + 0.03 + h),
                           (p0[0] + o[0], p0[1] + o[1], z0 + 0.03 + h), color=col)
            for k in range(nseg + 1):
                p = a + d * L * k / nseg
                _post(m, p[0], p[1], FENCE_H + 0.1, 0.045, 4, "#5d4c38")
        elif kind < 0.78:                         # wire fence on metal posts
            for k in range(nseg + 1):
                p = a + d * L * k / nseg
                _post(m, p[0], p[1], 0.95, 0.03, 4, "#8a8a8e", mat="metal")
            for hz in (0.5, 0.92):
                pts = []
                for k in range(nseg * 2 + 1):
                    p = a + d * L * k / (nseg * 2)
                    pts.append((p[0], p[1], ground(p[0], p[1]) + hz - 0.03 * (k % 2)))
                m.tube("metal_dark", pts, 0.011, sides=3, color="#55555a", caps=False)
        else:                                     # low brick wall with stone coping
            col = r.choice(["#a87e64", "#b08a70", "#9e755c"])
            for k in range(nseg):
                p0 = a + d * L * k / nseg; p1 = a + d * L * (k + 1) / nseg
                z0 = ground(*p0); z1 = ground(*p1)
                for s in (0.09, -0.09):
                    o = nrm * s
                    m.quad("brick",
                           (p0[0] + o[0], p0[1] + o[1], z0),
                           (p1[0] + o[0], p1[1] + o[1], z1),
                           (p1[0] + o[0], p1[1] + o[1], z1 + 0.55),
                           (p0[0] + o[0], p0[1] + o[1], z0 + 0.55), color=col)
                for s in (1, -1):
                    o = nrm * 0.13 * s
                    m.quad("stone",
                           (p0[0], p0[1], z0 + 0.55), (p1[0], p1[1], z1 + 0.55),
                           (p1[0] + o[0], p1[1] + o[1], z1 + 0.63),
                           (p0[0] + o[0], p0[1] + o[1], z0 + 0.63), color="#b9b4a8")


# ---------------------------------------------------------------- entry points

def build(cell, m, lod):
    if lod > 1:
        return m
    _paths(m, lod)
    if lod == 0:
        _poles(m)
        _laundry(m)
        _fences(m)
    return m


def place(cell):
    C = ctx()
    lane = unary_union([L.buffer(w / 2 - 0.1, cap_style=2) for L, w in C["rlines"]])
    bunion = C["bunion"]
    box = cell_box(CELL).buffer(-1.0)

    def free(p, clr=0.25):
        return (box.contains(Point(p)) and not lane.buffer(clr).contains(Point(p))
                and bunion.distance(Point(p)) >= clr)

    # benches under the trees, away from the streets
    n = 0
    for i, t in enumerate(C["trees"]):
        if n >= 6:
            break
        if _road_dist((t["x"], t["y"])) < 5.5 or not free((t["x"], t["y"]), 0.8):
            continue
        rr = rng(CELL, "benches", i)
        for _ in range(3):
            ang = rr.uniform(0, 2 * math.pi)
            x = t["x"] + math.cos(ang) * 2.4
            y = t["y"] + math.sin(ang) * 2.4
            if free((x, y), 0.8):
                yield "furniture/bench", x, y, ground(x, y), math.degrees(ang) + 90, 1.0
                n += 1
                break
    # bins at doorsteps facing the street
    nb = 0
    for b in sorted(C["bs"], key=lambda b: b["id"]):
        if nb >= 4:
            break
        if b["kind"] not in ("house", "retail"):
            continue
        e = b.main_edge()
        if e.get("road_dist", 99) > 8 or e["party"] >= 0.5:
            continue
        i = e["i"]
        ring = b["ring"]
        p = np.array(ring[i][:2]); q = np.array(ring[(i + 1) % len(ring)][:2])
        mid = (p + q) / 2
        nrm = np.array(e["normal"], float); nrm = nrm / np.linalg.norm(nrm)
        x, y = mid + nrm * 1.0
        if not free((x, y), 0.3):
            continue
        yield "furniture/bin_steel", x, y, ground(x, y), 0.0, 1.0
        nb += 1
    # retail doorstep gets a pair of bins
    for b in C["bs"]:
        if b["kind"] != "retail":
            continue
        e = b.main_edge()
        i = e["i"]; ring = b["ring"]
        p = np.array(ring[i][:2]); q = np.array(ring[(i + 1) % len(ring)][:2])
        mid = (p + q) / 2
        nrm = np.array(e["normal"], float); nrm = nrm / np.linalg.norm(nrm)
        d = (q - p) / np.linalg.norm(q - p)
        for s in (-1.2, 1.2):
            x, y = mid + nrm * 1.1 + d * s
            if free((x, y), 0.3):
                yield "furniture/bin_steel", x, y, ground(x, y), 0.0, 1.0
        break
    # green waste containers in the two biggest open yards, kept off the roads
    y = C["yards"]
    if y is not None and not y.is_empty:
        parts = sorted(list(y.geoms) if y.geom_type == "MultiPolygon" else [y], key=lambda p: -p.area)
        nc = 0
        for g in parts:
            if nc >= 2 or g.area < 300:
                continue
            c = g.centroid
            rr = rng(CELL, "containers")
            for _ in range(6):
                x = c.x + rr.uniform(-8, 8); y2 = c.y + rr.uniform(-8, 8)
                if not g.buffer(-2).covers(Point(x, y2)) or not free((x, y2), 1.2):
                    continue
                if _road_dist((x, y2)) < 6:
                    continue
                yield "furniture/container_green", x, y2, ground(x, y2), rr.uniform(0, 180), 1.0
                nc += 1
                break
    # a post box at the pavement edge of the longest street
    if C["rlines"]:
        L, w = max(C["rlines"], key=lambda t: t[0].length)
        for f in (0.3, 0.55, 0.75):
            p = L.interpolate(L.length * f)
            t = min(max(int(np.searchsorted(np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(L.coords), axis=0).T))],
                                            L.project(p), side="right")) - 1, 0), len(L.coords) - 2)
            a, b = np.array(L.coords[t]), np.array(L.coords[t + 1])
            d = b - a; d = d / (np.linalg.norm(d) or 1)
            nrm = np.array([d[1], -d[0]])
            for s in (1, -1):
                x, y = p.x + nrm[0] * s * (w / 2 + 0.7), p.y + nrm[1] * s * (w / 2 + 0.7)
                if free((x, y), 0.3):
                    yield "furniture/postbox", x, y, ground(x, y), math.degrees(math.atan2(nrm[1], nrm[0])), 1.0
                    break
            else:
                continue
            break
    # trash bags beside a few small sheds
    nshed = 0
    for b in sorted(C["bs"], key=lambda b: b["id"]):
        if nshed >= 3:
            break
        if b["kind"] in ("shed", "yes") and b["area"] < 30:
            cx, cy = b.centre
            rr = rng(b["id"], "bag")
            for _ in range(6):
                ang = rr.uniform(0, 2 * math.pi)
                rad = rr.uniform(1.0, 2.2)
                x, y2 = cx + math.cos(ang) * rad, cy + math.sin(ang) * rad
                if free((x, y2), 0.35):
                    yield "furniture/trashbag", x, y2, ground(x, y2), 0.0, 1.0
                    nshed += 1
                    break