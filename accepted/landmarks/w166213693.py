"""Свети Йосиф — the Roman Catholic Cathedral of St Joseph, бул. Княз Борис I 146, Sofia (2006).

Facts (bg/de wiki + Commons photos of the facade): bright hall church on a rectangular plan
(27 x 15 m, 19 m to the ridge, gabled roof) plus the parish-centre wing behind it; forms taken
from Italian Renaissance churches. Facade: pale travertine with thin grey-brown banding courses,
round-arched windows with dark-brown frames, granite columns at the recessed arched portal,
white marble statue of St Joseph with the child in front (the mapped artwork, edge 6), and a
slender bell tower (33 m) at the street corner.

The data ring (36 x 34 m) is the L-shaped complex: the south bar is the church hall, the
north-west block the parish centre. Local frame: u along the long south edge (E-SE), v to the
N-NE; the street (Княз Борис I) is in front of the church's west wall.

Params: wall_color (stone), accent (banding), roof_color, height."""
import math
import numpy as np
from shapely.geometry import Polygon, box as sbox
from ks import Wall, Opening
from arch.utility import _ccw, _tint
from arch.public import arch_win, _tri_out
from parts.roofs import flat_roof

# ---- colours (muted, sun-faded) ----
STONE = "#d8cfb9"        # pale travertine
BAND = "#b0a48c"         # grey-brown banding courses
TRIM = "#ddd3bd"         # arch surround trim, a touch brighter than the wall
EDGE = "#9a9080"         # thin dark edge line on the surrounds
PLINTH = "#b9ae9d"       # base plinth
ROOF = "#575d61"         # dark grey roof
GRANITE = "#8e8d86"      # entrance columns / statue pedestal
MARBLE = "#e9e6df"       # the statue
DOOR = "#5a4632"         # dark brown doors
FRAME = "#5f4030"        # maroon-brown window frames
GLASSC = "#46525c"       # dark blue-grey glass
DECK = "#8b8a84"
GOLD = "#c39a45"
PAVE = "#b6afa2"

CH_EAVES = 12.8          # church eaves above ground floor
CH_RIDGE = 18.6          # church ridge above ground floor
ANX_H = 8.4              # parish wing height
TOWER_H = 30.2           # tower shaft top above ground floor
TOWER_W = 4.4
TOWER_AT = (7.7, 1.3)    # local: the street corner of the church bar
STATUE_AT = (5.95, 12.05)  # local: the mapped artwork, in front of the west facade


# ---- stroke lettering for the plaque (cap height 1, width .59) ----
def _ellipse(cx, cy, rx, ry, n=8):
    pts = [(cx + rx * math.cos(2 * math.pi * k / n), cy + ry * math.sin(2 * math.pi * k / n)) for k in range(n)]
    return [(pts[k], pts[(k + 1) % n]) for k in range(n)]


GLYPHS = {
    "С": [((.52, .93), (0, .93)), ((0, .93), (0, 0)), ((0, 0), (.52, 0))],
    "В": [((0, 0), (0, .93)), ((0, .93), (.45, .93)), ((.45, .93), (.45, .5)), ((0, .5), (.45, .5)),
          ((.45, .5), (.45, 0)), ((0, 0), (.45, 0))],
    "Й": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, 0), (.59, .93)),
          ((.17, 1.10), (.295, .98)), ((.42, 1.10), (.295, .98))],
    "О": [((0, 0), (.59, 0)), ((0, .93), (.59, .93)), ((0, 0), (0, .93)), ((.59, 0), (.59, .93))],
    "И": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, 0), (.59, .93))],
    "Ф": [((.295, -.08), (.295, 1.04))] + _ellipse(.295, .48, .295, .36),
    ".": [((.08, .03), (.16, .03))],
    " ": [],
}


def _stroke(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n, t=.14):
    x = u
    for ch in s:
        for a, b in GLYPHS.get(ch, GLYPHS["О"]):
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), t * h, n, color)
        x += .74 * h


