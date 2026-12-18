"""Храм "Св. Св. Константин и Елена", Красно село (бул. Инж. Иван Иванов 70Б).

A small parish church on a tight 13 x 10 m plot: cross-plan body (nave E-W with
a stepped apse at the east end, lower transept arms N/S), white plaster with
warm ochre trim, terracotta gabled roofs over all four arms, a white drum with
a dark lead dome and gold cross over the crossing, tall arched windows with
ochre surrounds, grey stone plinth, and a small west porch with two columns
whose fascia carries the name in two lines of dark-red letters:
    СВ. СВ. КОНСТАНТИН
    И ЕЛЕНА
The entrance faces бул. Инж. Иван Иванов (west, edge 16); a paved terrace with
a kerb covers the whole plot.

Params: wall_color, accent (trim), roof_color, height."""
import math
import numpy as np
from shapely.geometry import Polygon, Point, LineString
from ks import Wall, Opening, ground
from arch.public import arch_win

# ---- colours (muted, sun-faded)
WALL = "#e7e2d3"        # white plaster, a little warm
TRIM = "#c8ab7c"        # warm ochre trim: arch surrounds, cornice
PLINTH = "#a29a89"      # grey stone base
ROOF = "#9c5138"        # terracotta tile
DOME = "#59636b"        # dark lead-grey dome
RIB = "#48525a"
GOLD = "#c39a45"
GLASS = "#3d4a56"       # dark church glass
DOOR = "#463527"
LETTER = "#7c4034"      # dark-red sign letters on the white fascia
CONC = "#b1aca1"
PAVE = "#aaa497"

# ---- plan (metres, local frame: u east-ish along the plot long axis, v north-ish)
AW = 4.6                # nave width (v)
TW = 4.4                # transept width (u)
LN = 9.6                # nave length (u)
LT = 8.5                # transept length (v)
EAVE = 3.85             # eaves above ground
RISE = 1.68             # roof ridge above eaves
DRUM_R = 1.38
APSE_R = 1.85
PORCH_D = 1.15          # porch depth out from the west wall
FASC0, FASC1 = 2.86, 3.58   # sign fascia above ground

# ---- stroke lettering (stencil hand, extended with Х М Ъ Г Д)
GLYPHS = {
    "А": [((0, 0), (.29, .93)), ((.58, 0), (.29, .93)), ((.14, .33), (.44, .33))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.4, .93)), ((.4, .93), (.4, .5)),
          ((0, .5), (.44, .5)), ((.44, .5), (.44, 0)), ((0, 0), (.4, 0))],
    "Д": [((.1, .93), (.5, .93)), ((.1, .93), (.02, .18)), ((.5, .93), (.58, .18)),
          ((-.02, .18), (.62, .18)), ((.14, .18), (.14, 0)), ((.46, .18), (.46, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((0, .5), (.42, .5)), ((0, 0), (.5, 0))],
    "И": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, 0), (.58, .93))],
    "К": [((0, 0), (0, .93)), ((.56, .93), (.05, .46)), ((.05, .46), (.56, 0))],
    "Л": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.6, 0))],
    "М": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, .93), (.29, .35)), ((.58, .93), (.29, .35))],
    "Н": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, .46), (.58, .46))],
    "О": [((0, 0), (.58, 0)), ((0, .93), (.58, .93)), ((0, 0), (0, .93)), ((.58, 0), (.58, .93))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, .5)), ((0, .5), (.5, .5))],
    "С": [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((0, 0), (.52, 0))],
    "Т": [((0, .93), (.58, .93)), ((.29, .93), (.29, 0))],
    "Х": [((0, 0), (.58, .93)), ((.58, 0), (0, .93))],
    "Ъ": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, .48)), ((.5, .48), (0, .48))],
    "Г": [((0, 0), (0, .93)), ((0, .93), (.5, .93))],
    "„": [((.03, .24), (.13, .02)), ((.19, .24), (.29, .02))],
    "\"": [((.07, .93), (.07, .72)), ((.25, .93), (.25, .72))],
    ".": [((.22, .05), (.3, .05))],
}
ADV = .74
NARROW = {"„": .34, "\"": .34, ".": .34}
NAME1, NAME2 = "СВ. СВ. КОНСТАНТИН", "И ЕЛЕНА"


