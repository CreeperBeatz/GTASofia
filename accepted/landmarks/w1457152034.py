# National Assembly of Bulgaria (Народно събрание), пл. Народно събрание 2.
# The 1930s parliament palace on its mapped zigzag ring. The main facade (the
# south-west end cap, data edge 53) carries the central risalit with three
# arched wooden doors, the inscription "СЪЕДИНЕНИЕТО ПРАВИ СИЛАТА" on a frieze
# and, above the eaves, a semicircular pediment with a bronze emblem; a raised
# attic block with four dark-green corner cupolas and urns crowns it. The two
# long sides run two window rows with pedimented ground-floor windows over a
# stone plinth; a gilded rotunda dome peeks over the north-west wing.
# Photos: cityphotos/w1457152034_1,3,4,5.
#
#   build(b, m, lod, r, P) -> None
# Self-contained: no imports from other gen/cells or gen/landmarks files.

import math

from shapely.geometry import Polygon

from ks import Opening
from ks.mesh import Wall
from arch.utility import _ccw, _tint

PLASTER = "#ddd6c4"          # sun-faded cream plaster
TRIM = "#efe9da"             # painted trim: cornices, pilasters, pediments
BASE = "#a9a294"             # stone plinth and stair
GLASS = "#2c343c"            # dark window openings (photos show voids)
DOOR = "#6b4a2c"             # warm brown portal doors
DOOR_D = "#4e3620"
BRONZE = "#5c4a26"           # emblem
COPPER = "#5f8d7c"           # dark green copper cupola domes
GOLD = "#c9a13b"             # gilded rotunda dome
ROOF = "#57534d"
INK = "#33302a"              # inscription letters

H_EAVES = 8.7                # eaves of the main block above b.zg
H_PAR = 0.95                 # parapet above the eaves
H_BLOCK = 11.7               # top of the raised attic block above b.zg
U_STEP = 4.21                # first facade step behind the risalit face
U_WING = U_STEP + 2.6        # second facade step (the wings beside the risalit)
RIS_W = 15.4                 # risalit width along the facade
BLK_W = 28.0                 # raised attic block width
BLK_D = 12.0                 # its depth
BAY = 4.6                    # window bay spacing

# --------------------------------------------------------------- stroke letters
# squared Cyrillic caps, strokes in a 0.62 x 1.0 box (as cut in the frieze)
GLYPHS = {
    " ": [],
    "С": [(0, .98, .56, .98), (0, .02, 0, .98), (0, .02, .56, .02)],
    "Ъ": [(0, .98, .30, .98), (.15, .98, .15, .02),
          (.30, .02, .30, .98), (.30, .98, .62, .98), (.62, .98, .62, .02),
          (.62, .02, .30, .02), (.30, .50, .62, .50)],
    "Е": [(0, .02, 0, .98), (0, .98, .56, .98), (0, .5, .44, .5),
          (0, .02, .56, .02)],
    "Д": [(.10, .20, .52, .20), (.52, .20, .52, .80), (.52, .80, .10, .80),
          (.10, .80, .10, .20), (.06, .02, .06, .20), (.56, .02, .56, .20),
          (.00, .02, .62, .02)],
    "И": [(0, .02, 0, .98), (.62, .02, .62, .98), (0, .02, .62, .98)],
    "Н": [(0, .02, 0, .98), (.62, .02, .62, .98), (0, .5, .62, .5)],
    "Т": [(0, .98, .62, .98), (.31, .98, .31, .02)],
    "О": [(.14, .02, .48, .02), (.48, .02, .62, .18), (.62, .18, .62, .80),
          (.62, .80, .48, .98), (.48, .98, .14, .98), (.14, .98, .00, .80),
          (.00, .80, .00, .18), (.00, .18, .14, .02)],
    "П": [(0, .02, 0, .98), (0, .98, .56, .98), (.56, .98, .56, .02)],
    "Р": [(0, .02, 0, .98), (0, .98, .52, .98), (.52, .98, .52, .50),
          (0, .50, .52, .50)],
    "А": [(0, .02, .31, .98), (.31, .98, .62, .02), (.12, .36, .50, .36)],
    "В": [(0, .02, 0, .98), (0, .98, .50, .98), (.50, .98, .50, .50),
          (0, .50, .50, .50), (.50, .50, .50, .02), (0, .02, .50, .02)],
    "Л": [(0, .02, 0, .98), (0, .98, .50, .98), (.50, .98, .62, .02)],
}
ADV = .78


