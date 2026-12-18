"""Св. Пророк Илия (St. Elijah), Knyazhevo / Gardova glava West, Sofia.

Late-20th-c. neo-Byzantine brick church, modelled from the OSM footprint
(long E-W hall 26.5 x 10 m with N and S transept arms, crossing dome) and the
cityphotos:
  - warm-white rough plaster walls divided by wide RED BRICK pilasters and a
    stone plinth; brick bargeboards and dentil courses along rakes/eaves;
  - tall round-arched windows with brick frames, dark glazing + grilles,
    a round oculus high in each gable;
  - red-tile gable roofs (ridge E-W, eaves 7.6, ridge 10.7); lower gabled
    transept arms;
  - octagonal brick drum with tall arched windows and a pointed galvanized
    metal dome + cross over the crossing (~20 m to the cross);
  - eight brick corner turrets (octagonal shaft, conical metal cap, cross);
  - east entrance porch: white plaster, gabled pediment with mosaic icon of
    St. Elijah and the church name in an arch of letters, arched dark doors,
    red-tiled steps, metal railing, mono-pitch metal roof wings, flags;
  - granite obelisk monument (fallen soldiers) on a paved pad west of the gable.

Params: wall_color, roof_color (accepted, minor effect).
Local frame: a = along the hall (east-ish), n = across (north-ish),
from O = (-3773.07, -2077.22); A = (0.99955, -0.02985), N = (0.02985, 0.99955).
"""
import math
import numpy as np
from ks import Wall, rng

# ---- colours (muted, sun-faded) ----
WALL = "#e8e3d8"      # warm white rough plaster
BRICK = "#a2543a"     # red brick, weathered
BRICK_D = "#8d4832"   # brick in shade / frames
STONE = "#9a9284"     # plinth
TILE = "#96432e"      # red tile roof
METAL = "#909aa0"     # galvanized metal: dome, turret caps, wings
METAL_D = "#5c6469"   # metal shade
IRON = "#33363a"      # crosses, railings, grilles
GLASS = "#23262b"     # dark window glass
DOOR = "#2b2e33"      # dark door leaves
GRAN = "#5f5c58"      # granite monument
BRONZE = "#8a6a3c"    # wreath, icon frame
GOLD = "#c9a13b"      # icon background
ROBE = "#8d3a2c"      # icon robe
SKIN = "#c9a181"
PAVE = "#a9a294"

# ---- frame ----
_O = np.array([-3773.07, -2077.22])
_A = np.array([0.99955426, -0.02985436])
_N = np.array([0.02985436, 0.99955426])

# ---- outline in local (a, n), from the OSM ring ----
L = [(0.0, 9.95), (0.0, 0.0), (10.99, 0.0), (10.99, -3.84), (19.11, -3.84),
     (19.12, 0.0), (26.46, 0.0), (26.46, 9.95), (19.12, 9.96), (19.12, 14.13),
     (11.0, 14.12), (11.0, 9.96)]

# ---- heights (m above ground floor zg) ----
EAVES = 7.6          # main hall eaves
RIDGE = 10.7         # main ridge
NC = 4.975           # centre line of the hall (n)
AC = 15.06           # crossing centre (a)
TEAVES = 6.3         # transept arm eaves
TRIDGE = 8.9         # transept ridge
DRUM_R = 2.35        # octagon circumradius of the drum
DRUM_B, DRUM_T = 10.4, 14.9
DOME_B, DOME_H = 15.05, 3.6
TUR_R, TUR_TOP, TUR_CAP = 0.72, 12.4, 13.85      # main corner turrets
TTUR_R, TTUR_TOP, TTUR_CAP = 0.55, 9.5, 10.85    # transept corner turrets
PORCH_A = 29.0       # porch front (a)
PORCH_N0, PORCH_N1 = 2.4, 7.6
PORCH_H, PED_TOP = 3.5, 5.6


def W2(a, n):
    p = _O + a * _A + n * _N
    return (float(p[0]), float(p[1]))


def W3(a, n, z):
    x, y = W2(a, n)
    return (x, y, float(z))


def WO(a, n):
    """Local (a, n) direction as a world 2D vector."""
    v = a * _A + n * _N
    return (float(v[0]), float(v[1]))


def Wout(pa, qa, z0, z1, out):
    """Wall from local pts pa to qa, flipped so its normal points along local dir `out`."""
    ow = np.array(WO(*out))
    w = Wall(W2(*pa), W2(*qa), z0, z1)
    if w.n[0] * ow[0] + w.n[1] * ow[1] < 0:
        w = Wall(W2(*qa), W2(*pa), z0, z1)
    return w


def q_out(m, mat, pts, ref, color=None):
    """Quad through 4 world pts, wound so its normal points away from ref."""
    p = [np.array(q, float) for q in pts]
    mid = (p[0] + p[1] + p[2] + p[3]) / 4.0
    if float(np.dot(np.cross(p[1] - p[0], p[2] - p[0]), mid - np.array(ref, float))) < 0:
        p = p[::-1]
    m.quad(mat, p[0], p[1], p[2], p[3], color)


def t_out(m, mat, pts, ref, color=None):
    """Triangle through 3 world pts, wound so its normal points away from ref."""
    p = [np.array(q, float) for q in pts]
    mid = (p[0] + p[1] + p[2]) / 3.0
    if float(np.dot(np.cross(p[1] - p[0], p[2] - p[0]), mid - np.array(ref, float))) < 0:
        p = p[::-1]
    m.tri(mat, np.array(p), None, color)


def _tint(c, k):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


