"""Свети Франциск от Асизи (Roman Catholic church, 1940s, neo-Romanesque).

Modelled from the OSM footprint (hall + polygonal east apse) and the cityphotos:
  - pale pink-cream rough plaster hall, grey metal gable roof (ridge E-W);
  - west gable: pointed portal with marble archivolt + wooden doors, small gablet
    with stone cross on consoles, big rose window with white double ring and
    stained glass, stepped white corbels under the grey bargeboards;
  - white bell-gablet with arched openings and flared grey cap on the ridge;
  - side walls: pilasters with stone caps, arched windows, string course,
    corbel table under the eaves; granite gate posts + black iron gate at the path.
Local frame: a = along the hall (east-ish), n = across (north-ish),
from O = (4583.23, 1932.95); a axes A = (0.9883, -0.1525), N = (0.1525, 0.9883).
"""
import math
import numpy as np
from ks import Wall, Opening

# ---- colours (muted, sun-faded) ----
WALL = "#e6d9cb"      # pink-cream rough plaster
TRIM = "#f2eee4"      # white-painted trim / corbels
ROOF = "#93999c"      # grey standing-seam metal
ROOF_D = "#7c8286"    # ridge / cap
WOOD = "#5d4030"      # portal doors
WOOD_D = "#4a3324"
GLASS = "#3e4a58"     # dark blue-grey window glass
STAIN = ["#46557e", "#5d5f86", "#8a6a3c", "#4a5a70"]   # rose window glass
STONE = "#b3aa9c"     # granite posts / consoles / quoins
IRON = "#26282b"      # gate
PAVE = "#a9a294"
MARBLE = "#c9c2b4"    # portal archivolt (grey-white marble look)

# ---- frame ----
_O = np.array([4583.23, 1932.95])
_A = np.array([0.9883, -0.1525])
_N = np.array([0.1525, 0.9883])
_ROT = math.atan2(_A[1], _A[0])

# outline in local (a, n): hall 0..14.08 x 0..10.28, apse bulge east to a=16.9
L = [(0.0, 0.0), (14.09, 0.0), (14.08, 3.54), (15.50, 3.55), (16.91, 4.97),
     (16.88, 8.28), (15.47, 9.68), (14.05, 9.66), (14.04, 10.30), (-0.02, 10.27)]
APSE = [2, 3, 4, 5, 6, 7]           # indices of the apse polygon edges' corners
EAVES, RIDGE, NR = 7.5, 10.7, 5.14  # ridge at n = NR


def W2(a, n):
    p = _O + a * _A + n * _N
    return (float(p[0]), float(p[1]))


def W3(a, n, z):
    x, y = W2(a, n)
    return (x, y, float(z))


def _tint(c, k):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


def cross(m, mat, c, h, t, color):
    """Simple cross centred at c (x, y, z of the vertical bar centre-bottom)."""
    m.box(mat, (c[0], c[1], c[2] + h / 2), (t, t, h), _ROT, color)
    m.box(mat, (c[0], c[1], c[2] + h * .62), (t, h * .52, t), _ROT, color)


def frustum(m, mat, ring0, z0, ring1, z1, color):
    n = len(ring0)
    for i in range(n):
        j = (i + 1) % n
        m.quad(mat, ring0[i], ring0[j], ring1[j], ring1[i], color)


def quad_auto(m, mat, pts, ref, color):
    """Quad through 4 world points, winding fixed so the normal points along ref."""
    p = np.array(pts, dtype=float)
    ref = np.asarray(ref, dtype=float)
    if ref.shape == (2,):
        ref = np.array([ref[0], ref[1], 0.0])
    n = np.cross(p[1] - p[0], p[2] - p[0])
    if np.dot(n, ref) < 0:
        p = p[[0, 3, 2, 1]]
    m.quad(mat, p[0], p[1], p[2], p[3], color)


