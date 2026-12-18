"""Дом Шавкулов (Дом Шавкулов / Chafcouloff House), Георги С. Раковски 96, Sofia.

A 1920s-30s neoclassical corner house (Q22303262) on the wedge between Rakovski
street and bul. Цар Освободител, recognisable by:
  - warm yellow plaster with white trim: pilaster strips between the bays,
    white surrounds on every window, string courses and a big main cornice;
  - the rounded corner turret (the 4 short arc edges of the real outline,
    R ~ 4.4 m): continuous windows and pilasters around the curve, a white
    balustrade at first-floor level, and above the cornice a pilastered drum
    with a dark blue-grey ribbed metal dome and a small figure finial;
  - ground floor rebuilt as dark shop glazing under a white fascia band;
  - the arched entrance portal on Rakovski street with granite reveals,
    dark wood doors, fanlight and steps, under the white wrought-iron sign
    arch "ДОМЪ ШАВКУЛОВЪ" (photo cityphotos/w298001628_1.jpg);
  - low hipped roof of red tiles behind the cornice (photo ..._4.jpg).
Photos: cityphotos/w298001628_1..5.jpg.

Params: wall_color (plaster), roof_color, accent (iron sign / trim)."""
import math
import numpy as np
from ks import Wall, Opening, ground
from parts.windows import window
from parts.roofs import pitched_roof

# ------------------------------------------------------------------ colours (muted)
YEL = "#e7d6a4"          # pale butter-yellow plaster (photos 3/5, sun-faded)
WHT = "#ece7da"          # white trim: pilasters, surrounds, cornices
WHT2 = "#d9d3c4"         # trim in shade
DARK = "#3e3d39"         # ground-floor shop zone: dark bronze-grey
SHOPGL = "#2c3a44"       # dark shop glass
DOME = "#49544f"         # dark blue-grey metal dome
RIB = "#3c4642"          # dome ribs, a shade darker
ROOF = "#a2563c"         # red tile roof
GRAN = "#9a968e"         # granite portal reveals and steps
WOOD = "#4a3626"         # entrance door
IRON = "#e6e4de"         # white wrought iron
INK = "#26241f"          # sign letters
GLASS = "#6c7f90"

# ------------------------------------------------------------------ levels above b.zg
GF_T = 4.30              # top of ground floor / bottom of the white fascia
FAS_T = 4.95             # top of fascia = floor 1 level
L1_T = 8.35              # top of floor 1 (string course below)
STR_T = 8.55
L2_T = 11.75             # top of floor 2 (big cornice below floor 3)
COR_T = 12.35            # top of mid cornice = floor 3 level
L3_T = 14.35             # top of floor 3 = bottom of main cornice
MAI_T = 15.15            # top of main cornice (b.z1 = zg + 15.2)
ROOF_Z = 15.20           # eaves of the hipped tile roof: sits ON the wall top, red slopes show above the cornice
# turret / drum / dome
DRUM_R = 4.05            # drum radius (turret arc R ~ 4.43)
DRUM_B, DRUM_T = MAI_T, 17.55      # drum base / top
DOME_B = 17.95           # dome springing
DOME_H = 3.30            # dome height
# entrance portal (Rakovski edge, u measured from the ring start of edge 13)
ENT_U = 9.6
ENT_W, ENT_HR, ENT_AR = 2.4, 2.5, 1.2      # portal rect width / rect height / arch radius
# window sizes
WW1, WH1 = 1.70, 2.40    # floor 1
WW2, WH2 = 1.70, 2.10    # floor 2
WW3, WH3 = 1.40, 1.50    # floor 3 (attic, smaller)
WTW = 0.95               # turret windows on the arc
SILL = 0.80              # sill above floor level

# bays on the Rakovski facade (u from the SW end of edge 13); the entrance
# replaces the bay at 9.6, the first bay is dropped at the party-wall corner
RAK_BAYS = [5.25, 13.95, 18.30, 22.65, 27.00]
RAK_L3 = [5.25, 9.60, 13.95, 18.30, 22.65, 27.00]

