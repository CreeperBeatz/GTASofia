"""Катедрален храм "Успение Богородично" (Greek Catholic eparchy cathedral, Krasno Selo).

Data gives 4 volumes tiling a pinwheel plan (355 m2): a 2-level central block
(17.1 x 10.0 m parallelogram, gabled, 6.3 m eaves) and three 1-level arms (3.4 m).
Photos w166213136_2/3 (the church, taken from NW and NE) and _1 (the golden dome
behind the eparchy): white plaster, grey granite plinth, beige stone band, deep
eaves with dark fascia, dark brown tile roofs. The NW end wall of the annex arm
(toward Люлин планина, 14.6 m away) carries the arched portal (moulded arch, dark
timber door, gilded icon semicircle) under a baroque parapet with swept cornices,
quatrefoil roundel and crosses; the white bell tower (chamfered shaft with clock,
octagonal belfry with piers and gold trim, blunt dark cap, cross) rises behind it
over the arm/central junction. A gilded dome on a white drum rises over the
crossing of the central block.

Params: wall_color, roof_color, accent."""
import math
from shapely.geometry import Polygon
from ks import Wall, Opening
from arch.utility import _ccw
from parts.roofs import pitched_roof, Bld
from parts import clutter

C_WHITE = "#e9e7e0"          # sun-faded white plaster, cool in shade
PLINTH = "#8e8a82"         # grey granite ashlar
BAND = "#cfc3a4"           # beige stone band
C_TILE = "#6b564a"           # dark brown-grey tile roof
FASCIA = "#4a3a2c"         # dark wood eaves fascia
WOOD = "#4a3626"           # door
DARK = "#37322a"           # window openings, belfry interior
C_GOLD = "#c8a13c"           # gilded dome, trim bands
C_ICON = "#a8873c"           # muted gilding for door icon / emblem (not the dome)
CONE = "#575049"           # bell tower cone, grey-brown
METAL = "#8f9094"
NW = (-.698, .716)         # outward normal of the portal gable / street side


def _nrm(p, q):
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1
    return (dy / L, -dx / L)


def _walls_of(ring, z0, z1):
    return [(i, Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1)) for i in range(len(ring))]


def _disc(m, mat, w, cu, cv, rad, n, color, segs=14, a0=0.0, a1=2 * math.pi):
    """Flat disc (or half-disc for a0=0, a1=pi) on a wall frame: triangle fan."""
    pts = [w.at(cu, cv, n)] + [w.at(cu + rad * math.cos(a0 + (a1 - a0) * k / segs),
                                            cv + rad * math.sin(a0 + (a1 - a0) * k / segs), n) for k in range(segs + 1)]
    m.tri(mat, [q for k in range(segs) for q in (pts[0], pts[k + 1], pts[k + 2])], color=color)


def _arcband(m, mat, w, cu, cv, r0, r1, a0, a1, n0, n1, color, segs=8):
    """Moulded band following an arc: front face plus inner and outer returns."""
    Q = []
    for k in range(segs):
        ta, tb = a0 + (a1 - a0) * k / segs, a0 + (a1 - a0) * (k + 1) / segs
        p = lambda r, a, n: w.at(cu + r * math.cos(a), cv + r * math.sin(a), n)
        Q += [p(r1, ta, n1), p(r1, tb, n1), p(r0, tb, n1), p(r0, ta, n1)]
        Q += [p(r1, ta, n1), p(r0, ta, n1), p(r0, ta, n0), p(r1, ta, n0)]
        Q += [p(r1, tb, n0), p(r0, tb, n0), p(r0, tb, n1), p(r1, tb, n1)]
    m.tri(mat, Q, color=color)


def _sweep(m, mat, w, pts, h, n0, n1, color):
    """Moulded cornice ribbon along a 2D polyline in wall coords: front band h high plus top/bottom returns."""
    Q = []
    for k in range(len(pts) - 1):
        (ua, va), (ub, vb) = pts[k], pts[k + 1]
        A, B = w.at(ua, va, n1), w.at(ub, vb, n1)
        C, D = w.at(ub, vb + h, n1), w.at(ua, va + h, n1)
        A2, B2 = w.at(ua, va, n0), w.at(ub, vb, n0)
        C2, D2 = w.at(ub, vb + h, n0), w.at(ua, va + h, n0)
        Q += [A, B, C, A, C, D, D, C, C2, D, C2, D2, A2, B2, B, A2, B, A]
    m.tri(mat, Q, color=color)


