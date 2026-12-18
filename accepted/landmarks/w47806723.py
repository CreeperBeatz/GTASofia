"""Държавен фонд "Земеделие" (State Fund Agriculture), бул. Цар Борис III 136.

A four-storey 1970s ministry slab on the south-east side of the boulevard: the
front line is a sawtooth - two long bays (edges 4 and 12) pushed 3 m towards
the street, the rest set back, and the recessed entrance edge 8 between two
short returns. Warm grey-beige plaster (#cfc8b6) on a stone plinth, white trim
string courses under each floor and a cornice under the parapet; the flat roof
gets a 55 cm parapet painted in the wall colour, not the usual cream. The
entrance is a wide portal with recessed dark-green
doors under a thin canopy, the name "ДЪРЖАВЕН ФОНД „ЗЕМЕДЕЛИЕ"" painted in two
lines of big dark stroke lettering straight onto the plaster (as on the 075
reference), two ground flagpoles with the
tricolour and a "136" plate. Service door on the rear edge 20. Bays of L/3.3,
mixed frame ages, AC units under some upper sills, downpipes on the sawtooth
returns, concrete apron all round.

Params: wall_color, roof_color, height."""
import math
import numpy as np
from shapely.geometry import Point, Polygon
from ks import Opening, ground
from arch.utility import _ccw, walls, same, _weather, _tint, _Shim, metal_door
from parts.windows import window, GLASS
from parts.clutter import ac_unit, downpipe, wall_lamp, vent
from parts.roofs import flat_roof

WALL = "#cfc8b6"        # sun-faded warm grey-beige plaster
PLINTH = "#a29b8e"      # stone base
TRIM = "#e8e3d5"        # white string courses, portal, cornice
ROOF = "#75726a"        # bitumen deck, weathered grey
APRON = "#9b968b"
DOORG = "#2e5546"       # dark green entrance doors
LETTER = "#39443d"      # dark grey-green painted letters
STEP = "#aca89e"
FLAG = ("#e8e6e0", "#2f7d52", "#b03a30")     # white, green, red, aged
GH = 3.9                # tall ground storey; three upper storeys share the rest
CAP = .44               # letter cap height, painted straight on the plaster
LINES = ("ДЪРЖАВЕН ФОНД", '„ЗЕМЕДЕЛИЕ"')

# ------------------------------------------------------------------ stroke lettering
# Same stencil hand as the physiotherapy centre down the street: segments in
# units of the cap height, drawn as flat quads straight onto the plaster.
GLYPHS = {
    "А": [((0, 0), (.29, .93)), ((.58, 0), (.29, .93)), ((.14, .33), (.44, .33))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.4, .93)), ((.4, .93), (.4, .5)),
          ((0, .5), (.44, .5)), ((.44, .5), (.44, 0)), ((0, 0), (.4, 0))],
    "Д": [((.1, .93), (.48, .93)), ((.1, .93), (.02, 0)), ((.48, .93), (.56, 0)),
          ((0, 0), (.58, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((0, .46), (.44, .46)), ((0, 0), (.5, 0))],
    "Ж": [((.29, 0), (.29, .93)), ((0, 0), (0, .93)), ((.58, 0), (.58, .93)),
          ((0, .93), (.29, .5)), ((.29, .5), (.58, .93)), ((0, 0), (.29, .5)), ((.29, .5), (.58, 0))],
    "З": [((.06, .93), (.52, .93)), ((.52, .93), (.52, .52)), ((.1, .52), (.52, .52)),
          ((.52, .52), (.52, 0)), ((.06, 0), (.52, 0))],
    "И": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, 0), (.58, .93))],
    "Л": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.6, 0))],
    "М": [((0, 0), (0, .93)), ((.66, 0), (.66, .93)), ((0, .93), (.33, .4)), ((.33, .4), (.66, .93))],
    "Н": [((0, 0), (0, .93)), ((.58, 0), (.58, .93)), ((0, .46), (.58, .46))],
    "О": [((0, 0), (.58, 0)), ((0, .93), (.58, .93)), ((0, 0), (0, .93)), ((.58, 0), (.58, .93))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.5, .93)), ((.5, .93), (.5, .5)), ((0, .5), (.5, .5))],
    "С": [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((0, 0), (.52, 0))],
    "Т": [((0, .93), (.58, .93)), ((.29, .93), (.29, 0))],
    "У": [((0, .93), (.29, .36)), ((.58, .93), (.29, .36)), ((.29, .36), (.17, 0))],
    "Ъ": [((0, 0), (0, .93)), ((0, .93), (.4, .93)), ((0, .46), (.4, .46)),
          ((.4, .46), (.4, 0)), ((0, 0), (.4, 0)), ((.62, 0), (.62, .93))],
    "Ф": [((.29, 0), (.29, .93)),
          ((.55, .46), (.47, .75)), ((.47, .75), (.29, .8)), ((.29, .8), (.11, .75)),
          ((.11, .75), (.03, .46)), ((.03, .46), (.11, .17)), ((.11, .17), (.29, .13)),
          ((.29, .13), (.47, .17)), ((.47, .17), (.55, .46))],
    "Х": [((0, 0), (.58, .93)), ((.58, 0), (0, .93))],
    "1": [((.29, .93), (.29, 0)), ((.13, .74), (.29, .93))],
    "3": [((.06, .93), (.52, .93)), ((.52, .93), (.52, 0)), ((.14, .46), (.52, .46)),
          ((.06, 0), (.52, 0))],
    "6": [((.08, .93), (.52, .93)), ((.08, .93), (.08, 0)), ((.08, .46), (.52, .46)),
          ((.08, 0), (.52, 0)), ((.52, .46), (.52, 0))],
    "„": [((.03, .24), (.13, .02)), ((.19, .24), (.29, .02))],
    "\"": [((.07, .93), (.07, .72)), ((.25, .93), (.25, .72))],
    ".": [((.22, .05), (.3, .05))],
}
ADV = .74
NARROW = {"„": .34, "\"": .34, ".": .34, "1": .5, "–": .5}


