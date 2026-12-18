"""c15_-6 - the last village plots before the wood: a two-floor family house and a
one-floor detached house in their own big yard. Place details: worn dirt path from
the road at the south cell edge to the yard gate, low wooden fence with a gate,
fenced soil vegetable plot, clotheslines, log stacks, one bench."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point
from ks import D, ground, rng, roads, cell_box

YARD = 0.06
PATH_DZ = 0.078
DRIVE_DZ = 0.082
FENCE_H = 1.05
POST = 0.09
RAIL_R = 0.035
CLOTH = ["#a06a5a", "#7a8a9a", "#cfc9ba", "#8a927e", "#b09a72"]
_LANE = None


def _lane_poly():
    """traffic lanes of the region, a little wider than the checker's buffer"""
    global _LANE
    if _LANE is None:
        _LANE = shapely.union_all([roads.line(r).buffer(r["width"] / 2 + 0.1, cap_style=2)
                                   for r in roads.drivable() if not r["tunnel"] and not r["bridge"]]
                                  or [Point(1e9, 1e9)])
        shapely.prepare(_LANE)
    return _LANE


def g(x, y):
    return float(ground(x, y))


def _u(p, q):
    d = np.subtract(np.asarray(q, float), np.asarray(p, float))
    L = math.hypot(float(d[0]), float(d[1]))
    return (d / L if L > 1e-9 else np.array([1.0, 0.0])), L


def drive(m, p0, p1, w, mat="gravel", dz=DRIVE_DZ, others=(), color=None, step=2.0):
    p0 = np.asarray(p0, float)[:2]
    p1 = np.asarray(p1, float)[:2]
    u, L = _u(p0, p1)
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
    m.drape(mat, Polygon(quad), dz=dz, step=step, color=color)


def path(m, pts, w=1.4, dz=PATH_DZ, mat="soil", step=2.0):
    for a, b in zip(pts[:-1], pts[1:]):
        drive(m, a, b, w, mat=mat, dz=dz, others=(), step=step)


def fence(m, segs, kind="wood", h=FENCE_H, color=None):
    """low fence along segments; posts and rails dropped where a lane runs through"""
    lane = _lane_poly()
    wire = kind == "wire"
    spacing = 3.0 if wire else 2.5
    pr = 0.028 if wire else POST / 2
    for (a, b) in segs:
        a = np.asarray(a, float)[:2]
        b = np.asarray(b, float)[:2]
        u, L = _u(a, b)
        n = max(2, int(round(L / spacing)) + 1)
        ts = [i / (n - 1) for i in range(n)]
        pts = [a + u * (L * t) for t in ts]
        zs = [g(*p) for p in pts]
        free = [not lane.contains(Point(p[0], p[1])) for p in pts]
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
                mid = (pts[j] + pts[j + 1]) / 2
                if lane.contains(Point(mid[0], mid[1])):
                    continue
                if wire:
                    for hz in (0.45, 0.75, 1.05):
                        m.tube("metal_dark", [(pts[j][0], pts[j][1], zs[j] + hz),
                                              (pts[j + 1][0], pts[j + 1][1], zs[j + 1] + hz)],
                               0.012, sides=4, caps=False, color=color)
                else:
                    for hz in (0.4, h - 0.15):
                        m.tube("wood", [(pts[j][0], pts[j][1], zs[j] + hz),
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


def build(cell, m, lod):
    r = rng(cell)
    x0, y0, x1, y1 = cell_box(cell).bounds
    foot = [Polygon(b.ring) for b in D.buildings
            if x0 - 18 < b.centre[0] < x1 + 18 and y0 - 18 < b.centre[1] < y1 + 18]
    if lod >= 1:
        path(m, [(1227, -2799), (1226.5, -2740), (1226, -2706.5)], step=6)
        return
    # worn path: road end at the south edge -> yard gate -> between the houses
    path(m, [(1227, -2799), (1226.5, -2740), (1226, -2706.5), (1226, -2702.0)])
    path(m, [(1224, -2696), (1220, -2690), (1218, -2682.2)])
    path(m, [(1226.9, -2677), (1230, -2676.5), (1232.8, -2676)])
    # yard fence with a gate on the path
    fence(m, [((1208, -2706), (1224.5, -2706)),
              ((1227.5, -2706), (1238, -2706)),
              ((1208, -2706), (1208, -2668)),
              ((1208, -2668), (1238, -2668)),
              ((1238, -2706), (1238, -2668))], kind="wood")
    # fenced soil vegetable plot east of the two houses
    fence(m, [((1232.8, -2684.5), (1237.6, -2684.5)),
              ((1237.6, -2684.5), (1237.6, -2671.5)),
              ((1237.6, -2671.5), (1232.8, -2671.5)),
              ((1232.8, -2671.5), (1232.8, -2684.5))], kind="wire", h=0.9)
    m.drape("soil", Polygon([(1233.1, -2684.2), (1237.3, -2684.2), (1237.3, -2671.8), (1233.1, -2671.8)]),
            dz=0.07, step=2.0)
    for i in range(4):
        yy = -2683.0 + i * 2.6
        m.box("soil", (1235.2, yy, g(1235.2, yy) + 0.05), (3.4, 0.35, 0.1), rot=0)
    clothesline(m, (1215.5, -2704.0), (1221.0, -2704.0), r)
    clothesline(m, (1215.0, -2684.0), (1220.0, -2682.5), r, n_cloth=2)
    log_stack(m, 1230.5, -2674.0, r, rot=0)
    log_stack(m, 1211.0, -2690.0, r, rot=90, rows=2, per=4)
    log_stack(m, 1234.0, -2665.0, r, rot=90, rows=2, per=4)


def place(cell):
    r = rng(cell + "p")
    out = []

    def put(name, x, y, rot=0.0, sc=1.0, dz=YARD):
        if roads.in_lane(x, y, 0.5):
            return
        out.append((name, x, y, g(x, y) + dz, rot, sc))

    put("furniture/bench_iron", 1222.5, -2704.5, 190)
    put("furniture/bin_steel", 1224.0, -2703.0, 0)
    put("vehicles/vaz", 1231.5, -2686.5, 65)
    return iter(out)