def build(b, m, lod, r, P):
    z0, zg = b.z0, b.zg
    stone = P.get("wall_color") or STONE
    band = P.get("accent") or BAND
    roofc = P.get("roof_color") or ROOF
    hmul = (P.get("height") or 0) / 11.6 if P.get("height") else 1.0
    ze = zg + min(CH_EAVES * hmul, 14.0)
    zr = zg + min(CH_RIDGE * hmul, 20.0)
    za = zg + ANX_H
    zt = zg + TOWER_H
    gw = zg - z0

    # ---- local frame: u along the longest edge (the south edge), v to the N-NE
    R = _ccw(b.ring)
    Ra = np.array(R, float)
    d = np.roll(Ra, -1, 0) - Ra
    L = np.hypot(d[:, 0], d[:, 1])
    u = d[int(np.argmax(L))]
    u = u / np.linalg.norm(u)
    if u[0] < 0:
        u = -u
    v = np.array([-u[1], u[0]])
    if v[1] < 0:
        v = -v
    Cw = (Ra @ u).min() * u + (Ra @ v).min() * v
    loc = [(float((p - Cw) @ u), float((p - Cw) @ v)) for p in Ra]
    W = lambda a, bb: Cw + u * a + v * bb
    W3 = lambda a, bb, z: (W(a, bb)[0], W(a, bb)[1], z)

    def biggest(g):
        """The largest polygon part of an intersection (can be a collection with slivers)."""
        if g.is_empty:
            return None
        ps = [g] if g.geom_type == "Polygon" else [q for q in g.geoms if q.geom_type == "Polygon"]
        ps = [q for q in ps if q.area > 1.0]
        return max(ps, key=lambda q: q.area) if ps else None

    Pp = Polygon(loc)
    split = loc[1][1]                                    # the line where the church bar ends to the N
    A = biggest(Pp.intersection(sbox(-50, -50, 200, split)))      # church hall (south bar)
    B = biggest(Pp.intersection(sbox(-50, split, 200, 200)))      # parish wing (NW block)
    Ar = _ccw([tuple(p) for p in A.simplify(.02).exterior.coords][:-1])   # shapely hands back CW
    Br = _ccw([tuple(p) for p in B.simplify(.02).exterior.coords][:-1]) if B else []
    amin, bmin, amax, bmax = A.bounds
    ae = max((p[0] for p in Br), default=0.0)            # wing east edge: the hall's N wall starts here

    # ---- terrace over the whole plot (the walls themselves form the podium fascia)
    m.polygon("flat" if lod == 2 else "paving", b.ring, zg + .10, (), PAVE)
    if lod < 2:                                           # paved forecourt apron in front of the west facade
        ap = [W(amin - 4.1, bmin + .2), W(amin + .5, bmin + .2),
              W(amin + .5, bmax - .2), W(amin - 4.1, bmax - .2)]
        m.prism("flat", ap, zg - 1.0, zg + .08, [], _tint(GRANITE, .8))    # stone fascia under the paving
        m.polygon("paving", ap, zg + .12, (), PAVE)                        # paved top, 2 cm above the terrace

    def banding(w, ztop, obs=()):
        """Grey-brown banding courses + plinth + cornice (lod 0 only), kept clear of the
        obstacle rectangles obs=(u0,u1,v0,v1) so no course ever crosses a window or portal."""
        if lod != 0 or w.L < 1.2:
            return
        gv = zg - w.z0

        def runs(v, h):
            gs = sorted([(max(a, 0.0), min(b, w.L)) for a, b, v0, v1 in obs if v0 < v + h and v1 > v])
            out, cur = [], 0.0
            for a, b in gs:
                if a > cur + .05:
                    out.append((cur, a))
                cur = max(cur, b)
            if cur < w.L - .05:
                out.append((cur, w.L))
            return out

        for a, b in runs(gv, .72):
            m.block("plaster", w, a, gv, b - a, .72, 0, .08, PLINTH)
        zb = gv + 1.15
        while zb + .3 < ztop - w.z0 - .75:
            for a, b in runs(zb, .30):
                m.block("plaster", w, a, zb, b - a, .30, 0, .055, band)
            zb += 1.32
        m.block("plaster", w, 0, (ztop - w.z0) - .42, w.L, .30, 0, .09, TRIM)

    def fac_win(w, u, v, ww, wh):
        """Round-arch facade window: maroon-brown frame, pale stone archivolt, dark glass."""
        if lod == 2:
            return
        if lod == 1:
            m.panel("glass", w, u, v, ww, wh, .02, GLASSC)
            return
        rh = wh - ww / 2
        m.panel("glass", w, u, v, ww, rh, .025, GLASSC)
        cu, cv, R = u + ww / 2, v + rh, ww / 2
        aa = np.linspace(0, math.pi, 7)
        tri = []
        for i in range(6):
            tri += [w.at(cu, cv, .025),
                    w.at(cu + R * math.cos(aa[i]), cv + R * math.sin(aa[i]), .025),
                    w.at(cu + R * math.cos(aa[i + 1]), cv + R * math.sin(aa[i + 1]), .025)]
        m.tri("glass", np.array(tri), None, GLASSC)
        ab = np.linspace(0, math.pi, 13)
        for i in range(12):
            m.quad("plastic",
                   w.at(cu + R * math.cos(ab[i]), cv + R * math.sin(ab[i]), .05),
                   w.at(cu + (R + .13) * math.cos(ab[i]), cv + (R + .13) * math.sin(ab[i]), .05),
                   w.at(cu + (R + .13) * math.cos(ab[i + 1]), cv + (R + .13) * math.sin(ab[i + 1]), .05),
                   w.at(cu + R * math.cos(ab[i + 1]), cv + R * math.sin(ab[i + 1]), .05), FRAME)
            m.quad("plaster",
                   w.at(cu + (R + .15) * math.cos(ab[i]), cv + (R + .15) * math.sin(ab[i]), .05),
                   w.at(cu + (R + .33) * math.cos(ab[i]), cv + (R + .33) * math.sin(ab[i]), .05),
                   w.at(cu + (R + .33) * math.cos(ab[i + 1]), cv + (R + .33) * math.sin(ab[i + 1]), .05),
                   w.at(cu + (R + .15) * math.cos(ab[i + 1]), cv + (R + .15) * math.sin(ab[i + 1]), .05), TRIM)
        m.block("plastic", w, u - .12, v, .12, rh, .02, .09, FRAME)
        m.block("plastic", w, u + ww, v, .12, rh, .02, .09, FRAME)
        m.block("plaster", w, u - .29, v, .15, rh, .02, .07, TRIM)
        m.block("plaster", w, u + ww + .14, v, .15, rh, .02, .07, TRIM)
        m.block("plaster", w, u - .33, v - .07, ww + .66, .11, 0, .12, TRIM)

    def row_specs(w, keep=None):
        """(u, v, w, h) of every facade window on a wall; keep(u) -> True skips one."""
        out = []
        if w.L < 2.4:
            return out
        for (vv, ww, wh) in ((gw + 1.5, 1.35, 4.3), (gw + 7.3, 1.05, 2.2)):
            n = max(1, round(w.L / 3.4))
            s = w.L / n
            for k in range(n):
                uc = (k + .5) * s - ww / 2
                if keep and keep(uc + ww / 2):
                    continue
                if uc < .35 or uc + ww > w.L - .35:
                    continue
                out.append((uc, vv, ww, wh))
        return out

    def win_obs(specs):
        """Obstacle rectangles around windows: just past the surrounds, so the banding
        courses resume right at the arch trim instead of leaving floating dashes."""
        return [(u - .30, u + ww + .30, v - .10, v + wh + .40) for (u, v, ww, wh) in specs]

    # ==================================================================== lod 2: flat blocks
    if lod == 2:
        m.prism("flat", [tuple(W(*p)) for p in Ar], z0, ze, [], color=stone, top_mat="flat", top_color=roofc)
        if Br:
            m.prism("flat", [tuple(W(*p)) for p in Br], z0, za, [], color=stone, top_mat="flat", top_color=DECK)
        tc = W(*TOWER_AT)
        m.box("flat", (tc[0], tc[1], (z0 + zt) / 2), (TOWER_W, TOWER_W, zt - z0),
              math.degrees(math.atan2(u[1], u[0])), stone)
        return

    # ==================================================================== walls
    Aw = [Wall(W(*Ar[i]), W(*Ar[(i + 1) % len(Ar)]), z0, ze) for i in range(len(Ar))]
    Bw = [Wall(W(*Br[i]), W(*Br[(i + 1) % len(Br)]), z0, za) for i in range(len(Br))]
    west, south, east, north = None, None, None, []
    for w in Aw:
        if w.n @ u > .7:
            east = w
        elif w.n @ (-u) > .7:
            west = w if (w.q - w.p) @ v < 0 else Wall(w.q, w.p, z0, ze)   # p at the north end
        elif w.n @ v > .7:
            # the hall's north wall: keep only the part free of the wing
            a0, a1 = sorted([(w.p - Cw) @ u, (w.q - Cw) @ u])
            if a1 > ae + .3:
                north.append(Wall(W(a1, (w.p - Cw) @ v), W(max(a0, ae + .1), (w.p - Cw) @ v), z0, ze))
        else:
            south = w
    if west is not None:
        w = west
        ent_u = w.L * .5                                  # portal at the middle of the street facade
        specs = row_specs(w, keep=lambda uc: abs(uc - ent_u) < 2.9)
        ops = [Opening(u, v, ww, wh, .18) for (u, v, ww, wh) in specs]
        ops.append(Opening(ent_u - 1.55, gw, 3.1, 2.35, .34))
        m.wall("plaster", w, ops, stone)
        banding(w, ze, win_obs(specs) + [(ent_u - 2.6, ent_u + 2.6, gw - .1, gw + 5.0)])
        for s in specs:
            fac_win(w, *s)
        portal(m, w, ent_u, gw, lod)
    for w in [x for x in (east, south) if x is not None] + north:
        if w.L < 1.2:
            continue
        specs = row_specs(w)
        ops = [Opening(u, v, ww, wh, .18) for (u, v, ww, wh) in specs]
        m.wall("plaster", w, ops, stone)
        banding(w, ze, win_obs(specs))
        for s in specs:
            fac_win(w, *s)
    for w in Bw:
        if w.L < 1.2:
            continue
        n = max(1, round(w.L / 3.4))
        specs = [((k + .5) * w.L / n - .6, gw + 1.6, 1.2, 2.7) for k in range(n)]
        specs += [((k + .5) * w.L / n - .5, gw + 5.6, 1.0, 1.9) for k in range(n)]
        ops = [Opening(u, v, ww, wh, .18) for (u, v, ww, wh) in specs]
        m.wall("plaster", w, ops, stone)
        banding(w, za, win_obs(specs))
        for s in specs:
            fac_win(w, *s)

    # ==================================================================== church gable roof
    o = .35
    bmid = (bmin + bmax) / 2
    A0, A1 = W3(amin - o, bmin - o, ze), W3(amax + o, bmin - o, ze)
    R0, R1 = W3(amin - o, bmid, zr), W3(amax + o, bmid, zr)
    B0, B1 = W3(amax + o, bmax + o, ze), W3(amin - o, bmax + o, ze)
    m.tri("roof_metal", np.array([A0, A1, R1, A0, R1, R0]), None, roofc)
    m.tri("roof_metal", np.array([B0, B1, R0, B0, R0, R1]), None, roofc)
    # gable ends above the eaves
    _tri_out(m, "plaster", [W3(amin, bmin, ze), W3(amin, bmax, ze), W3(amin, bmid, zr)], np.array([-u[0], -u[1], 0.0]), stone)
    _tri_out(m, "plaster", [W3(amax, bmax, ze), W3(amax, bmin, ze), W3(amax, bmid, zr)], np.array([u[0], u[1], 0.0]), stone)
    if lod == 0:                                          # banding courses continue up the gables
        gv = zr - ze
        zb = .30
        while zb + .3 < gv - .45:
            t0, t1 = zb / gv, (zb + .3) / gv
            for e, s in ((amin, -1), (amax, 1)):
                xo = e + s * .055
                qs = [W3(xo, bmin + (bmid - bmin) * t0, ze + zb),
                      W3(xo, bmax - (bmax - bmid) * t0, ze + zb),
                      W3(xo, bmax - (bmax - bmid) * t1, ze + zb + .3),
                      W3(xo, bmin + (bmid - bmin) * t1, ze + zb + .3)]
                if s < 0:
                    qs = qs[::-1]                       # quad must be CCW seen from outside
                m.quad("plaster", qs[0], qs[1], qs[2], qs[3], band)
            zb += 1.32
    m.tube("metal", [R0, R1], .08, 5, _tint(roofc, 1.25))
    if lod == 0:                                          # small cross at the west ridge
        m.tube("metal", [W3(amin - o, bmid, zr), W3(amin - o, bmid, zr + 1.1)], .04, 6, GOLD)
        m.tube("metal", [W3(amin - o, bmid - .3, zr + .72), W3(amin - o, bmid + .3, zr + .72)], .035, 5, GOLD)

    # ==================================================================== parish wing flat roof
    if Br:
        flat_roof(m, _ShimR(Br, Cw, u, v), za - .06, lod, r, parapet=.5, color=DECK, details=False)

    # ==================================================================== bell tower at the street corner
    tc = W(*TOWER_AT)
    ang = math.degrees(math.atan2(u[1], u[0]))
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    hw = TOWER_W / 2
    cor = [(tc[0] + ca * dx - sa * dy, tc[1] + sa * dx + ca * dy)
           for dx, dy in ((-hw, -hw), (hw, -hw), (hw, hw), (-hw, hw))]
    if lod == 0:
        for k in range(4):
            w = Wall(cor[k], cor[(k + 1) % 4], z0, zt)
            if w.L < 1.2:
                continue
            uw, v0 = w.L / 2 - .62, gw + TOWER_H - 7.0    # tall round-arched belfry opening
            m.wall("plaster", w, [Opening(uw, v0, 1.24, 3.5, .26)], stone)
            m.panel("plastic", w, uw - .02, v0 - .02, 1.28, 3.54, -.25, DOOR)
            arch_win(m, w, uw, v0, 1.24, 4.12, lod, frame=TRIM, glass=GLASSC)
            zb = gw + 1.6
            while zb + .3 < TOWER_H - 7.6:
                m.block("plaster", w, 0, zb, w.L, .28, 0, .05, band)
                zb += 1.32
            m.block("plaster", w, -.08, gw + TOWER_H - .62, w.L + .16, .34, 0, .12, TRIM)
    else:
        m.prism("plaster", cor, z0, zt, [], color=stone)
        for k in range(4):
            w = Wall(cor[k], cor[(k + 1) % 4], z0, zt)
            arch_win(m, w, w.L / 2 - .62, gw + TOWER_H - 7.0, 1.24, 4.12, lod, frame=TRIM, glass=GLASSC)
    # cap: setback cornice + pyramidal splet + gold cross
    cor2 = [(tc[0] + ca * dx - sa * dy, tc[1] + sa * dx + ca * dy)
            for dx, dy in ((-hw - .14, -hw - .14), (hw + .14, -hw - .14),
                           (hw + .14, hw + .14), (-hw - .14, hw + .14))]
    m.prism("plaster", cor2, zt, zt + .5, [], color=TRIM)
    apex = (tc[0], tc[1], zt + 3.7)
    for k in range(4):
        p0, p1 = cor2[k], cor2[(k + 1) % 4]
        mx, my = (p0[0] + p1[0]) / 2 - tc[0], (p0[1] + p1[1]) / 2 - tc[1]
        nl = math.hypot(mx, my)
        _tri_out(m, "roof_metal", [(*p0, zt + .5), (*p1, zt + .5), apex],
                 np.array([mx / nl, my / nl, .8]), roofc)
    m.tube("metal", [(tc[0], tc[1], zt + 3.55), (tc[0], tc[1], zt + 4.85)], .045, 6, GOLD)
    m.tube("metal", [(tc[0] - ca * .4, tc[1] - sa * .4, zt + 4.42),
                     (tc[0] + ca * .4, tc[1] + sa * .4, zt + 4.42)], .04, 5, GOLD)

    # ==================================================================== statue of St Joseph (the mapped artwork)
    statue(m, W3(*STATUE_AT, zg + .10), v, lod)


