"""Национален исторически музей (National History Museum, Витошко лале 16, foot of Vitosha).

A 1976 monumental modernist museum: a wide (70 x 73 m), low concrete block that tops a
4 m slope. The main (north) facade facing the plaza reads, bottom to top: a warm dark
granite plinth (~1.7 m, lawn meets it) with dark basement grilles; a tan granite ground
floor carrying a 25 m entrance zone of 5 tall dark-glazed bays with cream carved
balustrade panels (ring motifs) under the glass; two dark bronze hex-ring lattice screens
flanking the entrance; a continuous upper window band (dark glass, cream mullions, 3.2 m
pitch) that cantilevers ~0.7 m over the ground floor; and a smooth cream cornice with the
museum name in dark Cyrillic letters. Above the cornice: parapet piers, golden-bronze
louver monitors, dark skylight domes and the Bulgarian flag. Stone monuments (steles, a
sarcophagus, a column) stand on the lawn in front. Side doors on the east, south and west
fronts per the map data.

Params: wall_color (ground-floor wall), roof_color, accent (sign letters)."""
import math
import numpy as np
from ks import Wall, Opening, ground
from arch.utility import _ccw

NAME = "НАЦИОНАЛЕН ИСТОРИЧЕСКИ МУЗЕЙ"
# ------------------------------------------------------------------ colours (muted, sun-faded)
WALL = "#c6b795"          # ground floor: warm tan granite cladding
BAND = "#cfc8b7"          # upper window-band spandrel, a shade lighter
CORNICE = "#d7d0c0"       # smooth cream cornice / parapet
PIER = "#dcd5c5"          # parapet piers, brightest cream
GRAN = "#4a453c"          # warm dark-brown granite skirt
GRAN2 = "#443f37"         # granite joints in shadow
FIN = "#4a4136"           # dark bronze: entrance piers, sill band
MULL = "#c8c1b0"          # cream mullions in the window band
SCREEN = "#26221c"        # near-black bronze screen backing
BRONZE = "#7a6830"        # golden-bronze roof monitors
SCREENR = "#54462c"       # dark bronze screen lattice
GLASSD = "#42464a"        # dark grey glass (window band)
GLASSE = "#454238"        # entrance glass, dark bronze-tinted
ROOF = "#6e6a63"          # weathered bitumen roof
STEP = "#b2ada3"          # sun-faded concrete stairs
LETTER = "#3b3a36"        # dark grey sign letters
STONE = "#b6b0a2"         # weathered white-limestone monuments
FRAME = "#3a3733"         # dark door / window frames
FLAGW, FLAGG, FLAGR = "#e9e7e1", "#37794f", "#a63a30"

Z_BASE = 2.1              # granite plinth band, measured from z0 (lawn shows ~1.7 m)
Z_GF = 5.6                # top of the ground-floor wall (= soffit of the cantilever)
Z_FASCIA = 0.85           # shelf fascia height
Z_BAND_B = Z_GF + Z_FASCIA
Z_SILL = 0.45             # dark bronze sill under the band glass
Z_GLASS_B = Z_BAND_B + Z_SILL
BAL_T = 3.55              # top of the carved balustrade band at the entrance
GL_T = 9.35               # top of the entrance glass (just under the soffit)
Z_BAND_T = 9.35           # top of the window band (= bottom of the cornice)
OFF_B = 0.65              # upper volume: band ring offset (0.05 behind the fascia)
OFF_F = 0.70              # fascia / soffit ring
OFF_C = 0.82              # cornice face / parapet ring
BAY = 3.2                 # window-band bay pitch
ENT_W = 25.0              # entrance zone width
ENT_BAYS = 5
ENT_PITCH = ENT_W / ENT_BAYS
SCREEN_W = 3.4

ME = 4                    # main (north) edge index
SIGN_U = 33.0             # centre of the name sign on the north cornice
SIGN_H = 0.8


