"""Cell c17_02 (Южен парк woods, north of the Southern Park lake):
the transformer cabin ТП Южен парк II stands in the open grass with nothing around it,
so it gets what the map data does not carry: a low steel railing fence with a gate on
the door side, and - where the dirt footpath from the west meets the cabin - a bench
and a bin for whoever waits there. One more bench pair on the path junction down the
slope. Everything stands on ground(x, y); nothing in a traffic lane."""
import math
import shapely
from shapely.ops import nearest_points
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces
import ks.roads as R

FENCE = "#6b7370"          # faded green-grey steel railing
FENCE_D = "#575d5a"
POST_H = 1.25
RAILS = (0.32, 0.72, 1.12)


def _polys(g):
    return list(getattr(g, "geoms", [g])) if g is not None and not g.is_empty else []


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _fence(m, ring, gate_at, gate_w=1.6, step=2.2):
    """Low railing fence around a closed ring: posts, three rails, a gate gap at gate_at
    (a 2D point outside the ring). Follows the terrain."""
    F = Polygon(_ccw(ring)).buffer(1.6)
    R2 = list(F.exterior.coords)[:-1]
    # split the edge whose outward normal is closest to the gate direction
    n = len(R2)
    gx, gy = gate_at
    best, bi = -2, 0
    for i in range(n):
        p, q = R2[i], R2[(i + 1) % n]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy) or 1e-9
        on, oo = (dy / L, -dx / L), (dx / L, dy / L)          # outward normal, along
        mid = ((p[0] + q[0]) / 2 - gx) * on[0] + ((p[1] + q[1]) / 2 - gy) * on[1]
        if mid > best:
            best, bi = mid, i
    p, q = R2[bi], R2[(bi + 1) % n]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1e-9
    ux, uy = dx / L, dy / L
    t0 = max(0.1, min(L - 0.1, (gx - p[0]) * ux + (gy - p[1]) * uy))
    g0, g1 = max(0.0, t0 - gate_w / 2), min(L, t0 + gate_w / 2)
    runs = []
    if g0 > 0.02:
        runs.append([p, (p[0] + ux * g0, p[1] + uy * g0)])
    if g1 < L - 0.02:
        runs.append([(p[0] + ux * g1, p[1] + uy * g1), q])
    for i in range(n):
        if i != bi:
            runs.append([R2[i], R2[(i + 1) % n]])
    for run in runs:
        (ax, ay), (bx, by) = run
        d = math.hypot(bx - ax, by - ay)
        if d < 0.3:
            continue
        k = max(1, round(d / step))
        pts = [(ax + (bx - ax) * j / k, ay + (by - ay) * j / k) for j in range(k + 1)]
        zs = [ground(*p) for p in pts]
        for j, p in enumerate(pts):
            m.tube("metal_dark", [(p[0], p[1], zs[j]), (p[0], p[1], zs[j] + POST_H)], 0.045, 6, FENCE_D)
        for h in RAILS:
            m.tube("metal", [(p[0], p[1], z + h) for p, z in zip(pts, zs)], 0.022 if h < 1 else 0.03, 5, FENCE)
    # gate posts a touch heavier
    for t in (g0, g1):
        p = (p[0] + ux * t, p[1] + uy * t)
        z = ground(*p)
        m.tube("metal_dark", [(p[0], p[1], z), (p[0], p[1], z + POST_H + 0.05)], 0.055, 6, FENCE_D)


def build(cell, m, lod):
    if lod:
        return
    r = rng(cell, "fence")
    b = D.by_id["w358705345"]
    ring = _ccw(list(b.ring))
    cx, cy = b.centre
    # door side: the south-west wall (normal ~ -0.216,-0.976); gate stands in front of it
    gate = (cx - 0.216 * 3.0, cy - 0.976 * 3.0)
    _fence(m, ring, gate, gate_w=1.5 + r.uniform(-.1, .1))


def place(cell):
    r = rng(cell, "seat")
    paths = surfaces(cell).get("path_unpaved")
    spots = [(1642.8, -1064.8), (1644.3, -1065.7),              # at the cabin, on the dirt path
             (1699.0, -1141.0), (1700.6, -1141.6)]              # path junction down the slope
    for i, (x, y) in enumerate(spots):
        q = R.push_out(x, y, 0.4)
        if q:
            x, y = q
        z = ground(x, y) + (0.02 if i % 2 else 0.0)
        if paths is not None and not paths.is_empty:
            p = nearest_points(Point(x, y), paths)[1].coords[0]
            rot = math.degrees(math.atan2(p[1] - y, p[0] - x)) + r.uniform(-6, 6)
        else:
            rot = r.uniform(0, 360)
        yield ("furniture/bench_iron" if i % 2 == 0 else "furniture/bin_steel"), x, y, z, rot, 1.0