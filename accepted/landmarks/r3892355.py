"""Стадион Раковски (Rakovski Stadium, Krasno Selo, c15_08).

The OSM building is the whole bowl: an oval ring ~213 x 152 m (long axis N-S)
with the pitch and the running track as a hole. From the photos
(cityphotos/r3892355_1..3, photos/wikimedia/094..101):
  - concrete terraced tiers all round: bare stained concrete with the old
    seat-mount pedestals standing in rows on every open stand;
  - the WEST long side carries the covered main stand: a low mono-pitch metal
    canopy on a concrete back wall, white banner panels on its fascia, patchy
    yellow seat units on the tiers below;
  - the east long side and both ends are open terraces with patchy yellow
    seat panels lying on the treads; the brown commentator tower (4 floors,
    dark window bands) stands just outside the track at the SE curve;
  - terracotta running track ring inside a chain-link fence with white banner
    fabric, grass pitch with mowing stripes, goals at both ends;
  - low concrete parapet + railing around the whole site, pedestrian gate with
    the block-letter name sign on the east flat side (edge 2), weathered
    concrete portal monument outside the south end.
Params: wall_color (tiers), accent (seat yellow), roof_color (canopy)."""
import math
import numpy as np
import shapely
from ks import Wall, ground, rng

CONC = "#b3aea2"        # weathered tier concrete
CONC_D = "#948f85"      # risers, shaded
CONC_W = "#c4bfb2"      # sun-bleached treads
AISLE = "#a19c92"
TRACK = "#7a4736"       # muted brick running track
GRASS = "#2e5f1c"
GRASS2 = "#3b7124"
LINE = "#e2e0d8"
CANOPY = "#6e5343"      # rust-brown metal roof
FASCIA = "#4a3a30"
FENCE = "#70767a"       # galvanised fence
BANNER = "#e4e1d8"
BROWN = "#7d5b40"       # commentator tower cladding
BROWN_D = "#5d432d"
YELLOW = "#c9b23c"      # old seat yellow
MOUNT = "#57544d"
DARK = "#33363a"
SIGN_BG = "#41474a"
WHITE = "#eceae2"

TOP_OPEN = 5.0          # tier top above the track floor, open sides
TOP_COV = 5.6           # ... under the canopy
TIER_N = 16
FENCE_H = 2.2

UAX = np.array([-0.247, 0.969])    # long axis of the bowl (N end = +u)
VAX = np.array([0.969, 0.247])     # E = +v: the open stand; -v (W) is covered

# ---------------------------------------------------------------- block letters
GLYPHS = {
    "С": [(0, 6, 5, 7), (0, 1, 1, 6), (0, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 3, 4, 4)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 5.6), (2, 6.9), (4, 1.4), (3, 0.1)]],
    "О": [(0, 6, 5, 7), (0, 0, 5, 1), (0, 1, 1, 6), (4, 1, 5, 6)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "В": [(0, 0, 1, 7), (1, 6, 4, 7), (1, 3, 4, 4), (1, 0, 4, 1), (4, 4, 5, 6), (4, 1, 5, 3)],
    "К": [(0, 0, 1, 7), [(1, 3.0), (1, 4.2), (5, 7), (4, 7)], [(1, 2.8), (1, 4.0), (5, 0), (4, 0)]],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
}
ADV = 6.0


def _tint(c, k):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


def aim_quad(m, mat, a, b, c, d, aim, color):
    """Quad whose normal is turned towards `aim`."""
    a = np.asarray(a, float); b = np.asarray(b, float); c = np.asarray(c, float)
    n = np.cross(b - a, c - a)
    if float(np.dot(n, np.asarray(aim, float) - a)) < 0:
        m.quad(mat, a, d, c, b, color=color)
    else:
        m.quad(mat, a, b, c, d, color=color)


def sign_text(m, w, u, v, h, s, color, n=.04):
    """Flat block Cyrillic letters on a wall plane (u,v = lower-left)."""
    sc = h / 7.0
    x = u
    for ch in s:
        g = GLYPHS.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    x0, y0, x1, y1 = x + st[0] * sc, v + st[1] * sc, x + st[2] * sc, v + st[3] * sc
                    m.tri("flat", [w.at(x0, y0, n), w.at(x1, y0, n), w.at(x1, y1, n), w.at(x0, y0, n),
                                   w.at(x1, y1, n), w.at(x0, y1, n)], color=color)
                else:
                    P = [tuple(p) for p in st]
                    ar = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1]
                             for i in range(len(P)))
                    if ar < 0:
                        P = P[::-1]
                    Q = [w.at(x + px * sc, v + py * sc, n) for px, py in P]
                    for k in range(1, len(Q) - 1):
                        m.tri("flat", [Q[0], Q[k], Q[k + 1]], color=color)
        x += (3.0 if ch == " " else ADV) * sc
    return x - u