def rose(m, w, cu, cv, lod, r, rr):
    """Stained-glass rose window with white double ring, on wall frame w."""
    aa = np.linspace(0, 2 * math.pi, 13)
    for i in range(12):                                   # glass fan, muted stained patches
        col = STAIN[i % len(STAIN)] if lod == 0 else GLASS
        m.tri("glass", np.array([w.at(cu, cv, .03),
                                 w.at(cu + r * math.cos(aa[i]), cv + r * math.sin(aa[i]), .03),
                                 w.at(cu + r * math.cos(aa[i + 1]), cv + r * math.sin(aa[i + 1]), .03)]),
              None, col)
    if lod == 0:
        for i in range(0, 12, 2):                         # amber wedge accents
            a0, a1 = aa[i] + .12, aa[i + 1] - .12
            m.quad("glass", w.at(cu + .3 * r * math.cos(a0), cv + .3 * r * math.sin(a0), .05),
                   w.at(cu + .88 * r * math.cos(a0), cv + .88 * r * math.sin(a0), .05),
                   w.at(cu + .88 * r * math.cos(a1), cv + .88 * r * math.sin(a1), .05),
                   w.at(cu + .3 * r * math.cos(a1), cv + .3 * r * math.sin(a1), .05), STAIN[(i // 2) % 4])
        for i in range(8):                                # radial mullions + hub
            a = i * math.pi / 4
            m.quad("stone", w.at(cu + .12 * r * math.cos(a - .03), cv + .12 * r * math.sin(a - .03), .06),
                   w.at(cu + r * math.cos(a - .02), cv + r * math.sin(a - .02), .06),
                   w.at(cu + r * math.cos(a + .02), cv + r * math.sin(a + .02), .06),
                   w.at(cu + .12 * r * math.cos(a + .03), cv + .12 * r * math.sin(a + .03), .06), TRIM)
        m.block("stone", w, cu - .09, cv - .09, .18, .18, .05, .1, TRIM)
    for (r0, r1) in ((r + .06, r + .30), (r + .52, r + .92)):   # two white ring bands
        for i in range(16):
            a0, a1 = i * math.pi / 8, (i + 1) * math.pi / 8
            m.quad("plaster", w.at(cu + r0 * math.cos(a0), cv + r0 * math.sin(a0), .10),
                   w.at(cu + r1 * math.cos(a0), cv + r1 * math.sin(a0), .10),
                   w.at(cu + r1 * math.cos(a1), cv + r1 * math.sin(a1), .10),
                   w.at(cu + r0 * math.cos(a1), cv + r0 * math.sin(a1), .10), TRIM)


def arch_win(m, w, u, v, ww, wh, lod, r=None):
    """Arched window painted on the wall: glass, white arch band, jambs, sill."""
    rh = wh - ww / 2
    m.panel("glass", w, u, v, ww, rh, .03, GLASS)
    cu, cv, R = u + ww / 2, v + rh, ww / 2
    if lod == 0:
        aa = np.linspace(0, math.pi, 11)
        for i in range(10):                               # glass fan in the arch head
            m.tri("glass", np.array([w.at(cu, cv, .03),
                                     w.at(cu + R * math.cos(aa[i]), cv + R * math.sin(aa[i]), .03),
                                     w.at(cu + R * math.cos(aa[i + 1]), cv + R * math.sin(aa[i + 1]), .03)]),
                  None, GLASS)
        ab = np.linspace(0, math.pi, 13)
        for i in range(12):                               # white arch band
            m.quad("plaster", w.at(cu + R * math.cos(ab[i]), cv + R * math.sin(ab[i]), .09),
                   w.at(cu + (R + .17) * math.cos(ab[i]), cv + (R + .17) * math.sin(ab[i]), .09),
                   w.at(cu + (R + .17) * math.cos(ab[i + 1]), cv + (R + .17) * math.sin(ab[i + 1]), .09),
                   w.at(cu + R * math.cos(ab[i + 1]), cv + R * math.sin(ab[i + 1]), .09), TRIM)
        m.block("plaster", w, u - .14, v, .14, rh, .02, .09, TRIM)
        m.block("plaster", w, u + ww, v, .14, rh, .02, .09, TRIM)
    m.block("plaster", w, u - .21, v - .07, ww + .42, .1, 0, .12, TRIM)   # sill


# ---------------------------------------------------------------- main build
def build(b, m, lod, r, P_):
    zg, z0 = b.zg, b.z0
    VG = zg - z0
    wall_c = P_.get("wall_color") or WALL
    trim = P_.get("trim") or TRIM
    roof_c = P_.get("roof_color") or ROOF

    def vv(h):
        return VG + h

    # ============================================================ LOD 2: flat massing
    if lod == 2:
        m.prism("flat", [W2(a, n) for a, n in L], z0, zg + EAVES, color=wall_c)
        m.prism("flat", [W3(0.0, 0.6, 0), W3(14.2, 0.6, 0), W3(14.2, 9.7, 0), W3(0.0, 9.7, 0)],
                zg + EAVES, zg + 9.6, color=roof_c)     # blocky ridge mass
        m.box("flat", W3(1.2, NR, zg + 12.0), (1.7, 1.5, 2.4), _ROT, wall_c)   # bell-gablet
        return

    ring = [W2(a, n) for a, n in L]
    ws, wn = Wall(ring[0], ring[1], z0, zg + EAVES), Wall(ring[8], ring[9], z0, zg + EAVES)
    w9 = Wall(ring[9], ring[0], z0, zg + EAVES)                       # west facade
    wg9 = Wall(ring[9], ring[0], zg + EAVES, zg + RIDGE + .05)        # gable frame (no surface)
    apse_walls = [Wall(ring[i], ring[i + 1], z0, zg + EAVES) for i in APSE]

    # ============================================================ walls
    for i, w in enumerate([ws, Wall(ring[1], ring[2], z0, zg + EAVES)] + apse_walls +
                          [Wall(ring[7], ring[8], z0, zg + EAVES), wn]):
        m.wall("plaster_rough", w, color=wall_c if i % 3 else _tint(wall_c, .97))
    # west facade with the portal opening
    m.wall("plaster_rough", w9, [Opening(4.18, vv(.35), 1.9, 2.75, .45)], color=wall_c)

    # ============================================================ roof + gables
    rs, rn = [], []
    a0, a1 = -0.45, 14.35
    m.quad("roof_metal", W3(a0, -0.42, zg + EAVES), W3(a1, -0.42, zg + EAVES),
           W3(a1, NR, zg + RIDGE), W3(a0, NR, zg + RIDGE), roof_c)
    m.quad("roof_metal", W3(a1, 10.68, zg + EAVES), W3(a0, 10.68, zg + EAVES),
           W3(a0, NR, zg + RIDGE), W3(a1, NR, zg + RIDGE), roof_c)
    m.box("roof_metal", W3((a0 + a1) / 2, NR, zg + RIDGE + .10), (a1 - a0, .34, .30), _ROT, ROOF_D)
    # gable triangles (west outward, east inward-flipped)
    m.tri("plaster_rough", np.array([W3(-.04, 0, zg + EAVES), W3(-.04, NR, zg + RIDGE), W3(-.04, 10.28, zg + EAVES)]),
          None, wall_c)
    m.tri("plaster_rough", np.array([W3(14.06, 10.3, zg + EAVES), W3(14.06, NR, zg + RIDGE), W3(14.06, 0, zg + EAVES)]),
          None, wall_c)
    # eaves fascia bands (close the wall/roof gap, act as cornice)
    for nn in (-0.2, 10.48):
        m.box("plaster", W3((a0 + a1) / 2, nn, zg + 7.6), (a1 - a0 + .1, .46, .34), _ROT, trim)

    # ============================================================ apse roof (low, flush cone)
    C = np.array([15.5, 6.6])
    base = [C + (np.array(L[i]) - C) * 1.045 for i in APSE]
    mid = [C + (p - C) * .52 for p in base]
    for w in apse_walls:                             # white eaves ring: cone sits flush on the wall
        if w.L > 1.0:
            m.block("plaster", w, 0, vv(7.30), w.L, .30, 0, .13, trim)
    frustum(m, "roof_metal", [W3(p[0], p[1], zg + 7.58) for p in base], 0,
            [W3(p[0], p[1], zg + 8.5) for p in mid], 0, roof_c)
    apex = W3(15.55, 6.6, zg + 9.5)
    for i in range(len(mid)):
        j = (i + 1) % len(mid)
        m.tri("roof_metal", np.array([W3(mid[i][0], mid[i][1], zg + 8.5),
                                      W3(mid[j][0], mid[j][1], zg + 8.5), apex]), None, _tint(roof_c, .96))

    # ============================================================ side walls: pilasters, windows, corbels, string course
    for w, flip in ((ws, 0), (wn, 1)):
        for pu in (2.3, 5.9, 9.5, 13.0):
            u = pu if not flip else 14.06 - pu
            m.block("plaster", w, u - .31, vv(.1), .62, 6.9, 0, .15, _tint(wall_c, 1.04))
            if lod == 0:
                m.block("stone", w, u - .40, vv(6.95), .8, .26, 0, .2, _tint(STONE, 1.05))
        if lod == 0:
            for a in np.arange(.5, 13.9, .62):            # corbel table under the eaves
                u = a if not flip else 14.06 - a
                m.block("plaster", w, u - .11, vv(7.06), .22, .36, 0, .16, trim)
        m.block("plaster", w, 0, vv(3.22), w.L, .2, 0, .1, trim)          # string course
        for a in (4.6, 9.6):
            u = a - .575 if not flip else 14.06 - a - .575
            arch_win(m, w, u, vv(1.35), 1.15, 2.75, lod)

    # string course on the apse too
    for w in apse_walls:
        if w.L > 1.0:
            m.block("plaster", w, 0, vv(3.22), w.L, .2, 0, .1, trim)

    # ============================================================ west facade details
    # grey marble quoins at the facade corners
    for un in (9.85, 0.42):
        m.block("plaster", w9, un - .24, vv(.05), .48, 7.4, 0, .06, "#b5aea2")
    # stepped white corbels under the bargeboards, up the gable
    if lod == 0:
        for s in (-1, 1):
            for d in (0.85, 1.75, 2.65, 3.55, 4.45):
                zn = RIDGE - d * (RIDGE - EAVES) / NR - .06
                un = 5.13 + s * d
                m.block("plaster", wg9, un - .26, zn - EAVES - .34, .52, .34, 0, .09, trim)
        # grey bargeboards along the rake
        for s in (-1, 1):
            quad_auto(m, "roof_metal",
                      [wg9.at(5.13 + s * .05, RIDGE - EAVES + .04, .05),
                       wg9.at(5.13 + s * (NR + .42), .0, .05),
                       wg9.at(5.13 + s * (NR + .42) + s * .16, .28, .05),
                       wg9.at(5.13 + s * .05 + s * .16, RIDGE - EAVES + .32, .05)],
                      wg9.n, _tint(roof_c, .92))
        # grey bargeboards up the EAST gable rake too (close the ridge cap ends)
        for s in (-1, 1):
            quad_auto(m, "roof_metal",
                      [W3(a1 - .25, NR + s * .04, zg + RIDGE + .30),
                       W3(a1 - .25, NR + s * (NR + .50), zg + EAVES - .05),
                       W3(a1 - .25, NR + s * (NR + .50), zg + EAVES + .42),
                       W3(a1 - .25, NR + s * .04, zg + RIDGE + .78)],
                      _A, _tint(roof_c, .92))
    # rose window high in the gable
    rose(m, wg9, 5.13, RIDGE - EAVES - 2.8 + .0, lod, 1.02, 0)
    # small blue niche slit
    m.panel("plaster", wg9, 5.85, 1.55, .26, .72, .03, "#4a6a8a")

    # portal: doors, tympanum fan, marble archivolt, gablet with cross
    m.panel("wood", w9, 4.18, vv(.35), 1.9, 2.75, -.40, WOOD)
    if lod == 0:
        for k in range(1, 5):
            m.block("wood", w9, 4.18 + k * .38 - .03, vv(.35), .06, 2.75, -.38, -.33, WOOD_D)
        m.block("wood", w9, 4.18, vv(.35) + 1.28, 1.9, .1, -.38, -.33, WOOD_D)
    m.block("door", w9, 5.03, vv(.35), .2, 2.4, -.36, -.30, _tint(WOOD, 1.25))   # centre stile
    aa = np.linspace(0, math.pi, 11)                               # tympanum fan (dark)
    for i in range(10):
        m.tri("glass", np.array([w9.at(5.13, vv(3.1), .03),
                                 w9.at(5.13 + .95 * math.cos(aa[i]), vv(3.1) + .95 * math.sin(aa[i]), .03),
                                 w9.at(5.13 + .95 * math.cos(aa[i + 1]), vv(3.1) + .95 * math.sin(aa[i + 1]), .03)]),
              None, "#2e2b27")
    ab = np.linspace(0, math.pi, 13)
    for i in range(12):                                            # marble archivolt (smooth)
        m.quad("plaster", w9.at(5.13 + .95 * math.cos(ab[i]), vv(3.1) + .95 * math.sin(ab[i]), .02),
               w9.at(5.13 + 1.27 * math.cos(ab[i]), vv(3.1) + 1.27 * math.sin(ab[i]), .02),
               w9.at(5.13 + 1.27 * math.cos(ab[i + 1]), vv(3.1) + 1.27 * math.sin(ab[i + 1]), .02),
               w9.at(5.13 + .95 * math.cos(ab[i + 1]), vv(3.1) + .95 * math.sin(ab[i + 1]), .02), MARBLE)
    m.block("plaster", w9, 3.86, vv(.35), .32, 2.75, 0, .14, MARBLE)  # jambs
    m.block("plaster", w9, 6.08, vv(.35), .32, 2.75, 0, .14, MARBLE)
    if lod == 0:                                                   # consoles under the gablet
        for un in (6.63, 3.63):
            m.block("stone", w9, un - .17, vv(3.95), .34, .5, 0, .3, _tint(STONE, .96))
    # gablet: triangular end + two slopes + bargeboards + cross
    ge, gz0, gz1 = -0.5, 4.32, 5.5
    m.tri("plaster_rough", np.array([W3(ge, 3.64, zg + gz0), W3(ge, NR, zg + gz1), W3(ge, 6.64, zg + gz0)]),
          None, wall_c)
    wgt = Wall(W2(ge, 6.64), W2(ge, 3.64), zg + gz0, zg + gz1)      # gablet face frame
    for s in (-1, 1):                                               # stepped corbels under the rake
        for d in (0.45, 0.95, 1.42):
            un = 1.5 + s * d
            zt = (gz1 - gz0) - d * (gz1 - gz0) / 1.5 - 0.04
            m.block("plaster", wgt, un - .14, zt - .26, .28, .26, 0, .09, trim)
    for s in (-1, 1):
        quad_auto(m, "roof_metal",
                  [W3(-.02, NR + s * 1.5, zg + gz0 + .12), W3(ge, NR + s * 1.5, zg + gz0),
                   W3(ge, NR, zg + gz1), W3(-.02, NR, zg + gz1 + .1)],
                  np.array([_N[0] * s * .55, _N[1] * s * .55, .84]), _tint(roof_c, .95))
        quad_auto(m, "roof_metal",
                  [W3(ge - .03, NR + s * 1.5, zg + gz0), W3(ge - .03, NR, zg + gz1 + .02),
                   W3(ge - .03, NR, zg + gz1 + .24), W3(ge - .03, NR + s * 1.5, zg + gz0 + .24)],
                  -_A, _tint(roof_c, .82))
    cross(m, "stone", W3(ge - .02, NR, zg + gz1 + .05), .55, .07, _tint(STONE, 1.1))

    # ============================================================ bell-gablet on the ridge
    m.box("plaster", W3(1.2, NR, zg + 10.95), (1.6, 1.4, 1.5), _ROT, trim)
    m.box("door", W3(0.38, NR, zg + 11.0), (.06, .55, .85), _ROT, _tint(WOOD_D, .8))
    m.box("door", W3(1.2, NR - .72, zg + 11.0), (.6, .06, .85), _ROT, _tint(WOOD_D, .8))
    m.box("plaster", W3(1.2, NR, zg + 11.78), (1.86, 1.66, .16), _ROT, trim)
    b0l = [(.3, 4.34), (2.1, 4.34), (2.1, 5.94), (.3, 5.94)]
    b1l = [(.85, 4.9), (1.55, 4.9), (1.55, 5.4), (.85, 5.4)]
    b0 = [W3(a, n, zg + 11.86) for a, n in b0l]
    b1 = [W3(a, n, zg + 12.72) for a, n in b1l]
    frustum(m, "roof_metal", b0, 0, b1, 0, _tint(roof_c, .9))
    m.polygon("roof_metal", [W2(a, n) for a, n in b1l], zg + 12.72, color=_tint(roof_c, .9))
    cross(m, "metal_dark", W3(1.2, NR, zg + 12.72), .6, .055, IRON)

    # ============================================================ entrance: steps, gate, posts, plaza
    for k in range(3):
        m.box("concrete", W3(-.28 - k * .34, NR, zg + .12 - k * .12), (.68, 3.0 + k * .3, .24 + k * .02), _ROT,
              _tint(PAVE, 1.02 if k % 2 else .96))
    for s in (-1, 1):                                             # granite posts + iron gate
        m.box("stone", W3(-1.15, NR + s * 1.72, zg + 1.1), (.5, .5, 2.2), _ROT, STONE)
        m.box("stone", W3(-1.15, NR + s * 1.72, zg + 2.27), (.66, .66, .14), _ROT, _tint(STONE, 1.08))
    m.box("metal_dark", W3(-1.15, NR, zg + 2.02), (.06, 3.44, .07), _ROT, IRON)
    m.box("metal_dark", W3(-1.15, NR, zg + .28), (.06, 3.44, .07), _ROT, IRON)
    for k in range(11):
        m.box("metal_dark", W3(-1.15, NR - 1.55 + k * .31, zg + 1.12), (.045, .045, 1.85), _ROT, IRON)
    cross(m, "metal_dark", W3(-1.15, NR, zg + 2.06), .42, .05, IRON)
    for s in (-1, 1):                                             # low plaster wing walls
        ww = Wall(W2(-1.15, NR + s * 1.97), W2(-1.15, NR + s * 3.9), z0, zg + 1.12)
        m.wall("plaster_rough", ww, color=_tint(wall_c, .98))
        m.block("stone", ww, 0, ww.H - .12, ww.L, .12, 0, .3, _tint(STONE, 1.02))
    if lod == 0:
        m.polygon("paving", [W2(-2.7, 2.1), W2(.3, 2.1), W2(.3, 8.2), W2(-2.7, 8.2)],
                  zg + .04, color=PAVE)
        m.panel("plaster", w9, 6.9, vv(1.5), .4, .55, .05, "#d8d2c0")    # notice board by the portal
        for s in (0.3, 9.98):                                            # downpipes
            m.tube("metal_dark", [W3(-.12, s, zg + 7.3), W3(-.12, s, zg + .3)], .07, 6, _tint(IRON, 1.4))