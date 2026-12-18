"""Cell c16_01 (Южен парк, around the Siesta restaurant pavilion and the fenced
playground / dog park): the data names a restaurant on the south facade, so the
pavilion gets the terrace it deserves - a paved pad, cafe tables with parasols and
chairs under the canopy line - plus the low railing fence the transformer cabin
ТП Южен парк 3-ти is missing. Benches look over the terrace, a bin and two bike
racks stand at its ends. The playground, flowerbeds, dog park and their fences and
equipment already come from the shared modules."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces
import ks.roads as R

FENCE = "#6b7370"
FENCE_D = "#575d5a"
POST_H = 1.25


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _fence(m, ring, gate_at, gate_w=1.5, step=2.2):
    F = Polygon(_ccw(ring)).buffer(1.5)
    R2 = list(F.exterior.coords)[:-1]
    n = len(R2)
    gx, gy = gate_at
    best, bi = -2, 0
    for i in range(n):
        p, q = R2[i], R2[(i + 1) % n]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy) or 1e-9
        on, oo = (dy / L, -dx / L), (dx / L, dy / L)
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
        for h in (0.32, 0.72, 1.12):
            m.tube("metal", [(p[0], p[1], z + h) for p, z in zip(pts, zs)], 0.022 if h < 1 else 0.03, 5, FENCE)
    for t in (g0, g1):
        p = (p[0] + ux * t, p[1] + uy * t)
        z = ground(*p)
        m.tube("metal_dark", [(p[0], p[1], z), (p[0], p[1], z + POST_H + 0.05)], 0.055, 6, FENCE_D)


def _parasol(m, x, y, z, color, lod):
    sides = 8 if lod == 0 else 6
    m.tube("metal", [(x, y, z), (x, y, z + 2.35)], 0.028, 6, "#8b877e")
    m.revolve("fabric", [(1.25, 1.96), (0.10, 2.30), (0.0, 2.34)], (x, y, z), sides, color)
    if lod == 0:
        m.tube("metal", [(x, y, z + 2.34), (x, y, z + 2.44)], 0.02, 5, "#8b877e")


def _chair(m, x, y, z, rot, lod, color="#8a877e"):
    """Light metal garden chair: seat, back, four thin legs; +X faces the table."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def pt(a, b, zz):
        return (x + a * ca - b * sa, y + a * sa + b * ca, zz)
    m.box("metal", pt(0, 0, z + 0.44), (0.42, 0.42, 0.04), rot, color)
    m.box("metal", pt(-0.19, 0, z + 0.66), (0.04, 0.42, 0.40), rot, color)
    for a in (-0.17, 0.17):
        for b in (-0.17, 0.17):
            m.tube("metal", [pt(a, b, z), pt(a, b, z + 0.42)], 0.016, 5, "#77746c")


def build(cell, m, lod):
    # ---- terrace of the restaurant (pois: amenity=restaurant "Siesta", south facade).
    # The retail module already lays a paved terrace with a canopy and two tables on
    # this wall, so we add what it cannot: parasols over its tables, chairs around
    # them, and the railing fence the transformer cabin ТП Южен парк 3-ти is missing.
    A, B = (1468.4, -1232.66), (1486.33, -1231.73)
    dx, dy = B[0] - A[0], B[1] - A[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = 0.052, -0.999                                    # outward normal of that edge
    rb = D.by_id["w313638791"]
    zt = rb.zg + 0.16                                         # top of the module's terrace slab
    for t, col in ((4.74, "#96543f"), (13.22, "#4a6b52")):    # the module's two tables
        x, y = A[0] + ux * t + nx * 1.3, A[1] + uy * t + ny * 1.3
        _parasol(m, x, y, rb.zg, col, lod)
        for side in (-1, 1):
            cx, cy = x - uy * 0.8 * side, y + ux * 0.8 * side
            _chair(m, cx, cy, zt, math.degrees(math.atan2(y - cy, x - cx)), lod)
    # ---- railing fence around the transformer cabin
    b = D.by_id["w1315106553"]
    cx, cy = b.centre
    _fence(m, _ccw(list(b.ring)), (cx - 0.224 * 2.6, cy - 0.975 * 2.6))


def place(cell):
    r = rng(cell, "seat")
    A, B = (1468.4, -1232.66), (1486.33, -1231.73)
    dx, dy = B[0] - A[0], B[1] - A[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = 0.052, -0.999
    zt = lambda x, y: ground(x, y) + 0.02
    spots = [("furniture/bench_iron", A[0] + ux * 7.9 + nx * 2.5, A[1] + uy * 7.9 + ny * 2.5, 0.0),
             ("furniture/bench_iron", A[0] + ux * 17.3 + nx * 2.5, A[1] + uy * 17.3 + ny * 2.5, 180.0),
             ("furniture/bin_steel", A[0] + ux * 7.9 + nx * 3.05, A[1] + uy * 7.9 + ny * 3.05, 0.0),
             ("furniture/bike_rack", A[0] + ux * -1.6 + nx * 2.2, A[1] + uy * -1.6 + ny * 2.2, 90.0),
             ("furniture/bike_rack", A[0] + ux * -1.6 + nx * 3.2, A[1] + uy * -1.6 + ny * 3.2, 90.0)]
    for name, x, y, rot in spots:
        q = R.push_out(x, y, 0.4)
        if q:
            x, y = q
        yield name, x, y, zt(x, y), rot + r.uniform(-3, 3), 1.0