def cross(m, mat, c, h, t, color):
    """Small cross: vertical bar h, centre-bottom at c (world)."""
    m.box(mat, (c[0], c[1], c[2] + h / 2), (t, t, h), 0, color)
    m.box(mat, (c[0], c[1], c[2] + h * .62), (t, h * .5, t), 0, color)


def ball(m, c, r):
    """Small faceted ball finial seated at c (world); returns its top z."""
    prof = [(0.0, 0.0), (r * .72, r * .20), (r, r * .60), (r * .60, r * 1.10), (0.0, r * 1.30)]
    m.revolve("metal_dark", prof, c, 6, color=METAL_D)
    return c[2] + r * 1.30


AROT = math.degrees(math.atan2(_A[1], _A[0]))    # local a-axis in world degrees
NROT = AROT + 90                                 # local n-axis


def frustum(m, mat, ring0, ring1, color):
    for i in range(len(ring0)):
        j = (i + 1) % len(ring0)
        m.quad(mat, ring0[i], ring0[j], ring1[j], ring1[i], color)


def octa(c, r, rot=22.5):
    """8-gon of local points around centre c (a, n), circumradius r."""
    return [(c[0] + r * math.cos(math.radians(rot + k * 45)),
             c[1] + r * math.sin(math.radians(rot + k * 45))) for k in range(8)]


def turret(m, c, rb, z0, z1, zcap, lod, big=True):
    """Octagonal brick shaft + conical metal cap + cross; c = (a, n), z in m above zg."""
    b1 = [W3(p[0], p[1], z1) for p in octa(c, rb * .92)]
    frustum(m, "brick", [W3(p[0], p[1], z0) for p in octa(c, rb)], b1, BRICK)
    cap0 = [W3(p[0], p[1], z1) for p in octa(c, rb * 1.14)]
    cap1 = [W3(p[0], p[1], zcap) for p in octa(c, rb * .10)]
    frustum(m, "roof_metal", cap0, cap1, METAL)
    if lod == 0:
        for i in range(8):
            m.tube("metal_dark", [cap0[i], cap1[i]], .03, 4, METAL_D)
    m.polygon("roof_metal", [p[:2] for p in cap1], zcap, color=METAL_D)
    top = ball(m, W3(c[0], c[1], zcap - .02), .13 if big else .10)
    cross(m, "metal_dark", W3(c[0], c[1], top), .85 if big else .6, .06, IRON)


def arch_win(m, w, u, v, wd, hr, lod, grille=True):
    """Round-arched window on wall w (w may start above ground; v is wall-local).
    Dark glass, brick frame band, iron grille at lod 0."""
    cu, R = u + wd / 2, wd / 2
    cv = v + hr
    m.panel("glass", w, u, v, wd, hr, .04, GLASS)
    aa = np.linspace(0, math.pi, 13)
    for i in range(12):
        m.tri("glass", np.array([w.at(cu, cv, .04),
                                 w.at(cu + R * math.cos(aa[i]), cv + R * math.sin(aa[i]), .04),
                                 w.at(cu + R * math.cos(aa[i + 1]), cv + R * math.sin(aa[i + 1]), .04)]),
              None, GLASS)
    if lod == 0:
        for i in range(12):                                  # brick arch band
            m.quad("brick", w.at(cu + R * math.cos(aa[i]), cv + R * math.sin(aa[i]), .10),
                   w.at(cu + (R + .34) * math.cos(aa[i]), cv + (R + .34) * math.sin(aa[i]), .10),
                   w.at(cu + (R + .34) * math.cos(aa[i + 1]), cv + (R + .34) * math.sin(aa[i + 1]), .10),
                   w.at(cu + R * math.cos(aa[i + 1]), cv + R * math.sin(aa[i + 1]), .10), BRICK_D)
        m.block("brick", w, u - .34, v, .34, hr, .0, .10, BRICK_D)     # jambs
        if grille:
            for k in range(1, 5):
                m.block("metal_dark", w, u + k * wd / 5 - .025, v, .05, hr + R * .8, .06, .09, IRON)
            for k in range(1, 4):
                m.block("metal_dark", w, u, v + k * (hr + R * .7) / 4 - .025, wd, .05, .06, .09, IRON)
    m.block("stone", w, u - .42, v - .10, wd + .84, .12, .0, .14, _tint(STONE, .96))   # sill


def oculus(m, w, cu, cv, r):
    """Round oculus: brick ring + dark recessed centre."""
    aa = np.linspace(0, 2 * math.pi, 13)
    for i in range(12):
        m.quad("brick", w.at(cu + r * math.cos(aa[i]), cv + r * math.sin(aa[i]), .08),
               w.at(cu + (r + .22) * math.cos(aa[i]), cv + (r + .22) * math.sin(aa[i]), .08),
               w.at(cu + (r + .22) * math.cos(aa[i + 1]), cv + (r + .22) * math.sin(aa[i + 1]), .08),
               w.at(cu + r * math.cos(aa[i + 1]), cv + r * math.sin(aa[i + 1]), .08), BRICK_D)
    for i in range(16):                                                      # radial brick rays
        th = i * 2 * math.pi / 16
        hw = math.radians(6.5)
        m.quad("brick", w.at(cu + (r + .22) * math.cos(th - hw), cv + (r + .22) * math.sin(th - hw), .08),
               w.at(cu + (r + .60) * math.cos(th - hw * .65), cv + (r + .60) * math.sin(th - hw * .65), .08),
               w.at(cu + (r + .60) * math.cos(th + hw * .65), cv + (r + .60) * math.sin(th + hw * .65), .08),
               w.at(cu + (r + .22) * math.cos(th + hw), cv + (r + .22) * math.sin(th + hw), .08),
               BRICK if i % 2 else BRICK_D)
    for i in range(12):
        m.tri("glass", np.array([w.at(cu, cv, .03),
                                 w.at(cu + r * math.cos(aa[i]), cv + r * math.sin(aa[i]), .03),
                                 w.at(cu + r * math.cos(aa[i + 1]), cv + r * math.sin(aa[i + 1]), .03)]),
              None, GLASS)


