"""Cell c48_05 (west end of бул. Асен Йорданов): the last village row before the
logistics edge - lime-washed houses and sheds along a worn gravel lane, aprons and
container rows in front of the two commercial sheds, the gate to the yard at (7988,-449),
the west corner of the "Подстанция София Изток" fence ring (this cell draws only the
part west of x = 7999.5), and the 110 kV lattice pylon at (7831,-454) whose conductors
leave the cell west and east towards the substation.  Heights from ground(x, y)."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

T3 = (7831.1, -454.0)                        # tower on w1461663681
RING = [(7971.6, -496.5), (8088.6, -525.0), (8074.0, -584.8), (7957.0, -556.3)]   # w166110602
KEEP_W = shapely.box(7798.0, -602.0, 7999.5, -398.0)   # the 0.5 m gap at x = 8000 keeps c49_05 from doubling posts
# worn tracks: polyline, width, material, tint
TRACKS = [
    ([(7912, -536), (7898, -531), (7884, -526), (7870, -521), (7858, -516), (7852, -505),
      (7848, -492), (7843, -480), (7836, -468), (7831, -455)], 2.4, "soil", "#d8d2c6"),
    ([(7988, -449), (7972, -452), (7952, -455), (7930, -458), (7908, -461), (7886, -463)], 2.0, "soil", "#d8d2c6"),
]
APRONS = [
    ((7928.0, -517.5), (7966.0, -513.5)),    # in front of w471971346
    ((7866.0, -501.0), (7926.0, -497.0)),    # in front of w471971344
    ((7822.0, -579.0), (7846.0, -569.0)),    # yard apron by w744758434
]
GRAVEL_Z = 0.02

STEEL2 = "#7c8286"
CONC = "#b0aca0"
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


def _fence(m, ring, fine, keep, skip):
    """Mesh-look fence: concrete posts, two rails, sparse vertical bars facing outward.
    Only the part of the ring inside `keep` is drawn (the ring crosses into the next
    cell); posts, bars and rails that would stand inside a building of `skip` are left
    out, so the fence runs up to the wall and stops there."""
    pts = list(ring) + [ring[0]]
    cx = sum(p[0] for p in ring) / len(ring); cy = sum(p[1] for p in ring) / len(ring)
    step = 2.6 if fine else 8.0
    bar = .65 if fine else None
    for i in range(len(pts) - 1):
        edge = LineString([pts[i], pts[i + 1]]).intersection(keep)
        for seg in (g for g in shapely.get_parts(edge) if g.geom_type == "LineString" and g.length > .4):
            p = np.array(seg.coords[0], float); q = np.array(seg.coords[-1], float)
            L = float(np.linalg.norm(q - p)); d = (q - p) / L

            def free(t, p=p, d=d):
                c = p + d * t
                return not any(s.contains(shapely.Point(c[0], c[1])) for s in skip)

            n = max(1, int(L / step))
            for k in range(n + 1):
                t = k / n * L; c = p + d * t
                if not free(t): continue
                zg = ground(c[0], c[1])
                _beam(m, "concrete", (c[0], c[1], zg - .1), (c[0], c[1], zg + 2.3), .12, CONC)
            if bar:
                mid = (p + q) / 2
                outw = np.array([mid[0] - cx, mid[1] - cy, 0.0]); outw /= np.linalg.norm(outw)
                right = np.array([d[1], -d[0], 0.])                 # right of the walk direction
                flip = float(right @ outw) > 0
                wv = np.array([d[0], d[1], 0.]) * .035
                nb = max(1, int(L / bar))
                for k in range(1, nb):
                    t = k / nb * L; c = p + d * t
                    if not free(t): continue
                    zg = ground(c[0], c[1])
                    a = np.array([c[0], c[1], zg + .35]); b = a + [0, 0, 1.75]
                    if flip:
                        m.quad("metal_dark", a, a + wv, b + wv, b, STEEL2)
                    else:
                        m.quad("metal_dark", a, b, b + wv, a + wv, STEEL2)
            ts = np.linspace(0, L, max(2, int(L / .4) + 1))         # rails: runs clear of buildings
            runs = []; cur = None
            for t in ts:
                if free(t):
                    cur = [t, t] if cur is None else [cur[0], t]
                elif cur is not None:
                    runs.append(tuple(cur)); cur = None
            if cur is not None: runs.append(tuple(cur))
            for t0, t1 in runs:
                if t1 - t0 < .3: continue
                a = p + d * t0; b = p + d * t1
                for h in (2.15, 1.15):
                    za = ground(a[0], a[1]) + h; zb = ground(b[0], b[1]) + h
                    m.quad("metal_dark", (a[0], a[1], za), (b[0], b[1], zb),
                           (b[0], b[1], zb - .05), (a[0], a[1], za - .05), STEEL2)


def _pick(d, anch):
    a = math.degrees(math.atan2(d[1], d[0])) % 180
    k = min(anch, key=lambda k: abs((k - a + 90) % 180 - 90))
    return anch[k]


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod > 1: return
    r = rng(cell, "lane")
    fine = lod == 0
    wn = 12 if fine else 26
    z3 = ground(*T3)
    a3 = _pylon(m, T3[0], T3[1], z3, [0, 90], lod)
    # --- west corner of the substation fence ring
    ring = LineString(RING + [RING[0]])
    skip = [b.poly() for b in D.buildings if b.poly().intersects(ring.buffer(.8))]
    _fence(m, RING, fine, KEEP_W, skip)
    # conductors: east to the substation pylons, west out of the cell
    we = (7999.9, -509.6); dw = np.array([we[0] - T3[0], we[1] - T3[1]])
    aw = _pick(dw, a3)
    for i in range(6):
        _wire(m, aw[i], (we[0], we[1], aw[i][2] - 3.0), .022 * np.linalg.norm(dw), max(3, int(np.linalg.norm(dw) / wn)))
    wsw = (7800.1, -442.8); ds = np.array([wsw[0] - T3[0], wsw[1] - T3[1]])
    asw = _pick(ds, a3)
    for i in range(6):
        _wire(m, asw[i], (wsw[0], wsw[1], asw[i][2] - 2.0), .02 * np.linalg.norm(ds), max(3, int(np.linalg.norm(ds) / wn)))
    # worn village lane and yard aprons
    if fine:
        for pts, w, mat, tint in TRACKS:
            _ribbon(m, pts, w, mat, tint, GRAVEL_Z, 4, r, True)
        for (x0, y0), (x1, y1) in APRONS:
            g = shapely.box(x0, y0, x1, y1)
            m.drape("concrete", g, 0.10, 8, "#a9a59d")
            for _ in range(2):
                cx = r.uniform(x0 + .5, x1 - .5); cy = r.uniform(y0 + .5, y1 - .5); s = r.uniform(.3, .9)
                m.drape("concrete", shapely.box(cx - s, cy - s * .7, cx + s, cy + s * .7),
                        0.12, 2, r.choice(("#8f8b83", "#b6b2aa")))


# ------------------------------------------------------------------ place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/container", 7942.0, -516.5, 4),         # behind w471971346
        ("furniture/container_green", 7946.5, -516.2, 2),
        ("furniture/container", 7899.0, -485.5, 90),        # behind w471971344
        ("furniture/bin_steel", 7986.5, -451.0, 0),         # gate (7988,-449)
        ("furniture/bollard", 7985.0, -450.0, 0),
        ("furniture/bollard", 7990.8, -451.2, 0),
        ("furniture/bin_steel", 7855.0, -508.0, 30),        # village lane head
    ):
        q = R.push_out(x, y, .5) or (x, y)
        yield n, q[0], q[1], ground(*q) + .13, rot + r.uniform(-6, 6), 0.95 + .1 * r.random()