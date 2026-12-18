"""Terminal 1, Sofia Airport (ЛЕТИЩЕ СОФИЯ, ТЕРМИНАЛ 1).

The terminal is a long low bar (280 x 90 m, eaves 7.5 m) in beige cladding with a
curved glass curtain wall on the landside (SW/S) facade: glass rises from 8 m at
the ends to ~11.7 m over the middle. Recessed entrance in the middle under a
white curved canopy fascia with round discs and round columns, lettering
"ЗАМИНАВАНЕ" / "SA" / "DEPARTURES". A parapet screen on the roofline carries the
blue name letters "ЛЕТИЩЕ СОФИЯ" ... "SOFIA AIRPORT". The east end is the old
white terminal wing (plaster, strip windows, stone plinth) with a dark louver
band at the junction. The ATC tower rises behind the middle: ribbed white shaft,
flared cap, glazed cab, mast and radomes on the roof. North (airside) facade is
a flat-top glass curtain wall.

Params: wall_color (beige cladding), wall_color2 (white wing), accent (letters).
"""
import math
import numpy as np
from ks import Wall
from arch.utility import _ccw
from parts.windows import facade

BEIGE_DEF = "#cfc7b2"       # limestone-look cladding of the main bar
WHITE_DEF = "#ddd9cf"       # old terminal wing, sun-faded white
BLUE_DEF = "#2f66a8"        # name letters
BEIGE = BEIGE_DEF
WHITE = WHITE_DEF
BLUE = BLUE_DEF
STONE = "#a9a294"
GLASSC = "#8fa6b2"         # curtain wall tint
BACK = "#242a2e"           # dark interior behind the glass
MULL = "#4a4f52"
SCREEN = "#c9cccd"         # parapet screen carrying the name letters
DARKT = "#2a3138"          # entrance fascia letters
CANOPY = "#e8e6e0"         # white canopy fascia
CANOPY_U = "#b9bcbe"       # canopy underside
TOWER = "#d6d3ca"          # tower concrete
TOWER_D = "#b8b5ac"

# landside glass curtain wall line (world XY), W end -> east wing
GP = [(9203, 1377), (9247, 1348.6), (9280, 1344.2), (9303, 1331.4), (9316.4, 1316.4),
      (9313.8, 1304.0), (9338.0, 1296.6), (9424, 1293)]
ENT_A, ENT_B = (9354.0, 1295.9), (9398.0, 1294.1)   # entrance canopy line, on the bridge glass
TOWER_C = (9382.0, 1322.0)