# ---- stroke font for the name (unit box, y up) ----
GLYPHS = {
    "Х": [(0, 0, 1, 1), (0, 1, 1, 0)],
    "Р": [(0, 0, 0, 1), (0, 1, .85, 1), (.85, 1, .85, .55), (.85, .55, 0, .55)],
    "А": [(0, 0, .5, 1), (.5, 1, 1, 0), (.22, .4, .78, .4)],
    "М": [(0, 0, 0, 1), (0, 1, .5, .35), (.5, .35, 1, 1), (1, 1, 1, 0)],
    "С": [(.9, .95, .15, 1), (.15, 1, 0, .7), (0, .7, 0, .3), (0, .3, .15, 0), (.15, 0, .9, .05)],
    "В": [(0, 0, 0, 1), (0, 1, .8, 1), (.8, 1, .8, .55), (.8, .55, 0, .55),
          (.8, .55, .8, 0), (.8, 0, 0, 0)],
    "Е": [(0, 0, 0, 1), (0, 1, .9, 1), (0, .5, .7, .5), (0, 0, .9, 0)],
    "Т": [(0, 1, 1, 1), (.5, 1, .5, 0)],
    "И": [(0, 0, 0, 1), (0, 1, 1, 0), (1, 0, 1, 1)],
    "П": [(0, 0, 0, 1), (0, 1, 1, 1), (1, 1, 1, 0)],
    "О": [(0, 0, 0, 1), (0, 1, 1, 1), (1, 1, 1, 0), (1, 0, 0, 0)],
    "К": [(0, 0, 0, 1), (0, .5, .9, 1), (0, .5, .9, 0)],
    "Л": [(.08, 0, .25, 1), (.25, 1, .8, 1), (.8, 1, .8, 0)],
    "Я": [(.8, 0, .8, 1), (.8, 1, .2, 1), (.2, 1, .2, .55), (.2, .55, .8, .55), (.5, .55, .1, 0)],
    "«": [(.3, .45, .6, .9), (.3, .9, .6, .45)],
    "»": [(.4, .45, .7, .9), (.4, .9, .7, .45)],
    " ": [],
}


