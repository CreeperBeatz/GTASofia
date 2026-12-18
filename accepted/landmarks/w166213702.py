"""Church "St. George the Victorious" (w166213702), Krasno Selo.

A small Baroque-revival Orthodox church (1930s): white plastered nave, three
apsidal bulges at the east end, a west facade with a pedimented porch, icon
panel, clover window and a curved gable parapet, and FOUR dark oxidised-copper
domes on octagonal drumms with arched openings: two corner towers flanking the
west facade, the big crossing dome, and a smaller one over the central apse.
Blind arcades with roundels run under the cornice on every face; pilasters
divide the side walls, which each carry a pedimented side porch and a group of
three tall lancet windows near the apses.

Params: wall_color, accent (cross/dome tint), roof_color.
"""
import math
import numpy as np
from ks import Wall

# ---- colours (muted, weathered; photos 1-4)
PLASTER = "#e9e4d6"
PLASTER_T = ["#e9e4d6", "#e3dece", "#ede8db", "#dfd9c9"]
TRIM = "#f4f1e6"          # surrounds, pilasters, cornices
SHADOW = "#d3cebf"        # recessed blind-arch panels
PLINTH = "#8e8a80"        # grey stone base
ROOF = "#4b4842"
DOME = "#455046"          # dark oxidised copper
CROSSC = "#2e312d"
DOOR = "#4a3428"
GLASSC = "#252a2c"
ICON_R = "#7a2e28"
GOLD = "#c9a227"
BOARD = "#c9c5b8"
STONE_T = "#d9d4c6"

EG = 10.6                 # eaves above zg


# ---------------------------------------------------------------- helpers
def _fan(m, w, uc, vc, r, n, color, mat="plaster", a0=0.0, a1=math.pi, seg=8):
    """Disc/arc triangle fan in the wall plane, normal pointing out (+n)."""
    pts = [w.at(uc, vc, n)]
    for t in np.linspace(a0, a1, seg + 1):
        pts.append(w.at(uc + r * math.cos(t), vc + r * math.sin(t), n))
    for i in range(1, len(pts) - 1):
        m.tri(mat, [pts[0], pts[i], pts[i + 1]], None, color)


def _disc(m, w, uc, vc, r, n, color, mat="plaster"):
    _fan(m, w, uc, vc, r, n, color, mat, 0.0, 2 * math.pi, 10)


def _arch(m, w, u, v, wd, h, n, color, mat="plaster"):
    """Solid arch shape (rect + half-disc top) on the wall plane."""
    r = wd / 2
    if h > r:
        m.panel(mat, w, u, v, wd, h - r, n, color)
    _fan(m, w, u + r, v + h - r, r, n, color, mat)


def _awin(m, w, u, v, wd, h, mull=True, det=True):
    """Arched window: white surround band + dark glass in front + sill."""
    if not det:
        _arch(m, w, u, v, wd, h, .02, GLASSC, "glass")
        return
    _arch(m, w, u - .13, v - .06, wd + .26, h + .13, .025, TRIM)
    _arch(m, w, u, v, wd, h, .05, GLASSC, "glass")
    if mull and h > 1.6:
        m.block("plaster", w, u + wd / 2 - .03, v, .06, h - wd / 2, .05, .08, TRIM)
    m.block("stone", w, u - .2, v - .14, wd + .4, .14, 0, .12, STONE_T)


def _barch(m, w, u, v, wd, h, roundel=True, det=True):
    """Blind arcade arch: shadowed panel + white keystone + roundel above."""
    _arch(m, w, u, v, wd, h, .02, SHADOW)
    if not det:
        return
    m.block("plaster", w, u + wd / 2 - .09, v + h - .3, .18, .3, .02, .07, TRIM)
    if roundel:
        _disc(m, w, u + wd / 2, v + h + .14, .08, .03, TRIM)