def portal(m, w, cu, gw, lod):
    """Recessed round-arch portal: glazed bay with brown frames at the back of the recess,
    smooth granite columns at the arch springing, entablature with the church name."""
    if lod == 2:
        return
    Rw = 1.55
    if lod == 1:
        m.panel("glass", w, cu - Rw + .05, gw + .05, 2 * Rw - .1, 2.25, .02, GLASSC)
        m.panel("door", w, cu - .95, gw, 1.9, 2.15, .04, DOOR)
        return
    # glazed bay and door leaves at the back of the .34 m deep recess
    m.panel("glass", w, cu - Rw + .05, gw + .03, 2 * Rw - .1, 2.29, -.32, GLASSC)
    m.block("plastic", w, cu - Rw + .05, gw, .12, 2.35, -.31, -.25, FRAME)
    m.block("plastic", w, cu + Rw - .17, gw, .12, 2.35, -.31, -.25, FRAME)
    m.block("plastic", w, cu - Rw + .05, gw + 2.23, 2 * Rw - .1, .12, -.31, -.25, FRAME)
    m.panel("door", w, cu - 1.0, gw + .02, .95, 2.13, -.26, DOOR)
    m.panel("door", w, cu + .05, gw + .02, .95, 2.13, -.26, DOOR)
    m.block("plastic", w, cu - .04, gw + .02, .08, 2.13, -.25, -.23, _tint(FRAME, .8))
    # fanlight over the opening: dark glass with brown spokes, frame band, pale archivolt
    vs, R = gw + 2.35, Rw
    aa = np.linspace(0, math.pi, 9)
    tri = []
    for i in range(8):
        tri += [w.at(cu, vs, .03),
                w.at(cu + R * math.cos(aa[i]), vs + R * math.sin(aa[i]), .03),
                w.at(cu + R * math.cos(aa[i + 1]), vs + R * math.sin(aa[i + 1]), .03)]
    m.tri("glass", np.array(tri), None, GLASSC)
    for t in (math.pi / 4, math.pi / 2, 3 * math.pi / 4):
        m.quad("plastic",
               w.at(cu + .12 * math.cos(t - .03), vs + .12 * math.sin(t - .03), .05),
               w.at(cu + R * math.cos(t - .02), vs + R * math.sin(t - .02), .05),
               w.at(cu + R * math.cos(t + .02), vs + R * math.sin(t + .02), .05),
               w.at(cu + .12 * math.cos(t + .03), vs + .12 * math.sin(t + .03), .05), FRAME)
    ab = np.linspace(0, math.pi, 13)
    for i in range(12):
        m.quad("plastic",
               w.at(cu + R * math.cos(ab[i]), vs + R * math.sin(ab[i]), .05),
               w.at(cu + (R + .13) * math.cos(ab[i]), vs + (R + .13) * math.sin(ab[i]), .05),
               w.at(cu + (R + .13) * math.cos(ab[i + 1]), vs + (R + .13) * math.sin(ab[i + 1]), .05),
               w.at(cu + R * math.cos(ab[i + 1]), vs + R * math.sin(ab[i + 1]), .05), FRAME)
        m.quad("plaster",
               w.at(cu + (R + .15) * math.cos(ab[i]), vs + (R + .15) * math.sin(ab[i]), .05),
               w.at(cu + (R + .33) * math.cos(ab[i]), vs + (R + .33) * math.sin(ab[i]), .05),
               w.at(cu + (R + .33) * math.cos(ab[i + 1]), vs + (R + .33) * math.sin(ab[i + 1]), .05),
               w.at(cu + (R + .15) * math.cos(ab[i + 1]), vs + (R + .15) * math.sin(ab[i + 1]), .05), TRIM)
    # free-standing granite columns with simple capitals at the springing
    for s in (-1, 1):
        ux = cu + s * (Rw + .48)
        m.tube("plastic", [w.at(ux, gw + .16, .34), w.at(ux, gw + 2.28, .34)], .19, 10, GRANITE)
        m.tube("plastic", [w.at(ux, gw + 2.28, .34), w.at(ux, gw + 2.42, .34)], .23, 10, _tint(GRANITE, 1.08))
        m.block("plaster", w, ux - .27, gw + 2.42, .54, .26, .04, .58, TRIM)
        m.block("plastic", w, ux - .25, gw + .02, .50, .16, .04, .56, _tint(GRANITE, .9))
    # entablature above the archivolt with the church name in bronze letters
    vtop = vs + R + .33
    m.block("plaster", w, cu - Rw - .80, vtop + .04, 2 * (Rw + .80), .40, 0, .18, TRIM)
    m.block("plaster", w, cu - Rw - .58, vtop + .44, 2 * (Rw + .58), .16, 0, .28, _tint(TRIM, .96))
    sign_text(m, w, cu - .56, vtop + .13, .17, "СВ. ЙОСИФ", "#6d5a2e", .19)


