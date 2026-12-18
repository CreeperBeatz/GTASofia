"""c30_07 - the Sofia TV tower plot: paved yard inside a barred yard fence with a gate to the
crossroads, a row of parked cars along two edges (as in the survey photos), a worn dirt path
from the gate to the zebra crossing, two benches, and the small ornamental garden NE of the
crossroads with soil beds and flower dots.

Nothing here is a building: the plot paving, the fence, the path and the beds fill what the
generic ground leaves as plain grass inside the lot."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString
from ks import Mesh, ground, rng, surfaces, D
from ks import roads as R

# ------------------------------------------------------------------ plot facts
PLOT = [(4357.53, -104.32), (4386.59, -78.95), (4367.36, -57.05), (4338.28, -82.42)]
PODIUM = [(4376.13, -67.06), (4366.0, -75.88), (4357.22, -65.88), (4338.28, -82.42),
          (4357.53, -104.32), (4386.59, -78.95)]
GATE_E, GATE_T0, GATE_T1 = 1, 0.42, 0.58          # fence edge index and gate fraction along it
CROSS = (4387.0, -33.0)                            # the zebra crossing at the plot gate
GARDEN = [(4365.0, -14.0), (4369.0, -16.0), (4376.0, -18.0), (4381.0, -16.0),
          (4385.0, -12.0), (4387.0, -8.0), (4388.0, -2.0), (4387.0, 3.0)]
FLOWERS = ("#a8483c", "#c19a3e", "#b9b3a6", "#8d4a62", "#c46a45")

METAL = "#7d8388"
METAL_D = "#666c72"
RUST = "#7d6b55"
CONCRETE = "#b2aea5"


def _ds(m, mat, a, b, c, d, color=None):
    """One flat quad, visible from both sides (two windings)."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _faces(m, mat, P, z, v0, v1, color=None):
    """Double-sided vertical strip along the 3D line (P, z), from z+v0 to z+v1."""
    for i in range(len(P) - 1):
        a = (P[i, 0], P[i, 1], z[i] + v0); b = (P[i + 1, 0], P[i + 1, 1], z[i] + v0)
        c = (P[i + 1, 0], P[i + 1, 1], z[i] + v1); d = (P[i, 0], P[i, 1], z[i] + v1)
        _ds(m, mat, a, b, c, d, color)


def _post(m, mat, x, y, zb, h, s=0.07, color=None):
    m.box(mat, (x, y, zb + h / 2), (s, s, h), color=color, bottom=False)


def bar_fence(m, P, h, r, color=None):
    """Vertical metal bars on a low concrete base - the standard Sofia yard fence."""
    P = np.asarray(P, float)
    z = ground(P[:, 0], P[:, 1])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    L = s[-1]
    hb = 0.35
    col = color or (RUST if r.random() < 0.12 else METAL if r.random() < 0.5 else METAL_D)
    _faces(m, "concrete", P, z, -0.15, hb, CONCRETE)
    top = h - 0.04
    pstep = 3.0 if L < 40 else 5.0
    n = max(2, int(round(L / pstep)) + 1)
    for k in np.linspace(0, L, n):
        i = int(np.searchsorted(s, k, "right")) - 1; i = min(max(i, 0), len(P) - 2)
        t = (k - s[i]) / max(1e-9, s[i + 1] - s[i])
        _post(m, "metal", P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t, P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t,
              z[i] + (z[i + 1] - z[i]) * t + hb, top - hb, 0.08, col)
    pitch = 0.5 if L < 60 else 0.62
    nb = max(1, int(L / pitch))
    for k in range(nb + 1):
        u = L * k / nb
        i = int(np.searchsorted(s, u, "right")) - 1; i = min(max(i, 0), len(P) - 2)
        t = (u - s[i]) / max(1e-9, s[i + 1] - s[i])
        x = P[i, 0] + (P[i + 1, 0] - P[i, 0]) * t; y = P[i, 1] + (P[i + 1, 1] - P[i, 1]) * t
        zz = z[i] + (z[i + 1] - z[i]) * t + hb
        dx, dy = P[i + 1, 0] - P[i, 0], P[i + 1, 1] - P[i, 1]
        L2 = math.hypot(dx, dy) or 1; nx, ny = -dy / L2 * 0.025, dx / L2 * 0.025
        _ds(m, "metal", (x - nx, y - ny, zz), (x + nx, y + ny, zz),
            (x + nx, y + ny, zz + top - hb), (x - nx, y - ny, zz + top - hb),
            RUST if r.random() < 0.15 else col)
    _faces(m, "metal", P, z, top, top + 0.05, col)


def _runs(ring, skip=None):
    """Polyline runs of the ring, leaving a gap (skip = (edge index, t0, t1))."""
    out = []
    n = len(ring)
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        if skip and skip[0] == i:
            out.append([a, (a[0] + (b[0] - a[0]) * skip[1], a[1] + (b[1] - a[1]) * skip[1])])
            out.append([(a[0] + (b[0] - a[0]) * skip[2], a[1] + (b[1] - a[1]) * skip[2]), b])
        else:
            out.append([a, b])
    return out