def arch_text(m, w, cu, cv, radius, a0, a1, text, h, t, color, n_off=.07, xs=1.2):
    """Text following an arc from a0 to a1 degrees (CCW), letters upright
    relative to the radius, drawn on wall frame w. xs = letter width scale."""
    widths = [.6 if c == " " else 1.0 for c in text]
    total = sum(widths)
    adv = (a1 - a0) / total
    a = a0
    for c, wdt in zip(text, widths):
        if wdt > 0:
            mid = math.radians(a + adv * wdt / 2)
            X = np.array([math.sin(mid), -math.cos(mid)])      # travel direction
            Y = np.array([math.cos(mid), math.sin(mid)])       # radial out
            C = np.array([cu, cv]) + radius * np.array([math.cos(mid), math.sin(mid)])
            for (x0, y0, x1, y1) in GLYPHS.get(c.upper(), []):
                p0 = C + X * ((x0 - .5) * h * xs) + Y * (y0 * h - h / 2)
                p1 = C + X * ((x1 - .5) * h * xs) + Y * (y1 * h - h / 2)
                d = p1 - p0
                Lg = math.hypot(*d) or 1e-9
                d /= Lg
                nrm = np.array([-d[1], d[0]]) * t / 2
                q_out(m, "plaster",
                      [w.at(p0[0] + nrm[0], p0[1] + nrm[1], n_off),
                       w.at(p1[0] + nrm[0], p1[1] + nrm[1], n_off),
                       w.at(p1[0] - nrm[0], p1[1] - nrm[1], n_off),
                       w.at(p0[0] - nrm[0], p0[1] - nrm[1], n_off)],
                      w.at((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, n_off - .4), color)
        a += adv * wdt


# ---------------------------------------------------------------- main build
def build(b, m, lod, r, P_):
    zg, z0 = b.zg, b.z0
    VG = zg - z0
    wall_c = P_.get("wall_color") or WALL
    tile_c = P_.get("roof_color") or TILE
    ring = [W2(a, n) for a, n in L]

    # ============================================================ LOD 2: flat massing
    if lod == 2:
        m.prism("flat", ring, z0, zg + EAVES, color=wall_c)
        m.prism("flat", [W3(-.3, -.3, 0), W3(26.8, -.3, 0), W3(26.8, NC, 0), W3(-.3, NC, 0)],
                zg + EAVES, zg + RIDGE, color=tile_c)
        m.prism("flat", [W3(26.8, NC, 0), W3(-.3, NC, 0), W3(-.3, 10.3, 0), W3(26.8, 10.3, 0)],
                zg + EAVES, zg + RIDGE, color=tile_c)
        for (n0, n1) in ((-4.2, NC), (NC, 14.5)):
            m.prism("flat", [W3(AC - 4.4, n0, 0), W3(AC + 4.4, n0, 0), W3(AC + 4.4, n1, 0), W3(AC - 4.4, n1, 0)],
                    zg + TEAVES, zg + TRIDGE, color=tile_c)
        m.prism("flat", [W3(*p, 0) for p in octa((AC, NC), DRUM_R)], zg + DRUM_B, zg + DRUM_T, color=BRICK)
        m.revolve("flat", [(DRUM_R * 1.02, 0), (DRUM_R * .95, .9), (DRUM_R * .52, 2.3), (.04, DOME_H)],
                  W3(AC, NC, zg + DOME_B), 8, color=METAL)
        for c in ((0, 0), (26.46, 0), (0, 9.95), (26.46, 9.95)):
            m.prism("flat", [W3(*p, 0) for p in octa(c, TUR_R)], zg + EAVES, zg + TUR_CAP, color=BRICK)
        m.prism("flat", [W3(PORCH_A - 2.6, PORCH_N0, 0), W3(PORCH_A, PORCH_N0, 0),
                         W3(PORCH_A, PORCH_N1, 0), W3(PORCH_A - 2.6, PORCH_N1, 0)],
                zg, zg + PED_TOP, color=wall_c)
        return

    ws = {i: Wall(ring[i], ring[(i + 1) % 12], z0, zg + EAVES) for i in range(12)}

    # ============================================================ walls
    for i, w in ws.items():
        m.wall("plaster_rough", w, color=wall_c if i % 2 else _tint(wall_c, .97))
        m.block("stone", w, 0, 0, w.L, VG + .75, .0, .06, _tint(STONE, .98))       # plinth
        m.block("brick", w, 0, VG + EAVES - .30, w.L, .30, .0, .08, BRICK_D)        # eaves cornice
    if lod == 0:
        for i, w in ws.items():                                                     # dentil course
            if w.L < 1.2:
                continue
            for u in np.arange(.35, w.L - .2, .55):
                m.block("brick", w, u - .09, VG + EAVES - .62, .18, .30, .0, .10, BRICK)
        rw = rng(b.id, "weather")                                                   # sun-weathered plaster patches
        for wi in (1, 5, 7, 11):
            w = ws[wi]
            for _ in range(2):
                m.panel("plaster_rough", w, rw.uniform(.4, max(.5, w.L - 2.8)),
                        rw.uniform(VG + .9, VG + EAVES - 2.2),
                        rw.uniform(1.1, 2.2), rw.uniform(.7, 1.5), .02, _tint(wall_c, .93))

    # ============================================================ gables: triangles, rake trim, oculus
    gwW = Wall(W2(0, 9.95), W2(0, 0), zg + EAVES, zg + RIDGE + .1)
    gwE = Wall(W2(26.46, 0), W2(26.46, 9.95), zg + EAVES, zg + RIDGE + .1)
    t_out(m, "plaster_rough", [W3(0, 0, zg + EAVES), W3(0, NC, zg + RIDGE), W3(0, 9.95, zg + EAVES)], W3(6, NC, zg + EAVES + 1), wall_c)
    t_out(m, "plaster_rough", [W3(26.46, 9.95, zg + EAVES), W3(26.46, NC, zg + RIDGE), W3(26.46, 0, zg + EAVES)], W3(20, NC, zg + EAVES + 1), wall_c)
    oculus(m, gwW, gwW.L / 2, RIDGE - EAVES - 1.05, .42)
    oculus(m, gwE, gwE.L / 2, RIDGE - EAVES - 1.05, .42)
    for w in (gwW, gwE):                                                            # brick bargeboards
        for s in (-1, 1):
            pts = [(w.L / 2 + s * NC * t, (RIDGE - EAVES) * (1 - t) + .12)
                   for t in np.linspace(0, 1, 7)]
            for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
                q_out(m, "brick", [w.at(u0, v0 - .30, .06), w.at(u1, v1 - .30, .06),
                                   w.at(u1, v1 + .06, .06), w.at(u0, v0 + .06, .06)],
                      w.at((u0 + u1) / 2, (v0 + v1) / 2, -.6), BRICK_D)
    m.box("roof_tile", W3(13.2, NC, zg + RIDGE + .05), (27.4, .34, .24),
          math.degrees(math.atan2(_A[1], _A[0])), _tint(tile_c, .9))

    # ============================================================ main gable roof
    ov = .35
    m.quad("roof_tile", W3(-ov, -ov, zg + EAVES), W3(26.46 + ov, -ov, zg + EAVES),
           W3(26.46 + ov, NC, zg + RIDGE), W3(-ov, NC, zg + RIDGE), tile_c)
    m.quad("roof_tile", W3(26.46 + ov, 9.95 + ov, zg + EAVES), W3(-ov, 9.95 + ov, zg + EAVES),
           W3(-ov, NC, zg + RIDGE), W3(26.46 + ov, NC, zg + RIDGE), _tint(tile_c, .96))
    if lod == 0:                                                                     # tile courses
        for t in np.linspace(.12, .95, 7):
            z = zg + EAVES + (RIDGE - EAVES) * t + .015
            ref = W3(13.2, NC, zg + EAVES - 2)
            n = -ov + (NC + ov) * t
            q_out(m, "roof_tile", [W3(-ov, n, z), W3(26.46 + ov, n, z),
                                   W3(26.46 + ov, n + .07, z), W3(-ov, n + .07, z)], ref, _tint(tile_c, .88))
            n = 9.95 + ov - (9.95 + ov - NC) * t
            q_out(m, "roof_tile", [W3(-ov, n, z), W3(26.46 + ov, n, z),
                                   W3(26.46 + ov, n - .07, z), W3(-ov, n - .07, z)], ref, _tint(tile_c, .88))

    # ============================================================ transept arms
    for sgn, y_out, y_in in ((1, 14.13, 9.95), (-1, -3.84, 0.0)):
        o2 = .3
        # end wall (outer) + gable triangle
        wend = Wout((19.12, y_out), (11.0, y_out), z0, zg + TEAVES, (0, sgn))
        m.wall("plaster_rough", wend, color=wall_c)
        m.block("stone", wend, 0, 0, wend.L, VG + .75, .0, .06, _tint(STONE, .98))
        m.block("brick", wend, 0, VG + TEAVES - .26, wend.L, .26, .0, .07, BRICK_D)
        gt = Wout((19.12, y_out), (11.0, y_out), zg + TEAVES, zg + TRIDGE + .1, (0, sgn))
        t_out(m, "plaster_rough", [W3(11.0, y_out, zg + TEAVES), W3(AC, y_out, zg + TRIDGE),
                                   W3(19.12, y_out, zg + TEAVES)],
              W3(AC, y_out - sgn * 2, zg + TEAVES + 1), wall_c)
        for s in (-1, 1):                                                            # rake trim
            pts = [(gt.L / 2 + s * (AC - 11.0) * t, (TRIDGE - TEAVES) * (1 - t) + .10)
                   for t in np.linspace(0, 1, 6)]
            for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
                q_out(m, "brick", [gt.at(u0, v0 - .24, .05), gt.at(u1, v1 - .24, .05),
                                   gt.at(u1, v1 + .04, .05), gt.at(u0, v0 + .04, .05)],
                      gt.at((u0 + u1) / 2, (v0 + v1) / 2, -.6), BRICK_D)
        # side walls of the arm
        for a, out, (nA, nB) in ((10.99, (-1, 0), (y_out, y_in)), (19.11, (1, 0), (y_in, y_out))):
            w = Wout((a, nA), (a, nB), z0, zg + TEAVES, out)
            m.wall("plaster_rough", w, color=_tint(wall_c, .97))
            m.block("stone", w, 0, 0, w.L, VG + .75, .0, .06, _tint(STONE, .98))
            m.block("brick", w, 0, VG + TEAVES - .26, w.L, .26, .0, .07, BRICK_D)
        # arm roof: two slopes, ridge N-S at a = AC
        ref = W3(AC, (y_in + y_out) / 2, zg + TEAVES - 2)
        for sa in (-1, 1):
            q_out(m, "roof_tile",
                  [W3(AC + sa * (4.4 + o2), y_out + sgn * o2, zg + TEAVES),
                   W3(AC, y_out + sgn * o2, zg + TRIDGE),
                   W3(AC, y_in - sgn * .4, zg + TRIDGE),
                   W3(AC + sa * (4.4 + o2), y_in - sgn * .4, zg + TEAVES)],
                  ref, tile_c if sa > 0 else _tint(tile_c, .96))
        m.box("roof_tile", W3(AC, (y_out + y_in) / 2, zg + TRIDGE + .04), (.3, abs(y_out - y_in) + .6, .2),
              90, _tint(tile_c, .9))
        # small arched window on the arm end wall
        arch_win(m, wend, wend.L / 2 - .45, VG + 1.6, .9, 1.5, lod, grille=False)

    # ============================================================ brick pilasters
    pil = [((0.0, 0.0), (1.0, 0.0)), ((0.0, 9.95), (1.0, 9.95)),
           ((26.46, 0.0), (25.46, 0.0)), ((26.46, 9.95), (25.46, 9.95)),
           ((10.99, 0.0), (10.99, -1.0)), ((19.11, 0.0), (19.11, -1.0)),
           ((11.0, 9.95), (11.0, 10.95)), ((19.12, 9.95), (19.12, 10.95))]
    for (p0, p1) in pil:
        w = Wall(W2(*p0), W2(*p1), z0, zg + EAVES)
        m.block("brick", w, 0, VG, min(w.L, 1.3), EAVES, .0, .14, BRICK)
        if lod == 0:
            m.block("brick", w, -.12, VG + EAVES - .5, min(w.L, 1.3) + .24, .5, .0, .18, BRICK_D)
    for (p0, p1) in (((10.99, -3.84), (11.99, -3.84)), ((19.11, -3.84), (18.11, -3.84)),
                     ((11.0, 14.13), (12.0, 14.13)), ((19.12, 14.13), (18.12, 14.13))):
        w = Wall(W2(*p0), W2(*p1), z0, zg + TEAVES)
        m.block("brick", w, 0, VG, min(w.L, 1.0), TEAVES, .0, .12, BRICK)

    # ============================================================ big arched windows
    gwWl = Wout((0, 9.95), (0, 0), zg, zg + RIDGE, (-1, 0))
    arch_win(m, gwWl, gwWl.L / 2 - 1.15, VG + 1.4, 2.3, 3.0, lod)
    gwEl = Wout((26.46, 0), (26.46, 9.95), zg, zg + RIDGE, (1, 0))
    arch_win(m, gwEl, gwEl.L / 2 - 1.15, VG + 1.4, 2.3, 3.0, lod)
    wsw = Wout((0, 0), (10.99, 0), zg, zg + EAVES, (0, -1))
    arch_win(m, wsw, 5.5 - .75, VG + 1.5, 1.5, 2.6, lod)
    wse = Wout((19.11, 0), (26.46, 0), zg, zg + EAVES, (0, -1))
    arch_win(m, wse, (26.46 - 19.11) / 2 - .75, VG + 1.5, 1.5, 2.6, lod)
    wnw = Wout((11.0, 9.95), (0, 9.95), zg, zg + EAVES, (0, 1))
    arch_win(m, wnw, wnw.L / 2 - .75, VG + 1.5, 1.5, 2.6, lod)
    wne = Wout((19.12, 9.95), (26.46, 9.95), zg, zg + EAVES, (0, 1))
    arch_win(m, wne, wne.L / 2 - .75, VG + 1.5, 1.5, 2.6, lod)

    # ============================================================ drum + dome
    d0 = [W3(p[0], p[1], zg + DRUM_B) for p in octa((AC, NC), DRUM_R)]
    d1 = [W3(p[0], p[1], zg + DRUM_T) for p in octa((AC, NC), DRUM_R)]
    frustum(m, "brick", d0, d1, BRICK)
    if lod == 0:
        for i in range(8):
            m.tube("brick", [d0[i], d1[i]], .09, 4, BRICK_D)
    c0 = [W3(p[0], p[1], zg + DRUM_T) for p in octa((AC, NC), DRUM_R * 1.10)]
    c1 = [W3(p[0], p[1], zg + DOME_B) for p in octa((AC, NC), DRUM_R * .98)]
    frustum(m, "brick", c0, c1, BRICK_D)
    m.polygon("brick", [p[:2] for p in c1], zg + DOME_B, color=BRICK_D)
    # drum windows on the four cardinal faces
    for k in range(4):
        na = math.radians(k * 90)
        Nv = np.array([math.cos(na), math.sin(na)])
        Tv = np.array([-Nv[1], Nv[0]])
        c = np.array([AC, NC]) + Nv * (DRUM_R * .93)
        w = Wout(tuple(c - Tv * .95), tuple(c + Tv * .95), zg + DRUM_B, zg + DRUM_T,
                 (float(Nv[0]), float(Nv[1])))
        arch_win(m, w, w.L / 2 - .42, 1.1, .84, 1.8, lod, grille=False)
    # ogee (pointed-convex) octagonal metal dome: slight bulge at the base, then
    # a concave sweep to the tip; ribbed on the facet edges
    prof = [(DRUM_R * 1.02, 0), (DRUM_R * 1.06, .38), (DRUM_R * .99, 1.05),
            (DRUM_R * .82, 1.85), (DRUM_R * .60, 2.55), (DRUM_R * .36, 3.12),
            (DRUM_R * .15, 3.5), (.02, DOME_H)]
    m.revolve("roof_metal", prof, W3(AC, NC, zg + DOME_B), 8, color=METAL, smooth=False)
    if lod == 0:
        for i in range(8):                                                    # ribs over the dome facet edges
            th = math.radians(i * 45)
            pts = [W3(AC + r * math.cos(th), NC + r * math.sin(th), zg + DOME_B + h)
                   for r, h in prof]
            m.tube("metal_dark", pts, .045, 4, METAL_D)
        for k in range(4):                                                     # 4 small spires on the drum corners
            th = math.radians(67.5 + k * 90)
            p = (AC + DRUM_R * 1.10 * math.cos(th), NC + DRUM_R * 1.10 * math.sin(th))
            zb = zg + DRUM_T - .15
            frustum(m, "brick", [W3(q[0], q[1], zb) for q in octa(p, .19)],
                    [W3(q[0], q[1], zb + .95) for q in octa(p, .15)], BRICK)
            frustum(m, "roof_metal", [W3(q[0], q[1], zb + .95) for q in octa(p, .23)],
                    [W3(q[0], q[1], zb + 1.62) for q in octa(p, .03)], METAL)
            ball(m, W3(p[0], p[1], zb + 1.60), .07)
    top = ball(m, W3(AC, NC, zg + DOME_B + DOME_H - .05), .15)
    cross(m, "metal_dark", W3(AC, NC, top), 1.3, .08, IRON)

    # ============================================================ turrets
    for c in ((0.15, .15), (26.31, .15), (0.15, 9.8), (26.31, 9.8)):
        turret(m, c, TUR_R, zg + EAVES - .4, zg + TUR_TOP, zg + TUR_CAP, lod, big=True)
    for c in ((11.35, -3.5), (18.77, -3.5), (11.35, 13.78), (18.77, 13.78)):
        turret(m, c, TTUR_R, zg + TEAVES - .3, zg + TTUR_TOP, zg + TTUR_CAP, lod, big=False)

    # ============================================================ entrance porch (east)
    pw0 = Wout((PORCH_A, PORCH_N0), (PORCH_A, PORCH_N1), zg, zg + PED_TOP, (1, 0))
    pwB = Wout((PORCH_A, PORCH_N0), (PORCH_A, PORCH_N1), z0, zg, (1, 0))
    m.wall("plaster_rough", pwB, color=wall_c)
    m.block("stone", pwB, 0, 0, pwB.L, VG + .75, .0, .06, _tint(STONE, .98))
    for nn, out in ((PORCH_N0, (0, -1)), (PORCH_N1, (0, 1))):
        w = Wout((26.46, nn), (PORCH_A, nn), z0, zg + PORCH_H, out)
        m.wall("plaster_rough", w, color=_tint(wall_c, .98))
        m.block("stone", w, 0, 0, w.L, VG + .7, .0, .06, _tint(STONE, .98))
    t_out(m, "plaster_rough", [W3(PORCH_A, PORCH_N0, zg + PORCH_H),
                               W3(PORCH_A, (PORCH_N0 + PORCH_N1) / 2, zg + PED_TOP),
                               W3(PORCH_A, PORCH_N1, zg + PORCH_H)],
          W3(PORCH_A - 1.5, (PORCH_N0 + PORCH_N1) / 2, zg + PORCH_H + .4), wall_c)
    # porch gable roof (metal), ridge E-W from the pediment back to the wall
    m.quad("roof_metal", W3(PORCH_A + .25, PORCH_N0 - .25, zg + PORCH_H + .05),
           W3(PORCH_A + .25, PORCH_N1 + .25, zg + PORCH_H + .05),
           W3(26.3, PORCH_N1 + .25, zg + PORCH_H - .5), W3(26.3, PORCH_N0 - .25, zg + PORCH_H - .5), METAL)
    # pediment rake trim
    for s in (-1, 1):
        pts = [(pw0.L / 2 + s * (PORCH_N1 - PORCH_N0) / 2 * t,
                PORCH_H + (PED_TOP - PORCH_H) * (1 - t) + .06)
               for t in np.linspace(0, 1, 6)]
        for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
            q_out(m, "plaster", [pw0.at(u0, v0 - .20, .07), pw0.at(u1, v1 - .20, .07),
                                 pw0.at(u1, v1 + .03, .07), pw0.at(u0, v0 + .03, .07)],
                  pw0.at((u0 + u1) / 2, (v0 + v1) / 2, -.6), _tint(wall_c, 1.04))
    # icon niche: terracotta arch band + gold fan + figure + halo (fan sits over the door arch)
    cu, cv, R = pw0.L / 2, VG + PORCH_H + .25, .85
    aa = np.linspace(0, math.pi, 13)
    for i in range(12):
        m.quad("brick", pw0.at(cu + R * math.cos(aa[i]), cv + R * math.sin(aa[i]), .05),
               pw0.at(cu + (R + .16) * math.cos(aa[i]), cv + (R + .16) * math.sin(aa[i]), .05),
               pw0.at(cu + (R + .16) * math.cos(aa[i + 1]), cv + (R + .16) * math.sin(aa[i + 1]), .05),
               pw0.at(cu + R * math.cos(aa[i + 1]), cv + R * math.sin(aa[i + 1]), .05), BRICK)
    for i in range(12):
        m.tri("plaster", np.array([pw0.at(cu + R * .86 * math.cos(aa[i]), cv + R * .86 * math.sin(aa[i]), .04),
                                   pw0.at(cu + R * .86 * math.cos(aa[i + 1]), cv + R * .86 * math.sin(aa[i + 1]), .04),
                                   pw0.at(cu, cv, .04)]), None, GOLD)
    if lod == 0:
        m.block("plaster", pw0, cu - .26, cv + .02, .52, .5, .05, .07, ROBE)        # robe
        m.block("plaster", pw0, cu - .11, cv + .52, .22, .2, .05, .08, SKIN)        # head
        for i in range(8):                                                          # halo
            a0, a1 = i * math.pi / 8, (i + 1) * math.pi / 8
            m.quad("plaster", pw0.at(cu + .12 * math.cos(a0), cv + .62 + .12 * math.sin(a0), .06),
                   pw0.at(cu + .17 * math.cos(a0), cv + .62 + .17 * math.sin(a0), .06),
                   pw0.at(cu + .17 * math.cos(a1), cv + .62 + .17 * math.sin(a1), .06),
                   pw0.at(cu + .12 * math.cos(a1), cv + .62 + .12 * math.sin(a1), .06), GOLD)
        m.block("plaster", pw0, cu - .32, cv + .08, .09, .42, .05, .07, BRONZE)     # blessing arm
    # the name in an arch of letters just outside the icon band
    arch_text(m, pw0, cu, cv, R + .30, 170, 10, "ХРАМ «СВЕТИ ПРОРОК ИЛИЯ»", .17, .045, BRICK_D, .06, xs=.8)
    # doors: wide arched dark double leaves, recessed, dark arch frame
    dw, dh, dv = 1.30, 2.0, .62
    m.panel("door", pw0, cu - dw, dv, dw * 2, dh, -.18, DOOR)
    for i in range(12):
        m.tri("door", np.array([pw0.at(cu, dv + dh, -.18),
                                pw0.at(cu + dw * math.cos(aa[i]), dv + dh + dw * math.sin(aa[i]), -.18),
                                pw0.at(cu + dw * math.cos(aa[i + 1]), dv + dh + dw * math.sin(aa[i + 1]), -.18)]),
              None, DOOR)
    if lod == 0:
        for k in range(1, 4):
            m.block("metal_dark", pw0, cu - dw + k * dw * .5 - .03, dv, .06, dh + .9, -.16, -.12, IRON)
        m.block("metal_dark", pw0, cu - .03, dv, .06, dh + dw * .95, -.16, -.12, IRON)
    for i in range(12):                                                            # door arch frame
        m.quad("metal_dark", pw0.at(cu + (dw + .05) * math.cos(aa[i]), dv + dh + (dw + .05) * math.sin(aa[i]), .06),
               pw0.at(cu + (dw + .30) * math.cos(aa[i]), dv + dh + (dw + .30) * math.sin(aa[i]), .06),
               pw0.at(cu + (dw + .30) * math.cos(aa[i + 1]), dv + dh + (dw + .30) * math.sin(aa[i + 1]), .06),
               pw0.at(cu + (dw + .05) * math.cos(aa[i + 1]), dv + dh + (dw + .30) * math.sin(aa[i + 1]), .06), IRON)
    m.block("metal_dark", pw0, cu - dw - .30, dv, .30, dh, .0, .06, IRON)
    m.block("metal_dark", pw0, cu + dw, dv, .30, dh, .0, .06, IRON)
    # side niche windows on the porch front (round-arched, dark)
    for un in (cu - 1.95, cu + 1.95):
        arch_win(m, pw0, un - .35, dv + .9, .7, .95, lod, grille=False)
    # steps (red tile) + stone landing
    for k in range(4):
        m.box("roof_tile", W3(PORCH_A + .40 + k * .30, (PORCH_N0 + PORCH_N1) / 2, zg + dv - .09 - k * .16),
              (.32, 4.3 + k * .12, .18), 0, _tint(TILE, 1.0 if k % 2 else .92))
    m.box("stone", W3(PORCH_A + .40 + 4 * .30 + .12, (PORCH_N0 + PORCH_N1) / 2, zg + .08),
          (.26, 4.6, .16), 0, _tint(STONE, .95))
    if lod == 0:                                                                    # raking railings
        midn = (PORCH_N0 + PORCH_N1) / 2
        for sgn in (-1, 1):
            ns = midn + sgn * 1.95
            m.tube("metal_dark", [W3(PORCH_A + .25, ns, zg + dv + .85),
                                  W3(PORCH_A + 1.75, ns, zg + .80)], .03, 5, IRON)
            for t in np.linspace(0, 1, 6):
                pz = zg + dv + .85 - t * (dv + .05)
                m.tube("metal_dark", [W3(PORCH_A + .25 + t * 1.5, ns, pz - .85),
                                      W3(PORCH_A + .25 + t * 1.5, ns, pz)], .022, 4, IRON)
    # mono-pitch metal wings along the east wall, falling away from the porch
    for (n0, n1) in ((.5, PORCH_N0 - .15), (PORCH_N1 + .15, 9.5)):
        za, zb = (3.15, 3.6) if n0 < PORCH_N0 else (3.6, 3.15)
        q_out(m, "roof_metal", [W3(26.46, n0, zg + za), W3(28.4, n0, zg + za),
                                W3(28.4, n1, zg + zb), W3(26.46, n1, zg + zb)],
              W3(27.4, (n0 + n1) / 2, zg + za - 1), _tint(METAL, .9))
        nlo = n0 if za < zb else n1
        m.box("roof_metal", W3(28.4, nlo, zg + min(za, zb) + .04), (.14, n1 - n0, .16), 0, METAL_D)
        if lod == 0:                                                                    # slim posts to the ground
            for nn2, zz in ((n0, za), (n1, zb)):
                m.tube("metal_dark", [W3(28.28, nn2, zg), W3(28.28, nn2, zg + zz - .05)], .035, 5, METAL_D)
    # flags on raking poles at the pediment corners
    for nn, sgn in ((PORCH_N0 - .45, -1), (PORCH_N1 + .45, 1)):
        ta, tn, tz = PORCH_A - .1, nn + sgn * .95, zg + 6.0
        m.tube("metal_dark", [W3(PORCH_A - .3, nn, zg + 3.5), W3(ta, tn, tz)], .035, 5, IRON)
        for dz, col in ((-.12, "#f2efe6"), (-.47, "#2e7d43"), (-.82, "#b3352b")):
            q_out(m, "fabric", [W3(ta, tn, tz + dz), W3(ta, tn + sgn * .85, tz + dz),
                                W3(ta, tn + sgn * .85, tz + dz - .35), W3(ta, tn, tz + dz - .35)],
                  W3(ta - 2, tn + sgn * .4, tz + dz - .17), col)
    cross(m, "metal_dark", W3(PORCH_A, (PORCH_N0 + PORCH_N1) / 2, zg + PED_TOP), .8, .06, IRON)

    # ============================================================ monument (west yard)
    ma, mn = -4.2, NC
    curb, cw = 1.70, .20                                     # bed half-size, curb width
    SOIL = "#4a3b2f"                                         # dark planted soil
    for dn in (-1, 1):                                       # stone curb, 4 mitred-ish slabs
        m.box("stone", W3(ma, mn + dn * (curb - cw / 2), zg + .17), (2 * curb, cw, .34), AROT, _tint(STONE, 1.0))
        m.box("stone", W3(ma + dn * (curb - cw / 2), mn, zg + .17), (2 * curb - 2 * cw, cw, .34), NROT, _tint(STONE, .97))
    m.polygon("paving", [W2(ma - curb + cw, mn - curb + cw), W2(ma + curb - cw, mn - curb + cw),
                         W2(ma + curb - cw, mn + curb - cw), W2(ma - curb + cw, mn + curb - cw)],
              zg + .26, color=SOIL)                          # soil bed, below curb top
    m.box("stone", W3(ma, mn, zg + .55), (1.7, 1.7, .5), AROT, _tint(GRAN, 1.15))
    m.box("stone", W3(ma, mn, zg + 1.02), (1.25, 1.25, .45), AROT, _tint(GRAN, 1.0))
    m.box("stone", W3(ma, mn, zg + 1.36), (.95, .95, .22), AROT, _tint(GRAN, .9))
    frustum(m, "stone", [W3(ma + s * .42, mn + t * .42, zg + 1.47) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
            [W3(ma + s * .26, mn + t * .26, zg + 3.9) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
            _tint(GRAN, .95))
    m.polygon("stone", [W2(ma + s * .26, mn + t * .26) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
              zg + 3.9, color=_tint(GRAN, .95))
    if lod == 0:
        # dark inscription plaque with carved letter lines on the die's west face
        m.box("metal_dark", W3(ma - .415, mn, zg + 1.95), (.06, .58, .44), AROT, IRON)
        for lz, lw in ((2.06, .42), (1.95, .50), (1.84, .34)):
            m.box("stone", W3(ma - .455, mn, zg + lz), (.02, lw, .035), AROT, _tint(STONE, 1.3))
        wmf = Wout((ma - .36, mn + .45), (ma - .36, mn - .45), zg, zg + 4, (-1, 0))
        for i in range(10):                                                        # bronze wreath
            a0, a1 = i * 2 * math.pi / 10, (i + 1) * 2 * math.pi / 10
            m.quad("metal", wmf.at(.45 + .20 * math.cos(a0), 2.72 + .20 * math.sin(a0), .06),
                   wmf.at(.45 + .28 * math.cos(a0), 2.72 + .28 * math.sin(a0), .06),
                   wmf.at(.45 + .28 * math.cos(a1), 2.72 + .28 * math.sin(a1), .06),
                   wmf.at(.45 + .20 * math.cos(a1), 2.72 + .20 * math.sin(a1), .06), BRONZE)
        cross(m, "metal_dark", W3(ma, mn, zg + 4.0), .5, .05, IRON)