# ------------------------------------------------------------------ stroke letters
# (width in em, segments x0,y0,x1,y1 in a 0..1 box) - only the chars used below
_G = {
    "Д": (.80, [(.10, .82, .70, .82), (.10, .82, .00, .00), (.70, .82, .80, .00), (.00, .00, .80, .00)]),
    "О": (.72, [(.20, 1, .52, 1), (.52, 1, .72, .78), (.72, .78, .72, .22), (.72, .22, .52, .00),
                (.52, .00, .20, .00), (.20, .00, .00, .22), (.00, .22, .00, .78), (.00, .78, .20, 1)]),
    "М": (.82, [(.00, .00, .00, 1), (.00, 1, .41, .40), (.41, .40, .82, 1), (.82, 1, .82, .00)]),
    "Ъ": (.86, [(.00, 1, .30, 1), (.15, 1, .15, .00), (.00, .00, .30, .00), (.30, 1, .30, .00),
                (.30, 1, .62, 1), (.62, 1, .72, .84), (.72, .84, .72, .16), (.72, .16, .62, .00), (.62, .00, .30, .00)]),
    "Ш": (.86, [(.00, .00, .00, 1), (.43, .00, .43, 1), (.86, .00, .86, 1), (.00, .00, .86, .00)]),
    "А": (.72, [(.00, .00, .36, 1), (.36, 1, .72, .00), (.15, .32, .57, .32)]),
    "В": (.62, [(.00, .00, .00, 1), (.00, 1, .50, 1), (.50, 1, .62, .82), (.62, .82, .62, .68), (.62, .68, .50, .50),
                (.00, .50, .50, .50), (.50, .50, .62, .32), (.62, .32, .62, .18), (.62, .18, .50, .00), (.50, .00, .00, .00)]),
    "К": (.66, [(.00, .00, .00, 1), (.00, .48, .66, 1), (.00, .48, .66, .00)]),
    "У": (.70, [(.00, 1, .35, .28), (.70, 1, .35, .28), (.35, .28, .28, .00)]),
    "Л": (.78, [(.78, 1, .78, .00), (.24, 1, .78, 1), (.24, 1, .04, .00)]),
    " ": (.35, []),
}


def _text(m, w, u, v, h, s, color, n=.04, t=None):
    """Stroke letters on a wall frame, centred on u, baseline v, height h."""
    t = t or .14 * h
    tot = sum(_G[c][0] for c in s) * h
    x = u - tot / 2
    for c in s:
        wd, segs = _G[c]
        for x0, y0, x1, y1 in segs:
            px, py = x + x0 * h, v + y0 * h
            qx, qy = x + x1 * h, v + y1 * h
            L = math.hypot(qx - px, qy - py)
            if L < 1e-6:
                continue
            ox, oy = -(qy - py) / L * t / 2, (qx - px) / L * t / 2
            m.quad("plastic", w.at(px - ox, py - oy, n), w.at(qx - ox, qy - oy, n),
                   w.at(qx + ox, qy + oy, n), w.at(px + ox, py + oy, n), color)
        x += wd * h
    return tot


def _arch_ops(uc, v0, wd, hrect, r_head, depth=.5):
    """Rectangular opening + stepped semicircular head."""
    ops = [Opening(uc - wd / 2, v0, wd, hrect, depth)]
    n = 5
    for k in range(n):
        yb = r_head * k / n
        hw = math.sqrt(max(r_head ** 2 - yb ** 2, .02))
        ops.append(Opening(uc - hw, v0 + hrect + yb, 2 * hw, r_head / n, depth))
    return ops


def _band(m, ring, z, h, out, mat, color):
    """Closed horizontal band (cornice / fascia) swept around the outline."""
    prof = [(0, 0), (-out, 0), (-out, h), (0, h)]
    m.sweep(mat, prof + [prof[0]], ring, z=z, closed=True, color=color)


def _pilaster(m, w, u, v0, v1, wd=.62, out=.07, color=WHT):
    m.block("plaster", w, u - wd / 2, v0, wd, v1 - v0, .0, out, color=color)
    m.block("plaster", w, u - wd / 2 - .10, v1 - .22, wd + .20, .22, .0, out + .03, color=color)


