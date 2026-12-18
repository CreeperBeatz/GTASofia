"""c16_-6 - the new side of the village: houses on Асен Йорданов and Никола
Крушкин-Чолака, a 4-floor office on the corner, two industrial sheds, a carport and
a construction site in the NE corner. Place details: gravel drives and low front
fences with gate gaps computed from the map edges, a worn path along Хрельо Драговол
with spurs into the yards, office forecourt, site hoarding, yard clutter."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString
from ks import D, ground, rng, roads, cell_box

YARD = 0.06
PATH_DZ = 0.078
DRIVE_DZ = 0.082
PAVE_DZ = 0.13
FENCE_H = 1.05
POST = 0.09
RAIL_R = 0.035
CLOTH = ["#a06a5a", "#7a8a9a", "#cfc9ba", "#8a927e", "#b09a72"]
NO_LOOP = {"w362860922", "w362860924", "m2147617275", "w1458297944", "w362860905",
           "w362860909", "w438032229", "w362860908"}
_LANE = None
SAFE = None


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
    """ground cover strip from p0 towards p1, stopped before it enters any footprint;
    clip = box that keeps the whole quad inside the cell"""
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
    for a, b in zip(pts[:-1], pts[1:]):
        drive(m, a, b, w, mat=mat, dz=dz, step=step, clip=clip)


def _clear(a, b, others):
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    for t in np.linspace(0.05, 0.95, 12):
        p = a + (b - a) * t
        if any(o.buffer(-0.35).contains(Point(p[0], p[1])) for o in others):
            return False
    return True


def fence(m, segs, kind="wood", h=FENCE_H, color=None, avoid=()):
    """low fence along segments; posts and rails dropped where a lane or a
    building runs through"""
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
                        m.tube("metal_dark" if kind == "metal" else "wood",
                               [(pts[j][0], pts[j][1], zs[j] + hz),
                                (pts[j + 1][0], pts[j + 1][1], zs[j + 1] + hz)],
                               RAIL_R, sides=4, caps=False, color=color)


def hoard(m, segs):
    """solid construction-site hoarding panels, 2 m high"""
    for (a, b) in segs:
        a = np.asarray(a, float)[:2]
        b = np.asarray(b, float)[:2]
        u, L = _u(a, b)
        n = max(1, int(round(L / 2.4)))
        for i in range(n):
            p = a + u * (L * i / n)
            q = a + u * (L * (i + 1) / n)
            z0 = min(g(*p), g(*q)) - 0.05
            z1 = max(g(*p), g(*q)) + 2.0
            c = ("#8a949c", "#9aa2a8", "#7f8a92", "#a8adb0")[i % 4]
            m.box("metal", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (z0 + z1) / 2),
                  (max(0.2, float(np.hypot(*(q - p)))), 0.06, z1 - z0),
                  rot=math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), color=c)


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


def _in_safe(p):
    return SAFE[0][0] <= p[0] <= SAFE[1][0] and SAFE[0][1] <= p[1] <= SAFE[1][1]


def build(cell, m, lod):
    global SAFE
    r = rng(cell)
    bx = cell_box(cell).bounds
    SAFE = ((bx[0] + 1.0, bx[1] + 1.0), (bx[2] - 1.0, bx[3] - 1.0))
    bs = [b for b in D.buildings if bx[0] - 18 < b.centre[0] < bx[2] + 18 and bx[1] - 18 < b.centre[1] < bx[3] + 18]
    foot = [Polygon(b.ring) for b in bs]
    forecourt = Polygon([(1520.6, -2696), (1528.2, -2696), (1528.2, -2668), (1520.6, -2668)])
    if lod >= 1:
        path(m, [(1489, -2657.8), (1511, -2657.6), (1546, -2657)], step=6, clip=SAFE)
        m.drape("paving", forecourt, dz=PAVE_DZ, step=6)
        return
    # ---- street houses: gravel drive + fenced front yard ---------------------
    for b in bs:
        if b.id in NO_LOOP or b.kind not in ("detached", "yes", "transportation"):
            continue
        fe, e = front_edge(b)
        if fe is None or e["road_dist"] > 22 or e["len"] < 5:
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
        if dn > 24:                                  # never shoot across the cell
            tgt = mid + d / dn * 24
        drive(m, mid + n * 0.3, tgt, 2.6, others=foot, clip=SAFE)
        # front yard fence where there is room between house and road, gate at the drive;
        # short front edges get no fence at all - clipped stubs read as broken rails
        if e["road_dist"] < 5.0 or e["len"] < 6.5:
            continue
        off = 3.0
        gc = mid + n * off
        corners = (gc, p + n * off, q + n * off)
        if any(f.contains(Point(c[0], c[1])) for f in foot for c in corners):
            continue
        gap = 3.0                                   # wider than the 2.6 m drive
        t0 = float(np.dot(p + n * off - gc, u))
        t1 = float(np.dot(q + n * off - gc, u))
        lo, hi = min(t0, t1), max(t0, t1)
        if (hi - lo - gap) / 2 < 1.4:               # no full bay left beside the gate
            continue
        segs = [(gc + u * lo, gc - u * gap), (gc + u * gap, gc + u * hi),
                (p + n * 0.2, p + n * off), (q + n * 0.2, q + n * off)]
        segs = [(a, b) for a, b in segs if _clear(a, b, foot)]
        mgn = 0.3
        if not all(SAFE[0][0] + mgn <= a[0] <= SAFE[1][0] - mgn and SAFE[0][1] + mgn <= a[1] <= SAFE[1][1] - mgn
                   and SAFE[0][0] + mgn <= b[0] <= SAFE[1][0] - mgn and SAFE[0][1] + mgn <= b[1] <= SAFE[1][1] - mgn
                   for a, b in segs):
            continue                                # fence would run out of the cell
        fence(m, segs, kind="wood", avoid=foot)
    # ---- worn paths: north side of Хрельо Драговол, spur down Никола
    # Крушкин-Чолака to the industrial yard, spur to the north houses -------------
    path(m, [(1489, -2657.8), (1511, -2657.6), (1546, -2657)], clip=SAFE)
    path(m, [(1510.5, -2658), (1511, -2680), (1509, -2697), (1507.5, -2712),
             (1505.5, -2728), (1505, -2740)], clip=SAFE)
    path(m, [(1530, -2663.8), (1530.5, -2650), (1530.6, -2642), (1530.7, -2637.8)], clip=SAFE)
    # ---- office forecourt on the west side -----------------------------------
    m.drape("paving", forecourt, dz=PAVE_DZ, step=2.0)
    # ---- industrial yard: metal fence with a gate, material boxes ------------
    fence(m, [((1481, -2746.5), (1493, -2746.5)),
              ((1495, -2746.5), (1506, -2746.5)),
              ((1506, -2746.5), (1506, -2727))], kind="metal", h=1.5)
    for (xx, yy, sx, sy, sz, rot, mat, col) in (
            (1487, -2744.2, 2.2, 1.2, 0.9, 0, "metal_dark", "#5d6367"),
            (1497.5, -2744.6, 3.0, 1.5, 1.0, 0, "wood", "#7c644a"),
            (1503.5, -2743.6, 1.8, 1.0, 0.8, 10, "metal_dark", "#6b7075")):
        m.box(mat, (xx, yy, g(xx, yy) + sz / 2), (sx, sy, sz), rot=rot, color=col)
    # ---- construction site hoarding + material piles -------------------------
    hoard(m, [((1587.0, -2625.5), (1587.0, -2600.6)),
              ((1587.0, -2625.5), (1599.9, -2625.5))])
    for (xx, yy, sx, sy, sz, mat) in ((1589.0, -2623.7, 0.8, 0.6, 0.35, "soil"),
                                      (1598.8, -2623.6, 0.9, 0.7, 0.40, "gravel"),
                                      (1596.5, -2623.3, 0.7, 0.55, 0.30, "ballast")):
        m.box(mat, (xx, yy, g(xx, yy) + sz / 2), (sx, sy, sz), rot=15)
    # ---- yard clutter: clotheslines, log stacks (all verified clear of the
    # mapped footprints: north yards, gaps between the houses) ------------------
    clothesline(m, (1492.5, -2624.0), (1497.0, -2623.5), r)
    clothesline(m, (1528.0, -2624.0), (1533.0, -2623.5), r, n_cloth=2)
    clothesline(m, (1452.0, -2688.5), (1456.5, -2688.0), r, n_cloth=2)
    log_stack(m, 1499.0, -2624.0, r, rot=90)
    log_stack(m, 1539.0, -2624.5, r, rot=0, rows=2, per=4)
    log_stack(m, 1455.0, -2687.5, r, rot=0)
    log_stack(m, 1449.0, -2701.5, r, rot=90, rows=2, per=4)
    log_stack(m, 1594.0, -2656.5, r, rot=0, rows=2, per=4)


def place(cell):
    r = rng(cell + "p")
    out = []

    def put(name, x, y, rot=0.0, sc=1.0, dz=YARD, zfix=0.0):
        if roads.in_lane(x, y, 0.5):
            return
        out.append((name, x, y, g(x, y) + dz + zfix, rot, sc))

    put("furniture/bench_iron", 1526.5, -2690.0, 180, zfix=0.07)
    put("furniture/bench_iron", 1526.5, -2676.0, 180, zfix=0.07)
    put("furniture/bin_steel", 1527.5, -2694.5, 0, zfix=0.07)
    put("furniture/container", 1476.0, -2734.0, 0)
    put("furniture/container_green", 1497.0, -2723.0, 90)
    put("furniture/container", 1594.5, -2623.9, 0)
    put("vehicles/hatch", 1521.5, -2659.9, 4)
    put("vehicles/wagon", 1530.5, -2659.5, 4)
    return iter(out)