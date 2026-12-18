"""Cell c49_05 (eastern logistics edge): the 110/35/10 kV substation "Подстанция София
Изток" with its fence ring (the part of the ring inside this cell - the west corner
belongs to c48_05), portal gantries and transformers in the open south-east yard; two
110 kV lattice pylons with sagging conductors crossing the cell; a weathered billboard
by the service loop; gravel aprons and worn tracks between the warehouse sheds.
Heights from ground(x, y)."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ------------------------------------------------------------------ the place
RING = [(7971.6, -496.5), (8088.6, -525.0), (8074.0, -584.8), (7957.0, -556.3)]   # w166110602
KEEP = shapely.box(8000.0, -602.0, 8202.0, -398.0)     # this cell draws only the ring east of x = 8000
PORTALS = [((8060.2, -569.9), (8069.3, -572.6)), ((8050.4, -567.4), (8058.0, -569.5)),
           ((8024.5, -561.5), (8042.2, -566.5))]
T1 = (8081.5, -536.6)          # carries w1499557860/61 and w1461663681
T2 = (8073.0, -438.5)          # w1499557860 from T1, w463690645 onwards
TRANSF = [(8042.0, -553.0, 15), (8052.0, -549.0, 15), (8062.0, -545.0, 15)]   # open yard inside the ring
BILL = (8047.0, -465.0)
# worn tracks: polyline, width, material, tint
TRACKS = [
    ([(8049.0, -472.0), (8047.0, -465.0), (8056.0, -457.5), (8066.0, -455.0), (8078.0, -452.0)], 2.2, "ballast", "#c9c5ba"),
    ([(8060.0, -452.0), (8080.0, -446.0), (8100.0, -441.0), (8130.0, -436.0), (8165.0, -432.0)], 3.0, "ballast", "#c2beb3"),
]
APRONS = [((8076.0, -431.0), (8178.0, -408.0)), ((8082.0, -442.0), (8106.0, -436.0))]
GRAVEL_Z = 0.02

STEEL2 = "#7c8286"             # weathered galvanised steel
CONC = "#b0aca0"
WIRE = "#4c5254"


# ------------------------------------------------------------------ small helpers (standalone)
def _beam(m, mat, p0, p1, w, color=None):
    """Square-section beam p0->p1, side w, four outward quads."""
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
    """One sagging conductor: double-sided 7 cm ribbon, parabolic sag."""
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


def _arms(m, x, y, z, angs, lod):
    """Cross-arms of a lattice tower at angles `angs` (deg). -> {ang: [6 anchors]}"""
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
        if lod == 0:
            for s in (1.0, -1.0):
                _beam(m, "metal_dark", ctr + wv * s + [0, 0, 33.0], ctr + [0, 0, 33.0], .10, STEEL2)
        else:
            for s in (1.0, -1.0):
                m.quad("metal_dark", ctr + wv * s + [0, 0, 33.0], ctr + [0, 0, 33.0],
                       ctr + [0, 0, 32.9], ctr + wv * s + [0, 0, 32.9], STEEL2)
        tips = [(4.6, 22.0), (-4.6, 22.0), (3.7, 28.0), (-3.7, 28.0), (1.0, 33.0), (-1.0, 33.0)]
        out[a] = [tuple(ctr + wv * s + [0, 0, h]) for s, h in tips]
    return out


def _pylon(m, x, y, z, angs, lod):
    """Tapered lattice tower: 4 legs in 3 segments, chords and X braces, cross-arms."""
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
    return _arms(m, x, y, z, angs, lod)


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


def _portal(m, p0, p1, z):
    """Steel portal gantry over a cable bay: two legs, beam, insulator stubs."""
    p0 = np.array([p0[0], p0[1], z]); p1 = np.array([p1[0], p1[1], z])
    for p in (p0, p1):
        _beam(m, "metal_dark", p, p + [0, 0, 9.6], .22, STEEL2)
    _beam(m, "metal_dark", p0 + [0, 0, 9.6], p1 + [0, 0, 9.6], .26, STEEL2)
    for f in (.25, .5, .75):
        c = p0 + (p1 - p0) * f
        m.quad("metal_dark", (c[0], c[1], c[2] + 9.4), (c[0], c[1], c[2] + 8.4),
               (c[0] + .1, c[1], c[2] + 8.4), (c[0] + .1, c[1], c[2] + 9.4), "#5d6063")


def _portal_anchors(g, z):
    """Six conductor anchors on a portal beam, spread along it."""
    p0 = np.array([g[0][0], g[0][1], z + 8.6]); p1 = np.array([g[1][0], g[1][1], z + 8.6])
    p2 = np.array([g[0][0], g[0][1], z + 9.6]); p3 = np.array([g[1][0], g[1][1], z + 9.6])
    q = np.array([(g[0][0] + g[1][0]) / 2, (g[0][1] + g[1][1]) / 2, z + 10.3])
    return [tuple(p0 + (p1 - p0) * .18), tuple(p0 + (p1 - p0) * .82),
            tuple(p2 + (p3 - p2) * .3), tuple(p2 + (p3 - p2) * .7),
            tuple(q + [.5, 0, 0]), tuple(q - [.5, 0, 0])]


def _transf(m, x, y, z, rot):
    """Oil transformer: tank, radiator banks, bushings, conservator, plinth."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    P = lambda u, v, w: (x + u * c - v * s, y + u * s + v * c, z + w)
    m.box("concrete", P(0, 0, .15), (3.4, 2.6, .3), rot, CONC)
    m.box("metal", P(0, 0, 1.1), (2.6, 1.8, 2.2), rot, "#7d8286")
    for u in (-1.7, 1.7):
        m.box("metal_dark", P(u, 0, 1.0), (.5, 2.2, 1.8), rot, "#6e7d84")
    for u in (-.8, 0, .8):
        _beam(m, "metal", P(u, 0, 2.2), P(u, 0, 3.6), .16, "#8d8578")
    m.box("metal_dark", P(0, -1.3, 2.6), (2.2, .6, .6), rot, "#77857b")