# stroke capitals: char -> (width, segments [(x0,y0,x1,y1)]), unit cap height 1
GLYPH = {
    "А": (.66, [(.02, 0, .33, 1), (.33, 1, .64, 0), (.14, .40, .52, .40)]),
    "В": (.60, [(.02, 0, .02, 1), (.02, 1, .50, 1), (.50, 1, .50, .55), (.02, .55, .50, .55),
                (.50, .55, .50, 0), (.02, 0, .50, 0)]),
    "Е": (.58, [(.02, 0, .02, 1), (.02, 1, .54, 1), (.02, .52, .46, .52), (.02, 0, .54, 0)]),
    "З": (.60, [(.06, 1, .54, 1), (.54, 1, .54, .54), (.10, .54, .54, .54), (.54, .54, .54, 0), (.06, 0, .54, 0)]),
    "И": (.64, [(.02, 0, .02, 1), (.02, 1, .62, 0), (.62, 0, .62, 1)]),
    "Л": (.66, [(.06, 0, .22, 1), (.22, 1, .64, 1), (.64, 0, .64, 1)]),
    "М": (.72, [(.02, 0, .02, 1), (.02, 1, .36, .30), (.36, .30, .70, 1), (.70, 1, .70, 0)]),
    "Н": (.64, [(.02, 0, .02, 1), (.62, 0, .62, 1), (.02, .50, .62, .50)]),
    "О": (.64, [(.06, .02, .58, .02), (.58, .02, .58, .98), (.58, .98, .06, .98), (.06, .98, .06, .02)]),
    "Р": (.60, [(.02, 0, .02, 1), (.02, 1, .54, 1), (.54, 1, .54, .50), (.02, .50, .54, .50)]),
    "С": (.62, [(.58, 1, .06, 1), (.06, 1, .06, 0), (.06, 0, .58, 0)]),
    "Т": (.66, [(.02, 1, .64, 1), (.33, 0, .33, 1)]),
    "У": (.64, [(.02, 1, .32, .34), (.62, 1, .32, .34), (.32, .34, .32, -.14)]),
    "Ф": (.72, [(.36, -.12, .36, 1.12), (.08, .18, .08, .84), (.08, .84, .64, .84),
                (.64, .84, .64, .18), (.08, .18, .64, .18)]),
    "Ц": (.68, [(.02, 0, .02, 1), (.50, 0, .50, 1), (.02, 0, .50, 0), (.50, .08, .66, -.16)]),
    "Щ": (.76, [(.02, 0, .02, 1), (.02, 0, .62, 0), (.62, 0, .62, 1), (.32, 0, .32, 1), (.62, .06, .76, -.16)]),
    "Я": (.64, [(.62, 0, .62, 1), (.12, 1, .62, 1), (.12, 1, .12, .48), (.12, .48, .62, .48), (.34, .48, .10, 0)]),
    "A": (.66, [(.02, 0, .33, 1), (.33, 1, .64, 0), (.14, .40, .52, .40)]),
    "D": (.64, [(.02, 0, .02, 1), (.02, 1, .38, 1), (.38, 1, .60, .72), (.60, .72, .60, .28),
                (.60, .28, .38, 0), (.02, 0, .38, 0)]),
    "E": (.58, [(.02, 0, .02, 1), (.02, 1, .54, 1), (.02, .52, .46, .52), (.02, 0, .54, 0)]),
    "F": (.56, [(.02, 0, .02, 1), (.02, 1, .52, 1), (.02, .52, .44, .52)]),
    "I": (.10, [(.04, 0, .04, 1)]),
    "S": (.60, [(.06, 1, .54, 1), (.54, 1, .54, .54), (.06, .54, .54, .54), (.06, .54, .06, 0), (.06, 0, .54, 0)]),
    "P": (.60, [(.02, 0, .02, 1), (.02, 1, .54, 1), (.54, 1, .54, .50), (.02, .50, .54, .50)]),
    "R": (.62, [(.02, 0, .02, 1), (.02, 1, .54, 1), (.54, 1, .54, .50), (.02, .50, .54, .50), (.30, .50, .62, 0)]),
    "U": (.64, [(.02, 1, .02, 0), (.02, 0, .62, 0), (.62, 0, .62, 1)]),
}


def _seg(m, at, x0, y0, x1, y1, t, n0, n1, color):
    """One letter stroke as a thin box: at(u, v, n) -> 3D point."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    px, py = -dy / L * t / 2, dx / L * t / 2
    A, B, C, D = (x0 + px, y0 + py), (x1 + px, y1 + py), (x1 - px, y1 - py), (x0 - px, y0 - py)
    P = [at(*a, n1) for a in (A, B, C, D)] + [at(*a, n0) for a in (A, B, C, D)]
    c = np.mean(np.asarray(P), axis=0)
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        q = [P[i] for i in f]
        n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
        if np.dot(n, np.subtract(np.mean(q, axis=0), c)) < 0:
            q = q[::-1]
        m.quad("plastic", q[0], q[1], q[2], q[3], color)


def _text(m, at, u, v, h, s, color, n0=.10, n1=.20):
    """Stroke-capital text, baseline v, centred on u."""
    t = .17 * h
    x = -len(s) * .80 * h / 2
    for ch in s:
        if ch != " ":
            w, segs = GLYPH.get(ch.upper(), GLYPH["О"])
            for x0, y0, x1, y1 in segs:
                _seg(m, at, u + x + x0 * h, v + y0 * h, u + x + x1 * h, v + y1 * h, t, n0, n1, color)
            x += (w + .14) * h
        else:
            x += .40 * h


def _pl(pts, step=3.0):
    """Resample a polyline every ~step metres."""
    p = np.asarray(pts, float)
    out = [p[0]]
    for a, b in zip(p[:-1], p[1:]):
        d = b - a
        L = float(np.hypot(*d))
        k = max(1, int(round(L / step)))
        for i in range(1, k + 1):
            out.append(a + d * i / k)
    return np.asarray(out)


def _south(a, b):
    """Outward (south) horizontal normal of line a->b."""
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array([d[1], -d[0]])
    return n if n[1] < 0 else -n


def _line_at(a, b, z0):
    """at(u, v, n): u along a->b, v above z0, n outward (south)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    n = _south(a, b)
    return lambda u, v, nn=0.0: [float(a[0] + d[0] * u + n[0] * nn), float(a[1] + d[1] * u + n[1] * nn), z0 + v]


