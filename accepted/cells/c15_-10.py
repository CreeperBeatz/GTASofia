"""c15_-10 - Krastova vada centre: retail strip on the ring road, the old village
cluster of small houses around its parking, and one 3-floor house in the wood NE.
Place details: worn dirt paths and gravel drives, low yard fences with gate gaps,
clotheslines, log stacks, waste containers by the shops. Everything derived from
the map data (edges, roads, footprints), deterministic via rng()."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString
from ks import D, ground, rng, roads, cell_box

YARD = 0.06          # yard/grass drape dz of the ground module
PATH_DZ = 0.078      # worn dirt path, a little above the grass
DRIVE_DZ = 0.082     # gravel / concrete apron in the yards
FENCE_H = 1.05       # low village fence
POST = 0.09          # wooden post section
RAIL_R = 0.035       # rail tube radius
CLOTH = ["#a06a5a", "#7a8a9a", "#cfc9ba", "#8a927e", "#b09a72"]   # dusty laundry
SAFE = None          # keep-out margin inside the cell, set in build()
_LANE = None


def g(x, y):
    return float(ground(x, y))


def _lane_poly():
    """traffic lanes of the region, a little wider than the checker's buffer"""
    global _LANE
    if _LANE is None:
        _LANE = shapely.union_all([roads.line(r).buffer(r["width"] / 2 + 0.1, cap_style=2)
                                   for r in roads.drivable() if not r["tunnel"] and not r["bridge"]]
                                  or [Point(1e9, 1e9)])
        shapely.prepare(_LANE)
    return _LANE


def _u(p, q):
    d = np.subtract(np.asarray(q, float), np.asarray(p, float))
    L = math.hypot(float(d[0]), float(d[1]))
    return (d / L if L > 1e-9 else np.array([1.0, 0.0])), L


def _edge(b, i):
    r = b.ring
    return np.asarray(r[i], float)[:2], np.asarray(r[(i + 1) % len(r)], float)[:2]


def front_edge(b):
    es = [e for e in b.edges if e.get("party", 0) < .5 and e["len"] > 3.0 and "road_dist" in e]
    if not es:
        return None, None
    e = min(es, key=lambda e: e["road_dist"])
    p, q = _edge(b, e["i"])
    return (p, q), e


def road_line(name):
    if not name:
        return None, None
    for r in D.roads:
        if (r.get("tags") or {}).get("name") == name:
            return np.asarray(r["pts"], float), float(r.get("width") or 5.0)
    return None, None


def project(p, line):
    ln = LineString(line)
    pt = ln.interpolate(ln.project(Point(p)))
    return np.array([pt.x, pt.y])


def drive(m, p0, p1, w, mat="gravel", dz=DRIVE_DZ, others=(), clip=None, color=None, step=2.0):
    """a ground cover strip from p0 towards p1, stopped before it enters any
    footprint; clip = box that keeps the whole quad inside the cell"""
    p0 = np.asarray(p0, float)[:2]
    p1 = np.asarray(p1, float)[:2]
    if clip is not None:
        p0 = np.clip(p0, clip[0], clip[1])
        p1 = np.clip(p1, clip[0], clip[1])
    u, L = _u(p0, p1)
    if not np.isfinite(L) or L < 1e-6:
        return
    n = np.array([-u[1], u[0]])
    t = 0.0
    while t < L:
        t2 = min(L, t + 1.0)
        mid = p0 + u * ((t + t2) / 2.0)
        if any(o.buffer(-0.3).contains(Point(mid)) for o in others):
            break
        t = t2
    if t < 1.2:
        return
    p1e = p0 + u * t
    quad = [p0 + n * w / 2, p1e + n * w / 2, p1e - n * w / 2, p0 - n * w / 2]
    poly = Polygon(quad)
    if not poly.is_valid:
        poly = poly.buffer(0)
    m.drape(mat, poly, dz=dz, step=step, color=color)


def path(m, pts, w=1.4, dz=PATH_DZ, mat="soil", step=2.0, clip=None):
    """worn dirt path along a polyline: one drape per segment"""
    for a, b in zip(pts[:-1], pts[1:]):
        drive(m, a, b, w, mat=mat, dz=dz, step=step, clip=clip)