def _tri_prism(m, w, pts, n0, n1, color, mat="plaster"):
    """Solid triangular prism on the wall plane (pediments). pts CCW in (u,v)."""
    A = [w.at(u, v, n1) for u, v in pts]
    B = [w.at(u, v, n0) for u, v in pts]
    m.tri(mat, [A[0], A[1], A[2]], None, color)
    m.tri(mat, [B[0], B[2], B[1]], None, color)
    for i in range(3):
        j = (i + 1) % 3
        m.tri(mat, [A[i], B[i], B[j]], None, color)
        m.tri(mat, [A[i], B[j], A[j]], None, color)


def _gable(m, w, u0, u1, hgt, thick, color, mat="plaster"):
    """Curved Baroque gable parapet: extruded segmental-arch outline."""
    W = u1 - u0
    um = (u0 + u1) / 2
    hb = hgt * .34
    pts = [(u0, 0), (u1, 0), (u1, hb)]
    for t in np.linspace(0, math.pi, 9)[1:-1]:
        pts.append((um + (W / 2) * math.cos(t), hb + (hgt - hb) * math.sin(t)))
    pts += [(u0, hb)]
    A = [w.at(u, v, thick / 2) for u, v in pts]
    B = [w.at(u, v, -thick / 2) for u, v in pts]
    ca, cb = w.at(um, hgt * .3, thick / 2), w.at(um, hgt * .3, -thick / 2)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        m.tri(mat, [ca, A[i], A[j]], None, color)
        m.tri(mat, [cb, B[j], B[i]], None, color)
        m.tri(mat, [A[i], B[i], B[j]], None, color)
        m.tri(mat, [A[i], B[j], A[j]], None, color)


def _cross(m, x, y, z, h, ang, color=CROSSC):
    """Orthodox cross: bars along (cos ang, sin ang), slanted footbar."""
    dx, dy = math.cos(ang), math.sin(ang)
    m.tube("metal_dark", [(x, y, z), (x, y, z + h)], .045, sides=6, color=color)
    for frac, half in ((.76, .16), (.52, .23)):
        m.tube("metal_dark", [(x - dx * half * h, y - dy * half * h, z + frac * h),
                              (x + dx * half * h, y + dy * half * h, z + frac * h)], .034, sides=6, color=color)
    m.tube("metal_dark", [(x - dx * .2 * h, y - dy * .2 * h, z + .3 * h),
                          (x + dx * .2 * h, y + dy * .2 * h, z + .13 * h)], .03, sides=6, color=color)


def _dome(m, cx, cy, z, r, h, color, sides=14):
    prof = [(.99 * r, 0), (.97 * r, .22 * h), (.88 * r, .5 * h), (.68 * r, .78 * h),
            (.38 * r, .94 * h), (.1 * r, h), (0, h * 1.02)]
    m.revolve("roof_metal", prof, (cx, cy, z), sides=sides, color=color)


def _drum(m, cx, cy, z, R, h, wallcol, open_w=True, sides=8):
    """Octagonal drum with arched openings, pilasters and a cornice."""
    a0 = math.pi / 8
    ring = [(cx + R * math.cos(a0 + k * 2 * math.pi / sides), cy + R * math.sin(a0 + k * 2 * math.pi / sides))
            for k in range(sides)]
    rb = [(cx + R * 1.12 * math.cos(a0 + k * 2 * math.pi / sides), cy + R * 1.12 * math.sin(a0 + k * 2 * math.pi / sides))
          for k in range(sides)]
    m.prism("plaster", rb, z - .25, z + .12, top=False, color=STONE_T)      # base moulding
    m.prism("plaster", ring, z, z + h, top=True, color=wallcol)
    rc = [(cx + R * 1.14 * math.cos(a0 + k * 2 * math.pi / sides), cy + R * 1.14 * math.sin(a0 + k * 2 * math.pi / sides))
          for k in range(sides)]
    m.prism("plaster", rc, z + h, z + h + .24, top=True, color=TRIM)          # cornice
    if not open_w:
        return
    fw = 2 * R * math.sin(math.pi / sides)
    oh = h * .62
    for k in range(sides):
        p, q = ring[k], ring[(k + 1) % sides]
        w = Wall(p, q, z + .3, z + h - .1)
        ow = fw * .5
        _arch(m, w, (fw - ow) / 2, .12, ow, oh - .3, .02, GLASSC, "glass")
        m.block("plaster", w, 0, 0, .13, w.H, .0, .06, TRIM)
        m.block("plaster", w, fw - .13, 0, .13, w.H, .0, .06, TRIM)