def _sq(cx, cy, half, rot):
    c, s = math.cos(rot), math.sin(rot)
    return [(cx + u * c - v * s, cy + u * s + v * c) for u, v in ((-half, -half), (half, -half), (half, half), (-half, half))]


def _lantern(m, wp, u, v):
    """Black bracket lantern by the portal (photo _2): iron body, warm lens band, cap."""
    m.block("metal_dark", wp, u - .03, v + .34, .06, .06, .02, .18, DARK)                 # bracket arm
    m.block("metal_dark", wp, u - .13, v, .26, .40, .14, .36, DARK)                       # body
    m.block("lamp", wp, u - .155, v + .05, .31, .14, .12, .38, "#ffe9b8")                 # lens band, 2 cm proud
    m.block("metal_dark", wp, u - .18, v + .40, .36, .05, .10, .40, DARK)                 # cap


def _cham(cx, cy, a, c, ang):
    """Square half-width a with its 4 corners chamfered by c, rotated by ang: 8 vertices CCW."""
    pts = [(a - c, a), (-(a - c), a), (-a, a - c), (-a, -(a - c)), (-(a - c), -a), (a - c, -a), (a, -(a - c)), (a, a - c)]
    cs, sn = math.cos(ang), math.sin(ang)
    return [(cx + u * cs - v * sn, cy + u * sn + v * cs) for u, v in pts]


