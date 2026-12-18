"""Cell c49_06 (north of the tram boulevard): the industrial sidings that run across
the top of the cell get their ballast, sleepers and rails back; the 110 kV pylon at
(8104,-310) carries its conductors in from the substation and out to the south-east;
worn tracks and gravel aprons serve the warehouse halls and the low offices.
Heights from ground(x, y)."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

T4 = (8104.0, -310.5)                        # tower on w463690645
RAILS = [                                     # w106513930 and w106513944, clipped to the cell
    [(8000.0, -224.3), (8101.4, -248.8), (8149.3, -263.0), (8200.0, -282.4)],
    [(8169.4, -249.4), (8138.7, -221.0), (8124.9, -209.7), (8113.1, -200.0)],
]
TRACKS = [
    ([(8010.0, -330.0), (8046.0, -334.0), (8075.0, -322.0), (8092.0, -300.0), (8095.0, -295.0)], 3.0, "ballast", "#c2beb3"),
    ([(8060.0, -392.0), (8075.0, -390.0), (8090.0, -388.0), (8096.0, -384.5)], 2.2, "ballast", "#c9c5ba"),
]
APRONS = [((8060.0, -302.0), (8100.0, -288.0)), ((8040.0, -338.0), (8060.0, -330.0))]
GRAVEL_Z = 0.02

STEEL2 = "#7c8286"
WIRE = "#4c5254"


# ------------------------------------------------------------------ small helpers (standalone)
def _beam(m, mat, p0, p1, w, color=None):
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float)
    ax = p1 - p0; L = np.linalg.norm(ax)
    if L < 1e-6: return
    ax /= L
    ref = np.array([0., 0., 1.]) if abs(ax[2]) < .9 else np.array([1., 0., 0.])
    u = np.cross(ax, ref); u /= np.linalg.norm(u)
    v = np.cross(ax, u); h = w / 2
    c = [(u + v) * h, (v - u) * h, (-u - v) * h, (u - v) * h]
    for i in range(4):
        a, b = c[i], c[(i + 1) % 4]
        m.quad(mat, p0 + a, p0 + b, p1 + b, p1 + a, color)


def _wire(m, a, b, sag, n=8, color=WIRE):
    a = np.asarray(a, float); b = np.asarray(b, float)
    P = []
    for t in np.linspace(0, 1, n + 1):
        p = (a + (b - a) * t).copy()
        p[2] -= sag * 4 * t * (1 - t)
        P.append(p)
    for i in range(n):
        p, q = P[i], P[i + 1]
        p2 = p - [0, 0, .07]; q2 = q - [0, 0, .07]
        m.quad("metal_dark", p, q, q2, p2, color)
        m.quad("metal_dark", p2, q2, q, p, color)


def _pylon(m, x, y, z, angs, lod):
    zs = [z, z + 10.0, z + 20.0, z + 30.0]
    bw = [2.7, 2.0, 1.45, 1.05]
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for k in range(3):
        for sx, sy in corners:
            _beam(m, "metal_dark", (x + sx * bw[k], y + sy * bw[k], zs[k]),
                  (x + sx * bw[k + 1], y + sy * bw[k + 1], zs[k + 1]), .16, STEEL2)
        for fa in range(4):                       # horizontal ring at the segment top
            a = corners[fa]; b = corners[(fa + 1) % 4]
            _beam(m, "metal_dark", (x + a[0] * bw[k + 1], y + a[1] * bw[k + 1], zs[k + 1]),
                  (x + b[0] * bw[k + 1], y + b[1] * bw[k + 1], zs[k + 1]), .10, STEEL2)
        if lod == 0:
            for fa in range(4):
                a = corners[fa]; b = corners[(fa + 1) % 4]
                d = np.array([b[0] - a[0], b[1] - a[1], 0.]); d /= np.linalg.norm(d)
                q0 = np.array([x + a[0] * bw[k], y + a[1] * bw[k], zs[k]])
                q1 = np.array([x + b[0] * bw[k], y + b[1] * bw[k], zs[k]])
                r0 = np.array([x + a[0] * bw[k + 1], y + a[1] * bw[k + 1], zs[k + 1]])
                r1 = np.array([x + b[0] * bw[k + 1], y + b[1] * bw[k + 1], zs[k + 1]])
                for e in (r1 - q0, r0 - q1):      # open frame: X braces, no solid face
                    p = np.cross(np.array([d[1], -d[0], 0.]), e)
                    p /= np.linalg.norm(p); p *= .09
                    m.quad("metal_dark", q0, q0 + p, q0 + p + e, q0 + e, STEEL2)
    out = {}
    for a in angs:
        wv = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0.])
        ctr = np.array([x, y, z])
        for s in (4.6, -4.6, 3.7, -3.7):
            h = 22.0 if abs(s) > 4 else 28.0
            if lod == 0:
                _beam(m, "metal_dark", ctr + wv * s + [0, 0, h], ctr - wv * s + [0, 0, h], .14, STEEL2)
                for t in (.45, -.45):
                    q = ctr + wv * (s * t) + [0, 0, h]
                    m.quad("metal_dark", (q[0], q[1], q[2]), (q[0], q[1], q[2] - .8),
                           (q[0] + .12, q[1], q[2] - .8), (q[0] + .12, q[1], q[2]), "#5d6063")
        for s in (1.0, -1.0):
            _beam(m, "metal_dark", ctr + wv * s + [0, 0, 33.0], ctr + [0, 0, 33.0], .10, STEEL2)
        out[a] = [tuple(ctr + wv * s + [0, 0, h]) for s, h in
                  ((4.6, 22.0), (-4.6, 22.0), (3.7, 28.0), (-3.7, 28.0), (1.0, 33.0), (-1.0, 33.0))]
    return out


def _siding(m, pts, fine, lane, r):
    """Industrial spur: ballast bed, sleepers, two rails. Gauge 1435.
    Rails stop short of any mapped road that crosses the spur - nothing of ours
    may stand in a traffic lane (sleepers and ballast stay, they are low)."""
    line = LineString(pts)
    bed = line.buffer(2.0, cap_style=2, join_style=1)
    m.drape("ballast", bed, .05, 4 if fine else 8)
    if not fine:
        return
    n = int(line.length / 1.4)
    for k in range(n + 1):
        s = k / n * line.length
        c = line.interpolate(s); t = line.interpolate(min(s + .3, line.length))
        a = math.atan2(t.y - c.y, t.x - c.x)
        ca, sa = math.cos(a), math.sin(a)
        x, y = c.x, c.y
        z = ground(x, y) + .10
        q = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in
             ((-1.25, -.11), (1.25, -.11), (1.25, .11), (-1.25, .11))]
        m.polygon("concrete", q, z, color="#8f8b83")     # sleeper, flat
    shapely.prepare(lane)
    guard = lane.buffer(.12)                            # keep beam corners clear
    for off in (-.718, .718):
        L = line.length; ns = max(2, int(L / .4))
        runs = []; s0 = None; sf = None
        for k in range(ns + 1):
            s = k / ns * L
            c = line.interpolate(s); t = line.interpolate(min(s + .3, L))
            a = math.atan2(t.y - c.y, t.x - c.x)
            x = c.x - math.sin(a) * off; y = c.y + math.cos(a) * off
            if not guard.contains(Point(x, y)):
                if s0 is None: s0 = s
                sf = s
            elif s0 is not None:
                runs.append((s0, sf)); s0 = None
        if s0 is not None: runs.append((s0, sf))
        for u0, u1 in runs:
            if u1 - u0 < .3: continue
            nseg = max(1, int((u1 - u0) / 12))
            for j in range(nseg):
                s = u0 + (u1 - u0) * j / nseg; e = u0 + (u1 - u0) * (j + 1) / nseg
                p = line.interpolate(s); q = line.interpolate(e)
                d = np.array([q.x - p.x, q.y - p.y]); d /= np.linalg.norm(d) or 1
                nn = np.array([-d[1], d[0]])
                a = (p.x + nn[0] * off, p.y + nn[1] * off, ground(p.x, p.y) + .22)
                b = (q.x + nn[0] * off, q.y + nn[1] * off, ground(q.x, q.y) + .22)
                _beam(m, "metal", a, b, .09, "#9aa0a2")


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches: return
    for _ in range(max(2, int(line.length / 16))):
        p = line.interpolate(r.random() * line.length); s = r.uniform(.9, 2.2); a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-.5, -.4), (.5, -.5), (.5, .45), (-.45, .5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < .4: continue
        m.drape(mat, poly, dz + .02, 2, r.choice(("#9b968b", "#b7b1a6", "#918d84")))


def _pick(d, anch):
    a = math.degrees(math.atan2(d[1], d[0])) % 180
    k = min(anch, key=lambda k: abs((k - a + 90) % 180 - 90))
    return anch[k]


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod > 1: return
    r = rng(cell, "yard")
    fine = lod == 0
    wn = 12 if fine else 26
    z4 = ground(*T4)
    a4 = _pylon(m, T4[0], T4[1], z4, [0, 90], lod)
    # conductors: in from the substation pylon (south), out to the south-east
    se = (8082.4, -400.0); ds = np.array([se[0] - T4[0], se[1] - T4[1]])
    a_s = _pick(ds, a4)
    for i in range(6):
        _wire(m, a_s[i], (se[0], se[1], a_s[i][2] - 2.0), .022 * np.linalg.norm(ds), max(3, int(np.linalg.norm(ds) / wn)))
    ne = (8199.9, -333.3); dn = np.array([ne[0] - T4[0], ne[1] - T4[1]])
    a_n = _pick(dn, a4)
    for i in range(6):
        _wire(m, a_n[i], (ne[0], ne[1], a_n[i][2] - 1.0), .02 * np.linalg.norm(dn), max(3, int(np.linalg.norm(dn) / wn)))
    # the sidings (rails stop where a mapped road crosses)
    near = cell_box(cell).buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable()
                              if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
                             or [shapely.Point(1e7, 1e7)])
    for pts in RAILS:
        _siding(m, pts, fine, lane, r)
    # worn tracks and aprons between the halls
    if fine:
        for pts, w, mat, tint in TRACKS:
            _ribbon(m, pts, w, mat, tint, GRAVEL_Z, 4, r, True)
        for (x0, y0), (x1, y1) in APRONS:
            g = shapely.box(x0, y0, x1, y1)
            m.drape("ballast", g, GRAVEL_Z, 8, "#c9c5ba")
            for _ in range(2):
                cx = r.uniform(x0 + .5, x1 - .5); cy = r.uniform(y0 + .5, y1 - .5); s = r.uniform(.4, 1.1)
                m.drape("soil", shapely.box(cx - s, cy - s * .7, cx + s, cy + s * .7),
                        GRAVEL_Z + .02, 2, "#9b968b")


# ------------------------------------------------------------------ place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/container", 8088.0, -383.0, 0),         # yard between w166203637 and w166204177
        ("furniture/container_green", 8092.0, -383.5, 4),
        ("furniture/container", 8070.0, -336.0, 90),       # yard of w166203643
        ("furniture/hydrant", 8050.0, -336.5, 0),
        ("furniture/bin_steel", 8016.0, -303.5, 0),        # offices (8015,-289)..(8004,-303)
    ):
        q = R.push_out(x, y, .5) or (x, y)
        yield n, q[0], q[1], ground(*q) + .13, rot + r.uniform(-6, 6), 0.95 + .1 * r.random()