def _inside_ring(ring, x, y):
    p = Point(x, y)
    g = Polygon(ring)
    return g.contains(p) or shapely.boundary(g).distance(p) < 0.05


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "plot")
    poly = Polygon(PLOT)

    # ---- paved yard of the plot: the lot is concrete paving, not lawn (survey photos)
    m.drape("paving", poly, dz=0.08, step=4.0)

    # ---- barred yard fence around the lot, gate on the crossroads side
    for run in _runs(PLOT, skip=(GATE_E, GATE_T0, GATE_T1)):
        if math.dist(run[0], run[1]) < 1.0:
            continue
        bar_fence(m, run, 1.6, r)

    # ---- worn dirt path from the gate to the zebra crossing
    g = Polygon(PLOT)
    ge = PLOT[GATE_E]
    gp = PLOT[(GATE_E + 1) % 4]
    gate = (ge[0] + (gp[0] - ge[0]) * 0.5, ge[1] + (gp[1] - ge[1]) * 0.5)
    path = [gate, ((gate[0] + CROSS[0]) / 2 + 2.0, (gate[1] + CROSS[1]) / 2), CROSS]
    m.ribbon("soil", path, 1.6, lambda xs, ys: ground(xs, ys) + 0.08)
    # and a short spur from the porch side of the podium to the same gate
    m.ribbon("soil", [path[0], (gate[0] - 3.0, gate[1] - 2.5)], 1.2,
             lambda xs, ys: ground(xs, ys) + 0.08)

    # ---- the small ornamental garden NE of the crossing: soil beds, flowers, one bench pad
    bed = Polygon(GARDEN).buffer(-3.0)
    for q in (bed.geoms if bed.geom_type == "MultiPolygon" else [bed]):
        if q.area < 4:
            continue
        m.drape("soil", q, dz=0.10, step=2.0)
        rr = rng(cell, "beds")
        for k in range(int(q.area * 0.5)):
            x, y = rr.random() * q.bounds[0] + rr.random() * (q.bounds[2] - q.bounds[0]), 0
            # sample a point properly inside the bed
            for _ in range(8):
                px = rr.uniform(q.bounds[0], q.bounds[2]); py = rr.uniform(q.bounds[1], q.bounds[3])
                if q.contains(Point(px, py)):
                    x, y = px, py
                    break
            else:
                continue
            z = ground(x, y) + 0.10
            h = rr.uniform(0.25, 0.5)
            c = rr.choice(FLOWERS)
            uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
            m.quad("leaf", (x - 0.09, y, z), (x + 0.09, y, z), (x + 0.09, y, z + h), (x - 0.09, y, z + h), c, uv)
            m.quad("leaf", (x, y - 0.09, z), (x, y + 0.09, z), (x, y + 0.09, z + h), (x, y - 0.09, z + h), c, uv)


def place(cell):
    sf = surfaces(cell)
    pod = Polygon(PODIUM)
    r = rng(cell, "cars")
    models = ("logan", "hatch", "saloon", "wagon", "tucson", "punto", "hatch5", "merc")

    def ok(x, y):
        if pod.contains(Point(x, y)):
            return False
        if not Polygon(PLOT).contains(Point(x, y)):
            return False
        return not R.in_lane(x, y, 0.3)

    # ---- rows of parked cars on the grass shoulders outside the fence (the tower lot itself is
    # the building polygon of the landmark, so nothing may stand inside it; the survey aerials
    # show the same rows hugging the fence from outside and a few inside by the shed)
    for e, fr in ((2, (0.18, 0.4, 0.62, 0.84)), (1, (0.7, 0.85, 0.95))):
        a, b = PLOT[e], PLOT[(e + 1) % 4]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
        nx, ny = uy, -ux                                     # outward for this ccw ring
        rot = math.degrees(math.atan2(dy, dx))
        for t in fr:
            x = a[0] + dx * t + nx * 4.5; y = a[1] + dy * t + ny * 4.5
            if R.in_lane(x, y, 0.4) or pod.contains(Point(x, y)):
                continue
            yield "vehicles/" + r.choice(models), x, y, ground(x, y) + 0.06, rot + r.uniform(-2, 2), 1.0

    # ---- benches: one by the gate facing the tower, one at the crossing corner
    tower = (4362.4, -80.7)
    for (x, y), tx, ty in (((4374.5, -64.0), tower[0], tower[1]), ((4352.0, -27.0), 4387.0, -33.0)):
        if R.in_lane(x, y, 0.3):
            continue
        yield "furniture/bench", x, y, ground(x, y) + 0.06, math.degrees(math.atan2(ty - y, tx - x)), 1.0
    # ---- a bin just outside the gate
    yield "furniture/bin_steel", 4378.6, -66.6, ground(4378.6, -66.6) + 0.06, 20.0, 1.0