def fence(m, segs, kind="wood", h=FENCE_H, color=None, avoid=()):
    """low fence along ((x0,y0),(x1,y1)) segments: posts + rails (wood|wire|metal).
    Posts and rails are dropped where a traffic lane or a building runs through."""
    lane = _lane_poly()
    av = None
    if len(avoid):
        av = shapely.union_all(avoid)
        shapely.prepare(av)
    wire = kind == "wire"
    spacing = 3.0 if wire else 2.5
    pr = 0.028 if wire else POST / 2

    def blocked(p):
        if lane.contains(Point(p[0], p[1])):
            return True
        return av is not None and av.contains(Point(p[0], p[1]))

    for (a, b) in segs:
        a = np.asarray(a, float)[:2]
        b = np.asarray(b, float)[:2]
        u, L = _u(a, b)
        n = max(2, int(round(L / spacing)) + 1)
        pts = [a + u * (L * i / (n - 1)) for i in range(n)]
        zs = [g(*p) for p in pts]
        free = [not blocked(p) for p in pts]
        runs, cur = [], []
        for i, ok in enumerate(free):
            if ok:
                cur.append(i)
            elif cur:
                runs.append(cur)
                cur = []
        if cur:
            runs.append(cur)
        for run in runs:
            for i in run:
                ph = h + 0.15
                m.box("wood" if not wire else "metal_dark",
                      (pts[i][0], pts[i][1], zs[i] - 0.08 + ph / 2),
                      (pr * 2, pr * 2, ph), color=color)
            for j in run[:-1]:
                if not free[j + 1]:
                    continue
                if wire:
                    for hz in (0.45, 0.75, 1.05):
                        m.tube("metal_dark", [(pts[j][0], pts[j][1], zs[j] + hz),
                                              (pts[j + 1][0], pts[j + 1][1], zs[j + 1] + hz)],
                               0.012, sides=4, caps=False, color=color)
                else:
                    for hz in (0.4, h - 0.15):
                        m.tube("wood" if kind == "wood" else "metal_dark",
                               [(pts[j][0], pts[j][1], zs[j] + hz),
                                (pts[j + 1][0], pts[j + 1][1], zs[j + 1] + hz)],
                               RAIL_R, sides=4, caps=False, color=color)


def clothesline(m, p0, p1, r, n_cloth=3):
    a = np.asarray(p0, float)[:2]
    b = np.asarray(p1, float)[:2]
    u, L = _u(a, b)
    za, zb = g(*a), g(*b)
    h = 1.6
    for p, z in ((a, za), (b, zb)):
        m.tube("wood", [(p[0], p[1], z - 0.05), (p[0], p[1], z + h)], 0.045, sides=5, color="#8a6a42")
    mid = (a + b) / 2
    m.tube("metal_dark", [(a[0], a[1], za + h), (mid[0], mid[1], (za + zb) / 2 + h - 0.12),
                          (b[0], b[1], zb + h)], 0.008, sides=4, caps=False)
    for i in range(n_cloth):
        t = 0.25 + 0.5 * (i + 0.5) / max(1, n_cloth)
        p = a + u * (L * t)
        z = za + (zb - za) * t + h - 0.12 * math.sin(math.pi * t)
        w = 0.38 + 0.26 * r.random()
        hh = 0.55 + 0.35 * r.random()
        n = np.array([-u[1], u[0]])
        m.quad("fabric", (p[0], p[1], z), (p[0] + u[0] * w, p[1] + u[1] * w, z),
               (p[0] + u[0] * w + n[0] * 0.06, p[1] + u[1] * w + n[1] * 0.06, z - hh),
               (p[0] + n[0] * 0.06, p[1] + n[1] * 0.06, z - hh),
               color=CLOTH[int(r.random() * len(CLOTH))])