def _surround(m, w, u, v, wd, h, color=WHT, t=.22, out=.05):
    """Flat white border around an opening."""
    m.block("plaster", w, u - t, v - .04, t, h + .20, .0, out, color=color)
    m.block("plaster", w, u + wd, v - .04, t, h + .20, .0, out, color=color)
    m.block("plaster", w, u - t, v + h, wd + 2 * t, t, .0, out, color=color)


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    n = len(ring)
    edges = list(b.get("edges") or [])
    zg, z1, z0 = b.zg, b.z1, b.z0
    DZ = zg - z0          # wall v is measured from b.z0: heights above zg need + DZ
    yel = P.get("wall_color", YEL)
    roofc = P.get("roof_color", ROOF)
    trim = P.get("accent", WHT)

    # turret centre: circle fit through the 4 arc vertices (local coords, see data)
    _o = np.asarray(ring[13]); _ex = np.asarray([ring[0][0] - ring[13][0], ring[0][1] - ring[13][1]]); _ex /= np.linalg.norm(_ex)
    _ey = np.asarray([-_ex[1], _ex[0]])
    loc = lambda p: np.asarray([(np.asarray(p) - _o) @ _ex, (np.asarray(p) - _o) @ _ey])
    c_loc = np.asarray([31.245, 4.264])
    TC = _o + c_loc[0] * _ex + c_loc[1] * _ey          # turret centre in global xy

    def wall(i, za, zb):
        return Wall(ring[i], ring[(i + 1) % n], za, zb)

    if lod >= 2:
        m.prism("flat", ring, z0, z1, color=yel)
        _band(m, ring, zg + L3_T, MAI_T - L3_T, .28, "flat", trim)
        _band(m, ring, zg + GF_T, FAS_T - GF_T, .10, "flat", trim)
        m.revolve("flat", [(DRUM_R, 0), (DRUM_R, DRUM_T - DRUM_B), (DRUM_R * .96, DOME_B - DRUM_T + .0)],
                  (TC[0], TC[1], zg + DRUM_B), sides=8, color=DOME)
        m.revolve("flat", [(DRUM_R * .99, 0), (DRUM_R * .8, .9), (DRUM_R * .45, 2.0), (0.0, DOME_H)],
                  (TC[0], TC[1], zg + DOME_B), sides=8, color=DOME)
        pitched_roof(m, _RoofShim(ring), zg + ROOF_Z, lod, r, kind="hipped", pitch=13, overhang=-.2, color=roofc, chimneys=0)
        m.cover(b["id"])
        return

    # ---------------------------------------------------------------- walls
    ops_rak = []
    for k, u in enumerate(RAK_BAYS):
        ops_rak += [Opening(u - WW1 / 2, FAS_T - GF_T + SILL, WW1, WH1, .16),
                    Opening(u - WW2 / 2, L1_T - GF_T + SILL, WW2, WH2, .16)]
        if u != ENT_U:
            ops_rak.append(Opening(u - WW3 / 2, L2_T - GF_T + SILL + .1, WW3, WH3, .16))
    for i in range(n):
        w = wall(i, z0, zg + GF_T)
        if i == 13:
            m.wall("plaster", w, _arch_ops(ENT_U, -.75 + DZ, ENT_W, ENT_HR, ENT_AR, .5), color=yel, reveal="stone")
        else:
            m.wall("plaster", w, color=yel)
        wu = wall(i, zg + GF_T, z1)
        if i == 13:
            ops = ops_rak
        elif i == 4:                                   # boulevard facade, 3 bays
            ops = []
            for u in (1.875, 5.625, 9.375):
                ops += [Opening(u - WW1 / 2, FAS_T - GF_T + SILL, WW1, WH1, .16),
                        Opening(u - WW2 / 2, L1_T - GF_T + SILL, WW2, WH2, .16),
                        Opening(u - WW3 / 2, L2_T - GF_T + SILL + .1, WW3, WH3, .16)]
        elif i in (0, 1, 2, 3):                        # turret arc: one window per segment
            ops = []
            for v0, wh in ((FAS_T - GF_T + SILL, WH1), (L1_T - GF_T + SILL, WH2), (L2_T - GF_T + SILL + .1, WH3)):
                ops.append(Opening(wu.L / 2 - WTW / 2, v0, WTW, wh, .16))
        elif i in (7, 9):                              # courtyard: same three-floor rhythm as the front
            ops = []
            nb = max(1, round(wu.L / 3.3))
            for k in range(nb):
                u = wu.L / nb * (k + .5)
                ops += [Opening(u - .60, FAS_T - GF_T + SILL, 1.20, 1.80, .16),
                        Opening(u - .60, L1_T - GF_T + SILL, 1.20, 1.80, .16),
                        Opening(u - .50, L2_T - GF_T + SILL + .1, 1.00, 1.30, .16)]
        else:
            ops = []
        cut = m.wall("plaster", wu, ops, color=yel)
        if i == 13:
            _portal(m, w, r, lod, DZ)
        for o in cut:
            u, v, wd, h = o.u, o.v, o.w, o.h
            st = "white"
            window(m, wu, u, v, wd, h, lod, style=st, r=r)
            _surround(m, wu, u, v, wd, h, color=trim)
        # white pilasters between the bays
        if i in (13, 4):
            us = RAK_BAYS if i == 13 else [1.875, 5.625, 9.375]
            for u in us:
                for s in (-1, 1):
                    uu = u + s * (WW1 / 2 + .75)
                    if 0.4 < uu < wu.L - .4:
                        _pilaster(m, wu, uu, FAS_T - GF_T, L3_T - GF_T, color=trim)
        if i in (0, 1, 2, 3):                          # pilasters at the arc joints
            for u in (0.10, wu.L - 0.10):
                _pilaster(m, wu, u, FAS_T - GF_T, L3_T - GF_T, wd=.34, out=.06, color=trim)

    # ground-floor shop glazing (dark band + glass), skip the portal and party walls
    for i in range(n):
        if i in (5, 12) or (i == 6):
            continue
        w = wall(i, zg, zg + GF_T)
        if i == 13:
            segs = [(0.3, ENT_U - ENT_W / 2 - .55), (ENT_U + ENT_W / 2 + .55, w.L - .3)]
        else:
            segs = [(.3, w.L - .3)] if w.L > 1.4 else []
        for u0, u1 in segs:
            # the site falls ~1..2 m towards the street: a dark plinth below the
            # (sloping) shop glazing, glass sill 22 cm above the local ground
            m.panel("plastic", w, u0, -2.30, u1 - u0, GF_T + 2.15, .02, color=DARK)
            k = max(1, round((u1 - u0) / 3.0))
            for j in range(k):
                a, bb = u0 + (u1 - u0) * j / k, u0 + (u1 - u0) * (j + 1) / k
                c = w.at((a + bb) / 2, 0)
                vb = float(ground(c[0], c[1])) - zg + .22
                m.panel("glass_shop", w, a + .12, vb, bb - a - .24, 3.25 - vb, .05, color=SHOPGL)
                m.block("metal_dark", w, a + .02, vb - .05, .10, 3.35 - vb + .05, .02, .07, color="#33383b")
                m.block("metal_dark", w, bb - .12, vb - .05, .10, 3.35 - vb + .05, .02, .07, color="#33383b")
            m.block("metal_dark", w, u1 - .12, -2.30, .10, GF_T + 2.2, .02, .07, color="#33383b")

    # ---------------------------------------------------------------- bands
    _band(m, ring, zg + GF_T, FAS_T - GF_T, .10, "plaster", trim)          # shop fascia
    _band(m, ring, zg + L1_T, STR_T - L1_T, .08, "plaster", trim)          # string course
    prof = [(0, 0), (-.16, .12), (-.16, .42), (0, .60)]
    m.sweep("plaster", prof + [prof[0]], ring, z=zg + L2_T, closed=True, color=trim)   # mid cornice
    prof = [(0, 0), (-.28, .14), (-.28, .55), (0, .80)]
    m.sweep("plaster", prof + [prof[0]], ring, z=zg + L3_T, closed=True, color=trim)   # main cornice
    m.cover(b["id"])

    # ---------------------------------------------------------------- roof
    pitched_roof(m, _RoofShim(ring), zg + ROOF_Z, lod, r, kind="hipped", pitch=13, overhang=-.2,
                 color=roofc, dormers=0, chimneys=0)

    # ---------------------------------------------------------------- balustrade on the turret
    arc = ring[0:5]
    _rail(m, arc, zg + FAS_T + .80, .16, .07, trim)
    _rail(m, arc, zg + FAS_T + .06, .16, .07, trim)
    pts = _polyline(arc, .24)
    for p, ang in pts:
        m.box("plaster", (p[0], p[1], zg + FAS_T + .43), (.07, .07, .74), rot=ang, color=trim)

    # ---------------------------------------------------------------- drum, dome, finial
    sides = 16
    rr = [ (TC[0] + DRUM_R * math.cos(2 * math.pi * k / sides), TC[1] + DRUM_R * math.sin(2 * math.pi * k / sides))
           for k in range(sides) ]
    for k in range(sides):
        w = Wall(rr[k], rr[(k + 1) % sides], zg + DRUM_B, zg + DRUM_T)
        ops = []
        a = 2 * math.pi * (k + .5) / sides
        if math.sin(a) > -.55:                          # windows around the outward half+
            ops = [Opening(w.L / 2 - .35, .50, .70, 1.50, .12)]
        m.wall("plaster", w, ops, color=yel)
        for o in ops:
            window(m, w, o.u, o.v, o.w, o.h, lod, style="white", r=r)
            _surround(m, w, o.u, o.v, o.w, o.h, color=trim, t=.14, out=.04)
    m.revolve("plaster", [(DRUM_R, 0), (DRUM_R + .30, .10), (DRUM_R + .30, .36), (DRUM_R, .46), (DRUM_R, .46)],
              (TC[0], TC[1], zg + DRUM_T), sides=sides, color=trim)
    prof = [(DRUM_R * 1.02, 0), (DRUM_R * .99, .35), (DRUM_R * .94, .80), (DRUM_R * .86, 1.35),
            (DRUM_R * .72, 1.90), (DRUM_R * .55, 2.35), (DRUM_R * .36, 2.70), (DRUM_R * .18, 2.95),
            (DRUM_R * .11, DOME_H), (DRUM_R * .10, DOME_H + .12)]
    m.revolve("roof_metal", prof, (TC[0], TC[1], zg + DOME_B), sides=24, color=DOME)
    for k in range(12):                                  # meridian ribs
        a = 2 * math.pi * k / 12
        pts = [(TC[0] + (rr_ * 1.012) * math.cos(a), TC[1] + (rr_ * 1.012) * math.sin(a), zg + DOME_B + h)
               for rr_, h in prof[::2]]
        m.tube("roof_metal", pts, .045, sides=4, color=RIB)
    fin = [(0, 0), (.16, .06), (.09, .26), (.17, .46), (.09, .62), (.13, .78), (.04, .95), (0, 1.05)]
    m.revolve("metal_dark", fin, (TC[0], TC[1], zg + DOME_B + DOME_H + .10), sides=8, color="#3a423c")

    # ---------------------------------------------------------------- iron sign over the portal
    w = wall(13, zg, zg + GF_T)
    u, v0 = ENT_U, 3.25
    m.block("metal", w, u - 1.70, v0, 3.40, 1.00, .10, .14, color=IRON)      # plate
    m.block("metal", w, u - 1.78, v0 + 1.00, 3.56, .07, .10, .17, color=IRON)
    m.block("metal", w, u - 1.78, v0 - .07, 3.56, .07, .10, .17, color=IRON)
    for s in (-1, 1):
        m.block("metal", w, u + s * 1.76 - .03, v0 - .70, .06, 1.80, .10, .15, color=IRON)
        m.block("metal", w, u + s * 2.00 - .10, v0 + .45, .20, .60, .0, .10, color=IRON)
    _text(m, w, u, v0 + .60, .26, "ДОМЪ", INK, n=.16)
    _text(m, w, u, v0 + .08, .42, "ШАВКУЛОВЪ", INK, n=.16)

    # ---------------------------------------------------------------- clutter
    if lod == 0:
        for i in (5, 12):
            w = wall(i, z0, zg + L3_T)
            m.tube("metal_dark", [(*w.p, z0), (*w.p, zg + L3_T)], .06, sides=6, color="#5a564e")