def _porch(m, w, uc, wide, deep, col_wall, vz, door_w=1.7, det=True):
    """Pedimented porch: piers, entablature, pediment, columns, recessed door, steps."""
    hw = wide / 2
    m.block("plaster", w, uc - hw, vz, .5, 4.3, 0, deep, col_wall)
    m.block("plaster", w, uc + hw - .5, vz, .5, 4.3, 0, deep, col_wall)
    m.block("plaster", w, uc - hw - .12, vz + 4.3, wide + .24, .55, 0, deep + .1, TRIM)
    if det:
        _tri_prism(m, w, [(uc - hw - .12, vz + 4.85), (uc + hw + .12, vz + 4.85), (uc, vz + 5.95)],
                   deep - .1, deep + .02, TRIM)
        for s in (-1, 1):
            p = w.at(uc + s * (hw - .28), vz, deep - .18)
            m.tube("plaster", [(p[0], p[1], p[2]), (p[0], p[1], p[2] + 4.3)], .12, sides=8, color=TRIM)
        m.block("stone", w, uc - hw - .3, vz, wide + .6, .3, deep + .3, deep + .62, PLINTH)
        m.block("stone", w, uc - hw - .15, vz, wide + .3, .55, deep - .05, deep + .3, PLINTH)
    _arch(m, w, uc - door_w / 2 - .2, vz + .12, door_w + .4, 3.35, .02, "#3a332c")
    _arch(m, w, uc - door_w / 2, vz + .12, door_w, 3.0, .045, DOOR, "door")