def _billboard(m, x, y, z, rot):
    """Faded ad board on two posts; blank weathered panel, no invented logo."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    P = lambda u, v, w: (x + u * c - v * s, y + u * s + v * c, z + w)
    for u in (-2.2, 2.2):
        _beam(m, "metal_dark", P(u, 0, 0), P(u, 0, 4.6), .2, STEEL2)
    m.box("metal_dark", P(0, .12, 6.0), (6.2, .1, 2.8), rot, STEEL2)
    m.box("metal", P(0, 0, 6.0), (6.0, .16, 2.6), rot, "#c9c2b4")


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
    """Anchors of the arm set most perpendicular to direction d."""
    a = math.degrees(math.atan2(d[1], d[0])) % 180
    k = min(anch, key=lambda k: abs((k - a + 90) % 180 - 90))
    return anch[k]


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod > 1: return
    r = rng(cell, "yard")
    fine = lod == 0
    wn = 12 if fine else 26                      # metres per conductor segment
    z1 = ground(*T1); z2 = ground(*T2)
    # --- the substation: fence, portals, transformers, control house
    ring = LineString(RING + [RING[0]])
    skip = [b.poly() for b in D.buildings if b.poly().intersects(ring.buffer(.8))]
    _fence(m, RING, fine, KEEP, skip)
    for p0, p1 in PORTALS:
        gm = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
        _portal(m, p0, p1, ground(*gm))
    for x, y, rot in TRANSF:
        _transf(m, x, y, ground(x, y), rot)
    if fine:
        m.box("plaster", (8045.0, -520.0, ground(8045, -520) + 1.5), (5.0, 3.6, 3.0), 12, "#cfc8b8")
    # --- pylons and conductors
    a1 = _pylon(m, T1[0], T1[1], z1, [0, 90], lod)
    a2 = _pylon(m, T2[0], T2[1], z2, [0], lod)
    g = PORTALS[0]
    gm = ((g[0][0] + g[1][0]) / 2, (g[0][1] + g[1][1]) / 2)
    ga = _portal_anchors(g, ground(*gm))
    spans = []
    d = np.array([T2[0] - T1[0], T2[1] - T1[1]]); spans.append((_pick(d, a1), _pick(d, a2), d))
    d = np.array([T1[0] - gm[0], T1[1] - gm[1]]); spans.append((ga, _pick(d, a1), d))
    for src, edge in ((PORTALS[1], (8046.2, -599.0)), (PORTALS[2], (8036.0, -599.0))):
        sm = ((src[0][0] + src[1][0]) / 2, (src[0][1] + src[1][1]) / 2)
        sa = _portal_anchors(src, ground(*sm))
        dd = np.array([edge[0] - sm[0], edge[1] - sm[1]])
        spans.append((sa, [(edge[0], edge[1], e[2] - 1.0) for e in sa], dd))
    we = (8000.0, -509.6); dw = np.array([we[0] - T1[0], we[1] - T1[1]])
    aw = _pick(dw, a1)
    spans.append((aw, [(we[0], we[1], e[2] - 3.0) for e in aw], dw))
    ne = (8082.4, -400.0); dn = np.array([ne[0] - T2[0], ne[1] - T2[1]])
    an = a2[0]
    spans.append((an, [(ne[0], ne[1], e[2] + 1.5) for e in an], dn))
    for A, B, dd in spans:
        n = max(3, int(np.linalg.norm(dd) / wn))
        for i in range(6):
            _wire(m, A[i], B[i], .022 * np.linalg.norm(dd), n)
    # --- billboard by the service loop
    _billboard(m, BILL[0], BILL[1], ground(*BILL), -90)
    # --- worn tracks and gravel aprons in the warehouse yards
    if fine:
        for pts, w, mat, tint in TRACKS:
            _ribbon(m, pts, w, mat, tint, GRAVEL_Z, 4, r, True)
        for (x0, y0), (x1, y1) in APRONS:
            g2 = shapely.box(x0, y0, x1, y1)
            m.drape("ballast", g2, GRAVEL_Z, 8, "#c9c5ba")
            for _ in range(3):
                cx = r.uniform(x0 + 1, x1 - 1); cy = r.uniform(y0 + 1, y1 - 1); s = r.uniform(.5, 1.4)
                m.drape("soil", shapely.box(cx - s, cy - s * .7, cx + s, cy + s * .7), GRAVEL_Z + .02, 2, "#9b968b")


# ------------------------------------------------------------------ place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/container", 8053.0, -452.0, 12),       # car-wash yard
        ("furniture/container", 8086.0, -452.0, 8),        # yard by the sheds
        ("furniture/container_green", 8090.0, -451.0, 6),
        ("furniture/bin_steel", 8023.6, -464.6, 20),       # by the bus stop
        ("furniture/bollard", 8102.0, -473.5, 0),          # gate (8103,-472)
        ("furniture/bollard", 8104.5, -473.8, 0),
        ("furniture/bollard", 8056.8, -458.6, 90),         # gate (8056,-457)
        ("furniture/bin_steel", 8119.5, -522.5, 0),        # tram stop (8118,-521)
    ):
        q = R.push_out(x, y, .5) or (x, y)
        yield n, q[0], q[1], ground(*q) + .13, rot + r.uniform(-6, 6), 0.95 + .1 * r.random()