def log_stack(m, x, y, r, rot=0.0, rows=3, per=5, ln=0.55):
    """a pile of cut logs, axis horizontal, perpendicular to rot"""
    z0 = g(x, y)
    a = math.radians(rot)
    u = np.array([math.cos(a), math.sin(a)])
    v = np.array([-u[1], u[0]])
    rad = 0.115
    for row in range(rows):
        for i in range(per - row):
            off = (i - (per - row - 1) / 2.0) * (rad * 2 + 0.01)
            cx = x + v[0] * off
            cy = y + v[1] * off
            cz = z0 + rad + row * (rad * 2 - 0.02)
            m.tube("bark", [(cx - u[0] * ln / 2, cy - u[1] * ln / 2, cz),
                            (cx + u[0] * ln / 2, cy + u[1] * ln / 2, cz)],
                   rad, sides=6, color="#6b5844")


def _cell_buildings(cell, pad=18.0):
    x0, y0, x1, y1 = cell_box(cell).bounds
    out = []
    for b in D.buildings:
        c = b.centre
        if x0 - pad < c[0] < x1 + pad and y0 - pad < c[1] < y1 + pad:
            out.append(b)
    return out


def _in_safe(p):
    return SAFE[0][0] <= p[0] <= SAFE[1][0] and SAFE[0][1] <= p[1] <= SAFE[1][1]