def sign_width(s, h):
    return sum(3.0 if ch == " " else ADV for ch in s) * h / 7.0


# ---------------------------------------------------------------- the bowl
def rays(b, M):  # noqa: keep name
    """(centre, outer pts, inner pts) of M radial rays from the ring to the hole."""
    R = shapely.Polygon(b.ring)
    Hl = shapely.Polygon(b.holes[0])
    C = np.asarray(R.centroid.coords[0])
    outs, ins = [], []
    for k in range(M):
        a = 2 * math.pi * k / M
        d = np.array([math.cos(a), math.sin(a)])
        ray = shapely.LineString([C - d * 5, C + d * 400])
        po = shapely.get_parts(ray.intersection(R.boundary))
        pi = shapely.get_parts(ray.intersection(Hl.boundary))
        po = max(po, key=lambda g: g.distance(shapely.Point(C)))
        pi = max(pi, key=lambda g: g.distance(shapely.Point(C)))
        outs.append(np.asarray(po.coords[0])[:2])
        ins.append(np.asarray(pi.coords[0])[:2])
    return C, np.array(outs), np.array(ins)


def tier_z(C, outs, ins, M, tiers, FL):
    """Z levels of every tier of every ray; lower/upper per side (canopy side higher)."""
    tops = []
    for k in range(M):
        d = outs[k] - C
        d /= np.hypot(*d)
        w = min(1.0, max(0.0, (-float(d @ VAX) - .12) / .5))
        tops.append(TOP_OPEN + (TOP_COV - TOP_OPEN) * w)
    ts = [.03 + .97 * (k / tiers) for k in range(tiers + 1)]
    Z = [[FL + .25 + (tops[k] - .25) * ((t - .03) / .97) ** 1.03 for t in ts] for k in range(M)]
    return tops, ts, Z


