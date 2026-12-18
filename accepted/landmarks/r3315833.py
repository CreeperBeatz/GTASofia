"""Българска патриаршия - Синодална палата, Оборище 4, Sofia Centre (1877-79).

The old seat of the Holy Synod: a two-storey neo-Renaissance villa with the
characteristic striped facade - pale cream plaster bands alternating with
reddish-brown brick bands - under a low hipped red-tile roof over a courtyard.
The north facade (toward the patriarchate garden and Oborishte) steps forward in
the middle; that central risalit carries three tall round-arched windows with
white stone surrounds and green oculi. Below them a three-arched porch with
columns carries three ribbed verdigris copper domes. Above: a band of glazed
ceramic plaques, the gold inscription "СИНОДНА ПАЛАТА" on white, and the
segmental gable with the golden mosaic of the church fathers, flanked by two
small corner cupolas on the roof.

Params: wall_color, wall_color2 (bands), accent (letters), roof_color."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon as SPoly
from ks import Wall, rng
from arch.utility import _ccw, _tint, walls
from parts.roofs import _ridge_segs, _merge_segs

CREAM = "#e4dab6"          # pale cream plaster band
BRICK = "#a05a42"          # reddish-brown brick band
TRIM = "#ece6d6"           # white stone surrounds, cornices
TRIM_D = "#d5cdb9"         # shaded stone
GLASS = "#333c3a"          # dark grey-green glass
ROOFC = "#9c5039"          # red roof tiles
COPPER = "#7fa693"         # verdigris domes
COPPER_D = "#5f8574"
GOLD = "#c9a22e"
MOSG = "#6f5a26"           # mosaic gold ground (muted, photo-matched)
PARC = "#cfc5ae"           # courtyard parapet plaster
DARK = "#23282e"           # mosaic robes / door recess
SKIN = "#c9c2b4"
CERAM = "#2e4f47"          # glazed ceramic frieze
CERAM2 = "#7d3b32"         # ceramic plaque red
STEP = "#b9b2a0"

PER = 0.62                 # stripe period
BRH = 0.20                 # brick band height (rest is cream)
PL = 11.0                  # porch width
PN = 2.8                   # porch projection beyond the facade
SPR = 3.30                 # arch springing above the porch floor
PITCH = 11.0               # roof pitch: the palace roof is a low hip
DOMES = ((-3.4, 1.30), (0.0, 1.55), (3.4, 1.30))   # (offset from axis, radius)
BAYS = ((.875, 2.5), (4.15, 2.7), (7.625, 2.5))    # (u, width) of the three arches
COLS = ((.5, .32), (3.75, .32), (7.25, .32), (10.5, .32))
TURS = (-5.4, 5.4)         # corner cupolas flanking the risalit
SIGN = "СИНОДНА ПАЛАТА"

# ---- block Cyrillic letters (self-contained)
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 2.6, 4, 3.6)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "С": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1)],
    "Д": [(.3, 1.2, 1.3, 7), (3.7, 1.2, 4.7, 7), (.3, 6, 4.7, 7), (0, 0, 5, 1.2)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7)],
    "Л": [[(0, 0), (.9, 0), (1.7, 7), (.8, 7)], [(4.1, 0), (5, 0), (4.1, 7), (3.2, 7)], (.4, 5.9, 4.6, 7)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
}
ADV = 6.2


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def sign_text(m, w, u, v, h, s, color, n=.06):
    """Block Cyrillic letters flat on wall w at offset n; u, v = lower-left."""
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    q = [(x + st[0] * sc, v + st[1] * sc), (x + st[2] * sc, v + st[1] * sc),
                         (x + st[2] * sc, v + st[3] * sc), (x + st[0] * sc, v + st[3] * sc)]
                else:
                    q = _quad_ccw([(x + a * sc, v + b * sc) for a, b in st])
                if len(q) == 3:
                    m.tri("plastic", [w.at(*q[0], n), w.at(*q[1], n), w.at(*q[2], n)], None, color)
                else:
                    m.quad("plastic", w.at(*q[0], n), w.at(*q[1], n), w.at(*q[2], n), w.at(*q[3], n), color)
        x += sc * (3.2 if ch == " " else ADV)
    return x - u


def sign_width(s, h):
    return sum(3.2 if c == " " else ADV for c in s) * h / 7.0


def stripes(m, w, v0, v1, r, mat="plaster"):
    """Alternating cream / brick-red horizontal bands, flat panels 2 cm out."""
    if w.L < .3:
        return
    v = v0
    while v < v1 - .02:
        hb = min(BRH, v1 - v)
        m.panel(mat, w, 0, v, w.L, hb, .02, _tint(BRICK, r.uniform(.94, 1.06)))
        v += hb
        hc = min(PER - BRH, v1 - v)
        if hc <= .02:
            break
        m.panel(mat, w, 0, v, w.L, hc, .02, _tint(CREAM, r.uniform(.96, 1.04)))
        v += hc


def band(m, w, v0, v1, n0, n1, color, u0=None, u1=None, mat="plaster"):
    u0 = 0.0 if u0 is None else u0
    u1 = w.L if u1 is None else u1
    if u1 - u0 < .05 or v1 - v0 < .02:
        return
    m.block(mat, w, u0, v0, u1 - u0, v1 - v0, n0, n1, color)


def plaques(m, w, v0, v1, n0, n1, step, color, skip=None):
    """Row of small glazed plaque blocks along a band."""
    nn = max(1, int(w.L / step))
    for k in range(nn):
        uc = (k + .5) * w.L / nn
        if skip and skip(uc):
            continue
        m.block("tiles", w, uc - .16, v0, .32, v1 - v0, n0, n1, color)


def arch_band(m, w, uc, vs, r, wid, n0, n1, color, a0=0.0, a1=math.pi, k=9, mat="plaster"):
    """Radial voussoir band of a semicircular arch: centre uc, springing vs."""
    for i in range(k):
        b0 = a0 + (a1 - a0) * i / k
        b1 = a0 + (a1 - a0) * (i + 1) / k
        c0, s0 = math.cos(b0), math.sin(b0)
        c1, s1 = math.cos(b1), math.sin(b1)
        m.quad(mat, w.at(uc + r * c0, vs + r * s0, n0), w.at(uc + (r + wid) * c0, vs + (r + wid) * s0, n0),
               w.at(uc + (r + wid) * c1, vs + (r + wid) * s1, n0), w.at(uc + r * c1, vs + r * s1, n0), color)
        m.quad(mat, w.at(uc + (r + wid) * c0, vs + (r + wid) * s0, n0), w.at(uc + (r + wid) * c0, vs + (r + wid) * s0, n1),
               w.at(uc + (r + wid) * c1, vs + (r + wid) * s1, n1), w.at(uc + (r + wid) * c1, vs + (r + wid) * s1, n0),
               _tint(color, .93))


def fan(m, w, uc, vc, r0, r1, a0, a1, n, color, k=10, mat="plaster"):
    """Annular fan sector in the wall plane (u,v), flat at offset n."""
    for i in range(k):
        b0 = a0 + (a1 - a0) * i / k
        b1 = a0 + (a1 - a0) * (i + 1) / k
        m.quad(mat, w.at(uc + r0 * math.cos(b0), vc + r0 * math.sin(b0), n),
               w.at(uc + r1 * math.cos(b0), vc + r1 * math.sin(b0), n),
               w.at(uc + r1 * math.cos(b1), vc + r1 * math.sin(b1), n),
               w.at(uc + r0 * math.cos(b1), vc + r0 * math.sin(b1), n), color)


def segfan(m, w, uc, vc, R, vbase, n, color, k=14, mat="plaster"):
    """Circular segment above the chord v=vbase: fan of triangles from the chord midpoint."""
    s = max(-1.0, min(1.0, (vbase - vc) / R))
    b0 = math.asin(s)
    M = w.at(uc, vbase, n)
    for i in range(k):
        t0 = b0 + (math.pi - 2 * b0) * i / k
        t1 = b0 + (math.pi - 2 * b0) * (i + 1) / k
        m.tri(mat, [M, w.at(uc + R * math.cos(t0), vc + R * math.sin(t0), n),
                    w.at(uc + R * math.cos(t1), vc + R * math.sin(t1), n)], None, color)


def rectwin(m, w, uc, v0, wd, hh, lod, rr=None, arch=False, ocu=False):
    """Window on a striped wall: dark glass + deep white frame, no cut."""
    u0 = uc - wd / 2
    m.panel("glass", w, u0, v0, wd, hh, .06, _tint(GLASS, .92 + (.14 * rr.random() if rr else 0)))
    if lod:
        return
    f = .17
    m.block("plaster", w, u0 - f, v0 - .10, wd + 2 * f, .12, .03, .13, TRIM)          # sill
    for a, bq, c, d in (((u0 - f, v0), (u0, v0), (u0, v0 + hh), (u0 - f, v0 + hh)),
                        ((u0 + wd, v0), (u0 + wd + f, v0), (u0 + wd + f, v0 + hh), (u0 + wd, v0 + hh)),
                        ((u0 - f, v0 + hh), (u0 + wd + f, v0 + hh), (u0 + wd + f, v0 + hh + .16), (u0 - f, v0 + hh + .16))):
        m.quad("plaster", w.at(*a, .09), w.at(*bq, .09), w.at(*c, .09), w.at(*d, .09), TRIM)
    if arch:
        r = wd / 2
        arch_band(m, w, uc, v0 + hh, r, .34, .06, .18, TRIM, k=8)
        m.panel("glass", w, uc - r * .55, v0 + hh + r * .18, r * 1.1, r * .8, .06, _tint(GLASS, .8))
        if ocu:   # green oculus in the arch head
            fan(m, w, uc, v0 + hh + r * .42, .001, r * .38, 0.0, math.pi, .08, COPPER, k=8, mat="glass")
    m.block("plaster", w, uc - .04, v0, .08, hh, .06, .10, TRIM_D)                    # mullion
    m.block("plaster", w, u0, v0 + hh * .55, wd, .06, .06, .10, TRIM_D)               # transom


def dome(m, x, y, zv, r, h, lod):
    """Ribbed verdigris dome on a low drum with a small finial."""
    sides = 14 if lod == 0 else 8
    m.revolve("roof_metal", [(r * 1.06, zv), (r * 1.06, zv + .16)], (x, y, 0), sides, TRIM, smooth=False)
    prof = []
    for k in range(7):
        t = k / 6
        rr = r * math.cos(t * math.pi / 2) * (1 - .06 * t)
        prof.append((max(.02, rr), zv + .16 + h * math.sin(t * math.pi / 2)))
    m.revolve("roof_metal", prof, (x, y, 0), sides, COPPER, smooth=False)
    m.revolve("metal", [(.001, zv + .16 + h - .02), (.07, zv + .16 + h + .1), (.10, zv + .16 + h + .22),
                        (.05, zv + .16 + h + .34), (.02, zv + .16 + h + .5)], (x, y, 0), 6, COPPER_D)


def cupola(m, x, y, zb, lod):
    """Small stone corner cupola on the roof, flanking the risalit."""
    sides = 10 if lod == 0 else 6
    m.revolve("plaster", [(.52, zb), (.52, zb + .18), (.42, zb + .26), (.42, zb + 1.05), (.50, zb + 1.12)],
              (x, y, 0), sides, TRIM, smooth=False)
    m.revolve("roof_metal", [(.46, zb + 1.10), (.40, zb + 1.30), (.26, zb + 1.62), (.08, zb + 1.86), (.02, zb + 1.95)],
              (x, y, 0), sides, COPPER_D, smooth=False)
    m.revolve("metal", [(.001, zb + 1.93), (.05, zb + 2.05), (.02, zb + 2.22)], (x, y, 0), 6, COPPER_D)


# ---------------------------------------------------------------- own hip roof
# parts.roofs.pitched_roof takes the lower envelope of the eave planes over the
# whole footprint, hole edges included; on this outline a courtyard plane then
# runs linearly across the entire material and drags the sheet metres below the
# wall top. Here the envelope uses the convex-hull eaves only - by convexity
# every hull plane is at or above the eave level everywhere inside the hull, so
# the sheet can never sink - the courtyard is cut out of the sheet and closed
# with a parapet that follows the roof underside.
def _halfplane(g, c, R, near):
    l = math.hypot(*g) or 1e-9
    u = g / l
    w = np.array([-u[1], u[0]])
    p0 = near - ((g @ near + c) / (l * l)) * g
    return SPoly([p0 + w * R, p0 - w * R, p0 - u * 2 * R - w * R, p0 - u * 2 * R + w * R])


def _minplane(geom, xs, ys):
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    return np.min(np.stack([geom["C"][k] + geom["G"][k, 0] * xs + geom["G"][k, 1] * ys
                            for k in range(len(geom["G"]))]), 0)


def hip_roof(m, ring, holes, z, lod, r, color, ov=.35):
    """Low hipped roof over the convex hull; open courtyard cut out and rimmed."""
    t = math.tan(math.radians(PITCH))
    P = shapely.make_valid(SPoly(ring, holes))
    H = P.convex_hull
    B = H.buffer(ov, join_style=2, mitre_limit=3)      # eave tip line
    Q = B
    for h in holes:
        Q = Q.difference(SPoly(h))
    if Q.is_empty:
        return z + 1.
    G, C, E = [], [], []
    rr = list(np.asarray(H.exterior.coords)[:-1])
    for i in range(len(rr)):
        p = np.asarray(rr[i], float)
        q = np.asarray(rr[(i + 1) % len(rr)], float)
        d = q - p
        L = math.hypot(*d)
        if L < .5:
            continue
        d /= L
        nrm = np.array([-d[1], d[0]])
        mid = (p + q) / 2
        if not H.contains(Point(*(mid + nrm * .3))):
            nrm = -nrm                               # inward, into the hull
        G.append(t * nrm)
        C.append(z + t * ov - float(G[-1] @ p))
        E.append((p, d, nrm, L))
    G = np.array(G)
    C = np.array(C)
    x0, y0, x1, y1 = Q.bounds
    R = math.hypot(x1 - x0, y1 - y0) * 1.5 + 60
    ZC = C[:, None] + (np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]]) @ G.T).T
    qp = Q.representative_point()
    near = np.array([qp.x, qp.y])
    seen, faces = set(), []
    for i in range(len(E)):
        key = (round(float(G[i, 0]), 6), round(float(G[i, 1]), 6), round(float(C[i]), 6))
        if key in seen:
            continue
        seen.add(key)
        if np.all(ZC < ZC[i] - 1e-9, axis=1).any():
            continue
        poly = Q
        for j in range(len(E)):
            if i == j or np.all(ZC[j] > ZC[i] + 1e-9):
                continue
            g = G[i] - G[j]
            if math.hypot(*g) < 1e-9:
                continue
            poly = poly.intersection(_halfplane(g, C[i] - C[j], R, near))
            if poly.is_empty:
                break
        for q in ([poly] if poly.geom_type == "Polygon" else getattr(poly, "geoms", [])):
            if shapely.area(q) >= .04:
                faces.append((q, i))
    geom = dict(faces=faces, G=G, C=C, E=E, ridge=z + .05)
    for poly, i in faces:
        cs = np.vstack([np.asarray(q.exterior.coords)[:, :2]
                        for q in ([poly] if poly.geom_type == "Polygon" else poly.geoms)])
        geom["ridge"] = max(geom["ridge"], float((cs @ G.T + C).min(axis=1).max()))
    zs = lambda x, y: C + G[:, 0] * x + G[:, 1] * y
    for poly, i in faces:
        m.shape("roof_tile", poly, lambda xs, ys, i=i: C[i] + G[i, 0] * xs + G[i, 1] * ys, color)
    # rim every courtyard opening: a parapet from the wall top up to the roof
    # underside, split at plane crossings so each strip sits on exactly one plane
    for h in holes or []:
        hp = SPoly(h)
        rr = list(np.asarray(hp.exterior.coords)[:-1])
        for i in range(len(rr)):
            p = np.asarray(rr[i], float)
            q = np.asarray(rr[(i + 1) % len(rr)], float)
            d = q - p
            nrm = np.array([-d[1], d[0]])
            into = hp.contains(Point(*((p + q) / 2 + nrm * .3)))   # left normal into the void?
            ts = [0.0, 1.0]
            for a in range(len(E)):
                for bb in range(a + 1, len(E)):
                    den = float((G[a] - G[bb]) @ d)
                    if abs(den) < 1e-9:
                        continue
                    tt = float((C[bb] - C[a] + (G[a] - G[bb]) @ p) / den)
                    if 1e-3 < tt < 1 - 1e-3:
                        ts.append(tt)
            ts.sort()
            for t0, t1 in zip(ts, ts[1:]):
                a0, a1 = p + d * t0, p + d * t1
                za, zb = float(zs(a0[0], a0[1]).min()), float(zs(a1[0], a1[1]).min())
                if min(za, zb) < z + .01:
                    continue
                A, Bq = (a0[0], a0[1], za), (a1[0], a1[1], zb)
                Cq, Dq = (a1[0], a1[1], z), (a0[0], a0[1], z)
                if into:
                    m.quad("plaster", A, Bq, Cq, Dq, PARC)
                else:
                    m.quad("plaster", A, Dq, Cq, Bq, PARC)
    if lod == 0:
        band_ = B.difference(P)                                  # soffit under the overhang
        for h in holes or []:
            band_ = band_.difference(SPoly(h))                   # never lid the courtyard
        if not band_.is_empty:
            m.shape("wood", band_, lambda xs, ys: _minplane(geom, xs, ys) - .13, _tint(color, .55), up=False)
        tip = list(np.asarray(B.exterior.simplify(.05).coords)[:-1])
        m.sweep("metal_dark", [(-.12, -.02), (-.12, -.27), (.12, -.27), (.12, -.02)], tip,
                z=lambda xs, ys: _minplane(geom, xs, ys), closed=True, color="#66696d")
        for p0, p1, i in _merge_segs(_ridge_segs(geom)):
            m.sweep("roof_tile", [(-.15, -.03), (0, .16), (.15, -.03)], [p0, p1],
                    z=lambda xs, ys, i=i: C[i] + G[i, 0] * xs + G[i, 1] * ys - .02, color=_tint(color, .8))
    return geom["ridge"]


def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    holes = [[tuple(p[:2]) for p in h] for h in (b.holes or [])]
    z0, zg, z1 = b.z0, b.zg, b.z1
    VG = zg - z0                       # ground level in wall-local v
    H = z1 - z0                        # eaves
    ws = walls(ring, holes, z0, z1)
    wc = P.get("wall_color") or CREAM
    rc = P.get("roof_color") or ROOFC

    # ---- the main (north) facade: walls facing ~north on the Oborishte side
    main = [i for i, (e, w) in enumerate(ws)
            if i < len(ring) and w.n[1] > .85 and (w.p[1] + w.q[1]) / 2 > 2005 and w.L > 5]
    wi = max(main, key=lambda i: ws[i][1].L) if main else None
    fw = ws[wi][1] if wi is not None else None
    if fw is not None:
        Fp = np.array([(fw.p[0] + fw.q[0]) / 2, (fw.p[1] + fw.q[1]) / 2])
        fd, fn = fw.d, fw.n
    else:
        Fp, fd, fn = np.mean(ring, 0), np.array([1., 0.]), np.array([0., 1.])

    def facade_wall(s0, s1, n0=0.0, ztop=None):
        """Wall parallel to the main facade, s measured from Fp along fd."""
        a = Fp + fd * s0 + fn * n0
        bq = Fp + fd * s1 + fn * n0
        return Wall(tuple(a), tuple(bq), z0, ztop if ztop is not None else z1)

    # ------------------------------------------------------------ lod 2: silhouette
    if lod == 2:
        m.prism("flat", ring, z0, z1, holes, color=wc, top_mat="flat", top_color=rc)
        rot = math.degrees(math.atan2(fd[1], fd[0]))
        m.box("flat", (*tuple(Fp + fn * PN / 2), z0 + (VG + 6.98) / 2), (PL, PN + .1, VG + 6.98), rot, wc)
        m.box("flat", (*tuple(Fp + fn * .15), z1 + 1.0), (9.6, .5, 2.4), rot, wc)
        for off, rr in DOMES:
            c = Fp + fd * off + fn * 1.4
            m.revolve("flat", [(rr, zg + 6.5), (rr * .6, zg + 7.9), (.02, zg + 8.6)], (c[0], c[1], 0), 8, wc, smooth=False)
        return

    # ------------------------------------------------------------ walls + stripes + windows
    for i, (e, w) in enumerate(ws):
        inner = i >= len(ring)
        m.wall("plaster", w, color=_tint(wc, .96 if not inner else .9))
        if inner:
            continue                                # court walls stay plain plaster
        stripes(m, w, VG, VG + 8.45, rng(b.id, "st", i))
        band(m, w, VG + 3.40, VG + 3.86, .02, .09, _tint(CERAM, .9))      # inter-storey ceramic band
        if w.L >= 2.2:
            plaques(m, w, VG + 3.46, VG + 3.80, .09, .13, 1.15,
                    _tint(TRIM, .9), skip=lambda uc, w=w: i == wi and abs(uc - w.L / 2) < 2.6)
        band(m, w, H - .42, H, .02, .16, TRIM)                            # cornice
        if i == wi or w.L < 2.2:
            continue
        n = int(round(w.L / 3.5))
        for k in range(n):
            uc = (k + .5) * w.L / n
            rectwin(m, w, uc, VG + 1.05, 1.45, 2.25, lod, rng(b.id, "w", i, k))
            rectwin(m, w, uc, VG + 4.75, 1.45, 2.55, lod, rng(b.id, "W", i, k))

    # ------------------------------------------------------------ central risalit: 3 tall arch windows
    if fw is not None:
        rw = facade_wall(-5.55, 5.55)
        band(m, rw, VG + 3.40, VG + 3.86, .02, .09, _tint(CERAM, .9))
        for s in (-4.0, 0.0, 4.0):
            rectwin(m, rw, 5.55 + s, VG + 4.55, 1.7, 3.0, lod, rng(b.id, "aw", s), arch=True, ocu=True)

    # ------------------------------------------------------------ porch: 3 arches on columns, domes
    pw = facade_wall(-PL / 2, PL / 2, PN, ztop=z0 + VG + 6.98)      # front line
    pb = facade_wall(-PL / 2, PL / 2, PN - 1.15, ztop=z0 + VG + 6.98)   # recessed back wall
    L = pw.L
    vs = VG + SPR + .45                    # arch springing (wall-local v)
    for lodp in (0, 1):
        if lod != lodp:
            continue
        m.wall("plaster", pb, color=_tint(wc, .90))
        for (u0, awd) in BAYS:
            m.panel("door", pb, u0 + .12, VG + .45, awd - .24, SPR + .55, .03, DARK)
            fan(m, pb, u0 + awd / 2, vs, .001, awd / 2 - .10, 0.0, math.pi, .06, DARK, k=9, mat="door")
            if lodp == 0:
                for k in range(1, 5):       # grille bars on the dark openings
                    m.block("metal_dark", pb, u0 + .12 + (awd - .24) * k / 5, VG + .6, .05, SPR + .3, .05, .09, "#4a4d50")
        m.block("stone", pw, -.12, VG, L + .24, .45, -2.85, .0, _tint(STEP, .95))       # stylobate
        if lodp == 0:
            m.block("stone", pw, 1.0, VG, L - 2.0, .30, .0, .55, _tint(STEP, 1.0))      # steps
            m.block("stone", pw, 1.3, VG, L - 2.6, .15, .55, 1.10, _tint(STEP, .97))
        for (u0, awd) in BAYS:
            uc, rr = u0 + awd / 2, awd / 2
            if lodp == 0:
                arch_band(m, pw, uc, vs, rr, .30, .04, .18, TRIM, k=9)                  # archivolt on the face
                m.block("plaster", pw, uc - .13, vs + rr + .26, .26, .42, .04, .20, TRIM)   # keystone
                m.block("plaster", pw, uc - rr - .30, vs + rr + .28, 2 * rr + .60,
                        max(.05, (vs + 2.10) - (vs + rr + .28)), .0, .14, _tint(wc, 1.0))  # spandrel
        for u0, u1 in ((0., .875), (3.375, 4.15), (6.85, 7.625), (10.125, L)):          # piers
            m.block("plaster", pw, u0, VG, u1 - u0, (vs + 2.10) - VG, .0, .14, _tint(wc, 1.0))
        for uc, rcol in COLS:
            x, y, _ = pw.at(uc, 0, .10)
            zb, zt = z0 + VG + .45, z0 + VG + 5.85
            if lodp == 0:
                m.revolve("plaster", [(rcol * 1.30, zb), (rcol * 1.30, zb + .20), (rcol * 1.05, zb + .30),
                                      (rcol * .95, zb + .55), (rcol * .92, zt - .9), (rcol * 1.02, zt - .5),
                                      (rcol * 1.22, zt - .28), (rcol * 1.22, zt)], (x, y, 0), 12, TRIM, smooth=False)
            else:
                m.revolve("plaster", [(rcol * 1.2, zb), (rcol, zb + .4), (rcol * .94, zt - .4),
                                       (rcol * 1.18, zt)], (x, y, 0), 6, TRIM, smooth=False)
        band(m, pw, vs + 2.10, vs + 2.60, .02, .26, TRIM)                      # entablature
        band(m, pw, vs + 2.60, vs + 2.83, .02, .36, _tint(TRIM, .96))          # porch cornice
        band(m, pw, vs + 2.83, vs + 3.23, .02, .18, _tint(wc, 1.0))            # parapet
        if lodp == 0:
            m.block("plaster", pw, .0, VG + 6.28, L, .30, -2.90, .02, _tint(TRIM, .94))   # porch roof slab
    for off, rr in DOMES:
        c = Fp + fd * off + fn * 1.4
        dome(m, c[0], c[1], z0 + VG + 6.50, rr, rr * 1.15, lod)

    # ------------------------------------------------------------ ceramic frieze + inscription + mosaic gable
    if fw is not None:
        for i in main:
            w = ws[i][1]
            band(m, w, VG + 8.45, VG + 9.05, .02, .08, CERAM)
            if lod == 0:
                plaques(m, w, VG + 8.52, VG + 8.98, .08, .14, 1.15, CERAM2,
                        skip=lambda uc, w=w: i == wi and abs(uc - w.L / 2) < 3.0)
        iw = fw
        band(m, iw, VG + 8.45, VG + 9.05, .02, .10, TRIM, u0=iw.L / 2 - 2.9, u1=iw.L / 2 + 2.9)
        if lod == 0:
            hgt = .42
            sign_text(m, iw, (iw.L - sign_width(SIGN, hgt)) / 2, VG + 8.52, hgt, SIGN, GOLD, n=.12)
        # segmental mosaic gable standing above the cornice
        v0 = H - .10
        GW, RISE = 9.6, 1.95
        R = (GW * GW / 4 + RISE * RISE) / (2 * RISE)
        vc = v0 + RISE - R
        uc = iw.L / 2
        if lod == 0:
            segfan(m, iw, uc, vc, R, v0, .04, TRIM, k=14)                       # stone frame
            segfan(m, iw, uc, vc, R - .26, v0, .06, MOSG, k=14)                 # muted gold field
            vb = v0 + .12
            for s, hh in ((-1.55, 1.00), (0.0, 1.20), (1.55, 1.00)):            # church fathers
                m.quad("plastic", iw.at(uc + s - .40, vb, .10), iw.at(uc + s + .40, vb, .10),
                       iw.at(uc + s + .34, vb + hh, .10), iw.at(uc + s - .34, vb + hh, .10), DARK)
                fan(m, iw, uc + s, vb + hh + .10, .10, .24, 0.0, math.pi, .08, GOLD, k=8, mat="plastic")
                m.quad("plastic", iw.at(uc + s - .13, vb + hh + .02, .12), iw.at(uc + s + .13, vb + hh + .02, .12),
                       iw.at(uc + s + .13, vb + hh + .26, .12), iw.at(uc + s - .13, vb + hh + .26, .12), SKIN)
            cx = uc + 2.3                                            # the little church
            m.quad("plastic", iw.at(cx - .40, vb, .10), iw.at(cx + .40, vb, .10),
                   iw.at(cx + .40, vb + .65, .10), iw.at(cx - .40, vb + .65, .10), "#d8cfba")
            m.quad("plastic", iw.at(cx - .28, vb + .65, .10), iw.at(cx + .28, vb + .65, .10),
                   iw.at(cx + .20, vb + .92, .10), iw.at(cx - .20, vb + .92, .10), ROOFC)
            m.quad("plastic", iw.at(cx - .035, vb + .92, .10), iw.at(cx + .035, vb + .92, .10),
                   iw.at(cx + .035, vb + 1.04, .10), iw.at(cx - .035, vb + 1.04, .10), GOLD)
        elif lod == 1:
            segfan(m, iw, uc, vc, R, v0, .05, TRIM, k=8)
            segfan(m, iw, uc, vc, R - .26, v0, .07, MOSG, k=8)

    # ------------------------------------------------------------ roof + corner cupolas
    hip_roof(m, ring, holes, z1, lod, r, rc)
    if lod < 2:
        for off in TURS:
            c = Fp + fd * off + fn * (-2.0)
            cupola(m, c[0], c[1], z1 + .55, lod)