def _adv(c):
    return NARROW.get(c, ADV)


def _text_width(s, h):
    return sum((.36 if c == " " else _adv(c)) * h for c in s)


def _stroke(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n):
    x = u
    for ch in s:
        if ch == " ":
            x += .36 * h
            continue
        for ga, gb in GLYPHS[ch]:
            _stroke(m, w, (x + ga[0] * h, v + ga[1] * h), (x + gb[0] * h, v + gb[1] * h),
                    .13 * h, n, color)
        x += _adv(ch) * h


def _frame(ring):
    """Local (u, v) frame on the plot's long axis; u east-ish, v north-ish, min corner at 0."""
    poly = Polygon(ring).buffer(0)
    rc = list(poly.minimum_rotated_rectangle.exterior.coords)
    e0 = np.array(rc[1]) - np.array(rc[0]); e1 = np.array(rc[2]) - np.array(rc[1])
    u = e0 if np.hypot(*e0) >= np.hypot(*e1) else e1
    u = u / (np.hypot(*u) or 1)
    if u[0] < 0:
        u = -u
    v = np.array([-u[1], u[0]])
    if v[1] < 0:
        v = -v
    pr = np.array(rc[:-1])
    C = u * (pr @ u).min() + v * (pr @ v).min()
    return poly, C, u, v


def _tint(c, f):
    c = c.lstrip("#")
    r, g, bl = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (min(255, int(r * f)), min(255, int(g * f)), min(255, int(bl * f)))


def _clear(poly, pt, dirv, step=.25, n=40):
    for i in range(1, n + 1):
        if not poly.contains(Point(pt[0] + dirv[0] * i * step, pt[1] + dirv[1] * i * step)):
            return (i - 1) * step
    return n * step


def _column(m, W, a, b, z0, h, r=.19):
    ring = [(W(a + r * math.cos(t), b + r * math.sin(t))) for t in
            np.linspace(0, 2 * math.pi, 8, endpoint=False)]
    m.prism("plaster", ring, z0, z0 + h, top=False, color=WALL)
    m.box("plaster", (*W(a, b), z0 + h + .07), (.44, .44, .14), 0, _tint(WALL, .97), bottom=False)
    m.prism("stone", [(W(a + .24 * math.cos(t), b + .24 * math.sin(t))) for t in
                      np.linspace(0, 2 * math.pi, 8, endpoint=False)], z0, z0 + .13, color=PLINTH)