def build(cell, m, lod):
    global SAFE
    r = rng(cell)
    bx = cell_box(cell).bounds
    SAFE = ((bx[0] + 1.0, bx[1] + 1.0), (bx[2] - 1.0, bx[3] - 1.0))
    bs = _cell_buildings(cell)
    foot = [Polygon(b.ring) for b in bs]
    by = {b.id: b for b in bs}
    if lod >= 1:                                   # far view: worn paths only
        path(m, [(1234, -3520), (1226, -3524), (1222.7, -3516.7)], step=6, clip=SAFE)
        path(m, [(1227, -3543), (1222.7, -3530), (1222.7, -3516.7)], step=6, clip=SAFE)
        return
    # ---- west village cluster: drives + fenced front yards -------------------
    for b in bs:
        if b.id not in ("w1285888185", "w1285888190", "w1285888178", "w1285888188",
                        "w1416891563", "w1285888189", "w1285888177"):
            continue
        fe, e = front_edge(b)
        if fe is None or e["road_dist"] > 26:
            continue
        p, q = fe
        mid = (p + q) / 2
        if not _in_safe(mid):                      # edge runs past the cell border
            continue
        u, L = _u(p, q)
        n = np.array([-u[1], u[0]])
        if n @ (np.asarray(b.centre, float)[:2] - mid) > 0:
            n = -n                                    # outward, away from the centre
        line, rw = road_line(e.get("road"))
        if line is None:
            tgt = mid + n * (e["road_dist"] - 1.0)
        else:
            pr = project(mid + n * 2, line)
            d = mid - pr
            dn = float(np.hypot(*d))
            tgt = pr + (d / dn * (rw / 2 + 0.5) if dn > 1e-6 else n * (rw / 2 + 0.5))
        tgt = np.clip(tgt, SAFE[0], SAFE[1])
        d = tgt - mid
        dn = float(np.hypot(*d))
        if dn > 26:                                  # never shoot across the cell
            tgt = mid + d / dn * 26
        drive(m, mid + n * 0.3, tgt, 2.4, mat="gravel", others=foot, clip=SAFE)
        # front yard fence where there is room between house and road, gate at the drive;
        # short front edges get no fence at all - clipped stubs read as broken rails
        if e["road_dist"] < 5.0 or e["len"] < 6.5:
            continue
        off = 3.2
        gc = mid + n * off
        if any(f.contains(Point(gc[0], gc[1])) for f in foot):
            continue
        gap = 2.8                                   # wider than the 2.4 m drive
        t0 = float(np.dot(p + n * off - gc, u))
        t1 = float(np.dot(q + n * off - gc, u))
        lo, hi = min(t0, t1), max(t0, t1)
        if (hi - lo - gap) / 2 < 1.4:               # no full bay left beside the gate
            continue
        segs = [(gc + u * lo, gc - u * gap), (gc + u * gap, gc + u * hi),
                (p + n * 0.2, p + n * off), (q + n * 0.2, q + n * off)]
        mgn = 0.3
        if not all(SAFE[0][0] + mgn <= a[0] <= SAFE[1][0] - mgn and SAFE[0][1] + mgn <= a[1] <= SAFE[1][1] - mgn
                   and SAFE[0][0] + mgn <= b[0] <= SAFE[1][0] - mgn and SAFE[0][1] + mgn <= b[1] <= SAFE[1][1] - mgn
                   for a, b in segs):
            continue                                # fence would run out of the cell
        fence(m, segs, kind="wood", avoid=foot)
    # worn paths through the cluster, parking -> sheds -> service road -> west yards
    path(m, [(1235, -3524), (1228, -3522), (1222.7, -3516.7), (1216, -3520), (1210.3, -3542.8)], clip=SAFE)
    path(m, [(1225, -3501), (1218, -3498.5), (1211.5, -3496), (1208, -3495)], clip=SAFE)
    clothesline(m, (1226, -3527.2), (1231.5, -3526), r)
    clothesline(m, (1225.5, -3502.5), (1230.5, -3501.5), r, n_cloth=2)
    log_stack(m, 1219.0, -3540.0, r, rot=0)
    log_stack(m, 1210.0, -3496.0, r, rot=0)
    log_stack(m, 1200.5, -3525.5, r, rot=20, rows=2, per=4)
    # ---- NE house in the wood: fenced plot, gate apron, yard -----------------
    segs = [((1362.0, -3518.0), (1362.0, -3494.0)),
            ((1362.0, -3494.0), (1382.0, -3494.0)),
            ((1362.0, -3518.0), (1382.0, -3518.0)),
            ((1382.0, -3518.0), (1382.0, -3512.0)),
            ((1382.0, -3500.0), (1382.0, -3494.0))]
    fence(m, segs, kind="wood", avoid=foot)
    m.drape("gravel", Polygon([(1380.6, -3507.6), (1383.6, -3507.6), (1383.6, -3504.4), (1380.6, -3504.4)]),
            dz=DRIVE_DZ, step=2.0)
    clothesline(m, (1368.0, -3496.0), (1373.5, -3495.5), r, n_cloth=2)
    log_stack(m, 1381.3, -3516.0, r, rot=0)
    log_stack(m, 1389.5, -3506.5, r, rot=90, rows=2, per=4)
    # worn dirt path around the house base - the yard walk, and it keeps the dark
    # building pad of the ground module from showing as a black rim at the walls
    path(m, [(1364.0, -3515.2), (1372.0, -3515.3), (1379.5, -3515.2)], w=2.2, clip=SAFE)
    path(m, [(1365.0, -3515.2), (1365.0, -3508.0), (1365.2, -3500.5)], w=2.2, clip=SAFE)
    # ---- retail strip front: waste pad set back from the fascias -------------
    b = by.get("w426583532")
    if b is not None:
        for e in b.edges:
            if e.get("party", 0) < .5 and e["len"] > 10 and e.get("road_dist", 99) < 14:
                p, q = _edge(b, e["i"])
                u, L = _u(p, q)
                n = np.array([-u[1], u[0]])
                if n @ (np.asarray(b.centre, float)[:2] - (np.asarray(p) + np.asarray(q)) / 2) > 0:
                    n = -n
                mid = (np.asarray(p) + np.asarray(q)) / 2 + n * 2.2
                if _in_safe(mid) and not roads.in_lane(mid[0], mid[1], 0.5):
                    m.box("concrete", (mid[0], mid[1], g(*mid) + 0.03), (2.8, 1.5, 0.06),
                          rot=math.degrees(math.atan2(u[1], u[0])), color="#a19d92")


def place(cell):
    r = rng(cell + "p")
    out = []

    def put(name, x, y, rot=0.0, sc=1.0, dz=YARD):
        if roads.in_lane(x, y, 0.5):
            return
        out.append((name, x, y, g(x, y) + dz, rot, sc))

    put("furniture/container_green", 1284.0, -3580.0, 15)
    put("furniture/bin_steel", 1287.5, -3579.0, 0)
    put("furniture/bin_steel", 1289.0, -3579.4, 20)
    put("furniture/container", 1300.0, -3580.5, 8)
    put("furniture/bin_steel", 1296.0, -3579.0, 0)
    put("furniture/bin_steel", 1297.6, -3579.3, 15)
    put("furniture/bench_iron", 1372.0, -3495.6, 250)
    put("vehicles/punto", 1377.5, -3515.5, 95)
    return iter(out)