# ------------------------------------------------------------------ stroke lettering (block Cyrillic)
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Б": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1), (4, 1, 5, 4)],
    "В": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 3, 4, 4), (1, 0, 5, 1), (4, 1, 5, 3)],
    "Г": [(0, 0, 1, 7), (1, 6, 5, 7)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "К": [(0, 0, 1, 7), [(1, 4.4), (5, 7), (4, 7), (1, 3.5)], [(1, 3.5), (1, 2.6), (4, 0), (5, 0)]],
    "Л": [[(0, 0), (1.4, 0), (1.1, 6), (0, 6)], (0, 6, 5, 7), (4, 0, 5, 6)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7),
          [(1, 7), (1, 5.4), (2.5, 3.4), (2.5, 5.0)],
          [(4, 7), (2.5, 5.0), (2.5, 3.4), (4, 5.4)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "С": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "У": [[(0, 7), (1.8, 3.8), (3.0, 3.8), (1.2, 7)], (2.0, 0, 3.0, 3.8)],
    "Ф": [(2, 0, 3, 7), (0, 2, 1, 5), (1, 5, 2, 6), (1, 2, 2, 3),
          (3, 5, 4, 6), (3, 2, 4, 3), (4, 2, 5, 5)],
    "Я": [(4, 0, 5, 7), (1, 6, 5, 7), (0, 3, 1, 7), (0, 0, 1, 3), (1, 3, 4, 4)],
    "Ц": [(0, 0, 1, 6), (0, 5, 5, 6), (4, 0, 5, 5), (3.7, -1.1, 5.3, 0.2)],
    "Ч": [(0, 3, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "З": [(1, 6, 5, 7), (4, 3.6, 5, 7), (1, 3, 4, 4), (4, 0, 5, 3.6), (1, 0, 4, 1)],
    "Й": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)],
          (1.3, 7.35, 2.1, 8.25), (2.9, 7.35, 3.7, 8.25)],
}
ADV = 6.0


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def sign_width(s, h):
    return sum(3.0 if c == " " else ADV for c in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.05):
    """Block Cyrillic letters, flat on a wall at offset n. u, v = lower-left of the text."""
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    q = [(x + st[0] * sc, v + st[1] * sc), (x + st[2] * sc, v + st[1] * sc),
                         (x + st[2] * sc, v + st[3] * sc), (x + st[0] * sc, v + st[3] * sc)]
                else:
                    q = _quad_ccw([(x + a * sc, v + b * sc) for a, b in st])
                if len(q) == 3:
                    m.tri("plastic", w.at(*q[0], n), w.at(*q[1], n), w.at(*q[2], n), color)
                else:
                    m.quad("plastic", w.at(*q[0], n), w.at(*q[1], n),
                            w.at(*q[2], n), w.at(*q[3], n), color)
        x += sc * (3.0 if ch == " " else ADV)


# ------------------------------------------------------------------ geometry helpers
def _offset_ring(ring, d):
    """Counter-clockwise ring moved outward by d, same vertex count as `ring`
    (mitre at real corners; at shallow bends the two offset endpoints are averaged,
    so no mitre spike and edge indices stay aligned)."""
    R = _ccw(ring)
    n = len(R)
    seg = []
    for i in range(n):
        p, q = np.asarray(R[i], float), np.asarray(R[(i + 1) % n], float)
        L = float(np.hypot(*(q - p))) or 1e-9
        u = (q - p) / L
        seg.append((p + np.array([u[1], -u[0]]) * d, u))
    out = []
    for i in range(n):
        (p0, u0), (p1, u1) = seg[i - 1], seg[i]
        cross = u0[0] * u1[1] - u0[1] * u1[0]
        if abs(cross) > 0.26:                       # a real corner: mitre
            A = np.array([[u0[0], -u1[0]], [u0[1], -u1[1]]])
            out.append(p0 + u0 * float(np.linalg.solve(A, p1 - p0)[0]))
        else:                                       # shallow bend: average
            out.append((seg[i - 1][0] + seg[i][0]) / 2)
    return [tuple(p) for p in out]


def _walls(ring, z0, z1):
    R = _ccw(ring)
    return [Wall(R[i], R[(i + 1) % len(R)], z0, z1) for i in range(len(R))]


def _ring_walls(ring, d, z0, z1):
    return _walls(_offset_ring(ring, d), z0, z1)