def _portal(m, w, r, lod, DZ):
    """Arched entrance portal: the granite reveals are cut by the caller;
    wood doors, fanlight and an open stone stair down to the street, which
    falls ~1.7 m below the ground floor on the Rakovski side."""
    S = DZ - .75                      # portal threshold: wall-v of zg - .75
    uc, n = ENT_U, -.46
    m.panel("plastic", w, uc - 1.35, S, 2.70, ENT_HR + ENT_AR + .3, -.62, color="#26221d")  # dark interior backing
    m.panel("door", w, uc - .85, S + .02, 1.70, 2.30, n, color=WOOD)         # door leaves
    m.block("door", w, uc - .95, S + .02, .10, 2.42, n - .02, n + .10, color="#5c4936")
    m.block("door", w, uc + .85, S + .02, .10, 2.42, n - .02, n + .10, color="#5c4936")
    m.block("door", w, uc - .95, S + 2.34, 1.90, .10, n - .02, n + .10, color="#5c4936")
    m.block("door", w, uc - .04, S + .02, .08, 2.34, n - .01, n + .06, color="#5c4936")
    # fanlight: semicircular dark glass over the door with radial bars
    g, vs, R = -.44, S + 2.40, 1.15
    pts = [(uc + R * math.cos(a), vs + R * math.sin(a)) for a in np.linspace(math.pi, 0, 9)]
    nrm = [w.n[0], w.n[1], 0.0]
    for a, bb in zip(pts, pts[1:]):
        m.tri("glass", [w.at(uc, vs, g), w.at(bb[0], bb[1], g), w.at(a[0], a[1], g)],
              color=SHOPGL, normals=[nrm] * 3)
    for a in np.linspace(math.pi, 0, 5)[1:-1]:
        m.tube("door", [w.at(uc, vs, g + .02), w.at(uc + R * math.cos(a), vs + R * math.sin(a), g + .02)],
               .025, sides=4, color="#5c4936")
    # open stone stair from the threshold down to the street
    for k in range(6):
        m.block("stone", w, uc - 1.30, S - .15 * (k + 1), 2.60, .15, .30 * k, .30 * (k + 1) + .02, color=GRAN)


