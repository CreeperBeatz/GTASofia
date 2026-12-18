"""Театър „Българска армия" (Bulgarian Army Theatre, 1970s modernist block) -
modelled from the real 4-point footprint and the cityphotos:
  - light grey plaster block, 5 levels, 15.2 m to the parapet;
  - ground floor clad in dark green-grey polished stone: glass storefronts,
    central entrance, stone pilasters, poster cases; reached by broad steps
    (the street falls ~1.5 m);
  - silver metal entrance canopy across the whole facade with a dark red
    soffit band and big stroke-lettered "ТЕАТЪР • БЪЛГАРСКА АРМИЯ" on the
    fascia;
  - a huge screen of horizontal metal louvers (5.5-14.9 m) over dark glass
    covering the middle bays;
  - black LED screen box mounted on the right section;
  - rows of white-framed windows (some with roller blinds, a few AC units).
Local frame: u 0..28.03 along the Rakovsky facade (edge 1, p1->p2), w
positive OUTWARD from that facade (the block lies at negative w, 38.1 deep).
Heights in metres above b.zg unless noted.
Params: wall_color, roof_color, accent."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall

WALL = "#c9c9c3"     # light grey plaster
TRIM = "#e3e3df"     # white trim / window frames
FRM_G = "#9ba0a2"    # grey frames (a minority)
DARK = "#454a49"     # dark green-grey stone cladding
PIL = "#565b59"      # pilasters, a touch lighter
CANOPY = "#b6bbbf"   # silver metal canopy
RED = "#5e2a26"      # dark red soffit band / ticket banner
GLASS = "#2a3138"
GLASS_D = "#4d555a"  # louver backdrop: mid grey, not black (photos 4/5)
SLAT = "#b9bec2"     # louver slats: light silver
SCREEN = "#14181c"   # LED screen
LETTER = "#f2f2ee"
DECK = "#8e9294"
BLIND = "#b4b8ba"
ALU = "#8f9498"      # aluminium mullions

# local frame: origin at ring point 1 (SW corner of the Rakovsky facade)
_O = np.array([3306.7, 1903.34])
_U = np.array([0.4724, 0.8816])      # along the facade, towards p2 (NE)
_W = np.array([0.8816, -0.4724])     # outward from the facade

FAC_L = 28.03            # Rakovsky facade (edge 1)
DEP = 38.10              # depth to the back wall
TOP = 15.05              # wall top; coping 14.95..15.20
GF_TOP = 4.30            # dark cladding band
CAN_Z0, CAN_Z1 = 3.95, 5.05          # canopy fascia
CAN_TOP = 5.45                        # canopy slab top
CAN_W = 3.30                          # canopy projection
LOU = (6.8, 21.2, 5.55, 14.85)        # louver screen u0,u1,z0,z1
STEPS = 5

zg = 0.0                 # set in build()


def P(u, w):
    p = _O + _U * u + _W * w
    return (float(p[0]), float(p[1]))


def _tint(c, k):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


# ---------------------------------------------------------------- stroke lettering
GLYPHS = {
    "Т": [((.295, 0), (.295, .93)), ((0, .93), (.59, .93))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .46), (.50, .46)), ((0, 0), (.55, 0))],
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "Ъ": [((0, 0), (0, .93)), ((0, .50), (.32, .50)), ((.32, .50), (.32, .05)), ((.32, .05), (0, .05)),
          ((.46, 0), (.46, .93)), ((.46, .93), (.80, .93))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.50, .93)), ((.50, .93), (.56, .70)),
          ((.56, .70), (.50, .46)), ((.50, .46), (0, .46))],
    "Б": [((0, 0), (0, .93)), ((0, .93), (.50, .93)), ((0, .50), (.52, .50)),
          ((.52, .50), (.56, .25)), ((.56, .25), (.52, 0)), ((.52, 0), (0, 0))],
    "Л": [((.02, 0), (.16, .93)), ((.16, .93), (.59, .93)), ((.59, .93), (.59, 0))],
    "Г": [((0, 0), (0, .93)), ((0, .93), (.56, .93))],
    "С": [((.56, .82), (.30, .93)), ((.30, .93), (.06, .80)), ((.06, .80), (0, .55)),
          ((0, .55), (.06, .22)), ((.06, .22), (.30, .05)), ((.30, .05), (.56, .14))],
    "К": [((0, 0), (0, .93)), ((.57, .93), (.05, .46)), ((.05, .46), (.57, 0))],
    "М": [((0, 0), (0, .93)), ((.68, 0), (.68, .93)), ((0, .93), (.34, .12)), ((.34, .12), (.68, .93))],
    "И": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, 0), (.59, .93))],
    "Я": [((.59, 0), (.59, .93)), ((.59, .93), (.16, .93)), ((.16, .93), (.05, .70)),
          ((.05, .70), (.16, .46)), ((.16, .46), (.59, .46)), ((.32, .46), (.59, 0))],
    "•": [((.24, .38), (.40, .54))],
}
GW = {"М": .68, "Ъ": .80, "Я": .59, "•": .40}


def text_width(s, h, sx=1.0):
    adv = sum((.40 if ch == " " else GW.get(ch, .59) * 1.16) * h * sx for ch in s[:-1])
    return adv + GW.get(s[-1], .59) * h * sx


def _strokes(ch, h, sx, x, z0):
    """List of stroke segments (in the u/z plane) for one glyph at (x, z0)."""
    for a, b in GLYPHS[ch]:
        yield (x + a[0] * sx * h, z0 + a[1] * h), (x + b[0] * sx * h, z0 + b[1] * h)


def _bar_quad(m, pt, au, az, bu, bz, t, color):
    dx, dz = bu - au, bz - az
    L = math.hypot(dx, dz) or 1.0
    pu, pz = -dz / L * t / 2, dx / L * t / 2
    m.quad("plastic", pt(au - pu, az - pz), pt(bu - pu, bz - pz),
           pt(bu + pu, bz + pz), pt(au + pu, az + pz), color)


def fascia_text(m, s, h, sx, u_c, wf, z0, color):
    """Stroke lettering on the canopy fascia plane w=wf, centred on u_c."""
    x = u_c - text_width(s, h, sx) / 2
    t = .15 * h

    def pt(uu, zz):
        return (*P(uu, wf), zg + zz)

    for ch in s:
        if ch == " ":
            x += .40 * h * sx
            continue
        for (au, az), (bu, bz) in _strokes(ch, h, sx, x, z0):
            _bar_quad(m, pt, au, az, bu, bz, t, color)
        x += GW.get(ch, .59) * 1.16 * h * sx


# ---------------------------------------------------------------- windows
def win(m, w, u, v, wd, h, r, lod, blind=None, ac=False):
    """Overlay window on a solid wall: glass + frame + sill (+blind, +AC)."""
    if blind is None:
        blind = lod == 0 and r.random() < .28
    frm = FRM_G if (lod == 0 and r.random() < .22) else TRIM
    g = _tint(GLASS, .9 + r.random() * .35)
    n = .035
    m.quad("glass", w.at(u, v, n), w.at(u + wd, v, n), w.at(u + wd, v + h, n), w.at(u, v + h, n), g)
    if lod == 0:
        if blind:
            m.quad("plastic", w.at(u + .02, v + h * .45, n + .015), w.at(u + wd - .02, v + h * .45, n + .015),
                   w.at(u + wd - .02, v + h - .02, n + .015), w.at(u + .02, v + h - .02, n + .015), BLIND)
        f = .07
        for u0, v0, u1, v1 in ((u, v, u + f, v + h), (u + wd - f, v, u + wd, v + h),
                               (u, v + h - f, u + wd, v + f), (u, v, u + wd, v + f),
                               (u + wd / 2 - .03, v, u + wd / 2 + .03, v + h)):
            m.quad("plastic", w.at(u0, v0, n + .02), w.at(u1, v0, n + .02),
                   w.at(u1, v1, n + .02), w.at(u0, v1, n + .02), frm)
        m.block("plaster", w, u - .09, v - .07, wd + .18, .07, -.02, .10, TRIM)   # sill
        if ac:
            p = w.at(u + wd * .5, v - .55, .24)
            m.box("metal", (p[0], p[1], p[2]), (.75, .38, .52), w.angle, "#cfd2d2")


def build(b, m, lod, r, P_):
    global zg
    zg = b.zg
    ring = [tuple(p) for p in b["ring"]]
    z0 = b.z0
    VG = zg - z0
    col_w = P_.get("wall_color") or WALL
    col_r = P_.get("roof_color") or DECK
    rot = math.degrees(math.atan2(_U[1], _U[0]))

    # ================================================================ LOD 2: flat massing
    if lod == 2:
        m.prism("flat", ring, z0, zg + TOP, color=col_w, top=False)
        return

    # ================================================================ shell walls
    for i in range(4):
        w = Wall(ring[i], ring[(i + 1) % 4], z0, zg + TOP)
        m.wall("plaster", w, color=_tint(col_w, .97 + r.random() * .06))
    # coping + deck + roof structures
    cor = list(Polygon(ring).buffer(.12).exterior.coords)[:-1]
    m.prism("plaster", cor, zg + 14.95, zg + 15.20, color=TRIM, top=True)
    m.polygon("concrete", ring, zg + 14.95, color=col_r)
    if lod == 0:
        for uu, ww, sx in ((6.0, -12.0, 2.6), (19.0, -26.0, 1.8)):
            p = P(uu, ww)
            m.box("metal", (p[0], p[1], zg + 15.35), (sx, 1.6, .8), rot, "#a9adaf")

    # dark stone cladding on the ground floor, all round (its face stands .05 out)
    dk = list(Polygon(ring).buffer(.05).exterior.coords)[:-1]
    m.prism("plaster", dk, z0, zg + GF_TOP, color=DARK, top=False)

    # ================================================================ rows of windows
    rows = (5.60, 8.70, 11.80)
    WH, WW = 2.05, 1.50
    wf = Wall(ring[1], ring[2], z0, zg + TOP)           # Rakovsky facade
    for uc in (1.9, 4.9, 23.0, 25.9):                   # side sections only
        for z in rows:
            win(m, wf, uc - WW / 2, VG + z, WW, WH, r, lod, ac=(r.random() < .18))
    for i in (0, 2):                                    # long side walls
        w = Wall(ring[i], ring[(i + 1) % 4], z0, zg + TOP)
        n = 8
        for k in range(n):
            uc = (k + .5) * w.L / n
            for z in rows:
                win(m, w, uc - WW / 2, VG + z, WW, WH, r, lod, ac=(r.random() < .12))
    w = Wall(ring[3], ring[0], z0, zg + TOP)            # back
    for k in range(6):
        uc = (k + .5) * w.L / 6
        for z in rows:
            win(m, w, uc - WW / 2, VG + z, WW, WH, r, lod)

    # ================================================================ ground floor storefronts
    gz0 = .15
    # display glass with aluminium mullions, bays between the pilasters
    for a, bb in ((1.6, 6.0), (7.2, 11.7), (17.7, 21.3), (22.5, 26.7)):
        m.quad("glass", wf.at(a, VG + gz0, .12), wf.at(bb, VG + gz0, .12),
               wf.at(bb, VG + 3.45, .12), wf.at(a, VG + 3.45, .12), _tint(GLASS, .85))
        nm = max(2, round((bb - a) / 1.5))
        for k in range(nm + 1):
            uc = a + (bb - a) * k / nm
            m.quad("metal", wf.at(uc - .045, VG + gz0, .14), wf.at(uc + .045, VG + gz0, .14),
                   wf.at(uc + .045, VG + 3.45, .14), wf.at(uc - .045, VG + 3.45, .14), ALU)
        m.quad("metal", wf.at(a, VG + 2.55, .14), wf.at(bb, VG + 2.55, .14),
               wf.at(bb, VG + 2.64, .14), wf.at(a, VG + 2.64, .14), ALU)
    # central entrance: glass doors
    m.quad("glass", wf.at(12.7, VG + .1, .12), wf.at(16.7, VG + .1, .12),
           wf.at(16.7, VG + 3.5, .12), wf.at(12.7, VG + 3.5, .12), _tint(GLASS, .8))
    for uc in (12.7, 14.7, 16.7):
        m.quad("metal", wf.at(uc - .06, VG + .1, .14), wf.at(uc + .06, VG + .1, .14),
               wf.at(uc + .06, VG + 3.5, .14), wf.at(uc - .06, VG + 3.5, .14), ALU)
    m.quad("metal", wf.at(12.7, VG + 3.42, .14), wf.at(16.7, VG + 3.42, .14),
           wf.at(16.7, VG + 3.5, .14), wf.at(12.7, VG + 3.5, .14), ALU)
    if lod == 0:
        for uc in (14.35, 14.65, 15.35, 15.65):         # door pull bars
            m.quad("metal", wf.at(uc - .02, VG + .9, .17), wf.at(uc + .02, VG + .9, .17),
                   wf.at(uc + .02, VG + 1.8, .17), wf.at(uc - .02, VG + 1.8, .17), "#c8ccce")
    # pilasters
    for uc in (1.0, 6.6, 12.3, 17.1, 21.9, 27.3):
        m.block("plaster", wf, uc - .45, VG + gz0 - .15, .90, GF_TOP - gz0 - .20, .02, .16, PIL)
        m.block("plaster", wf, uc - .52, VG + GF_TOP - .50, 1.04, .18, .02, .20, _tint(PIL, 1.1))
    if lod == 0:
        # poster cases + lamps over the entrance + red "КАСА" banner
        for uc in (11.4, 18.0):
            m.block("metal_dark", wf, uc - .5, VG + .8, 1.0, 1.5, .02, .14, "#3a3f42")
            m.quad("plastic", wf.at(uc - .42, VG + .88, .17), wf.at(uc + .42, VG + .88, .17),
                   wf.at(uc + .42, VG + 2.22, .17), wf.at(uc - .42, VG + 2.22, .17), _tint(GLASS, 1.6))
        for uc in (12.3, 17.1):
            m.block("metal_dark", wf, uc - .09, VG + 3.0, .18, .34, .16, .34, "#2f3437")
            m.quad("plastic", wf.at(uc - .07, VG + 2.92, .37), wf.at(uc + .07, VG + 2.92, .37),
                   wf.at(uc + .07, VG + 3.0, .37), wf.at(uc - .07, VG + 3.0, .37), "#e8d9a8")
        # vertical red ticket banner right of the entrance
        m.block("plaster", wf, 19.6, VG + 1.1, .62, 2.7, .02, .10, RED)
        zz = VG + 3.62
        for ch in "КАСА":
            for (a, b2) in GLYPHS[ch]:
                _bar_quad(m, lambda uu, jj: wf.at(uu, jj, .13),
                          19.72 + a[0] * .48, zz - (.93 - a[1]) * .45,
                          19.72 + b2[0] * .48, zz - (.93 - b2[1]) * .45, .055, LETTER)
            zz -= .55

    # ================================================================ platform, steps, cheeks
    drop = zg + 34.30                        # ~1.44 m down to the pavement
    p = P(FAC_L / 2, 1.275)
    m.box("concrete", (p[0], p[1], (z0 + zg + .02) / 2), (FAC_L + .8, 2.65, zg + .02 - z0), rot, "#b0ada5")
    for k in range(STEPS):
        top_z = zg - drop * (k + 1) / STEPS
        w_out = 2.6 + (k + 1) * .34
        p = P(FAC_L / 2, (2.55 + w_out) / 2)
        m.box("concrete", (p[0], p[1], (z0 + top_z) / 2), (FAC_L + .8, w_out - 2.55, top_z - z0), rot,
              _tint("#a7a49c", 1.0 if k % 2 else .96))
    for uu in (-.55, FAC_L + .15):           # cheek walls at the ends of the steps
        p = P(uu + .2, 2.15)
        m.box("concrete", (p[0], p[1], (z0 + zg + .35) / 2), (.4, 4.5, zg + .35 - z0), rot, _tint("#a7a49c", .95))

    # ================================================================ canopy
    u0, u1 = .5, FAC_L - .5
    p = P(FAC_L / 2, CAN_W / 2)
    m.box("metal", (p[0], p[1], zg + (CAN_Z1 + CAN_TOP) / 2), (u1 - u0, CAN_W, CAN_TOP - CAN_Z1), rot, CANOPY)
    p = P(FAC_L / 2, CAN_W - .11)
    m.box("metal", (p[0], p[1], zg + (CAN_Z0 + CAN_Z1) / 2), (u1 - u0, .22, CAN_Z1 - CAN_Z0), rot, CANOPY)
    p = P(FAC_L / 2, (CAN_W - .22) / 2)
    m.box("plaster", (p[0], p[1], zg + CAN_Z0 - .10), (u1 - u0, CAN_W - .22, .20), rot, RED)
    if lod == 0:
        # lettering band: a slightly darker silver strip so the pale letters read
        # at street distance (photo 5: letters stand out against the fascia)
        m.box("metal", (P(FAC_L / 2, CAN_W + .005)[0], P(FAC_L / 2, CAN_W + .005)[1],
                        zg + (CAN_Z0 + .10 + CAN_Z1 - .10) / 2),
              (u1 - u0 - .3, .05, CAN_Z1 - CAN_Z0 - .20), rot, _tint(CANOPY, .78))
        fascia_text(m, "ТЕАТЪР • БЪЛГАРСКА АРМИЯ", .88, 1.5, FAC_L / 2, CAN_W + .05,
                    CAN_Z0 + .11, LETTER)

    # ================================================================ louver screen
    lu0, lu1, lz0, lz1 = LOU
    wl = Wall(P(lu0 - .3, 0), P(lu1 + .3, 0), z0, zg + TOP)
    m.quad("plastic", wl.at(0, VG + lz0 - .3, .07), wl.at(wl.L, VG + lz0 - .3, .07),
           wl.at(wl.L, VG + lz1 + .25, .07), wl.at(0, VG + lz1 + .25, .07), GLASS_D)
    if lod == 0:
        # thin bright slats on a light pitch: reads as the silver screen of photo 5
        nl = int((lz1 - lz0) / .44)
        ws = Wall(P(lu0, 0), P(lu1, 0), z0, zg + TOP)
        for k in range(nl + 1):
            m.block("metal", ws, 0, VG + lz0 + k * .44, lu1 - lu0, .13, .16, .46,
                    _tint(SLAT, .96 + (k % 3) * .02))
        for uu in (lu0 - .28, lu1 + .06):
            m.block("metal", ws, uu - lu0, VG + lz0 - .3, .22, lz1 - lz0 + .55, .10, .50, "#878d91")

    # ================================================================ LED screen (right section)
    if lod == 0:
        s0, s1, zs0, zs1 = 21.7, 26.9, 8.15, 11.45
        wq = Wall(P(s0, 0), P(s1, 0), z0, zg + TOP)
        m.block("metal_dark", wq, 0, VG + zs0, s1 - s0, zs1 - zs0, .08, .52, "#2b3033")
        m.quad("plastic", wq.at(.18, VG + zs0 + .18, .55), wq.at(s1 - s0 - .18, VG + zs0 + .18, .55),
               wq.at(s1 - s0 - .18, VG + zs1 - .18, .55), wq.at(.18, VG + zs1 - .18, .55), SCREEN)
        for uc in (s0 + 1.2, s1 - 1.2):
            m.block("metal_dark", wq, uc - s0 - .06, VG + zs0 - .55, .12, .62, .02, .30, "#2b3033")