def _adv(c):
    return NARROW.get(c, ADV)


def _text_width(s, h):
    return sum((.36 if c == " " else _adv(c)) * h for c in s)


def _stroke(m, w, a, b, t, n, color):
    """One letter stroke as a flat quad on the plane of wall w, from a to b (u, v metres)."""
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


def _steps(m, w, u, ww, gw, lod):
    """Steps (or a landing when the ground is flush) from ground up to floor level."""
    p = w.at(u, 0, 1.2)
    d = gw - (ground(p[0], p[1]) - w.z0)              # floor-to-ground drop, m
    if d < .06:
        m.block("concrete", w, u - ww / 2 - .2, gw - .10, ww + .4, .14, 0, 1.45, STEP)
        return
    if lod:
        m.block("concrete", w, u - ww / 2 - .2, gw - d - .1, ww + .4, d + .12, 0, 1.4, STEP)
        return
    nst = max(2, math.ceil(d / .17))
    h = d / nst
    t = .34
    for k in range(nst):                              # k=0: top tread nearest the door
        vt = gw - (k + 1) * h
        wd = ww + .5 - .22 * k
        m.block("concrete", w, u - wd / 2, gw - d - .12, wd, vt - (gw - d - .12),
                k * t, (k + 1) * t, STEP)


def _flagpole(m, w, u, n, hgt):
    """Ground flagpole on the apron, tricolour hanging from the top."""
    p = w.at(u, 0, n)
    gz = ground(p[0], p[1])
    top = gz + hgt
    m.tube("metal", [(p[0], p[1], gz - .3), (p[0], p[1], top)], .05, 6, "#8f8c84")
    E = np.array([w.d[0], w.d[1], 0.])
    for k in range(3):
        za = top - .05 - .27 * k
        zb = za - .26
        m.quad("fabric", (p[0], p[1], za), (p[0] + E[0] * .9, p[1] + E[1] * .9, za - .05),
               (p[0] + E[0] * .9, p[1] + E[1] * .9, zb - .05), (p[0], p[1], zb), color=FLAG[k])


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    R = _ccw(b.ring)
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or WALL
    rc = P.get("roof_color") or ROOF
    v0 = zg - z0                        # ground line in wall coords
    H = z1 - z0
    n_ring = len(R)
    stu = (H - v0 - GH) / 3.0           # upper-storey height

    if lod == 2:
        m.prism("flat", R, z0, z1, [], color=wc, top_mat="flat", top_color=rc)
        return

    ws = walls(R, [], z0, z1)
    E = {e["i"]: e for e in b.get("edges") or []}

    def find_wall(i):
        p, q = R[i], R[(i + 1) % n_ring]
        for _e, w in ws:
            if np.allclose(w.p, p, atol=1e-6) and np.allclose(w.q, q, atol=1e-6):
                return w
        return None

    mw = find_wall(8)                   # entrance edge, recessed between the returns
    sw = find_wall(20)                  # service edge at the rear
    uc = mw.L / 2 if mw is not None else 0.0
    suc = sw.L / 2 if sw is not None else 0.0

    for i, (_e, w) in enumerate(ws):
        if w.L < .4:
            continue
        e = E.get(i) or {}
        party = e.get("party", 0) > .5
        is_ent = mw is not None and same(w, mw)
        is_svc = sw is not None and same(w, sw)
        ops, wins = [], []
        if (not party) and w.L >= 1.2:
            n = max(1, round(w.L / 3.3))
            s = w.L / n
            ww = min(1.7, s - 1.2)
            if ww >= .9:
                for f in range(4):
                    sv, sh = (v0 + .85, 2.3) if f == 0 else (v0 + GH + (f - 1) * stu + 1.0, 1.75)
                    for k in range(n):
                        u = k * s + (s - ww) / 2
                        cu = u + ww / 2
                        if is_ent and f == 0 and abs(cu - uc) < 3.9:
                            continue                 # portal + lintel slab zone
                        if is_svc and f == 0 and abs(cu - suc) < 2.2:
                            continue                 # service door
                        wins.append((u, sv, ww, sh, f))
                        if lod == 0:
                            ops.append(Opening(u, sv, ww, sh, .16))
        if is_ent:
            ops.append(Opening(uc - 1.3, v0, 2.6, 2.75, .18))
        if is_svc:
            p = w.at(suc, 0, 0)
            gv = ground(p[0], p[1]) - z0
            ops.append(Opening(suc - .9, gv, 1.8, 2.5, .16))
        m.wall("plaster" if lod == 0 else "flat", w, ops, wc)
        for (u, sv, ww, sh, f) in wins:
            if lod == 0:
                st = r.random()
                style = "white" if st < .5 else ("brown" if st < .7 else ("dark" if st < .85 else "strip"))
                window(m, w, u, sv, ww, sh, 0, style, r, sill=True, blind=r.random() < .3)
                if f >= 1 and r.random() < .38 and u > .45 and u + ww < w.L - .45:
                    ac_unit(m, w, u + ww / 2 - .4, sv - .8, r, 0)
            else:
                m.panel("glass", w, u, sv, ww, sh, .02, GLASS)
        if lod == 0 and not party:
            # stone plinth, split around the openings that reach the ground
            ph = v0 + .75
            gaps = []
            if is_ent: gaps.append((uc - 2.65, uc + 2.65))
            if is_svc: gaps.append((suc - 1.15, suc + 1.15))
            segs, u = [], 0.0
            for (g0, g1) in sorted(gaps):
                if g0 > u: segs.append((u, g0))
                u = max(u, g1)
            if u < w.L: segs.append((u, w.L))
            for (u0, u1) in segs:
                m.block("stone", w, u0, 0, u1 - u0, ph, 0, .045, PLINTH)
            # white string courses under each upper floor, cornice under the eaves
            for f in (1, 2, 3):
                cv = v0 + GH + (f - 1) * stu - .16
                if is_ent:
                    if uc - 3.7 > .05:
                        m.block("concrete", w, 0, cv, uc - 3.7, .12, -.02, .06, TRIM)
                    if uc + 3.7 < w.L - .05:
                        m.block("concrete", w, uc + 3.7, cv, w.L - uc - 3.7, .12, -.02, .06, TRIM)
                else:
                    m.block("concrete", w, 0, cv, w.L, .12, -.02, .06, TRIM)
            m.block("concrete", w, 0, H - .72, w.L, .18, -.02, .09, TRIM)
            # downpipes: always on the sawtooth returns, now and then on long walls
            if i in (3, 5, 11, 13):
                downpipe(m, w, .16, .1, H - .6, 0)
            elif w.L > 8 and r.random() < .4:
                up = r.choice([.2, w.L - .29])
                if not (is_ent and abs(up - uc) < 4.2) and not (is_svc and abs(up - suc) < 2.4):
                    downpipe(m, w, up, .1, H - .6, 0)
            # sun-faded plaster patches, kept off the openings and off the painted name
            def hit(uu, vv, pw, phh):
                return any(not (uu + pw < o.u or uu > o.u + o.w or vv + phh < o.v or vv > o.v + o.h) for o in ops)
            prot = []
            if is_ent:
                prot = [(uc - 2.4, uc + 2.4, v0 + 3.2, v0 + 4.75),    # the two name lines
                        (uc + 2.6, uc + 3.3, v0 + 1.4, v0 + 1.8)]     # the "136"
            for _ in range(r.randint(2, 4) if w.L > 6 else 1):
                pw = r.uniform(1.2, 2.8); phh = r.uniform(1.0, 2.2)
                pu = r.uniform(0, max(.1, w.L - pw)); pv = r.uniform(v0 + .5, max(v0 + .6, H - .8 - phh))
                if hit(pu, pv, pw, phh):
                    continue
                if any(p0 < pu + pw and pu < p1 and q0 < pv + phh and pv < q1 for (p0, p1, q0, q1) in prot):
                    continue
                m.panel("plaster", w, pu, pv, pw, phh, .07, _tint(wc, r.uniform(.9, 1.07)))
            _weather(m, w, r, wc, zg, tuple(ops))

    # ---- entrance: portal, canopy, painted name, lamps, steps, flagpoles
    if mw is not None:
        if lod <= 1:
            m.block("concrete", mw, uc - 2.5, v0, 1.2, 2.95, 0, .25, TRIM)          # jambs
            m.block("concrete", mw, uc + 1.3, v0, 1.2, 2.95, 0, .25, TRIM)
            m.block("concrete", mw, uc - 2.7, v0 + 2.78, 5.4, .14, 0, 1.25, "#b3aea2")  # canopy
            # the name painted straight onto the plaster, as on the real 075 reference
            for ln, bv in zip(LINES, (v0 + 4.15, v0 + 3.35)):
                sign_text(m, mw, uc - _text_width(ln, CAP) / 2, bv, CAP, ln, LETTER, .05)
        if lod == 0:
            m.panel("door", mw, uc - 1.25, v0, 1.25, 2.15, -.12, _tint(DOORG, 1.04))
            m.panel("door", mw, uc, v0, 1.25, 2.15, -.12, DOORG)
            m.block("metal_dark", mw, uc - .03, v0, .06, 2.15, -.13, -.05, "#22352c")   # seam
            m.block("metal_dark", mw, uc - 1.3, v0 + 2.13, 2.6, .09, -.13, -.05, "#3a4a42")  # transom bar
            m.panel("glass", mw, uc - 1.25, v0 + 2.22, 2.5, .46, -.12, GLASS)
            for sx in (-.14, .09):
                m.block("metal_dark", mw, uc + sx, v0 + 1.0, .05, .34, -.11, -.05, "#8e8b83")  # handles
            wall_lamp(m, mw, uc - 2.95, v0 + 2.55, r, 0)
            wall_lamp(m, mw, uc + 2.79, v0 + 2.55, r, 0)
            sign_text(m, mw, uc + 2.72, v0 + 1.5, .22, "136", LETTER, .05)
            _steps(m, mw, uc, 3.0, v0, 0)
            _flagpole(m, mw, uc - 4.6, 2.2, 9.2)
            _flagpole(m, mw, uc + 4.6, 2.2, 9.2)
    if sw is not None:
        p = sw.at(suc, 0, 0)
        metal_door(m, sw, suc - .9, ground(p[0], p[1]) - z0, 1.8, 2.5, lod, "#6b7a70", r)

    # ---- ground: concrete apron all round
    if lod == 0:
        m.drape("concrete", Polygon(R).buffer(2.6), .14, 2.0, APRON)

    # flat roof; own parapet in the wall colour (roofs.py would paint it cream)
    flat_roof(m, _Shim(R, [], rc), z1, lod, r, parapet=0, color=rc, details=True)
    m.sweep("plaster", [(-.15, 0.), (-.15, .55), (.15, .55), (.15, 0.)], R, z1, closed=True, color=wc)
    m.sweep("metal_dark", [(-.22, .53), (-.22, .585), (.22, .585), (.22, .53)], R, z1, closed=True, color="#5c5f63")
    if lod == 0:
        # a few proper vent stacks: flat_roof's thin pipes read as nothing from the air
        poly = Polygon(R)
        x0, y0, x1, y1 = poly.bounds
        placed = []
        for _ in range(3):
            for _try in range(60):
                q = np.array([r.uniform(x0, x1), r.uniform(y0, y1)])
                if poly.contains(Point(q)) and poly.boundary.distance(Point(q)) > .9 \
                        and all(math.dist(q, s) > 6.0 for s in placed):
                    placed.append(q)
                    vent(m, q[0], q[1], z1, r, 0)
                    break