def fence_and_field(m, b, C, FL, r, lod):
    """Chain-link fence round the track, banners, track ring, pitch, goals."""
    H = np.array([tuple(p) for p in b.holes[0]])
    hpc = list(shapely.Polygon(H).exterior.coords)[:-1]
    hp = np.array(hpc)
    C_h = np.array(hpc).mean(0)
    # ---- fence: posts + two rails, on the hole boundary, banners on the SE side
    dense = []
    for i in range(len(hp)):
        p, q = hp[i], hp[(i + 1) % len(hp)]
        L = float(np.hypot(*(q - p)))
        n = max(1, int(L / 3.4))
        for j in range(n):
            dense.append(p + (q - p) * (j / n))
    dense = np.array(dense)
    inward = np.array([C_h - p for p in dense])
    inward /= np.maximum(np.hypot(*inward.T), 1e-9)[:, None]
    fp = dense + inward * .35
    z0, z1 = FL + .05, FL + FENCE_H
    if lod == 0:
        for p in fp:
            m.tube("metal_dark", [(*p, z0), (*p, z1)], .045, 4, FENCE)
    for z in (z1 - .12, FL + 1.0):
        pts = [(*p, z) for p in fp] + [(*fp[0], z)]
        m.tube("metal_dark", pts, .03, 3, _tint(FENCE, .9))
    if lod == 0:
        for i in range(len(fp)):
            p, q = fp[i], fp[(i + 1) % len(fp)]
            mid = (p + q) / 2 - C_h
            d = mid / (np.hypot(*mid) or 1)
            if abs(float(d @ VAX)) > .25 and rng(b.id, "ban", i).random() < .5:
                a, bb = np.asarray([*p, FL + .85]), np.asarray([*q, FL + .85])
                aim_quad(m, "fabric", a, bb, (bb[0], bb[1], bb[2] + 1.0), (a[0], a[1], a[2] + 1.0),
                         (C_h[0], C_h[1], FL + 1), _tint(BANNER, .82 + .2 * rng(b.id, "bj", i).random()))
    # ---- track ring + pitch (u,v frame around the hole centre)
    av, sv = UAX, VAX
    hpts = hp
    inner = []
    outer = list(hpts)
    # inner ring: radial shrink towards the pitch rectangle (track width ~3 m past it)
    for p in hpts:
        d = p - C_h
        L = float(np.hypot(*d))
        d = d / L
        du, dv = float(d @ av), float(d @ sv)
        s = min(56.0 / max(abs(du), 1e-6), 37.5 / max(abs(dv), 1e-6), L * .98)
        inner.append(C_h + av * du * s + sv * dv * s)
    for k in range(len(hpts)):
        k2 = (k + 1) % len(hpts)
        aim_quad(m, "sport", (*outer[k], FL + .06), (*outer[k2], FL + .06),
                 (*inner[k2], FL + .06), (*inner[k], FL + .06), (C_h[0], C_h[1], FL + 40),
                 _tint(TRACK, .92 + .12 * rng(b.id, "tr", k).random()))

    m.polygon("flat", [tuple(p) for p in inner], FL + .04, color=GRASS)

    def wpt(s, t):
        return C_h + av * s + sv * t

    # grass pitch with mowing stripes
    NS = 14
    for i in range(NS):
        s0, s1 = -52.5 + 105.0 * i / NS, -52.5 + 105.0 * (i + 1) / NS
        aim_quad(m, "flat", (*wpt(s0, -34), FL + .05), (*wpt(s1, -34), FL + .05),
                 (*wpt(s1, 34), FL + .05), (*wpt(s0, 34), FL + .05), (C_h[0], C_h[1], FL + 60),
                 GRASS if i % 2 else GRASS2)

    def gz(p):
        return FL + .10

    def line(a, b2, wd=.12):
        a2, b3 = wpt(*a), wpt(*b2)
        d = b3 - a2
        L = float(np.hypot(*d))
        if L < 1e-6:
            return
        n = np.array([-d[1], d[0]]) / L * wd / 2
        p0, p1, p2, p3 = a2 - n, b3 - n, b3 + n, a2 + n
        aim_quad(m, "marking", (*p0, gz(p0)), (*p1, gz(p1)), (*p2, gz(p2)), (*p3, gz(p3)),
                 (C_h[0], C_h[1], FL + 60), LINE)

    SA, SB = 52.5, 34.0
    line((-SA, -SB), (SA, -SB)); line((-SA, SB), (SA, SB))
    line((-SA, -SB), (-SA, SB)); line((SA, -SB), (SA, SB))
    line((0, -SB), (0, SB))
    for sg in (-1, 1):
        line((sg * SA, -20.16), (sg * 36.0, -20.16)); line((sg * SA, 20.16), (sg * 36.0, 20.16))
        line((sg * 36.0, -20.16), (sg * 36.0, 20.16))
    for k in range(24):
        a0 = 2 * math.pi * k / 24; a1 = 2 * math.pi * (k + 1) / 24
        p, q = wpt(9.15 * math.cos(a0), 9.15 * math.sin(a0)), wpt(9.15 * math.cos(a1), 9.15 * math.sin(a1))
        n0 = (p - C_h) / 9.15 * .06; n1 = (q - C_h) / 9.15 * .06
        p0, p1, p2, p3 = p - n0, q - n1, q + n1, p + n0
        aim_quad(m, "marking", (*p0, gz(p0)), (*p1, gz(p1)), (*p2, gz(p2)), (*p3, gz(p3)),
                 (C_h[0], C_h[1], FL + 60), LINE)
    if lod == 0:
        for sg in (-1, 1):                                   # goals
            for t in (-3.66, 3.66):
                p = wpt(sg * SA, t)
                m.tube("marking", [(*p, gz(p) - .04), (*p, gz(p) + 2.4)], .06, 6, WHITE)
            p1, p2 = wpt(sg * SA, -3.66), wpt(sg * SA, 3.66)
            m.tube("marking", [(*p1, gz(p1) + 2.4), (*p2, gz(p2) + 2.4)], .06, 6, WHITE)