def _gap_ring(m, mat, outer, hole, z, up, color):
    """Horizontal strip between two concentric rings (soffits, caps)."""
    m.polygon(mat, [tuple(p[:2]) for p in outer], z,
              [[tuple(p[:2]) for p in hole]], color=color, up=up)


def _ring_grid(m, w, u, v, cols, rows, cell, r_out, r_in, n, color):
    """A grid of flat hexagonal rings (the carved / perforated motif) on a wall."""
    for i in range(cols):
        for j in range(rows):
            cu, cv = u + (i + .5) * cell, v + (j + .5) * cell
            K = [[w.at(cu + r * math.cos(math.pi / 6 + s * math.pi / 3),
                       cv + r * math.sin(math.pi / 6 + s * math.pi / 3), n)
                  for r in (r_out, r_in)] for s in range(6)]
            for s in range(6):
                t = (s + 1) % 6
                m.quad("concrete", K[s][0], K[t][0], K[t][1], K[s][1], color)


def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    z0, zg, z1 = b.z0, b.zg, b.z1
    wc = P.get("wall_color") or WALL
    rc = P.get("roof_color") or ROOF
    ac = P.get("accent") or LETTER
    g = zg - z0
    ent = {e["edge"]: e for e in (b.entrances or [])}
    eme = ent.get(ME)
    eu = eme["at"] if eme else 31.15

    # ============================================================== lod 2: far massing
    if lod == 2:
        m.prism("flat", ring, z0, zg + Z_GF, color=wc, top=False)
        up = _offset_ring(ring, OFF_F)
        m.prism("flat", up, zg + Z_GF, z1, color=CORNICE, top_mat="flat", top_color=rc)
        for w in _walls(ring, z0, zg + Z_GF):
            m.panel("flat", w, 0, 0, w.L, Z_BASE, .05, GRAN)               # granite plinth
        for w in _ring_walls(ring, OFF_B, zg + Z_BAND_B, zg + Z_BAND_T):
            m.panel("flat", w, 0, 0, w.L, Z_BAND_T - Z_GLASS_B, .03, GLASSD)   # window band
        return

    # ============================================================== walls of the three volumes
    gf_walls = _walls(ring, z0, zg + Z_GF)                              # ground floor
    band_ws = _ring_walls(ring, OFF_B, zg + Z_BAND_B, zg + Z_BAND_T)    # window band
    fasc_ws = _ring_walls(ring, OFF_F, zg + Z_GF, zg + Z_BAND_B)        # shelf fascia
    corr_ws = _ring_walls(ring, OFF_C, zg + Z_BAND_T, z1)               # cornice
    offF, offB, offC = (_offset_ring(ring, d) for d in (OFF_F, OFF_B, OFF_C))

    # ============================================================== ground floor
    openings = {i: [] for i in range(len(ring))}
    if eme:
        u0 = eu - ENT_W / 2
        for i in range(ENT_BAYS):
            openings[ME].append(Opening(u0 + i * ENT_PITCH + .35, BAL_T,
                                        ENT_PITCH - .7, GL_T - BAL_T))
    for ei, e in ent.items():
        if ei == ME or gf_walls[ei].L < 2.4:
            continue
        uc = min(max(e["at"], 1.6), gf_walls[ei].L - 1.6)
        openings[ei].append(Opening(uc - 1.1, g, 2.2, 2.7))
    for i, w in enumerate(gf_walls):
        if w.L < 1.2:
            m.wall("plaster", w, color=wc)
            continue
        m.wall("plaster", w, openings[i], color=wc,
               reveal="concrete", reveal_color="#8f8a80")
        m.block("concrete", w, 0, 0, w.L, Z_BASE, 0, .07, GRAN)          # polished granite plinth
        if lod == 0:
            u = 3.6
            while u < w.L - 1:                                          # faint polished joints
                m.panel("concrete", w, u, 0, .04, Z_BASE, .075, GRAN2)
                u += 3.6
            skip = [(o.u - 1.9, o.u + o.w + 1.9) for o in openings[i]]  # cladding joints
            u = 2.6
            while u < w.L - .8:
                if not any(a < u < b for a, b in skip):
                    m.panel("plaster", w, u, Z_BASE + .1, .12,
                            g + Z_GF - Z_BASE - .35, .04, "#a99b79")
                u += 2.6
            if lod == 0 and i != ME and w.L > 20:      # small basement vents in the plinth
                u = 3.9
                while u < w.L - 2:
                    if not any(a < u < b for a, b in skip):
                        m.panel("metal_dark", w, u - .45, .95, .9, .55, .09, "#2e2b26")
                    u += 5.2
    _gap_ring(m, "concrete", offF, ring, zg + Z_GF, False, "#8f887a")   # cantilever soffit

    # ============================================================== upper window band
    for w in band_ws:
        if w.L < 1.2:
            continue
        n = max(1, round(w.L / BAY))
        bw = w.L / n
        ops = [Opening(j * bw + .19, Z_GLASS_B - (zg + Z_BAND_B), bw - .38,
                       Z_BAND_T - Z_GLASS_B) for j in range(n)]
        m.wall("concrete_panel", w, ops, color=BAND, reveal="metal_dark", reveal_color=FIN)
        m.block("metal_dark", w, 0, 0, w.L, Z_SILL, 0, .09, FIN)        # dark sill under glass
        for j in range(n + 1):                                          # cream mullions
            uf = min(max(j * bw - .21, 0), w.L - .42)
            m.block("concrete_panel", w, uf, 0, .42, Z_BAND_T - Z_BAND_B, -.03, .15, MULL)
        if lod == 0:
            for j in range(n):                                          # dark glass
                m.panel("glass", w, j * bw + .21, Z_GLASS_B - (zg + Z_BAND_B) + .03,
                        bw - .42, Z_BAND_T - Z_GLASS_B - .06, -.12, GLASSD)

    # ============================================================== shelf fascia + cornice
    for w in fasc_ws:
        m.wall("concrete", w, color="#a29a86")          # shadow slot under the cantilever
    for w in corr_ws:
        m.wall("concrete_panel", w, color=CORNICE)
        m.block("concrete_panel", w, 0, w.H - .16, w.L, .16, .02, .10, PIER)   # top lip
    _gap_ring(m, "concrete_panel", offC, offF, zg + Z_BAND_T, False, "#b8b1a1")  # cornice soffit
    _gap_ring(m, "concrete_panel", offC, offB, z1, True, "#c9c2b2")            # cornice cap

    # ============================================================== parapet tier above the roof
    for w in _ring_walls(ring, OFF_C, z1, z1 + .38):
        m.wall("concrete_panel", w, color=PIER)
    if lod == 0:
        for w in _ring_walls(ring, OFF_C, z1, z1 + .8):
            if w.L < 2:
                continue
            n = max(1, round(w.L / 5.5))
            for j in range(n):
                uc = (j + .5) * w.L / n
                m.block("concrete_panel", w, uc - .25, 0, .5, .8, -.06, .22, PIER)
    m.polygon("roof_bitumen", offC, z1, color=rc)

    # ============================================================== name sign
    cw = corr_ws[ME]
    if cw.L > 20:
        sw = sign_width(NAME, SIGN_H)
        sign_text(m, cw, SIGN_U - sw / 2, (z1 - (zg + Z_BAND_T) - SIGN_H) / 2, SIGN_H,
                  NAME, ac, n=.05)

    # ============================================================== main entrance (north)
    if eme and lod < 2:
        w = gf_walls[ME]
        u0 = eu - ENT_W / 2
        for i in range(ENT_BAYS):
            ug = u0 + i * ENT_PITCH + .35
            gw = ENT_PITCH - .7
            gc = "#5d5744" if i == 0 else GLASSE                        # one bay lit warm
            m.panel("glass", w, ug, BAL_T, gw, GL_T - BAL_T, -.15, gc)
            m.block("metal_dark", w, ug - .08, BAL_T, .1, GL_T - BAL_T + .1,
                    -.16, -.02, FRAME)                                  # bay edge frames
            m.block("metal_dark", w, ug + gw - .02, BAL_T, .1, GL_T - BAL_T + .1,
                    -.16, -.02, FRAME)
            m.block("metal_dark", w, ug - .08, GL_T - 1.55, gw + .16, .12,
                    -.16, -.02, FRAME)                                  # head transom
            for k in (1, 2):                                            # vertical mullions
                m.block("metal_dark", w, ug + gw * k / 3 - .05, BAL_T, .1,
                        GL_T - BAL_T, -.16, -.02, FRAME)
            # dark grille in the plinth under each bay
            m.panel("metal_dark", w, ug + gw / 2 - gw * .3, .35, gw * .6, 1.0, .09,
                    "#2e2b26")
            # carved balustrade band under the glass (deep shadow recess, bold cream relief)
            m.block("concrete", w, ug - .12, Z_BASE, gw + .24, BAL_T - Z_BASE,
                    .04, .30, "#9c9280")
            m.block("concrete", w, ug - .18, BAL_T - .14, gw + .36, .14, .02, .36,
                    "#e0d9c8")
            if lod == 0:
                cols = int((gw + .24) / .55)
                _ring_grid(m, w, ug - .045, Z_BASE + .14, cols,
                           int((BAL_T - Z_BASE - .28) / .55), .55, .21, .12,
                           .33, "#e0d9c8")
        # two bronze ring-lattice screens flanking the entrance, plinth to soffit
        for su in (eu - 19.5, eu + 19.5):
            s0 = su - SCREEN_W / 2
            sh = GL_T + .15 - Z_BASE
            m.panel("metal_dark", w, s0, Z_BASE, SCREEN_W, sh, .06, SCREEN)
            if lod == 0:
                cols, rows = int(SCREEN_W / .44), int(sh / .44)
                _ring_grid(m, w, s0 + .12, Z_BASE + .12, cols, rows, .44,
                           .165, .10, .20, SCREENR)
                for (a0, a1, b0, b1) in ((s0 - .18, s0, Z_BASE, GL_T + .15),
                                         (s0 + SCREEN_W, s0 + SCREEN_W + .18, Z_BASE,
                                          GL_T + .15),
                                         (s0 - .18, s0 + SCREEN_W + .18, GL_T - .02,
                                          GL_T + .15),
                                         (s0 - .18, s0 + SCREEN_W + .18, Z_BASE,
                                          Z_BASE + .18)):
                    m.block("metal", w, a0, b0, a1 - a0, b1 - b0, .02, .20, SCREENR)

    # ============================================================== side doors (E, S, W)
    for ei, e in ent.items():
        if ei == ME or lod >= 2 or gf_walls[ei].L < 2.4:
            continue
        w = gf_walls[ei]
        uc = min(max(e["at"], 1.6), w.L - 1.6)
        m.panel("glass_shop", w, uc - 1.0, g, 2.0, 2.5, .03, "#46525b")
        m.block("metal_dark", w, uc - 1.15, g, .15, 2.8, 0, .12, FRAME)
        m.block("metal_dark", w, uc + 1.0, g, .15, 2.8, 0, .12, FRAME)
        m.block("metal_dark", w, uc - 1.15, g + 2.65, 2.3, .15, 0, .12, FRAME)
        m.block("concrete", w, uc - 1.6, g + 2.95, 3.2, .12, 0, 1.0, STEP)   # canopy
        d0 = float(ground(*w.at(uc, 0, .4)[:2]))
        if zg - d0 > .35:
            nn = max(2, round((zg - d0) / .17))
            for i in range(nn):
                m.block("concrete", w, uc - 1.7, (d0 - .4) - z0, 3.4,
                        (zg - i * (zg - d0) / nn) - (d0 - .4), i * .3, (i + 1) * .3, STEP)

    # ============================================================== roof furniture (lod 0)
    if lod == 0:
        for su in (eu - 19, eu + 19):                                   # louver monitors
            for edge in (ME, 0):
                ww = gf_walls[edge]
                c = ww.at(su, 0, -2.4)
                m.box("metal", (c[0], c[1], z1 + .5), (8.5, 2.4, 1.0), ww.angle, BRONZE)
                for k in range(3):                                      # louver lines
                    zz = z1 + .3 + k * .28
                    a, bq = ww.at(su - 4.25, 0, -1.18), ww.at(su + 4.25, 0, -1.18)
                    a2, b2 = ww.at(su - 4.25, 0, -1.16), ww.at(su + 4.25, 0, -1.16)
                    m.quad("metal_dark", (a[0], a[1], zz), (bq[0], bq[1], zz),
                           (b2[0], b2[1], zz), (a2[0], a2[1], zz), "#54471f")
        for su in (eu - 11.5, eu - 6.5, eu + 6.5, eu + 11.5):           # skylight domes
            p = gf_walls[ME].at(su, 0, -4.5)
            m.box("concrete", (p[0], p[1], z1 + .12), (1.8, 1.8, .25),
                  gf_walls[ME].angle, "#b9b2a2")
            m.revolve("glass", [(0.78, 0), (.74, .3), (.52, .68), (.24, .9), (0, .98)],
                      (p[0], p[1], z1 + .25), 10, "#39424a")
        for su in (eu - 9, eu + 9):
            p = gf_walls[0].at(su, 0, -4.5)
            m.revolve("glass", [(0.78, 0), (.74, .3), (.52, .68), (.24, .9), (0, .98)],
                      (p[0], p[1], z1 + .25), 10, "#39424a")
        for su in (5.5, gf_walls[ME].L - 5.5):                          # stair bulkheads
            p = gf_walls[ME].at(su, 0, -2.6)
            m.box("concrete_panel", (p[0], p[1], z1 + .65), (3.0, 2.2, 1.3),
                  gf_walls[ME].angle, PIER)
        # flag pole with the Bulgarian tricolour
        p = gf_walls[ME].at(eu, 0, -6.5)
        m.tube("metal", [(p[0], p[1], z1 - .4), (p[0], p[1], z1 + 7.2)], .055, 6,
               "#8b8f92")
        fa, fb = gf_walls[ME].at(eu - 2.2, 0, -6.5), gf_walls[ME].at(eu, 0, -6.5)
        for zc0, zc1, col in ((z1 + 5.7, z1 + 6.2, FLAGW), (z1 + 5.2, z1 + 5.7, FLAGG),
                              (z1 + 4.7, z1 + 5.2, FLAGR)):
            for a, bq in ((fa, fb), (fb, fa)):
                m.quad("fabric", (a[0], a[1], zc0), (bq[0], bq[1], zc0),
                       (bq[0], bq[1], zc1), (a[0], a[1], zc1), col)

    # ============================================================== stone monuments on the lawn
    if lod == 0:
        w = gf_walls[ME]
        for k, su in enumerate((9.0, 17.0, 46.0, 57.0)):
            p = w.at(su, 0, 4.3)
            gz = float(ground(p[0], p[1]))
            ang = w.angle
            col = STONE if k % 2 == 0 else "#aaa496"
            if k in (0, 3):                               # steles on pedestals
                m.box("stone", (p[0], p[1], gz + .22), (1.7, .8, .45), ang, "#a9a396")
                m.box("stone", (p[0], p[1], gz + 1.4), (.85, .34, 1.9), ang, col)
                m.box("stone", (p[0], p[1], gz + 2.47), (.95, .42, .25), ang, col)
            elif k == 1:                                  # sarcophagus
                m.box("stone", (p[0], p[1], gz + .5), (2.5, 1.2, 1.0), ang, col)
                m.box("stone", (p[0], p[1], gz + 1.06), (2.66, 1.36, .18), ang,
                      "#c0baac")
            else:                                         # column drum + capital
                m.box("stone", (p[0], p[1], gz + .2), (1.5, 1.5, .4), ang, "#a9a396")
                m.revolve("stone", [(.42, 0), (.4, .1), (.36, 1.0), (.34, 1.7), (.4, 1.8)],
                          (p[0], p[1], gz + .4), 10, col)
                m.box("stone", (p[0], p[1], gz + 2.34), (1.0, .6, .28), ang, col)