def _tri_out(m, mat, pts, outv, color):
    p0, p1, p2 = (np.asarray(p, float) for p in pts)
    if np.dot(np.cross(p1 - p0, p2 - p0), outv) < 0:
        p1, p2 = p2, p1
    m.tri(mat, np.array([p0, p1, p2]), None, color)


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    poly, C, u, v = _frame(b.ring)
    W = lambda a, bb: tuple(C + u * a + v * bb)
    z0, zg = b.z0, b.zg
    gv = zg - z0
    Z = lambda h: zg + h
    wc = P.get("wall_color") or WALL
    tc = P.get("accent") or TRIM
    rc = P.get("roof_color") or ROOF
    pr = np.array(poly.minimum_rotated_rectangle.exterior.coords)[:-1]
    Lu = float((pr @ u).max() - (pr @ u).min())
    Lv = float((pr @ v).max() - (pr @ v).min())

    # ---- cross plan: arm lengths measured from the plot itself, so the
    #      church fills the plot instead of shrinking to a stub
    a2, t2 = AW / 2, TW / 2

    def _extent(p, dirv):
        """Length of the plot along dirv through p, as (min, max) in local coords."""
        it = poly.intersection(LineString([tuple(p - dirv * 9), tuple(p + dirv * 9)]))
        segs = [s for s in getattr(it, "geoms", [it]) if s.length > .5]
        if not segs:
            return -9.0, 9.0
        c = np.array(max(segs, key=lambda s: s.length).coords)
        t = (c - C) @ dirv
        return float(t.min()), float(t.max())

    cu, cv = Lu / 2, Lv / 2                            # start from the plot centre
    for _ in range(2):                                  # measure along u at v=cv, then along v at u=cu
        u0, u1 = _extent(C + v * cv, u)
        cu, hu = (u0 + u1) / 2, min(LN / 2, (u1 - u0) / 2 - .2)
        v0, v1 = _extent(C + u * cu, v)
        cv, hv = (v0 + v1) / 2, min(LT / 2, (v1 - v0) / 2 - .2)

    def ring2_of(hu, hv):
        return [W(cu + du, cv + dv) for du, dv in (
            (-hu, -a2), (-t2, -a2), (-t2, -hv), (t2, -hv), (t2, -a2), (hu, -a2),
            (hu, a2), (t2, a2), (t2, hv), (-t2, hv), (-t2, a2), (-hu, a2))]

    ring2 = ring2_of(hu, hv)
    while not poly.contains(Polygon(ring2)) and (hu > 2.6 or hv > 2.6):
        if hu > 2.6:
            hu -= .2
        if hv > 2.6:
            hv -= .2
        ring2 = ring2_of(hu, hv)
    if sum(ring2[i][0] * ring2[(i + 1) % len(ring2)][1] - ring2[(i + 1) % len(ring2)][0] * ring2[i][1]
           for i in range(len(ring2))) < 0:
        ring2 = ring2[::-1]
    ze = Z(EAVE)
    rise = (a2 + .25) * .62
    Rd = DRUM_R
    dR = Rd + .12
    dh = rise + 1.0                                   # drum stands proud of the arm roofs
    A2 = W(cu + hu - .25, cv)
    C0 = W(cu, cv)
    Ra = min(APSE_R, _clear(poly, A2, u) - .3)

    # ---- terrace over the whole plot (keeps the footprint covered)
    m.polygon("flat" if lod == 2 else "paving", b.ring, zg + .07, (), PAVE)
    if lod < 2:
        m.prism("kerb", b.ring, z0, zg + .07, top=False, color="#9f988b")

    # ---- body
    if lod == 2:
        m.prism("flat", ring2, z0, ze, top=False, color=wc)
        m.polygon("flat", ring2, ze, (), rc)
        if Ra > 1.0:
            ap = [(A2[0] + Ra * math.cos(t), A2[1] + Ra * math.sin(t)) for t in
                  np.linspace(0, 2 * math.pi, 8, endpoint=False)]
            m.prism("flat", ap, z0, ze, top=False, color=wc)
            m.revolve("flat", [(Ra + .12, 0), (.05, Ra * .95)], (*A2, ze), sides=8, color=rc)
        m.prism("flat", [(C0[0] + Rd * math.cos(t), C0[1] + Rd * math.sin(t)) for t in
                         np.linspace(0, 2 * math.pi, 6, endpoint=False)], ze, ze + dh, color=wc)
        m.revolve("flat", [(dR, 0), (.04, dR * 1.15)], (*C0, ze + dh), sides=6, color=DOME)
        return

    body = "plaster"
    m.prism(body, ring2, z0, ze, top=False, color=wc)
    if lod == 0:
        band = Polygon(ring2).buffer(.07, join_style=2)
        m.prism("stone", list(Polygon(ring2).buffer(.09, join_style=2).exterior.coords)[:-1],
                zg, zg + .72, top=False, color=PLINTH)
        m.prism("plaster", list(band.exterior.coords)[:-1], ze - .34, ze, top=False, color=tc)
    else:
        m.prism("stone", list(Polygon(ring2).buffer(.09, join_style=2).exterior.coords)[:-1],
                zg, zg + .72, top=False, color=PLINTH)

    # ---- gable roofs over the four arms + ridge caps
    arms = [(-hu, hu, True, 1), (-hu, hu, True, -1)]
    if hv > a2 + .35:
        # transept roofs stop at the nave walls: only the arms beyond them get roofs
        arms += [(a2 - .05, hv, False, 1), (-hv, a2 - .05, False, -1)]
    for (lo, hi, along_u, sgn) in arms:
        for s in (1, -1):
            if along_u:
                A, B2 = W(cu + lo, cv + s * (a2 + .26)), W(cu + hi, cv + s * (a2 + .26))
                Cc, Dd = W(cu + hi, cv), W(cu + lo, cv)
                outv = np.array([v[0] * s, v[1] * s, .2])
            else:
                A, B2 = W(cu + s * (t2 + .26), cv + lo), W(cu + s * (t2 + .26), cv + hi)
                Cc, Dd = W(cu, cv + hi), W(cu, cv + lo)
                outv = np.array([u[0] * s, u[1] * s, .2])
            _tri_out(m, "roof_tile", [(*A, ze - .1), (*B2, ze - .1), (*Cc, ze + rise)], outv, rc)
            _tri_out(m, "roof_tile", [(*A, ze - .1), (*Cc, ze + rise), (*Dd, ze + rise)], outv, rc)
    m.tube("metal", [(*W(cu - hu, cv), ze + rise + .02), (*W(cu + hu, cv), ze + rise + .02)],
           .08, 5, _tint(rc, .85))
    if hv > a2 + .35:                     # crossing ridge only exists with transept arms
        m.tube("metal", [(*W(cu, cv - hv), ze + rise + .02), (*W(cu, cv + hv), ze + rise + .02)],
                .08, 5, _tint(rc, .85))

    # ---- gable triangles (west over the entrance, east behind the apse, transept ends):
    #      each one stands over its own wall, apex on the ridge above it
    for (p1, p2, apex, outv) in ((W(cu - hu, cv - a2), W(cu - hu, cv + a2), W(cu - hu, cv), -u),
                                 (W(cu + hu, cv - a2), W(cu + hu, cv + a2), W(cu + hu, cv), u),
                                 (W(cu - t2, cv + hv), W(cu + t2, cv + hv), W(cu, cv + hv), v),
                                 (W(cu - t2, cv - hv), W(cu + t2, cv - hv), W(cu, cv - hv), -v)):
        _tri_out(m, body, [(*p1, ze), (*p2, ze), (*apex, ze + rise)],
                 np.array([outv[0], outv[1], 0.0]), wc)

    # ---- arched windows on the nave side segments and the transept ends
    ws = {}
    for i in range(len(ring2)):
        p, q = np.array(ring2[i]), np.array(ring2[(i + 1) % len(ring2)])
        mid = (p + q) / 2
        du, dv = (mid - C) @ u - cu, (mid - C) @ v - cv
        # a side wall keeps the SAME v-offset at both ends (it runs along u);
        # the midpoint test alone misreads the short corner segments of a side
        side = abs(((p - C) @ v - cv) - ((q - C) @ v - cv)) < .1 and abs(dv) > .5
        w = Wall(p, q, z0, ze)
        ws[i] = (w, du, dv, w.L, side)
    for i, (w, du, dv, L, side) in ws.items():
        if side and abs(abs(dv) - a2) < .2 and L > 1.2:         # nave side segments
            n = max(1, round(L / 3.2))                          # bay rhythm, as on real facades
            for j in range(n):
                arch_win(m, w, (j + .5) * L / n - .48, gv + 1.35, .96, 1.95,
                         lod, frame=tc, glass=GLASS)
        elif side and abs(abs(dv) - hv) < .2 and L > 3.6:       # transept end walls
            arch_win(m, w, w.L / 2 - 1.15, gv + 1.35, .8, 1.8, lod, frame=tc, glass=GLASS)
            arch_win(m, w, w.L / 2 + .35, gv + 1.35, .8, 1.8, lod, frame=tc, glass=GLASS)

    # ---- apse (east): cylinder, trim, three windows, conical roof
    if Ra > 1.0:
        sides = 16 if lod == 0 else 8
        ap = [(A2[0] + Ra * math.cos(t), A2[1] + Ra * math.sin(t)) for t in
              np.linspace(0, 2 * math.pi, sides, endpoint=False)]
        m.prism(body, ap, z0, ze, top=False, color=wc)
        if lod == 0:
            m.revolve("stone", [(Ra + .06, 0), (Ra + .06, .72)], (*A2, z0), sides=sides, color=PLINTH)
            m.revolve("plaster", [(Ra + .08, ze - z0 - .34), (Ra + .08, ze - z0)], (*A2, z0),
                      sides=sides, color=tc)
            for ang in (-.9, 0, .9):
                dirv = math.cos(ang) * u + math.sin(ang) * v
                tng = np.array([-dirv[1], dirv[0]])
                p0 = np.asarray(A2) + dirv * (Ra + .03)
                m.quad("glass", [*(p0 - tng * .24), zg + 1.8], [*(p0 + tng * .24), zg + 1.8],
                       [*(p0 + tng * .24), zg + 3.5], [*(p0 - tng * .24), zg + 3.5], GLASS)
        m.revolve("roof_tile" if lod < 2 else "flat",
                  [(Ra + .14, 0), (Ra * .8, .55 * Ra), (Ra * .4, .8 * Ra), (.04, .95 * Ra)],
                  (*A2, ze), sides=sides, color=rc)

    # ---- drum, dome, cross over the crossing
    dring = [(C0[0] + Rd * math.cos(t), C0[1] + Rd * math.sin(t)) for t in
             np.linspace(0, 2 * math.pi, 12, endpoint=False)]
    m.prism("plaster", dring, ze - .05, ze + dh, top=False, color=_tint(wc, 1.0))
    if lod == 0:
        for i in range(0, 12, 2):
            w = Wall(dring[i], dring[(i + 1) % 12], ze, ze + dh)
            m.panel("glass", w, w.L * .3, dh * .22, w.L * .4, dh * .55, .03, GLASS)
        rr = Rd + .15
        m.prism("plaster", [(C0[0] + rr * math.cos(t), C0[1] + rr * math.sin(t)) for t in
                            np.linspace(0, 2 * math.pi, 12, endpoint=False)],
                ze + dh, ze + dh + .2, top=False, color=tc)
    zt = ze + dh + (.2 if lod < 2 else 0)
    m.revolve("roof_metal" if lod < 2 else "flat",
              [(dR, 0), (dR * .96, dR * .45), (dR * .8, dR * .8), (dR * .5, dR * 1.05),
               (.03, dR * 1.18)] if lod < 2 else [(dR, 0), (.03, dR * 1.1)],
              (*C0, zt), sides=14 if lod == 0 else 8, color=DOME, smooth=lod == 0)
    if lod == 0:
        for kk in range(8):
            a = kk * math.pi / 4
            pts = [(C0[0] + (rr - .02) * math.cos(a), C0[1] + (rr - .02) * math.sin(a), zt + hh + .02)
                   for (rr, hh) in ((dR, 0), (dR * .96, dR * .45), (dR * .8, dR * .8),
                                    (dR * .5, dR * 1.05), (.03, dR * 1.18))]
            m.tube("roof_metal", pts, .03, 4, RIB)
        zc = zt + dR * 1.18
        m.tube("metal", [(*C0, zc - .05), (*C0, zc + .9)], .045, 6, GOLD)
        m.tube("metal", [(C0[0] - .27, C0[1], zc + .55), (C0[0] + .27, C0[1], zc + .55)], .038, 6, GOLD)
        m.tube("metal", [(C0[0] - .18, C0[1], zc + .2), (C0[0] + .18, C0[1], zc + .2)], .032, 5, GOLD)

    # ---- west porch: two columns, entablature, sign fascia, flat roof
    pu = cu - hu
    pw = a2 + .05                                 # porch as wide as the nave itself
    if lod < 2:
        for s in (1, -1):
            _column(m, W, pu - PORCH_D, cv + s * (pw - .5), Z(.12), 2.5)
        fw0, fw1 = pu - PORCH_D - .18, pu + .12
        m.polygon("concrete", [W(fw0, cv - pw), W(fw1, cv - pw), W(fw1, cv + pw),
                               W(fw0, cv + pw)], Z(FASC0 - .02), color=CONC)
        Fw = Wall(W(fw0, cv + pw), W(fw0, cv - pw), z0, ze)
        m.block("plaster", Fw, 0, gv + FASC0 - .36, Fw.L, .36, 0, .1, _tint(wc, 1.0))     # entablature
        m.block("plaster", Fw, -.06, gv + FASC0, Fw.L + .12, FASC1 - FASC0, 0, .12, wc)   # fascia
        m.block("plaster", Fw, -.1, gv + FASC1, Fw.L + .2, .12, 0, .18, tc)               # porch cornice
        # flat roof as a thick slab with its own edge, not a card
        m.prism("roof_tile", [W(fw0 - .14, cv - pw - .14), W(fw1 + .04, cv - pw - .14),
                              W(fw1 + .04, cv + pw + .14), W(fw0 - .14, cv + pw + .14)],
                Z(FASC1 + .12), Z(FASC1 + .26), color=_tint(rc, .95))
        if lod == 0:
            h1 = .23
            tw1 = _text_width(NAME1, h1)
            sign_text(m, Fw, (Fw.L - tw1) / 2, gv + FASC0 + .38, h1, NAME1, LETTER, .15)
            tw2 = _text_width(NAME2, h1)
            sign_text(m, Fw, (Fw.L - tw2) / 2, gv + FASC0 + .08, h1, NAME2, LETTER, .15)

    # ---- entrance: arched portal, double door, steps (west wall)
    wW = Wall(W(cu - hu, cv + a2), W(cu - hu, cv - a2), z0, ze)
    dw = min(1.7, wW.L * .42)
    cuw = wW.L / 2
    m.panel("door", wW, cuw - dw / 2, gv, dw, 2.3, .04, DOOR)
    m.panel("glass", wW, cuw - dw / 2 + .12, gv + 2.34, dw - .24, .34, .04, GLASS)
    m.block("metal_dark", wW, cuw - .05, gv, .1, 2.3, .05, .09, "#2e2620")
    if lod == 0:
        Rw = dw / 2 + .12
        vs = gv + 2.34
        ab = np.linspace(0, math.pi, 13)
        for i in range(12):
            m.quad("stone",
                   wW.at(cuw + Rw * math.cos(ab[i]), vs + Rw * math.sin(ab[i]), .04),
                   wW.at(cuw + (Rw + .22) * math.cos(ab[i]), vs + (Rw + .22) * math.sin(ab[i]), .04),
                   wW.at(cuw + (Rw + .22) * math.cos(ab[i + 1]), vs + (Rw + .22) * math.sin(ab[i + 1]), .04),
                   wW.at(cuw + Rw * math.cos(ab[i + 1]), vs + Rw * math.sin(ab[i + 1]), .04), tc)
        m.block("stone", wW, cuw - Rw - .22, gv, .22, 2.34, .02, .1, tc)
        m.block("stone", wW, cuw + Rw, gv, .22, 2.34, .02, .1, tc)
        for kk in range(3):                              # steps down to the plot ground
            m.block("concrete", wW, cuw - 1.5 + .22 * kk, gv - .16 * (kk + 1) + .12,
                    3.0 - .44 * kk, .16, .1 + .3 * kk, .4 + .3 * kk, CONC)
        # small arched window in the west gable, above the porch
        gw = Wall(W(cu - hu, cv + .8), W(cu - hu, cv - .8), ze, ze + rise)
        arch_win(m, gw, .25, .3, .5, .8, 0, frame=tc, glass=GLASS)
    elif lod == 1:
        m.panel("glass", wW, cuw - .5, gv + 1.3, 1.0, 1.9, .02, GLASS)

    m.cover(b.id)