def tower(m, b, C, FL):
    """Brown commentator tower standing at grade, just outside the SE curve."""
    d = -UAX * .78 + VAX * .50
    d /= np.hypot(*d)
    R = shapely.Polygon(b.ring)
    ray = shapely.LineString([C - d * 5, C + d * 400])
    po = shapely.get_parts(ray.intersection(R.boundary))
    p = np.asarray(max(po, key=lambda g: g.distance(shapely.Point(C))).coords[0])[:2]
    p = C + (p - C) * 1.04
    yaw = math.degrees(math.atan2(d[1], d[0]))
    m.box("concrete", (p[0], p[1], FL + 4.4), (3.4, 3.0, 8.8), yaw, _tint(CONC, .92))
    m.box("concrete", (p[0], p[1], FL + 9.0), (4.6, 4.0, .4), yaw, CONC_D)
    m.box("flat", (p[0], p[1], FL + 10.8), (4.2, 3.6, 3.2), yaw, BROWN)
    m.box("flat", (p[0], p[1], FL + 12.55), (4.8, 4.2, .3), yaw, BROWN_D)
    return p


def tower_windows(m, b, C, FL, p):
    """Dark window band round the four faces of the commentator cabin."""
    d = -UAX * .78 + VAX * .50
    d /= np.hypot(*d)
    t = np.array([-d[1], d[0]])
    for n, tang, half, wdt in ((d, t, 2.12, 3.4), (-d, t, 2.12, 3.4), (t, d, 1.82, 4.0), (-t, d, 1.82, 4.0)):
        c = p + n * half
        a = c - tang * wdt / 2
        bb = c + tang * wdt / 2
        aim_quad(m, "glass_shop", (a[0], a[1], FL + 9.9), (bb[0], bb[1], FL + 9.9),
                 (bb[0], bb[1], FL + 11.5), (a[0], a[1], FL + 11.5), (p[0], p[1], FL + 10.7), "#46525a")


def perimeter(m, b, FL, r, lod):
    """Low concrete parapet + railing round the site, the east gate, the west portal."""
    z0 = b.z0
    zt = z0 + 1.15
    for i in range(len(b.ring)):
        w = Wall(b.ring[i], b.ring[(i + 1) % len(b.ring)], z0, zt)
        if w.L < .3:
            continue
        m.wall("concrete", w, color=_tint(CONC, .97))
        m.wall("plaster", Wall(w.q, w.p, z0, zt), color=_tint(CONC, .9))
        m.block("concrete", w, 0, zt - z0 - .12, w.L, .12, 0, .08, CONC_D)
        if lod == 0:
            n = max(1, int(w.L / 4.6))
            for j in range(n):
                p = w.at((j + .5) * w.L / n, 0, .05)
                m.tube("metal_dark", [(p[0], p[1], zt), (p[0], p[1], zt + 1.05)], .04, 4, FENCE)
            for z in (zt + .95, zt + .5):
                m.tube("metal_dark", [(*w.at(0, 0, .05)[:2], z), (*w.at(w.L, 0, .05)[:2], z)], .025, 3, _tint(FENCE, .9))
    # ---- east gate on edge 2 with the name sign
    e = [en for en in b.entrances if en["edge"] == 2]
    if e:
        at = e[0]["at"]
        w = Wall(b.ring[2], b.ring[3], z0, zt + 1.1)
        gz = ground(*(w.p + w.d * at)) - z0
        for s in (-1, 1):
            m.block("concrete", w, at + s * 2.6 - .3, gz, .6, 2.9, 0, .5, _tint(CONC, 1.05))
            m.block("concrete", w, at + s * 2.6 - .36, gz + 2.9, .72, .18, -.05, .55, CONC_D)
        bw = sign_width("СТАДИОН РАКОВСКИ", .62) + 1.6
        m.block("flat", w, at - bw / 2, gz + 3.05, bw, 1.15, .1, .42, SIGN_BG)
        sign_text(m, w, at - (bw - 1.6) / 2, gz + 3.32, .62, "СТАДИОН РАКОВСКИ", WHITE, n=.44)
        m.panel("flat", w, at - 2.3, gz + .1, 4.6, 1.9, .12, DARK)
    # ---- weathered concrete portal monument outside the west end
    R = shapely.Polygon(b.ring)
    C = np.asarray(R.centroid.coords[0])
    d = -UAX
    ray = shapely.LineString([C - d * 5, C + d * 400])
    po = shapely.get_parts(ray.intersection(R.boundary))
    p = np.asarray(max(po, key=lambda g: g.distance(shapely.Point(C))).coords[0])[:2]
    p = p + d * 3.0
    yaw = math.degrees(math.atan2(VAX[1], VAX[0]))
    for s in (-1, 1):
        q = p + VAX * s * 3.1
        m.box("concrete", (q[0], q[1], ground(*q) + 1.7), (.85, .7, 3.4), yaw, _tint(CONC, .93))
    m.box("concrete", (p[0], p[1], ground(*p) + 3.6), (.85, 7.0, .9), yaw, _tint(CONC, .9))