def statue(m, base, vd, lod):
    """White marble St Joseph with the child on a light granite pedestal."""
    x, y, z = base
    if lod == 2:
        return
    hw = .40
    ped = [(x + dx, y + dy) for dx, dy in ((-hw, -hw), (hw, -hw), (hw, hw), (-hw, hw))]
    m.prism("flat", ped, z - .4, z + .50, [], color=_tint(GRANITE, 1.18))
    if lod == 1:
        m.revolve("flat", [(.28, 0), (.20, .8), (.13, 1.3), (.11, 1.5)], (x, y, z + .5), sides=8, color=MARBLE)
        return
    hw = .33
    slab = [(x + dx, y + dy) for dx, dy in ((-hw, -hw), (hw, -hw), (hw, hw), (-hw, hw))]
    m.prism("flat", slab, z + .50, z + .62, [], color=MARBLE)
    zb = z + .62
    ud = (-vd[1], vd[0])                                 # shoulders square to the viewer axis vd

    def rect(hd_, hu_):
        """Elliptical (octagonal) cross-section around the axis, hd_ along vd, hu_ along ud."""
        pts = []
        for k in range(8):
            a = k * math.pi / 4
            pts.append((x + math.cos(a) * hd_ * vd[0] + math.sin(a) * hu_ * ud[0],
                        y + math.cos(a) * hd_ * vd[1] + math.sin(a) * hu_ * ud[1]))
        return pts

    # robe: flared at the hem, cinched at the waist
    m.revolve("flat", [(.35, 0), (.31, .10), (.26, .32), (.22, .58), (.195, .84), (.175, 1.02), (.165, 1.10)],
              (x, y, zb), sides=10, color=MARBLE)
    # rounded shoulders and chest
    m.prism("flat", rect(.215, .135), zb + 1.02, zb + 1.34, [], color=MARBLE)
    m.prism("flat", rect(.175, .115), zb + 1.34, zb + 1.42, [], color=_tint(MARBLE, .985))
    # neck and head
    m.revolve("flat", [(.07, 0), (.075, .08), (.06, .14)], (x, y, zb + 1.42), sides=8, color=MARBLE)
    m.revolve("flat", [(.02, 0), (.095, .03), (.115, .10), (.105, .18), (.06, .245), (.02, .27)],
              (x, y, zb + 1.54), sides=10, color=MARBLE)
    # the child held on his left arm (towards the north end of the facade)
    cx, cy = x + vd[0] * .27, y + vd[1] * .27
    m.revolve("flat", [(.085, 0), (.10, .10), (.085, .26), (.045, .34)], (cx, cy, zb + 1.02), sides=8, color=MARBLE)
    m.revolve("flat", [(.02, 0), (.055, .03), (.06, .085), (.02, .11)], (cx, cy, zb + 1.34), sides=8, color=MARBLE)


class _ShimR:
    """ring/holes/poly for parts.roofs, in world coordinates."""
    def __init__(s, ring, Cw, u, v):
        s.ring = [tuple(Cw + u * a + v * bb) for a, bb in ring]
        s.holes = []
        s.roof_colour = None

    def poly(s):
        return Polygon(s.ring)

    def main_edge(s):
        return dict(normal=[0., -1.])