def _text(m, w, u, v, h, s, color, n0, n1):
    """Stroke-letter text on wall w, baseline at v; returns width used."""
    t = .16 * h
    x = 0.0
    for ch in s:
        if ch == " ":
            x += .40 * h
            continue
        for x0, y0, x1, y1 in GLYPHS[ch]:
            _seg(m, w, u + x + x0 * h, v + y0 * h, u + x + x1 * h, v + y1 * h,
                 t, n0, n1, color)
        x += ADV * h
    return x


def _seg(m, w, x0, y0, x1, y1, t, n0, n1, color):
    """One stroke as a thin solid box on wall w, from n0 to n1 outwards."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    px, py = -dy / L * t / 2, dx / L * t / 2
    A, B, C, D = (x0 + px, y0 + py), (x1 + px, y1 + py), (x1 - px, y1 - py), (x0 - px, y0 - py)
    lo = [w.at(A[0], A[1], n0), w.at(B[0], B[1], n0), w.at(C[0], C[1], n0), w.at(D[0], D[1], n0)]
    hi = [w.at(A[0], A[1], n1), w.at(B[0], B[1], n1), w.at(C[0], C[1], n1), w.at(D[0], D[1], n1)]
    ctr = _mid(lo + hi)
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        q = [lo[i] if i < 4 else hi[i - 4] for i in f]
        n = _cross(_sub(q[1], q[0]), _sub(q[2], q[0]))
        if _dot(n, _sub(_mid(q), ctr)) < 0:
            q = q[::-1]
        m.quad("plastic", q[0], q[1], q[2], q[3], color)


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _mid(q):
    n = len(q)
    return (sum(p[0] for p in q) / n, sum(p[1] for p in q) / n, sum(p[2] for p in q) / n)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


# ------------------------------------------------------------------ small parts
def _win(m, w, u, v, ww, wh, lod, ped=0):
    """Window: recessed glass, frame, sill; ped 1 = triangle, 2 = segmental head."""
    m.panel("flat", w, u, v, ww, wh, -.14, _tint(GLASS, .95))
    if lod:
        return
    m.block("plastic", w, u - .10, v - .05, .10, wh + .10, -.02, .06, TRIM)
    m.block("plastic", w, u + ww, v - .05, .10, wh + .10, -.02, .06, TRIM)
    m.block("plastic", w, u - .12, v + wh, ww + .24, .10, -.02, .07, TRIM)
    if ped == 1:                                    # triangular pediment
        m.block("plastic", w, u - .26, v + wh + .10, ww + .52, .09, -.02, .09, TRIM)
        m.tri("plastic", [w.at(u - .26, v + wh + .19, .04), w.at(u + ww / 2, v + wh + .52, .04),
                          w.at(u + ww + .26, v + wh + .19, .04)], None, _tint(TRIM, .97))
    elif ped == 2:                                  # segmental head
        cu = u + ww / 2
        for k in range(8):
            a0, a1 = math.pi * k / 8, math.pi * (k + 1) / 8
            r0, r1 = ww / 2 + .24, ww / 2 + .08
            m.quad("plastic",
                   w.at(cu + r0 * math.cos(a0), v + wh + .10 + .30 * math.sin(a0), .05),
                   w.at(cu + r0 * math.cos(a1), v + wh + .10 + .30 * math.sin(a1), .05),
                   w.at(cu + r1 * math.cos(a1), v + wh + .10 + .30 * math.sin(a1) * .82, .05),
                   w.at(cu + r1 * math.cos(a0), v + wh + .10 + .30 * math.sin(a0) * .82, .05),
                   _tint(TRIM, .96))
    m.block("plastic", w, u - .14, v - .10, ww + .28, .10, -.02, .10, _tint(TRIM, .94))


def _urn(m, x, y, z, s=1.0, col=TRIM, seg=8):
    prof = [(.14 * s, 0), (.19 * s, .12 * s), (.12 * s, .26 * s), (.20 * s, .5 * s),
            (.25 * s, .68 * s), (.12 * s, .82 * s), (.17 * s, .9 * s), (.04 * s, 1.0 * s),
            (0, 1.06 * s)]
    m.revolve("plastic", prof, (x, y, z), seg, col)


def _cupola(m, x, y, z, lod, rot=0.0):
    """Corner turret with a dark-green copper dome and spike."""
    m.box("plastic", (x, y, z + .75), (2.1, 2.1, 1.5), rot, TRIM)
    m.box("plastic", (x, y, z + 1.62), (2.4, 2.4, .24), rot, _tint(TRIM, .95))
    prof = [(1.25, 0), (1.3, .35), (1.05, 1.0), (.55, 1.7), (.12, 2.1), (.02, 2.2)]
    m.revolve("metal", prof, (x, y, z + 1.74), 12 if lod < 1 else 8, COPPER)
    m.tube("metal", [(x, y, z + 3.9), (x, y, z + 5.1)], .045, 6, "#4c4a45")
    m.revolve("metal", [(.02, 0), (.14, .1), (.02, .22)], (x, y, z + 5.1), 8, COPPER)


def _circle(x, y, r, n):
    return [(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n))
            for k in range(n)]


# ------------------------------------------------------------------------ build
def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    holes = b.holes or []
    z0, zg = b.z0, b.zg
    ze = zg + H_EAVES
    wc = P.get("wall_color") or PLASTER
    if lod == 2:
        m.prism("flat", ring, z0, ze, holes, color=wc, top_mat="flat", top_color=ROOF)
        m.prism("flat", ring, ze, ze + .5, holes, color=_tint(wc, .97),
                top_mat="flat", top_color=ROOF)
        return

    # --- local frame: u along the facade normal (0 at the risalit face),
    #     v across the facade; the (u,v) frame is left-handed, so boxes that
    #     face outwards run clockwise in it.
    ent = {e["edge"]: (float(e["at"]), e["kind"]) for e in (b.get("entrances") or [])}
    main_i = next((i for i, (a, k) in ent.items() if k == "main"), None)
    if main_i is not None:
        p, q = ring[main_i], ring[(main_i + 1) % len(ring)]
        nf = (float(Wall(p, q, 0, 1).n[0]), float(Wall(p, q, 0, 1).n[1]))
    else:
        nf = (0.0, -1.0)
    e1 = (nf[1], -nf[0])                       # long-side outward normal
    if e1[0] + e1[1] < 0:
        e1 = (-e1[0], -e1[1])
    ur = [p[0] * nf[0] + p[1] * nf[1] for p in ring]
    u0 = max(ur)                               # u = u0 - ur: 0 at the risalit face, growing inward
    vr = [p[0] * e1[0] + p[1] * e1[1] for p in ring]
    v0 = min(vr)

    def pt(u, v, z):
        a, bb = u0 - u, v + v0
        return (nf[0] * a + e1[0] * bb, nf[1] * a + e1[1] * bb, z)

    if main_i is not None:
        mx = (ring[main_i][0] + ring[(main_i + 1) % len(ring)][0]) / 2
        my = (ring[main_i][1] + ring[(main_i + 1) % len(ring)][1]) / 2
        ve = mx * e1[0] + my * e1[1] - v0
    else:
        ve = (max(vr) - min(vr)) / 2
    ang = math.degrees(math.atan2(e1[1], e1[0]))

    walls = [Wall(ring[i], ring[(i + 1) % len(ring)], z0, ze) for i in range(len(ring))]

    def cls(w):
        if _dot((w.n[0], w.n[1], 0.0), (nf[0], nf[1], 0.0)) > .97:
            return "facade"
        if _dot((w.n[0], w.n[1], 0.0), (nf[0], nf[1], 0.0)) < -.97:
            return "rear"
        if abs(_dot((w.n[0], w.n[1], 0.0), (e1[0], e1[1], 0.0))) > .97:
            return "side"
        return "corner"

    risalit_i = main_i
    eu_ris = ent[main_i][0] if main_i is not None else 0.0

    gv = zg - z0                       # ground floor level above the wall base
    v_gf, h_gf = gv + .95, 3.0         # ground-floor windows
    v_uf, h_uf = gv + 4.95, 2.5        # upper row
    v_at, h_at = gv + 7.55, .85        # attic slits

    # ---- the mass: ring walls with openings
    for i, w in enumerate(walls):
        c = cls(w)
        col = wc if i % 4 else _tint(wc, .97)
        ops, wins, slits = [], [], []
        if c == "facade" and i == risalit_i:
            for du in (-4.7, 0.0, 4.7):
                ops.append(Opening(eu_ris + du - 1.18, gv, 2.36, 4.5, .2))
            for du in (-5.4, -1.8, 1.8, 5.4):
                ops.append(Opening(eu_ris + du - .55, v_at, 1.1, h_at, .16))
                slits.append((eu_ris + du - .55, v_at, 1.1, h_at))
            m.wall("plaster", w, ops, col)
            for (su, sv, sw, sh) in slits:
                m.panel("flat", w, su, sv, sw, sh, -.14, _tint(GLASS, 1.05))
            continue
        if w.L > 1.2 and c in ("facade", "side"):
            n = max(1, round(w.L / BAY))
            s = w.L / n
            for k in range(n):
                uu = k * s + (s - 2.2) / 2
                if uu < .3 or uu + 2.2 > w.L - .3:
                    continue
                ops.append(Opening(uu, v_gf, 2.2, h_gf, .16))
                wins.append((uu, v_gf, 2.2, h_gf, 1 if k % 2 else 2))
                ops.append(Opening(uu + .1, v_uf, 2.0, h_uf, .16))
                wins.append((uu + .1, v_uf, 2.0, h_uf, 0))
                if c == "facade" or k % 2 == 0:
                    ops.append(Opening(uu + .5, v_at, 1.2, h_at, .16))
                    slits.append((uu + .5, v_at, 1.2, h_at))
        elif w.L > 1.2 and c == "rear":
            n = max(1, round(w.L / BAY))
            s = w.L / n
            for k in range(n):
                uu = k * s + (s - 2.0) / 2
                ops.append(Opening(uu, v_uf, 2.0, h_uf, .16))
                wins.append((uu, v_uf, 2.0, h_uf, 0))
        m.wall("plaster", w, ops, col)
        for (uu, vv, ww, wh, ped) in wins:
            _win(m, w, uu, vv, ww, wh, lod, ped)
        for (su, sv, sw, sh) in slits:
            m.panel("flat", w, su, sv, sw, sh, -.14, _tint(GLASS, 1.05))

    # ---- portals on the risalit: leaves, fanlights, arch band, pilasters
    if main_i is not None:
        w = walls[main_i]
        for du in (-4.7, 0.0, 4.7):
            u = eu_ris + du
            m.panel("door", w, u - 1.18, gv + .05, 2.36, 3.2, -.16, DOOR_D)
            for sgn in (-1, 1):                       # two leaves each
                m.panel("door", w, u + sgn * .6 - .55, gv + .1, 1.1, 3.0, -.13, DOOR)
                m.panel("flat", w, u + sgn * .6 - .42, gv + 1.7, .84, 1.2, -.12,
                        _tint(GLASS, 1.2))
            m.panel("flat", w, u - 1.18, gv + 3.25, 2.36, 1.25, -.16,
                    _tint(wc, 1.0))               # fan spandrels read as wall
            fan = [(u + 1.12 * math.cos(math.pi - math.pi * k / 8),
                    gv + 3.3 + 1.12 * math.sin(math.pi - math.pi * k / 8))
                   for k in range(9)]
            pts = [w.at(u, gv + 3.3, -.13)] + [w.at(*f) for f in fan]
            for k in range(1, 9):
                m.tri("flat", [pts[0], pts[k], pts[k + 1]], None, _tint(GLASS, 1.25))
            for k in range(10) if lod < 1 else ():   # arch band
                a0, a1 = math.pi * k / 10, math.pi * (k + 1) / 10
                m.quad("plastic",
                       w.at(u + 1.18 * math.cos(a0), gv + 3.3 + 1.18 * math.sin(a0), .05),
                       w.at(u + 1.18 * math.cos(a1), gv + 3.3 + 1.18 * math.sin(a1), .05),
                       w.at(u + 1.34 * math.cos(a1), gv + 3.3 + 1.34 * math.sin(a1), .05),
                       w.at(u + 1.34 * math.cos(a0), gv + 3.3 + 1.34 * math.sin(a0), .05),
                       _tint(TRIM, .96))
        for pu in (-RIS_W / 2 + .5, -2.35, 2.35, RIS_W / 2 - .5):
            m.block("plastic", w, eu_ris + pu - .35, gv, .7, 6.3, -.02, .28, TRIM)
            if lod < 1:
                m.block("plastic", w, eu_ris + pu - .5, gv + 6.3, 1.0, .22,
                        -.02, .34, TRIM)
        # inscription frieze
        m.block("plastic", w, eu_ris - 5.3, gv + 6.55, 10.6, .8, -.02, .14,
                _tint(TRIM, .98))
        if lod < 1:
            _text(m, w, eu_ris - 4.35, gv + 6.72, .46,
                  "СЪЕДИНЕНИЕТО ПРАВИ СИЛАТА", INK, .16, .22)

    # ---- plinth, cornice and parapet along every wall
    for i, w in enumerate(walls):
        if w.L < (1.2 if lod else .3):
            continue
        m.block("stone", w, 0, 0, w.L, 1.05, -.02, .10, BASE)
        m.block("plastic", w, 0, ze - z0 - .55, w.L, .30, -.02, .30, _tint(TRIM, .95))
        if lod < 1:
            m.block("plastic", w, 0, ze - z0 - .25, w.L, H_PAR + .25, -.02, .15,
                    _tint(wc, .97))
            m.block("plastic", w, 0, ze - z0 + H_PAR - .12, w.L, .12, -.02, .27, TRIM)
    m.polygon("roof_bitumen", ring, ze, holes, ROOF)

    # ---- raised attic block over the risalit (clockwise in the left-handed
    #      (u,v) frame so its walls face outwards)
    bu0, bu1 = U_STEP - .26, U_STEP - .26 + BLK_D
    bv0, bv1 = ve - BLK_W / 2, ve + BLK_W / 2
    A, B, C, D = pt(bu0, bv0, 0), pt(bu1, bv0, 0), pt(bu1, bv1, 0), pt(bu0, bv1, 0)
    bw = [Wall(A[:2], D[:2], ze, zg + H_BLOCK), Wall(D[:2], C[:2], ze, zg + H_BLOCK),
          Wall(C[:2], B[:2], ze, zg + H_BLOCK), Wall(B[:2], A[:2], ze, zg + H_BLOCK)]
    for w in bw:
        m.wall("plaster", w, (), wc)
    m.polygon("roof_bitumen", [(p[0], p[1]) for p in (A, D, C, B)],
              zg + H_BLOCK, (), ROOF)
    for w in (bw[0], bw[2]):
        vb = H_BLOCK - H_EAVES                    # attic height above the wall base
        m.block("plastic", w, 0, vb - .5, w.L, .26, -.02, .3, TRIM)
        m.block("plastic", w, 0, vb - .24, w.L, .24, -.02, .16, _tint(wc, .97))
    for cu, cv in ((bu0 + 1.2, bv0 + 1.1), (bu0 + 1.2, bv1 - 1.1),
                   (bu1 - 1.2, bv0 + 1.1), (bu1 - 1.2, bv1 - 1.1)):
        x, y, _z = pt(cu, cv, 0)
        _cupola(m, x, y, zg + H_BLOCK, lod, ang)

    # ---- risalit above the eaves: front wall, returns, pediment, urns
    ru0, ru1 = ve - RIS_W / 2, ve + RIS_W / 2
    fw = Wall(pt(0, ru0, 0)[:2], pt(0, ru1, 0)[:2], ze, zg + H_BLOCK)
    r1 = Wall(pt(bu0, ru0, 0)[:2], pt(0, ru0, 0)[:2], ze, zg + H_BLOCK)
    r2 = Wall(pt(0, ru1, 0)[:2], pt(bu0, ru1, 0)[:2], ze, zg + H_BLOCK)
    for w in (fw, r1, r2):
        m.wall("plaster", w, (), _tint(wc, 1.02))
    m.polygon("roof_bitumen",
              [(pt(0, ru0, 0)[0], pt(0, ru0, 0)[1]), (pt(0, ru1, 0)[0], pt(0, ru1, 0)[1]),
               (pt(bu0, ru1, 0)[0], pt(bu0, ru1, 0)[1]),
               (pt(bu0, ru0, 0)[0], pt(bu0, ru0, 0)[1])],
              zg + H_BLOCK, (), ROOF)
    m.block("plastic", fw, 0, H_BLOCK - H_EAVES - .5, fw.L, .26, -.02, .32, TRIM)
    pr = 6.3
    pz = zg + H_BLOCK - .02
    arc = [(ve + pr * math.cos(math.pi * k / 14), pz + pr * .5 * math.sin(math.pi * k / 14))
           for k in range(15)]
    c0 = pt(-.12, ve, pz)
    for k in range(14):                            # tympanum fan
        m.tri("plastic", [c0, pt(-.12, arc[k][0], arc[k][1]),
                          pt(-.12, arc[k + 1][0], arc[k + 1][1])], None,
              _tint(TRIM, .99))
    for k in range(14):                            # rim standing .22 proud
        m.quad("plastic", pt(.0, arc[k][0], arc[k][1]), pt(.0, arc[k + 1][0], arc[k + 1][1]),
               pt(-.22, arc[k + 1][0], arc[k + 1][1]), pt(-.22, arc[k][0], arc[k][1]),
               _tint(TRIM, .93))
    if lod < 1:                                    # bronze emblem
        x, y, _z = pt(-.16, ve, pz + pr * .30)
        m.box("metal", (x, y, _z), (2.2, .18, 1.4), ang, BRONZE)
    for sgn in (-1, 1):
        for du in (7.1, 8.9):
            x, y, _z = pt(bu0 - .15, ve + sgn * du, 0)
            _urn(m, x, y, zg + H_BLOCK, 1.05, TRIM, 8 if lod < 1 else 6)
    # flagpole and flag
    fz = pz + pr * .5
    m.tube("metal", [pt(-.3, ve, fz), pt(-.3, ve, fz + 3.0)], .05, 6)
    for k, fc in enumerate(("#e8e6df", "#2a7d4f", "#c03a30")):
        m.quad("plastic", pt(-.32, ve, fz + 2.9 - k * .26),
               pt(-.32, ve + 1.35, fz + 2.85 - k * .26),
               pt(-.32, ve + 1.35, fz + 2.64 - k * .26),
               pt(-.32, ve, fz + 2.69 - k * .26), fc)

    # ---- broad stair down to the square
    n_st, drop = 8, 1.5
    for k in range(n_st):
        top = zg - drop * (k + 1) / n_st
        u_a, u_b = -(k + 1) * .34, -k * .34
        c = pt((u_a + u_b) / 2, ve, (top + z0 + .1) / 2)
        m.box("stone", c, (13.0, .34, top - z0 - .1), ang, _tint(BASE, .97))
    for sgn in (-1, 1):
        c = pt(-1.5, ve + sgn * 7.0, (zg + .9 + z0) / 2)
        m.box("stone", c, (1.1, 2.6, zg + .9 - z0), ang, BASE)

    # ---- gilded rotunda over the north-west wing, kept inside the footprint
    poly = Polygon(ring)
    ru, rv, rr = 25.0, 8.0, 4.5
    for _try in range(10):
        if poly.contains(Polygon(_circle(*_loc(poly, nf, e1, u0, v0, ru, rv), rr, 12))):
            break
        rv += 2.0
    x, y, _z = pt(ru, rv, 0)
    n_seg = 16 if lod < 1 else 12
    m.prism("plaster", _circle(x, y, rr, n_seg), ze - .2, zg + 9.8, (), color=wc)
    m.prism("plastic", _circle(x, y, rr + .4, n_seg), zg + 9.8, zg + 10.1, (), color=TRIM)
    m.revolve("metal", [(.02, 0), (2.2, .25), (4.5, 1.1), (4.6, 1.9), (3.4, 2.9),
                        (1.2, 3.45), (.02, 3.6)], (x, y, zg + 10.1), n_seg, GOLD)
    m.tube("metal", [(x, y, zg + 13.6), (x, y, zg + 14.7)], .06, 6, GOLD)


def _loc(poly, nf, e1, u0, v0, u, v):
    """local (u,v) -> world xy (same mapping as pt)."""
    a, bb = u0 - u, v + v0
    return (nf[0] * a + e1[0] * bb, nf[1] * a + e1[1] * bb)