def build(b, m, lod, r, P):
    m.cover(b["id"])
    z0, z1 = b.z0, b.z1
    wall_c = P.get("wall_color") or CONC
    seat_c = P.get("accent") or YELLOW
    roof_c = P.get("roof_color") or CANOPY
    R = shapely.Polygon(b.ring)
    C_h = np.array(b.holes[0]).mean(0)
    FL = float(ground(*C_h))

    if lod == 2:
        m.prism("flat", [tuple(p) for p in b.ring], z0, z0 + 1.15,
                holes=[list(map(tuple, b.holes[0]))], top=True, color=wall_c)
        m.polygon("flat", [tuple(p) for p in b.holes[0]], FL + .06, color=TRACK)
        m.polygon("flat", [tuple(C_h + UAX * s + VAX * t) for s, t in ((-52.5, -34), (52.5, -34), (52.5, 34), (-52.5, 34))],
                  FL + .08, color=GRASS)
        d = -UAX * .78 + VAX * .50
        d /= np.hypot(*d)
        po = shapely.get_parts(shapely.LineString([C_h - d * 5, C_h + d * 400]).intersection(R.boundary))
        tp = np.asarray(max(po, key=lambda g: g.distance(shapely.Point(C_h))).coords[0])[:2]
        tp = C_h + (tp - C_h) * .9
        m.box("flat", (tp[0], tp[1], FL + 10), (5.6, 4.6, 3.0), 0, BROWN)
        return

    M, T = (160, TIER_N) if lod == 0 else (48, 6)
    C, outs, ins = rays(b, M)
    tops, ts, Z = tier_z(C, outs, ins, M, T, FL)
    # tiers
    for k in range(M):
        k2 = (k + 1) % M
        aisle = k % 13 == 0
        jit = .9 + .18 * rng(b.id, "stain", k).random()
        for i in range(T):
            p0 = ins[k] + (outs[k] - ins[k]) * ts[i]
            p1 = ins[k2] + (outs[k2] - ins[k2]) * ts[i]
            p2 = ins[k2] + (outs[k2] - ins[k2]) * ts[i + 1]
            p3 = ins[k] + (outs[k] - ins[k]) * ts[i + 1]
            z0i, z1i = Z[k][i], Z[k][i + 1]
            col = AISLE if aisle else _tint(wall_c if k % 7 else CONC_W, jit)
            aim_quad(m, "flat", (*p0, z0i), (*p1, z0i), (*p1, z1i), (*p0, z1i),
                     (C[0], C[1], z0i + 4), _tint(CONC_D, jit))
            aim_quad(m, "flat", (*p0, z1i), (*p1, z1i), (*p2, z1i), (*p3, z1i),
                     (p0[0], p0[1], z1i + 8), col)
        a, bb = (*outs[k], tops[k]), (*outs[k2], tops[k2])
        aim_quad(m, "flat", a, bb, (bb[0], bb[1], bb[2] + .5), (a[0], a[1], a[2] + .5),
                 (outs[k][0] + (outs[k] - C)[0], outs[k][1] + (outs[k] - C)[1], a[2]), wall_c)
    # canopy over the covered (W) side: middle ~55 m of the long flat side
    def along(k):
        return float((outs[k] - C) @ UAX)

    cov = [k for k in range(M)
           if float((outs[k] - C) @ VAX) < -.45 * np.hypot(*(outs[k] - C)) and abs(along(k)) < 27.0]
    if cov:
        lo, hi = min(cov), max(cov)
        for k in range(lo, hi):
            k2 = (k + 1) % M
            za, zb = FL + tops[k], FL + tops[k2]
            a, bb = outs[k], outs[k2]
            f0 = ins[k] + (outs[k] - ins[k]) * .45
            f1 = ins[k2] + (outs[k2] - ins[k2]) * .45
            aim_quad(m, "flat", (*f0, za + 2.6), (*f1, zb + 2.6),
                     (*bb, zb + 3.4), (*a, za + 3.4), (C[0], C[1], za + 9), roof_c)
            # dark underside so the roof reads as a solid band from the field too
            aim_quad(m, "flat", (*f0, za + 2.6), (*f1, zb + 2.6),
                     (*bb, zb + 3.4), (*a, za + 3.4), (C[0], C[1], za - 8), _tint(FASCIA, .95))
            # fascia with patchy white banner panels
            aim_quad(m, "flat", (*f0, za + 2.3), (*f1, zb + 2.3),
                     (*f1, zb + 2.6), (*f0, za + 2.6),
                     (C[0] + (f0 - C)[0], C[1] + (f0 - C)[1], za + 2.4),
                     _tint(BANNER, .8 + .2 * rng(b.id, "fbn", k).random()) if rng(b.id, "fbn2", k).random() < .6 else FASCIA)
        if lod == 0:
            for k in range(lo, hi + 1, 3):                       # slim steel posts
                k2 = (k + 1) % M
                za = FL + tops[k]
                for f, zz in ((.45, za + 2.35), (.97, za + 3.35)):
                    p = ins[k] + (outs[k] - ins[k]) * f
                    m.tube("metal_dark", [(*p, FL + 2.7), (*p, zz)], .07, 5, _tint(FASCIA, 1.2))
    # seats / mounts on the covered stand, yellow panels + pedestals elsewhere
    if lod == 0:
        for k in range(M):
            d = outs[k] - C
            dn = np.hypot(*d)
            d /= dn
            if float(d @ VAX) > -.5 or abs(float((outs[k] - C) @ UAX)) > 32.0 or k % 13 == 0:
                continue
            k2 = (k + 1) % M
            for i in range(1, T):
                z = Z[k][i]
                p0 = ins[k] + (outs[k] - ins[k]) * ts[i]
                p1 = ins[k2] + (outs[k2] - ins[k2]) * ts[i]
                ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
                L = float(np.hypot(*(p1 - p0)))
                ns = max(1, int(L / .72))
                if rng(b.id, "blk", k, i).random() > .40:      # bare patch, no seats
                    continue
                s0 = int(rng(b.id, "b0", k, i).random() * ns * .4)
                s1 = min(ns, s0 + 2 + int(rng(b.id, "b1", k, i).random() * (ns - s0 + 1)))
                for s in range(s0, s1):
                    if rng(b.id, "seat", k, i, s).random() < .08:
                        continue
                    p = p0 + (p1 - p0) * ((s + .5) / ns)
                    m.box("flat", (p[0], p[1], z + .17), (.46, .4, .34), ang,
                          _tint(seat_c, .75 + .35 * rng(b.id, "jt", k, i, s).random()), bottom=False)
        # yellow seat panels lying on the treads of the open (east) stand
        for k in range(M):
            k2 = (k + 1) % M
            d = outs[k] - C
            dn = np.hypot(*d)
            if float(d @ VAX) / dn < .35 or abs(float(d @ UAX)) > 55.0 or k % 13 == 0:
                continue
            for i in range(2, T):
                if rng(b.id, "epatch", k, i).random() > .40:
                    continue
                pa = ins[k] + (outs[k] - ins[k]) * (ts[i] + .006)
                pb = ins[k] + (outs[k] - ins[k]) * (ts[i + 1] - .004)
                qa = ins[k2] + (outs[k2] - ins[k2]) * (ts[i] + .006)
                qb = ins[k2] + (outs[k2] - ins[k2]) * (ts[i + 1] - .004)
                z = Z[k][i + 1] + .03
                aim_quad(m, "flat", (*pa, z), (*qa, z), (*qb, z), (*pb, z), (pa[0], pa[1], z + 6),
                         _tint(seat_c, .72 + .3 * rng(b.id, "ej", k, i).random()))
        # old seat-mount pedestals standing in rows on the uncovered stands
        for k in range(M):
            if k % 13 == 0:
                continue
            d = outs[k] - C
            dn = np.hypot(*d)
            if float(d @ VAX) / dn < -.45:
                continue
            ang = math.degrees(math.atan2(d[1], d[0]))
            for i in range(1, T):
                if rng(b.id, "ped", k, i).random() < .12:
                    continue
                p = ins[k] + (outs[k] - ins[k]) * (ts[i] + .006)
                m.box("flat", (p[0], p[1], Z[k][i] + .19), (.17, .16, .38), ang, MOUNT, bottom=False)
    fence_and_field(m, b, C, FL, r, lod)
    p = tower(m, b, C, FL)
    if lod == 0:
        tower_windows(m, b, C, FL, p)
    perimeter(m, b, FL, r, lod)