class _RoofShim:
    """pitched_roof reads b.ring/b.holes/b.area/b.box. The real outline has reflex
    comb-teeth on the courtyard side which break the infinite-plane hip clipping,
    so the roof is run on the convex hull of the outline (the teeth are hidden
    behind the building; the turret arc is only bridged by its 5 cm sagitta)."""
    def __init__(self, ring):
        from shapely.geometry import Polygon
        h = Polygon(np.asarray(ring, float)).convex_hull
        self.ring = [tuple(c) for c in h.exterior.coords][:-1]
        self.holes = ()
        self.area = float(h.area)
        x0, y0, x1, y1 = h.bounds
        self.box = (x1 - x0, y1 - y0)


def _rail(m, pts, z, out, h, color):
    prof = [(0, 0), (-out, 0), (-out, h), (0, h)]
    m.sweep("plaster", prof + [prof[0]], pts, z=z, color=color)


def _polyline(pts, step):
    """Points every `step` metres along a polyline, with the segment angle."""
    out = []
    for a, bb in zip(pts, pts[1:]):
        a, bb = np.asarray(a), np.asarray(bb)
        L = np.linalg.norm(bb - a)
        k = max(1, int(L / step))
        for j in range(k):
            p = a + (bb - a) * j / k
            out.append((p, math.degrees(math.atan2(bb[1] - a[1], bb[0] - a[0]))))
    return out