def oc1(tx, ty, rr):
    return [(tx + rr * math.cos(math.radians(22.5 + 45 * k)), ty + rr * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]


def build(b, m, lod, r, P):
    WHITE = P.get("wall_color", C_WHITE)
    TILE = P.get("roof_color", C_TILE)
    GOLD = P.get("accent", C_GOLD)
    parts = {p["id"]: p for p in b.get("parts") or []}
    zg, z0 = b.zg, b.z0
    gv = zg - z0                                    # ground above the wall base
    zc, za = zg + 6.3, zg + 3.4                     # central / arm eaves
    cen = parts.get("w686393814")
    cring = _ccw(cen["ring"]) if cen else _ccw(b["ring"])
    Ls = [math.dist(cring[i], cring[(i + 1) % len(cring)]) for i in range(len(cring))]
    imax = Ls.index(max(Ls))
    ang = math.atan2(cring[(imax + 1) % len(cring)][1] - cring[imax][1],
                     cring[(imax + 1) % len(cring)][0] - cring[imax][0])
    # portal wall = the NW end wall of the annex arm (16.8 m, toward Люлин планина);
    # the central block's NW gable is interior (the arm is joined to it)
    ap = parts.get("w298906565")
    wp = iw = None
    for i, w in _walls_of(_ccw(ap["ring"]) if ap else [], z0, za):
        n = _nrm(w.p, w.q)
        if n[0] * NW[0] + n[1] * NW[1] > .9 and w.L > 13:
            wp, iw = w, i
    if wp is None:
        wp = max(_walls_of(cring, z0, zc), key=lambda t: t[1].L)[1]
    cu = wp.L / 2
    v0 = gv + .54                                   # door threshold on top of the steps
    vw = gv + 3.4                                   # top of the arm wall in wall coords
    tx, ty = wp.at(cu, 0)[:2]
    tx -= NW[0] * 3.8; ty -= NW[1] * 3.8            # tower axis over the arm/central junction, behind the crown

    if lod >= 2:
        for p in (b.get("parts") or [{"ring": b["ring"], "height": b["height"] - b["min_height"]}]):
            m.prism("flat", _ccw(p["ring"]), z0, zg + p["height"], color=WHITE)
        m.prism("flat", _sq(tx, ty, 2.15, math.degrees(ang)), zc, zg + 18.8, color=WHITE)
        return

    # ---------------------------------------------------------------- bodies + roofs
    # NB: the arm (w298906565) and wedge (w298906559) rings are non-convex zigzags; the
    # hipped-roof path degenerates on them (tris plunge below ground) - gabled works.
    for pid, kind, pitch in (("w686393814", "gabled", 24), ("w298906559", "gabled", 26),
                             ("w298906565", "gabled", 26), ("w686393811", "hipped", 26)):
        p = parts.get(pid)
        if not p: continue
        ring = _ccw(p["ring"]); eave = zg + p["height"]
        pitched_roof(m, Bld(ring, z0=z0, z1=eave, zg=zg), eave, lod, r, kind=kind,
                     pitch=pitch, overhang=.5 if kind == "gabled" else .32, color=TILE, chimneys=0)
    for p in (b.get("parts") or []):
        ring = _ccw(p["ring"]); eave = zg + p["height"]
        for i, w in _walls_of(ring, z0, eave):
            if w.L < 1.2: continue
            n = _nrm(w.p, w.q)
            is_portal = p["id"] == "w298906565" and i == iw and abs(eave - za) < .1
            op = []
            if is_portal:
                op = [Opening(cu - .78, v0, 1.56, 1.95, .20)]          # portal opening
            elif abs(eave - zc) < .1 and w.L > 13 and (abs(n[0] * -.70 + n[1] * .70) > .9 or abs(n[0] * .70 + n[1] * .70) > .9):
                nb = max(1, round(w.L / 4.2))                          # arched windows, long walls
                op = [Opening(w.L * (k + .5) / nb - .7, gv + 1.5, 1.4, 2.3, .14) for k in range(nb)]
            elif eave < zc - .1 and w.L > 2.6 and not (n[0] * NW[0] + n[1] * NW[1] > .9 and w.L > 13):
                nb = max(1, round(w.L / 3.4))
                op = [Opening(w.L * (k + .5) / nb - .55, gv + 1.3, 1.1, 1.5, .12) for k in range(nb)]
            m.wall("plaster", w, op, color=WHITE)
            if is_portal:                                              # plinth and band break around the portal
                m.panel("stone", w, 0, 0, cu - .85, 1.35, .03, PLINTH)
                m.panel("stone", w, cu + .85, 0, w.L - cu - .85, 1.35, .03, PLINTH)
                m.panel("plaster", w, 0, gv + 2.3, cu - 1.0, .8, .02, BAND)
                m.panel("plaster", w, cu + 1.0, gv + 2.3, w.L - cu - 1.0, .8, .02, BAND)
            else:
                m.panel("stone", w, 0, 0, w.L, 1.35, .03, PLINTH)
                m.panel("plaster", w, 0, gv + 2.3, w.L, .8, .02, BAND)
        ro = list(Polygon(ring).buffer(.24, join_style=3).exterior.coords)[:-1]
        rf = list(Polygon(ring).buffer(.28, join_style=3).exterior.coords)[:-1]
        # tops sit below the roof plane at the overhang edge (eave - .24*tan(pitch) ~= -.12) or they poke through
        m.prism("plaster", ro, eave - .52, eave - .20, color=WHITE)
        m.prism("wood", rf, eave - .66, eave - .52, color=FASCIA)
    # arched window fills on the central block
    for p in (b.get("parts") or []):
        if abs(zg + p["height"] - zc) > .1: continue
        for i, w in _walls_of(_ccw(p["ring"]), z0, zc):
            if w.L < 1.2 or w.L < 13: continue
            n = _nrm(w.p, w.q)
            if not (abs(n[0] * -.70 + n[1] * .70) > .9 or abs(n[0] * .70 + n[1] * .70) > .9): continue
            nb = max(1, round(w.L / 4.2))
            for k in range(nb):
                uc, v0w = w.L * (k + .5) / nb, gv + 1.5
                m.panel("glass", w, uc - .7, v0w, 1.4, 2.3, -.10, DARK)
                _disc(m, "glass", w, uc, v0w + 2.3, .7, -.10, DARK, segs=10, a0=0, a1=math.pi)
                _arcband(m, "plaster", w, uc, v0w + 2.3, .70, .92, 0, math.pi, 0, .07, WHITE, segs=8)
                m.block("plaster", w, uc - .92, v0w, .22, 2.3, 0, .07, WHITE)
                m.block("plaster", w, uc + .70, v0w, .22, 2.3, 0, .07, WHITE)
                m.block("stone", w, uc - .85, v0w - .12, 1.7, .12, 0, .10, PLINTH)
    # arm window fills
    for pid in ("w298906559", "w298906565", "w686393811"):
        p = parts.get(pid)
        if not p: continue
        for i, w in _walls_of(_ccw(p["ring"]), z0, zg + 3.4):
            if w.L < 2.6: continue
            if pid == "w298906565" and i == iw and _nrm(w.p, w.q)[0] * NW[0] + _nrm(w.p, w.q)[1] * NW[1] > .9:
                continue                                               # portal wall: no windows
            nb = max(1, round(w.L / 3.4))
            for k in range(nb):
                uc, v0w = w.L * (k + .5) / nb, gv + 1.3
                m.panel("glass", w, uc - .55, v0w, 1.1, 1.5, -.08, DARK)
                m.block("plaster", w, uc - .68, v0w, .13, 1.5, 0, .05, WHITE)
                m.block("plaster", w, uc + .55, v0w, .13, 1.5, 0, .05, WHITE)
                m.block("plaster", w, uc - .68, v0w + 1.5, 1.36, .13, 0, .05, WHITE)
                m.block("stone", w, uc - .65, v0w - .10, 1.3, .10, 0, .08, PLINTH)

    # ---------------------------------------------------------------- portal, on the arm end wall
    for i in range(3):                                          # granite steps
        m.block("stone", wp, cu - 1.6, v0 - .18 * (i + 1), 3.2, .18, 0, .45 + .25 * i, PLINTH)
    m.panel("door", wp, cu - .78, v0, 1.56, 1.95, -.16, WOOD)
    m.block("wood", wp, cu - .04, v0, .08, 1.95, -.16, -.10, WOOD)
    _disc(m, "flat", wp, cu, v0 + 1.95, .76, -.05, DARK, segs=12, a0=0, a1=math.pi)
    _disc(m, "sign", wp, cu, v0 + 1.95, .65, .0, C_ICON, segs=12, a0=0, a1=math.pi)
    _arcband(m, "plaster", wp, cu, v0 + 1.95, .78, .98, 0, math.pi, .02, .12, WHITE, segs=10)
    for s in (-1, 1):                                           # pilasters with cross capitals
        m.block("plaster", wp, cu + (.78 if s > 0 else -1.10), v0, .32, 1.95, 0, .10, WHITE)
        m.block("plaster", wp, cu + (1.10 if s > 0 else -1.46), v0, .36, 1.60, 0, .14, WHITE)
        m.block("plaster", wp, cu + (1.02 if s > 0 else -1.54), v0 + 1.60, .52, .26, 0, .20, WHITE)
        xc = cu + s * 1.28
        m.block("flat", wp, xc - .025, v0 + 1.66, .05, .15, .20, .24, DARK)
        m.block("flat", wp, xc - .09, v0 + 1.71, .18, .05, .20, .24, DARK)
    _disc(m, "metal_dark", wp, cu - 2.9, gv + 2.0, .45, .04, DARK, segs=12)     # icon emblem
    _disc(m, "sign", wp, cu - 2.9, gv + 2.0, .30, .06, C_ICON, segs=12)
    _lantern(m, wp, cu - 2.2, gv + 1.9)
    _lantern(m, wp, cu + 2.2, gv + 1.9)
    for s in (-1, 1):
        m.tube("metal", [wp.at(cu + s * 1.4, gv + .80, .90), wp.at(cu + s * 1.4, gv + .12, 1.30)], .03, 6, METAL)
    # baroque parapet over the portal wall (photo _2): S-swept cornice ribbons meeting a
    # narrow central pediment over the tower, cross pattée + true quatrefoil on the wall
    m.block("stone", wp, cu - 2.32, vw - .03, 4.64, 2.02, .10, .17, "#a59d8d")  # stone reveal so the white pediment reads
    m.panel("plaster", wp, cu - 2.2, vw, 4.4, 1.95, .19, WHITE)               # central pediment, proud of the reveal
    m.block("plaster", wp, cu - 2.28, vw + 1.95, 4.56, .16, .17, .33, WHITE)  # pediment lip
    for s in (-1, 1):
        for (u0, u1, hh) in ((2.2, 2.9, 1.16), (2.9, 3.6, .92), (3.6, 4.3, .62), (4.3, 5.0, .32), (5.0, 5.8, .10)):
            m.block("plaster", wp, cu + min(s * u0, s * u1), vw, abs(u1 - u0), hh, 0, .08, WHITE)
        rib = [(cu + s * u, vw + v) for u, v in ((2.2, 1.38), (2.9, 1.20), (3.6, .94), (4.3, .64), (5.0, .34), (5.8, .12))]
        _sweep(m, "plaster", wp, rib, .24, .06, .30, WHITE)                  # main swept cornice, deep
        _sweep(m, "plaster", wp, [(u, v - .18) for u, v in rib], .10, .06, .16, WHITE)   # fillet under it
        _disc(m, "plaster", wp, cu + s * 5.85, vw + .24, .15, .06, WHITE, segs=10)       # scroll at the end
    xc0 = cu                                                              # cross pattée between arch and quatrefoil
    m.block("flat", wp, xc0 - .035, vw + .02, .07, .53, .10, .16, "#4a443c")
    m.block("flat", wp, xc0 - .15, vw + .28, .30, .07, .10, .16, "#4a443c")
    qv = vw + 1.05                                                      # quatrefoil: beige stone clover plate + dark openings
    for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
        _disc(m, "stone", wp, cu + .34 * math.cos(a), qv + .34 * math.sin(a), .44, .24, BAND, segs=12)
    _disc(m, "stone", wp, cu, qv, .44, .24, BAND, segs=12)
    for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
        _disc(m, "glass", wp, cu + .34 * math.cos(a), qv + .34 * math.sin(a), .24, .30, DARK, segs=10)
    _disc(m, "glass", wp, cu, qv, .22, .30, DARK, segs=10)

    # ---------------------------------------------------------------- bell tower
    rot = math.degrees(ang)
    zt1, zt2 = zg + 15.8, zg + 18.8
    ch = lambda a, c: _cham(tx, ty, a, c, ang)              # chamfered-corner square
    sq = _sq(tx, ty, 2.15, rot)
    if lod == 0:
        m.prism("plaster", ch(2.45, .8), zc - .4, zc + .3, color=WHITE)            # small flashing where the shaft meets the roof
        m.prism("plaster", ch(2.15, .75), zc - 2.5, zt1, color=WHITE)             # shaft
        m.prism("plaster", ch(2.45, .75), zt1 - .45, zt1, color=WHITE)            # shaft cornice
        m.prism("metal", ch(2.50, .75), zt1 - .58, zt1 - .45, color=GOLD)         # gold trim
        oc = lambda rr: [(tx + rr * math.cos(math.radians(22.5 + 45 * k)), ty + rr * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
        m.prism("plaster", oc(2.42), zt1, zt1 + .35, color=WHITE)                 # belfry sill
        m.prism("plaster", oc(2.00), zt1 + .35, zt2, color=DARK)                  # narrow dark core between the piers
        for k in range(8):
            m.box("plaster", (oc(2.30)[k][0], oc(2.30)[k][1], (zt1 + .35 + zt2) / 2), (.38, .38, zt2 - zt1 - .35), rot=22.5 + 45 * k, color=WHITE)
            a = math.radians(45 * k)                                              # mid-face pier: colonnade rhythm like the photo
            m.box("plaster", (tx + 2.13 * math.cos(a), ty + 2.13 * math.sin(a), (zt1 + .35 + zt2) / 2),
                  (.28, .28, zt2 - zt1 - .35), rot=45 * k, color=WHITE)
        m.prism("plaster", oc(2.72), zt2 - .5, zt2, color=WHITE)                  # belfry cornice
        m.prism("metal", oc(2.76), zt2 - .64, zt2 - .5, color=GOLD)
        m.prism("metal", oc(2.92), zt2, zt2 + .12, color=GOLD)                    # dome rim
        m.revolve("roof_metal", [(2.90, 0), (2.72, .30), (2.15, .72), (1.35, 1.05), (.55, 1.25), (.06, 1.35)],
                  (tx, ty, zt2 + .12), sides=8, color=CONE, smooth=False)         # blunt cap, crosses onto the cross
        m.box("metal", (tx, ty, zt2 + 1.87), (.08, .08, .9), rot=rot, color=WHITE)
        m.box("metal", (tx, ty, zt2 + 2.07), (.5, .07, .08), rot=rot, color=WHITE)
        for k in range(8):                                    # clock + oval lights on the shaft
            pass
        faces = [Wall(ch(2.15, .75)[k], ch(2.15, .75)[(k + 1) % 8], zt1 - 4.2, zt1 - .7) for k in range(8)]
        longs = sorted(faces, key=lambda w: -w.L)[:4]
        clocked = False
        for w in longs:
            n = _nrm(w.p, w.q)
            if not clocked and n[0] * NW[0] + n[1] * NW[1] > .9:
                clocked = True
                _disc(m, "metal_dark", w, w.L / 2, 2.7, .68, .03, DARK, segs=16)
                _disc(m, "plaster", w, w.L / 2, 2.7, .58, .06, "#f0efe8", segs=16)
                m.block("flat", w, w.L / 2 - .03, 2.7, .06, .40, .06, .08, DARK)
                m.block("flat", w, w.L / 2 - .02, 2.7, .30, .05, .06, .08, DARK)
            elif abs(n[0] * -.70 + n[1] * .70) > .9 or abs(n[0] * .70 + n[1] * .70) > .9:
                _disc(m, "plaster", w, w.L / 2, 2.7, .38, .03, WHITE, segs=12)
                _disc(m, "glass", w, w.L / 2, 2.7, .27, .05, DARK, segs=12)
    else:
        m.prism("plaster", ch(2.9, .8), zc - .3, zc + 1.3, color=WHITE)
        m.prism("plaster", ch(2.15, .75), zc - 2.5, zt1, color=WHITE)
        m.prism("plaster", oc1(tx, ty, 2.55), zt1, zt2, color=WHITE)
        m.revolve("roof_metal", [(2.90, 0), (1.35, 1.05), (.06, 1.35)], (tx, ty, zt2 + .12), sides=8, color=CONE, smooth=False)
        m.box("metal", (tx, ty, zt2 + 1.87), (.08, .08, .9), rot=rot, color=WHITE)

    # ---------------------------------------------------------------- golden dome over the crossing
    cx, cy = sum(p[0] for p in cring) / 4, sum(p[1] for p in cring) / 4
    for i in range(len(cring)):                                  # nudge 1 m toward the SE gable (unit vector)
        p, q = cring[i], cring[(i + 1) % len(cring)]
        n = _nrm(p, q)
        if n[0] * -NW[0] + n[1] * -NW[1] > .9 and math.dist(p, q) < 13:
            mx, my = (p[0] + q[0]) / 2 - cx, (p[1] + q[1]) / 2 - cy
            L = math.hypot(mx, my) or 1
            cx += mx / L; cy += my / L
            break
    sides = 16 if lod == 0 else 10
    m.revolve("plaster", [(2.05, 0), (2.05, 3.7)], (cx, cy, zc - .2), sides=sides, color=WHITE)   # tall drum, windows above the ridge
    m.revolve("plaster", [(2.20, 0), (2.20, .16)], (cx, cy, zc + 3.34), sides=sides, color=WHITE)
    m.revolve("metal", [(2.28, 0), (2.10, .95), (1.45, 1.75), (.55, 2.35), (.10, 2.62)], (cx, cy, zc + 3.50), sides=sides, color=GOLD)
    m.box("metal", (cx, cy, zc + 6.55), (.08, .08, .8), color=GOLD)
    m.box("metal", (cx, cy, zc + 6.72), (.42, .07, .07), color=GOLD)
    if lod == 0:                                              # drum windows
        for k in range(6):
            a = math.radians(60 * k + 15)
            t = (-math.sin(a), math.cos(a))
            p = (cx + 2.06 * math.cos(a), cy + 2.06 * math.sin(a))
            w = Wall(p, (p[0] + .55 * t[0], p[1] + .55 * t[1]), zc + 2.15, zc + 3.35)
            m.block("plaster", w, .02, 0, .5, 1.2, -.01, .04, WHITE)       # frame
            m.panel("glass", w, .08, .12, .38, .95, .06, DARK)             # glass, 2 cm proud of the frame