def build(b, m, lod, r, P):
    BEIGE = P.get("wall_color", BEIGE_DEF)
    WHITE = P.get("wall_color2", WHITE_DEF)
    BLUE = P.get("accent", BLUE_DEF)
    z0, zg, z1 = b.z0, b.zg, b.z1
    ring = _ccw(b.ring)

    # ------------------------------------------------------------- lod 2
    if lod >= 2:
        m.prism("flat", ring, z0, z1, color=BEIGE)
        gp = np.asarray(GP)
        for a, bb in zip(gp[:-1], gp[1:]):
            m.quad("flat", (*a, z1 - 4), (*bb, z1 - 4), (*bb, z1 + 3), (*a, z1 + 3), color=GLASSC)
        tx, ty = TOWER_C
        m.prism("flat", [(tx - 6, ty - 6), (tx + 6, ty - 6), (tx + 6, ty + 6), (tx - 6, ty + 6)], z1, z1 + 26, color=TOWER)
        return

    gp = _pl(GP)
    gcum = np.r_[0, np.cumsum(np.hypot(*np.diff(gp, axis=0).T))]
    GTOT = float(gcum[-1])

    def gtop(u):
        t = min(1.0, max(0.0, u / GTOT))
        peak = .52
        s = math.sin(math.pi * t / peak) if t < peak else math.sin(math.pi * (1 - (t - peak) / (1 - peak)))
        return zg + 8.0 + 3.7 * max(0.0, s) ** 1.1

    # ------------------------------------------------------------- base bar
    m.prism("concrete_panel", ring, z0, z1, color=BEIGE)
    m.polygon("flat", ring, z1 + .03, color="#8f9491")     # cool grey membrane over the prism cap
    # parapet lip around the roof edge: crisp light line against the membrane (flush, no teeth)
    rk2 = np.asarray(ring)
    for i in range(len(rk2)):
        p, q = rk2[i], rk2[(i + 1) % len(rk2)]
        L = float(np.hypot(*(q - p)))
        if L < 1.2:
            continue
        m.block("concrete", Wall(p, q, z1, z1 + .5), 0, 0, L, .5, -.35, .02, "#c7c5bd")

    # entrance span projected on the GP cumulative line
    dseg = gp[7] - gp[6]
    Lseg = float(np.linalg.norm(dseg))
    ent_u0 = gcum[6] + float(np.dot(np.array(ENT_A) - gp[6], dseg) / Lseg)
    ent_u1 = gcum[6] + float(np.dot(np.array(ENT_B) - gp[6], dseg) / Lseg)

    # ============================================================ landside curtain wall
    for i in range(len(gp) - 1):
        a, bb = gp[i], gp[i + 1]
        u0, u1 = gcum[i], gcum[i + 1]
        n = _south(a, bb)
        seg = u1 - u0
        k = max(1, int(round(seg / 3.0)))
        for j in range(k):
            t0, t1 = j / k, (j + 1) / k
            p0, p1 = a + (bb - a) * t0, a + (bb - a) * t1
            z0t, z1t = gtop(u0 + seg * t0), gtop(u0 + seg * t1)
            in_ent = ent_u0 - .5 < u0 + seg * (t0 + t1) / 2 < ent_u1 + .5
            vlow = zg + 5.0 if in_ent else z0
            m.quad("flat", (*p0, vlow), (*p1, vlow), (*p1, z1t), (*p0, z0t), color=BACK)
            m.quad("glass_curtain", (*(p0 + n * .45), vlow), (*(p1 + n * .45), vlow),
                   (*(p1 + n * .45), z1t), (*(p0 + n * .45), z0t), color=GLASSC)
            # white fascia trim following the curved glass top edge (photo 1/3 roofline)
            m.quad("plaster", (*(p0 + n * .48), z1t), (*(p1 + n * .48), z1t),
                   (*(p1 + n * .48), z1t + .55), (*(p0 + n * .48), z1t + .55), color="#e3e1da")
            if lod == 0:
                m.tube("metal_dark", [(*(p0 + n * .50), vlow), (*(p0 + n * .50), z0t)], .07, 4, MULL)
                for tv in (zg + 3.6, zg + 7.2):
                    if tv < min(z0t, z1t) - .3:
                        m.tube("metal_dark", [(*(p0 + n * .50), tv), (*(p1 + n * .50), tv)], .05, 4, MULL)

    # ============================================================ entrance
    ca, cb = np.array(ENT_A), np.array(ENT_B)
    cL = float(np.linalg.norm(cb - ca))
    at = _line_at(ca, cb, zg)
    # recessed entrance glazing 1.6 m inside
    m.quad("glass", at(0, 0, -1.6), at(cL, 0, -1.6), at(cL, 5.0, -1.6), at(0, 5.0, -1.6), color="#3d474d")
    if lod == 0:
        for u in np.arange(0, cL + .1, 1.5):
            m.tube("metal_dark", [at(u, 0, -1.5), at(u, 5.0, -1.5)], .05, 4, MULL)
        m.tube("metal_dark", [at(0, 2.6, -1.5), at(cL, 2.6, -1.5)], .05, 4, MULL)
        # plaza and two shallow steps
        m.polygon("paving", [at(0, 0, 0)[:2], at(cL, 0, 0)[:2], at(cL, 0, 4.2)[:2], at(0, 0, 4.2)[:2]], zg + .02, color="#b6b1a4")
        for o1, h in ((3.6, .10), (4.2, .05)):
            m.quad("concrete", at(0, -h, o1), at(cL, -h, o1), at(cL, 0, o1), at(0, 0, o1), color="#b3aea2")
    # canopy: white fascia band with arched top, 4.2 m proud
    if lod == 0:
        k = 16
        ft = lambda t: 4.3 + .9 * math.sin(math.pi * t) ** .8
        for j in range(k):
            t0, t1 = j / k, (j + 1) / k
            u0, u1 = cL * t0, cL * t1
            m.quad("plaster", at(u0, 3.2, 4.2), at(u1, 3.2, 4.2), at(u1, ft(t1), 4.2), at(u0, ft(t0), 4.2), color=CANOPY)
            m.quad("plaster", at(u0, 3.2, 4.2), at(u0, ft(t0), 4.2), at(u0, ft(t0), 3.5), at(u0, 3.2, 3.5), color=CANOPY)
            m.quad("plaster", at(u0, 3.2, 0), at(u1, 3.2, 0), at(u1, 3.2, 4.2), at(u0, 3.2, 4.2), color=CANOPY_U)
        for j in range(7):
            u = cL * (j + .5) / 7
            m.tube("metal", [at(u, 0, 4.0), at(u, 3.2, 4.0)], .22, 8, "#cfd2d3")
            cu, cv, rr = u, ft((j + .5) / 7) - .05, .62
            pts = [at(cu, cv, 4.28)] + [at(cu + rr * math.cos(t), cv + rr * math.sin(t), 4.28)
                                        for t in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
            m.tri("flat", [[pts[0], pts[kk + 1], pts[(kk + 1) % 12 + 1]] for kk in range(12)], color="#6f767a")
        _text(m, at, cL * .24, 3.35, 1.0, "ЗАМИНАВАНЕ", DARKT, 4.25, 4.33)
        _text(m, at, cL * .50, 3.35, 1.15, "SA", DARKT, 4.25, 4.35)
        _text(m, at, cL * .78, 3.35, 1.0, "DEPARTURES", DARKT, 4.25, 4.33)

    # ============================================================ roofline name letters
    if lod == 0:
        def gframe(u, v, nn=0.0):
            """point on the landside glass line: u along it, v absolute height, nn outward"""
            i = min(int(np.searchsorted(gcum, u)), len(gp) - 2)
            a, bb = gp[i], gp[i + 1]
            d = (bb - a) / np.linalg.norm(bb - a)
            p = a + d * (u - gcum[i]) + _south(a, bb) * nn
            return [float(p[0]), float(p[1]), float(v)]

        TOP = zg + 13.8                                  # straight parapet band carrying the name
        u0, u1 = GTOT * .14, GTOT * .90
        nseg = 26
        for j in range(nseg):
            ta, tb = u0 + (u1 - u0) * j / nseg, u0 + (u1 - u0) * (j + 1) / nseg
            ia = min(int(np.searchsorted(gcum, ta)), len(gp) - 2)
            ib = min(int(np.searchsorted(gcum, tb)), len(gp) - 2)
            a, bb = gp[ia], gp[ib]
            qa, qb = gframe(ta, 0, .5), gframe(tb, 0, .5)
            za, zb = max(gtop(ta) - .3, z1 - .2), max(gtop(tb) - .3, z1 - .2)
            m.quad("concrete", (qa[0], qa[1], za), (qb[0], qb[1], zb), (qb[0], qb[1], TOP), (qa[0], qa[1], TOP), color=SCREEN)
        for t0, t1, s, hh in ((.15, .42, "ЛЕТИЩЕ СОФИЯ", 1.9), (.45, .55, "SA", 2.1), (.58, .89, "SOFIA AIRPORT", 1.9)):
            at3 = lambda u, v, nn=0.0: gframe(u, TOP - 2.2 + v, nn)
            _text(m, at3, GTOT * (t0 + t1) / 2, 0, hh + .12, s, BLUE, .55, .67)

    # ============================================================ north (airside) glass ribbon
    # hugging the ring's own north edges, stood 0.8 m proud so it always covers the wall
    rk = np.asarray(ring)
    sel = []
    for i in range(len(rk)):
        p, q = rk[i], rk[(i + 1) % len(rk)]
        d = q - p
        L = float(np.hypot(*d))
        if L < 1.5:
            continue
        nn = np.array([d[1], -d[0]]) / L
        if nn[1] > .25:
            sel.append((p, q, nn))
    for p, q, nn in sel:
        P0, P1 = p + nn * .8, q + nn * .8
        m.quad("glass_curtain", (*P0, z0), (*P1, z0), (*P1, z1), (*P0, z1), color=GLASSC)
        if lod == 0:
            for tv in (zg + 3.4, zg + 6.6):
                m.tube("metal_dark", [(*(p + nn * .74), tv), (*(q + nn * .74), tv)], .05, 4, MULL)
    if lod == 0:
        for p, q, nn in sel:
            for pt in (p, q):
                m.tube("metal_dark", [(*(pt + nn * .72), z0), (*(pt + nn * .72), z1)], .07, 4, MULL)
            # grey coping fascia above the glass, with a flat cap: reads as one clean band
            m.quad("concrete", (*(p + nn * .8), z1), (*(q + nn * .8), z1),
                   (*(q + nn * .8), z1 + 1.0), (*(p + nn * .8), z1 + 1.0), color=SCREEN)
            m.quad("concrete", (*(p + nn * .05), z1 + 1.0), (*(q + nn * .05), z1 + 1.0),
                   (*(q + nn * .8), z1 + 1.0), (*(p + nn * .8), z1 + 1.0), color="#d3d4d2")

    # ============================================================ east wing (old terminal)
    ea, eb = np.array([9425.8, 1287.0]), np.array([9470.7, 1288.0])
    w = Wall(ea, eb, z0, z1 + .7)
    facade(m, w, lod, r, "plaster", WHITE, 2, max(2, round(w.L / 3.4)), 3.3, 1.3, ww=2.1, wh=2.6, sillh=.35, style="white")
    m.panel("stone", w, 0, zg - z0, w.L, 1.1, .05, STONE)
    m.block("plaster", w, 0, z1 - z0, w.L, .7, .02, .22, WHITE)
    ee = Wall(np.array([9471.9, 1288.0]), np.array([9473.8, 1346.9]), z0, z1 + .7)
    facade(m, ee, lod, r, "plaster", WHITE, 2, 10, 3.3, 1.3, ww=2.1, wh=2.6, sillh=.35, style="white")
    m.panel("stone", ee, 0, zg - z0, ee.L, 1.1, .05, STONE)
    m.block("plaster", ee, 0, z1 - z0, ee.L, .7, .02, .22, WHITE)
    # dark louver band at the glass|wing junction
    lb = Wall(np.array([9408.0, 1293.5]), ea, z0, z1)
    m.wall("metal_dark", lb, color="#4a5054")
    if lod == 0:
        for v in np.arange(zg + .6, z1 - zg, .5):
            m.panel("metal", lb, 0, v, lb.L, .24, .07, "#3d4347")

    # ============================================================ west landside walkway canopy
    if lod == 0:
        ja, jb = np.array([9206.0, 1372.0]), np.array([9306.0, 1332.0])
        dd = jb - ja
        Ln = float(np.linalg.norm(dd))
        dd = dd / Ln
        nn = np.array([dd[1], -dd[0]])
        if nn[1] > 0:
            nn = -nn
        cA, cB = ja - nn * 1.5, jb - nn * 1.5
        cC, cD = jb + nn * 2.4, ja + nn * 2.4
        m.polygon("metal", [cA, cB, cC, cD], z0 + 3.5, color="#c9ccce")
        m.polygon("metal", [cD, cC, cB, cA], z0 + 3.42, color="#b4b7b9", up=False)
        m.tube("metal_dark", [(*cD, z0 + 3.46), (*cC, z0 + 3.46)], .09, 4, MULL)
        for j in range(7):
            p = ja + dd * Ln * (j + .5) / 7 + nn * 1.9
            m.tube("metal", [(*p, z0), (*p, z0 + 3.42)], .12, 6, "#cfd2d3")

    # ============================================================ roof plant
    if lod == 0:
        for cx, cy, sx, sy, h in ((9262, 1372, 7, 4, 1.6), (9276, 1366, 4, 3, 1.2), (9352, 1352, 9, 5, 2.0),
                                  (9366, 1349, 4, 3, 1.3), (9440, 1330, 6, 4, 1.7), (9452, 1300, 4, 3, 1.2),
                                  (9230, 1358, 5, 3, 1.4), (9292, 1344, 4, 3, 1.1), (9418, 1344, 5, 3, 1.5),
                                  (9338, 1362, 3, 2.5, 1.0), (9300, 1310, 3, 2.5, .9)):
            m.block("metal", Wall(np.array([cx - sx / 2, cy - sy / 2]), np.array([cx + sx / 2, cy - sy / 2]),
                                  z1, z1 + h), 0, 0, sx, h, -sy, 0, "#b9bcb8")
        m.block("metal_dark", Wall(np.array([9398.0, 1352.0]), np.array([9410.0, 1352.0]), z1, z1 + 2.4),
                0, 0, 12, 2.4, -6, 0, "#4a4f52")
        m.block("metal_dark", Wall(np.array([9326.0, 1364.0]), np.array([9334.0, 1364.0]), z1, z1 + 2.0),
                0, 0, 8, 2.0, -5, 0, "#565b5e")

    # ============================================================ control tower
    tx, ty = TOWER_C
    rot = math.radians(-4)
    cr, sr = math.cos(rot), math.sin(rot)

    def box_at(hb, ht, zA, zB, color, mat="concrete_panel"):
        """Tapered square prism: hb = half width at bottom, ht at top."""
        cs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for i in range(4):
            (x0, y0), (x1, y1) = cs[i], cs[(i + 1) % 4]
            q = [(tx + (x0 * hb * cr - y0 * hb * sr), ty + (x0 * hb * sr + y0 * hb * cr), zA),
                 (tx + (x1 * hb * cr - y1 * hb * sr), ty + (x1 * hb * sr + y1 * hb * cr), zA),
                 (tx + (x1 * ht * cr - y1 * ht * sr), ty + (x1 * ht * sr + y1 * ht * cr), zB),
                 (tx + (x0 * ht * cr - y0 * ht * sr), ty + (x0 * ht * sr + y0 * ht * cr), zB)]
            n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[3], q[0]))
            if n[2] < 0:
                q = q[::-1]
            m.quad(mat, q[0], q[1], q[2], q[3], color=color)

    ZS = z1
    box_at(4.5, 4.5, ZS, ZS + 12.5, TOWER)
    box_at(4.5, 7.8, ZS + 12.5, ZS + 16.5, TOWER)               # flared cap
    box_at(8.4, 8.4, ZS + 16.5, ZS + 17.5, TOWER_D)            # cab floor band, overhanging
    box_at(7.9, 7.9, ZS + 22.3, ZS + 23.2, TOWER_D)            # cab head band
    box_at(8.6, 8.6, ZS + 23.2, ZS + 24.0, TOWER_D)            # cab roof slab
    if lod == 0:
        # glazed cab band with corner posts
        cs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for i in range(4):
            (x0, y0), (x1, y1) = cs[i], cs[(i + 1) % 4]
            p0 = (tx + (x0 * 7.9 * cr - y0 * 7.9 * sr), ty + (x0 * 7.9 * sr + y0 * 7.9 * cr))
            p1 = (tx + (x1 * 7.9 * cr - y1 * 7.9 * sr), ty + (x1 * 7.9 * sr + y1 * 7.9 * cr))
            m.quad("glass_curtain", (*p0, ZS + 17.5), (*p1, ZS + 17.5), (*p1, ZS + 22.3), (*p0, ZS + 22.3), color="#5d7482")
            m.tube("concrete_panel", [(*p0, ZS + 17.5), (*p0, ZS + 22.3)], .3, 4, TOWER)
        # shaft ribs
        for face in range(4):
            a0 = rot + math.pi / 2 * face
            dx, dy = math.cos(a0), math.sin(a0)
            px, py = -dy, dx
            for k in range(-4, 5):
                x0, y0 = tx + dx * 4.55 + px * k * 1.05, ty + dy * 4.55 + py * k * 1.05
                m.quad("flat", (x0 - px * .05, y0 - py * .05, ZS), (x0 + px * .05, y0 + py * .05, ZS),
                       (x0 + px * .05, y0 + py * .05, ZS + 12.5), (x0 - px * .05, y0 - py * .05, ZS + 12.5), color=TOWER_D)
        # railing on the slab
        for i in range(16):
            a0 = 2 * math.pi * i / 16
            a1 = 2 * math.pi * (i + 1) / 16
            p0 = (tx + 8.4 * math.cos(a0), ty + 8.4 * math.sin(a0))
            p1 = (tx + 8.4 * math.cos(a1), ty + 8.4 * math.sin(a1))
            m.tube("metal_dark", [(*p0, ZS + 24.0), (*p0, ZS + 25.0)], .04, 4, MULL)
            m.tube("metal_dark", [(*p0, ZS + 25.0), (*p1, ZS + 25.0)], .04, 4, MULL)
        # mast + antennas
        m.tube("metal", [(tx, ty, ZS + 24.0), (tx, ty, ZS + 31)], .16, 6, "#c8cbcc")
        m.tube("metal_dark", [(tx - 2.6, ty, ZS + 27.5), (tx + 2.6, ty, ZS + 27.5)], .06, 4, MULL)
        m.tube("metal_dark", [(tx, ty - 1.9, ZS + 29.3), (tx, ty + 1.9, ZS + 29.3)], .05, 4, MULL)
        m.tube("metal_dark", [(tx, ty, ZS + 31), (tx, ty, ZS + 33.5)], .05, 4, MULL)
        # radomes on the roof
        for cx, cy in ((9300, 1350), (9313, 1346)):
            m.revolve("plaster", [(0, 0), (1.5, .5), (1.9, 1.5), (1.5, 2.6), (0, 3.1)], (cx, cy, z1), 10, color="#e4e2da")