# ---------------------------------------------------------------- build
def build(b, m, lod, r, P):
    z0, zg = b.z0, b.zg
    ring = [tuple(p[:2]) for p in b.ring]
    col = P.get("wall_color") or PLASTER
    dome_c = P.get("accent") or DOME
    roof_c = P.get("roof_color") or ROOF

    # local frame: origin SW corner, u east-southeast along the nave, v north-northeast
    O = np.asarray(ring[24], float)
    U = np.asarray(ring[0], float) - O
    U /= np.linalg.norm(U)
    Vv = np.array([-U[1], U[0]])
    ang = math.atan2(Vv[1], Vv[0])

    def L(u, v):
        p = O + U * u + Vv * v
        return (float(p[0]), float(p[1]))

    def Vl(p):
        d = np.asarray(p, float) - O
        return (float(d @ U), float(d @ Vv))

    def V(z):
        return z - z0

    det = lod == 0

    if lod == 2:
        m.prism("flat", ring, z0, zg + EG, top=True, color=col)
        for u, v, s in ((16.26, 8.56, 5.2), (1.9, 17.0, 3.6), (1.9, 1.9, 3.6), (29.3, 9.35, 4.2)):
            c = L(u, v)
            m.box("flat", (c[0], c[1], zg + EG + s / 2 - .4), (s * .7, s * .7, s), color=dome_c)
        return

    # ---- classify ring edges -> facade kind
    def kind_of(mid):
        u, v = mid
        if u < 2.0:
            return "W"
        if v > 17.0 and u < 29.0:
            return "N"
        if v < 2.0 and u < 29.0:
            return "S"
        if v < 5.6:
            return "AS"
        if v > 14.0:
            return "AN"
        return "AC"

    def side_wall(w, kind, wallcol):
        """South / north wall: pilasters, arcade, windows, side porch, lancets."""
        m.wall("plaster", w, color=wallcol)
        Ln = w.L
        mir = kind == "N"                       # N wall runs east -> west
        def xu(d):                              # distance from the WEST end -> wall u
            return d if not mir else Ln - d
        for d in (4.85, 9.7, 14.55, 19.4, 24.25):
            u = xu(d)
            m.block("plaster", w, u - .22, V(zg + .9), .44, V(zg + EG - .62) - V(zg + .9), 0, .09, TRIM)
        na = int(Ln // 1.15)
        x0 = (Ln - na * 1.15) / 2 + .32
        for k in range(na):
            _barch(m, w, x0 + k * 1.15, V(zg + EG - 1.95), .5, 1.15, det=det)
        for d in (7.2, 12.05, 16.9):
            _awin(m, w, xu(d) - .5, V(zg + 6.1), 1.0, 2.3, det=det)
        for d in (9.7, 14.55):
            u = xu(d)
            m.panel("glass", w, u - .42, V(zg + 2.5), .84, 1.5, .03, GLASSC)
            m.block("stone", w, u - .56, V(zg + 2.36), 1.12, .14, 0, .1, STONE_T)
            m.block("plaster", w, u - .56, V(zg + 4.0), 1.12, .12, 0, .06, TRIM)
        _porch(m, w, xu(21.6), 2.7, 1.0, wallcol, V(zg), door_w=1.5, det=det)
        for d in (25.6, 26.75, 27.9):
            _awin(m, w, xu(d) - .42, V(zg + 4.5), .85, 4.3, det=det)
        u = xu(19.2)
        m.block("plaster", w, u - .5, V(zg + 1.2), 1.0, 1.25, 0, .07, BOARD)
        m.block("metal_dark", w, u - .5, V(zg + 1.2), 1.0, .06, .07, .09, "#6d6a62")
        m.block("metal_dark", w, u - .5, V(zg + 2.39), 1.0, .06, .07, .09, "#6d6a62")

    def apse_wall(w, kind, wallcol):
        m.wall("plaster", w, color=wallcol)
        if w.L < 1.2:
            return
        _arch(m, w, w.L / 2 - .48, V(zg + 2.7), .96, 2.9, .02, TRIM)
        _arch(m, w, w.L / 2 - .36, V(zg + 2.85), .72, 2.6, .045, SHADOW)
        if kind == "AC" and w.L > 2.2:
            _awin(m, w, w.L / 2 - .25, V(zg + 6.0), .5, 1.7, mull=False, det=det)

    def west_wall(w, wallcol):
        m.wall("plaster", w, color=wallcol)
        Ln = w.L
        for u in (Ln / 3, 2 * Ln / 3):
            m.block("plaster", w, u - .24, V(zg + .9), .48, V(zg + EG - .62) - V(zg + .9), 0, .1, TRIM)
        na = int(Ln // 1.15)
        x0 = (Ln - na * 1.15) / 2 + .32
        for k in range(na):
            _barch(m, w, x0 + k * 1.15, V(zg + EG - 1.95), .5, 1.15, det=det)
        uc = Ln / 2
        _porch(m, w, uc, 3.4, 1.15, wallcol, V(zg), door_w=1.8, det=det)
        for u in (Ln / 6, 5 * Ln / 6):
            _awin(m, w, u - .52, V(zg + 5.3), 1.05, 2.5, det=det)
        # icon panel above the porch
        m.block("stone", w, uc - .78, V(zg + 6.5), 1.56, 1.95, 0, .09, STONE_T)
        m.block("plaster", w, uc - .62, V(zg + 6.66), 1.24, 1.63, .09, .11, ICON_R)
        m.block("sign", w, uc - .05, V(zg + 6.86), .1, 1.23, .11, .13, GOLD)
        m.block("sign", w, uc - .34, V(zg + 7.42), .68, .1, .11, .13, GOLD)
        # clover window above the icon
        cv = V(zg + 9.0)
        for t in (math.pi / 4, 3 * math.pi / 4, 5 * math.pi / 4, 7 * math.pi / 4):
            _disc(m, w, uc + .3 * math.cos(t), cv + .3 * math.sin(t), .2, .015, TRIM)
        _disc(m, w, uc, cv, .27, .015, TRIM)
        for t in (math.pi / 4, 3 * math.pi / 4, 5 * math.pi / 4, 7 * math.pi / 4):
            _disc(m, w, uc + .3 * math.cos(t), cv + .3 * math.sin(t), .15, .035, GLASSC)
        _disc(m, w, uc, cv, .21, .035, GLASSC)

    # ---- walls + roof
    m.prism("roof_bitumen", ring, zg + EG - .06, zg + EG, walls=False, top=True, color=roof_c)
    m.sweep("stone", [(0, 0), (-.07, 0), (-.07, 1.5), (0, 1.5)], ring, zg - .6, closed=True, color=PLINTH)
    m.sweep("plaster", [(0, 0), (-.3, .15), (-.3, .4), (0, .55)], ring, zg + EG - .55, closed=True, color=TRIM)
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        if math.dist(p, q) < .05:
            continue
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        k = kind_of(Vl(mid))
        wallcol = col if k == "W" else r.choice(PLASTER_T)
        w = Wall(p, q, z0, zg + EG)
        if k == "W":
            west_wall(w, col)
        elif k in ("S", "N"):
            side_wall(w, k, wallcol)
        else:
            apse_wall(w, k, wallcol)

    if lod == 1:
        domes(m, L, zg, dome_c, ang, simple=True)
        gables(m, L, zg, ring, TRIM, ang, simple=True)
        return

    domes(m, L, zg, dome_c, ang)
    gables(m, L, zg, ring, TRIM, ang)


# ---------------------------------------------------------------- pieces
def domes(m, L, zg, dome_c, ang, simple=False):
    sides = 10 if simple else 14
    # crossing dome
    c = L(16.26, 8.56)
    _drum(m, c[0], c[1], zg + EG - .5, 2.4, 4.3, PLASTER, open_w=not simple)
    _dome(m, c[0], c[1], zg + EG - .5 + 4.54, 2.5, 3.2, dome_c, sides)
    _cross(m, c[0], c[1], zg + EG + 7.9, 1.35, ang)
    # apse dome over the central apse
    c = L(29.3, 9.35)
    _drum(m, c[0], c[1], zg + EG - .4, 1.85, 2.7, PLASTER, open_w=not simple)
    _dome(m, c[0], c[1], zg + EG - .4 + 2.94, 1.95, 2.2, dome_c, sides)
    _cross(m, c[0], c[1], zg + EG + 4.8, 1.15, ang)
    # two corner towers on the west facade
    rot = math.degrees(math.atan2(L(1, 0)[1] - L(0, 0)[1], L(1, 0)[0] - L(0, 0)[0]))
    for u, v in ((1.9, 17.0), (1.9, 1.9)):
        c = L(u, v)
        m.box("plaster", (c[0], c[1], zg + EG + .15), (3.7, 3.7, 1.5), rot, PLASTER)
        _drum(m, c[0], c[1], zg + EG + .9, 1.6, 2.5, PLASTER, open_w=not simple)
        _dome(m, c[0], c[1], zg + EG + .9 + 2.74, 1.7, 1.9, dome_c, sides)
        _cross(m, c[0], c[1], zg + EG + 5.6, 1.0, ang)


def gables(m, L, zg, ring, trim, ang, simple=False):
    """Curved gable parapets: big one on the west facade, one over each apse."""
    seg = 6 if simple else 8
    # west facade gable
    w = Wall(ring[23], ring[24], zg + EG, zg + EG + 2.8)
    _gable(m, w, 4.2, w.L - 4.2, 2.5, .3, trim)
    if not simple:
        for k in range(3):
            _barch(m, w, w.L / 2 - 1.6 + k * 1.1, .35, .5, 1.0, roundel=False)
    c = w.at(w.L / 2, 2.5, 0)
    _cross(m, c[0], c[1], zg + EG + 2.5, 1.05, ang)
    # apse gables on the chords
    for i0, i1, h in ((0, 7, 1.9), (8, 15, 2.6), (16, 22, 1.9)):
        w = Wall(ring[i0], ring[i1], zg + EG, zg + EG + h + .3)
        _gable(m, w, .15, w.L - .15, h, .28, trim)
        c = w.at(w.L / 2, h, 0)
        _cross(m, c[0], c[1], zg + EG + h, .8 if h < 2.2 else 1.2, ang)