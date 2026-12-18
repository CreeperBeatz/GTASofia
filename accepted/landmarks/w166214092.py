"""Театър „София“ (Sofia Theatre, 1981-83, brutalist): beige limestone-clad ziggurat.

Modelled from the OSM footprint, the mapped auditorium part and the cityphotos:
  - a low flat-roofed entrance podium over the whole footprint (warm beige stone,
    ashlar joint lines), with a wide recessed-bay entrance facade on the west:
    four tall bays between massive pilasters, deep dark reveals, wooden doors,
    the blue "ТЕАТЪР СОФИЯ" sign, a bronze coat-of-arms relief, and a broad stair;
  - behind it the auditorium: three stacked, shrinking faceted drums covered in
    abstract carved-relief bands (random vertical ribs on a frieze backing) and a
    tall tower block on top, plus the big faceted frieze slab at the NE corner;
  - the perforated bronze sculpture ("tourism=artwork") on the plaza NW of the stair.
Local frame: u = north metres, w = east metres from O = (4634.40, 2177.00).
Params: wall_color, wall_color2 (drums), accent (sign blue), roof_color.
"""
import math
import numpy as np
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient
from ks import Wall, Opening, ground

# ---- colours (muted, sun-faded limestone) ----
WALL = "#d3c6a9"      # limestone cladding
WALL2 = "#cabb9c"     # slightly darker patches
JOINT = "#b6a888"     # ashlar joint shadow lines
FRIEZE = "#c7b995"    # carved relief backing
RIB = "#e2d6b8"       # relief ribs (lighter, catch the sun)
DECK = "#8f8b80"      # roof deck
DARK = "#2c3036"      # dark recess glass
WOOD = "#5c452e"      # door frames
BRONZE = "#4a3c28"    # coat of arms / sculpture
BLUE = "#2e5f9e"      # name sign background
POSTER = ["#c8b84a", "#d8d2c2", "#b05a3c", "#7d8f9b"]
CONC = "#b3ab9c"      # stairs / cheeks

# ---- frame ----
_O = np.array([4634.40, 2177.00])


def P(u, w):
    p = _O + np.array([w, u])
    return (float(p[0]), float(p[1]))


# auditorium part footprint in local (u, w)
PART = [(40.82, 35.94), (34.94, 35.69), (35.09, 28.32), (30.76, 21.62), (14.62, 21.19),
        (4.55, 33.28), (3.82, 49.97), (5.05, 52.60), (34.00, 53.70), (40.21, 54.00)]

# ---- heights above zg ----
POD = 8.0             # podium top (b.height)
POD_FLOOR = 1.5       # entrance floor above the street
TIER_A = (7.85, 12.2)
TIER_B = (12.2, 15.6)
TIER_C = (15.6, 18.4)
TOWER = (18.4, 20.8)
SLAB = (12.2, 17.6)   # NE frieze slab on tier A

_zg = 0.0             # set in build()


# ---------------------------------------------------------------- stroke lettering
GLYPHS = {
    "Т": [((0, 1), (.66, 1)), ((.33, 1), (.33, 0))],
    "Е": [((0, 0), (0, 1)), ((0, 1), (.50, 1)), ((0, .50), (.42, .50)), ((0, 0), (.50, 0))],
    "А": [((0, 0), (.33, 1)), ((.66, 0), (.33, 1)), ((.15, .32), (.51, .32))],
    "Ъ": [((.16, 0), (.16, 1)), ((0, 1), (.34, 1)),
          ((.16, .52), (.66, .52)), ((.66, 0), (.66, .52)), ((.16, .02), (.66, .02))],
    "Р": [((0, 0), (0, 1)), ((0, 1), (.50, 1)), ((.50, .55), (.50, 1)), ((0, .55), (.50, .55))],
    "С": [((.60, .92), (.18, 1)), ((.18, 1), (.02, .72)), ((.02, .72), (.02, .28)),
          ((.02, .28), (.18, 0)), ((.18, 0), (.60, .08))],
    "О": [((.18, 1), (.48, 1)), ((.48, 1), (.64, .74)), ((.64, .74), (.64, .26)),
          ((.64, .26), (.48, 0)), ((.48, 0), (.18, 0)), ((.18, 0), (.02, .26)),
          ((.02, .26), (.02, .74)), ((.02, .74), (.18, 1))],
    "Ф": [((.33, -.10), (.33, 1.10)),
          ((.10, .78), (.56, .78)), ((.56, .78), (.66, .55)), ((.66, .55), (.66, .45)),
          ((.66, .45), (.56, .22)), ((.56, .22), (.10, .22)), ((.10, .22), (.0, .45)),
          ((.0, .45), (.0, .55)), ((.0, .55), (.10, .78))],
    "И": [((0, 0), (0, 1)), ((.55, 0), (.55, 1)), ((0, 1), (.55, 0))],
    "Я": [((.62, 0), (.62, 1)), ((.30, .55), (.62, .55)), ((.30, 1), (.62, 1)),
          ((.30, .55), (.30, 1)), ((.30, .55), (.02, .02))],
}


def _bar(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n, t=.15, adv=.80):
    x = u
    for ch in s:
        if ch == " ":
            x += .38 * h
            continue
        for a, b in GLYPHS[ch]:
            _bar(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), t * h, n, color)
        x += adv * h
    return x - u


def _tint(c, k):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


# ---------------------------------------------------------------- carved relief band
def carve_band(m, ring, z0, z1, seed, r, dense=1.0):
    """Dense carved-relief frieze around a polygon: the band is split into framed
    panels by recessed shadow joints, each panel filled with stacked motif blocks
    (the 'carved limestone mosaic' of the real building)."""
    rr = list(orient(Polygon(ring), 1.0).exterior.coords)[:-1]
    zb, zh = z0 + .22, z1 - .30
    H = zh - zb
    if H < .5:
        return
    for i in range(len(rr)):
        p, q = np.array(rr[i]), np.array(rr[(i + 1) % len(rr)])
        w = Wall(p, q, zb, zh)
        if w.L < 1.0:
            continue
        m.block("plaster", w, 0, 0, w.L, H, .0, .04, FRIEZE)
        u = 0.0
        while u < w.L - .35:
            gw = min(1.2 + r.random() * 1.5, w.L - u)          # framed panel width
            if u > .01:                                         # recessed shadow joint
                m.block("plaster", w, u - .08, .02, .16, H - .04, -.09, -.02, _tint(FRIEZE, .58))
            m.block("plaster", w, u + .05, H - .13, gw - .10, .11, .04, .10, _tint(FRIEZE, 1.07))
            m.block("plaster", w, u + .05, .02, gw - .10, .11, .04, .10, _tint(FRIEZE, .88))
            v = .15
            while v < H - .16:                                  # stacked motif rows
                bh = min(H * (.20 + .34 * r.random()), H - .16 - v)
                bu = u + .10
                while bu < u + gw - .16:
                    bw = min(.26 + r.random() * .80, u + gw - .16 - bu)
                    if bw > .12 and bh > .09:
                        col = _tint(RIB, .90 + r.random() * .18) if r.random() < .74 \
                            else _tint(FRIEZE, .78)
                        m.block("plaster", w, bu, v, bw, bh, .05, .09 + .19 * r.random() * dense, col)
                    bu += bw + .05
                v += bh + .05
            u += gw


# ---------------------------------------------------------------- sculpture (bronze, perforated look)
def sculpture(m, u, w, z):
    """Stylised perforated bronze horns on a stone pedestal (the artwork at the plaza)."""
    x, y = P(u, w)
    m.box("stone", (x, y, z + .30), (2.6, 1.4, .6), 0, "#a89f8f")
    rot = math.radians(25)
    for k, (du, hw, hh, tilt) in enumerate([(-.75, .34, 2.9, -.42), (-.15, .42, 3.3, -.16), (.55, .30, 2.5, .18)]):
        # two curved tubes per horn + cross ribs = perforated feel
        pts = []
        for t in np.linspace(0, 1, 7):
            off = du + math.sin(t * 2.4) * .35 * (1 if k % 2 else -1)
            zz = z + .6 + hh * t
            pts.append((x + (off + t * tilt * 2) * math.cos(rot), y + (off + t * tilt * 2) * math.sin(rot) + hw * math.sin(t * math.pi) * .3, zz))
        for s in (-1, 1):
            q = [(px + s * hw * math.cos(rot + 1.2), py + s * hw * math.sin(rot + 1.2), pz) for px, py, pz in pts]
            m.tube("metal_dark", q, .09 + .05 * (1 - k * .2), sides=6, color=_tint(BRONZE, 1.0 + .15 * s))
        # rungs between the two tubes
        for i in (2, 3, 4):
            t = np.linspace(0, 1, 7)[i]
            off = du + math.sin(t * 2.4) * .35 * (1 if k % 2 else -1)
            zz = z + .6 + hh * t
            cx, cy = x + (off + t * tilt * 2) * math.cos(rot), y + (off + t * tilt * 2) * math.sin(rot) + hw * math.sin(t * math.pi) * .3
            a = (cx - hw * math.cos(rot + 1.2), cy - hw * math.sin(rot + 1.2), zz)
            b = (cx + hw * math.cos(rot + 1.2), cy + hw * math.sin(rot + 1.2), zz)
            m.tube("metal_dark", [a, b], .06, 5, BRONZE)


# ---------------------------------------------------------------- main build
def build(b, m, lod, r, P_):
    global _zg
    _zg = b.zg
    zg, z0 = b.zg, b.z0
    ring = [tuple(p[:2]) for p in b["ring"]]
    wall_c = P_.get("wall_color") or WALL
    drum_c = P_.get("wall_color2") or _tint(WALL, .97)
    blue = P_.get("accent") or BLUE
    VG = zg - z0                     # v of ground-floor level on walls that start at z0
    top = zg + POD

    # ============================================================ LOD 2: flat massing
    if lod == 2:
        m.prism("flat", ring, z0, top, color=wall_c, top=False)
        for (buf, (za, zb)) in ((-1.0, TIER_A), (-5.0, TIER_B), (-9.0, TIER_C), (-12.5, TOWER)):
            g = orient(Polygon(PART).buffer(buf), 1.0)
            rr = [P(u, w) for u, w in list(g.exterior.coords)[:-1]]
            m.prism("flat", rr, zg + za, zg + zb, color=drum_c, top=False)
        m.prism("flat", [P(28, 44.5), P(40, 44.5), P(40, 52.4), P(28, 52.4)], zg + SLAB[0], zg + SLAB[1], color=drum_c, top=False)
        return

    # ============================================================ podium: whole footprint to 8 m
    Fw = Wall(ring[23], ring[24], z0, top)         # west entrance facade (faces the street)
    NBAYS = {5: 3, 8: 5, 14: 4, 16: 2}             # long free side walls get service bays
    for i in range(len(ring)):
        w = Wall(ring[i], ring[(i + 1) % len(ring)], z0, top)
        if i == 23:
            continue
        col = wall_c if r.random() < .8 else _tint(wall_c, .955)
        offs = []
        if i in (19, 21) and w.L > 2.5:            # narrow slot windows on the NW step walls
            for uu in (w.L * .3, w.L * .7):
                offs.append(Opening(uu - .3, VG + 2.2, .6, 2.6, .35))
                m.panel("glass", w, uu - .3, VG + 2.2, .6, 2.6, -.28, DARK)
        if i in NBAYS:                             # recessed service bays / slit windows
            nb = NBAYS[i]
            step = w.L / nb
            for k in range(nb):
                cu = step * (k + .5)
                if r.random() < .8:
                    offs.append(Opening(cu - .9, VG + .35, 1.8, 2.7, .9))
                    m.panel("glass", w, cu - .9, VG + .35, 1.8, 2.7, -.85, DARK)
                    m.block("wood", w, cu - .92, VG + .35, .1, 2.7, -.8, -.02, WOOD)
                    m.block("wood", w, cu + .82, VG + .35, .1, 2.7, -.8, -.02, WOOD)
                    if r.random() < .6:
                        m.panel("flat", w, cu - .62, VG + 1.05, .8, 1.1, -.22, r.choice(POSTER))
                else:
                    offs.append(Opening(cu - .35, VG + 1.1, .7, 2.3, .45))
                    m.panel("glass", w, cu - .35, VG + 1.1, .7, 2.3, -.40, DARK)
        m.wall("plaster", w, offs, color=col)
        if w.L > 1.2:                              # ashlar joint lines
            for k in range(6):
                v = VG + .6 + k * 1.25
                if v < w.H - .4 and not any(o.v - .05 < v < o.v + o.h + .05 for o in offs):
                    m.panel("plaster", w, 0, v, w.L, .05, .022, JOINT)
        if i in (5, 8, 14) and lod == 0:           # floodlight brackets near the wall top
            for fr in (.28, .72):
                fu = w.L * fr
                m.block("metal_dark", w, fu - .05, VG + 5.35, .1, .1, 0, .55, "#23262a")
                m.block("metal_dark", w, fu - .24, VG + 5.28, .48, .34, .45, .78, "#23262a")

    # entrance facade with bays
    offs = []
    BAYS = [3.2, 9.4, 15.3, 21.5]                  # u23 centres (u23: 0 = north end)
    BW, BH, BV = 4.3, 3.5, POD_FLOOR
    for c in BAYS:
        offs.append(Opening(c - BW / 2, VG + BV, BW, BH, 1.25))
    offs.append(Opening(11.55, VG + POD_FLOOR, 1.6, 2.6, 1.25))     # centre door between bays 2-3
    cut = m.wall("plaster", Fw, offs, color=wall_c)
    for k in range(6):                                          # joints on the facade too
        v = VG + .6 + k * 1.25
        if v < Fw.H - .4 and not (BV < v - VG < BV + BH):
            m.panel("plaster", Fw, 0, v, Fw.L, .05, .022, JOINT)
    # bay interiors: dark glass, wooden frames, posters
    for (o, c) in zip([q for q in cut if q.w > 3], BAYS[:len([q for q in cut if q.w > 3])]):
        m.panel("glass", Fw, o.u, o.v, o.w, o.h, -1.20, DARK)
        nf = 3
        for k in range(nf + 1):
            uu = o.u + o.w * k / nf
            m.block("wood", Fw, uu - .06, o.v, .12, o.h, -1.18, -1.02, WOOD)
        m.block("wood", Fw, o.u, o.v + o.h * .62, o.w, .10, -1.18, -1.02, WOOD)
        m.block("door", Fw, c - .55, o.v, 1.1, 2.3, -1.10, -.98, _tint(WOOD, 1.2))
        for k in range(2):
            pu = o.u + .25 + k * (o.w - 1.2)
            if r.random() < .8:
                m.panel("flat", Fw, pu, o.v + .8, .8, 1.1, -.30, r.choice(POSTER))
    # centre door (mapped entrance)
    m.panel("glass", Fw, 11.55, VG + POD_FLOOR, 1.6, 2.6, -1.20, DARK)
    m.block("door", Fw, 11.75, VG + POD_FLOOR, 1.2, 2.4, -1.05, -.95, _tint(WOOD, 1.15))

    # name sign across the centre bay: blue band + big white serif letters
    su, sv, sh = 15.3 - 2.25, VG + 2.60, 1.16
    m.block("metal_dark", Fw, su - .06, sv - .06, 4.5 + .12, sh + .12, -.02, .14, blue)
    if lod == 0:
        sign_text(m, Fw, su + .12, sv + .17, .62, "ТЕАТЪР СОФИЯ", "#e9e6da", .20, t=.14, adv=.58)

    # continuous entablature / canopy band over the whole facade
    m.block("plaster", Fw, 0, VG + 5.05, Fw.L, .5, 0, .55, _tint(wall_c, 1.05))
    m.block("plaster", Fw, 0, VG + 4.92, Fw.L, .13, 0, .38, _tint(wall_c, .88))
    # pilasters between the bays
    for pu in (0.35, 6.3, 12.35, 18.4, 24.35):
        m.block("plaster", Fw, pu - .75, VG + POD_FLOOR - .2, 1.5, POD - POD_FLOOR + .2, 0, .26, _tint(wall_c, 1.03))
    # coat-of-arms: big dark bronze shield with crown above the centre door
    # (sits proud of the centre pilaster, whose face is at n = .26)
    cu0 = 12.35 - .60
    m.block("metal_dark", Fw, cu0, VG + 5.78, 1.2, 1.05, .28, .46, BRONZE)
    m.block("metal_dark", Fw, cu0 + .18, VG + 5.60, .84, .22, .28, .42, BRONZE)
    m.block("metal_dark", Fw, cu0 - .07, VG + 6.86, 1.34, .30, .28, .48, _tint(BRONZE, .85))
    for k in range(3):
        m.block("metal_dark", Fw, cu0 + .10 + k * .44, VG + 7.14, .20, .24, .28, .44, _tint(BRONZE, .85))
    m.panel("metal", Fw, cu0 + .22, VG + 5.96, .76, .70, .47, _tint(BRONZE, 1.7))
    m.block("metal", Fw, cu0 + .52, VG + 6.04, .16, .54, .47, .53, _tint(BRONZE, 1.3))

    # roof deck
    m.polygon("flat", ring, top - .06, color="#9b968a")

    # ============================================================ entrance stair (west)
    g = ground(*P(12.34, -3.0))
    n_st = max(6, int(round(POD_FLOOR - (g - zg) + .1) / .17))
    rise = (POD_FLOOR + (zg - g) + .05) / n_st
    for k in range(n_st):
        vt = POD_FLOOR - k * rise
        cz = (zg + vt + g - .2) / 2
        p = P(12.34, -.05 - (k + .5) * .45)
        m.box("concrete", (p[0], p[1], cz), (.46, 20.0, zg + vt - (g - .2)), 0, CONC if k % 2 else _tint(CONC, 1.05))
    for s in (-1, 1):                                          # low kerb walls at the stair sides
        p0, p1 = P(12.34 + s * 10.15, .3), P(12.34 + s * 10.15, -5.3)
        wc = Wall(p0, p1, z0, zg + 1.05)
        m.wall("plaster", wc, color=_tint(wall_c, .96))
        m.block("plaster", wc, 0, wc.H - .10, wc.L, .10, 0, .34, _tint(wall_c, 1.03))

    # ============================================================ auditorium drums
    part = Polygon(PART)
    tiers = [(-1.0, TIER_A, .9), (-5.0, TIER_B, .8), (-9.0, TIER_C, .7)]
    for buf, (za, zb), dense in tiers:
        g = orient(part.buffer(buf), 1.0)
        rr = [(u, w) for u, w in list(g.exterior.coords)[:-1]]
        wring = [P(u, w) for u, w in rr]
        m.prism("plaster", wring, zg + za, zg + zb, top=True, color=drum_c)
        if za > POD - .5:                       # dark shadow reveal at the base of each tier
            gb = orient(part.buffer(buf + .05), 1.0)
            m.prism("plaster", [P(u, w) for u, w in list(gb.exterior.coords)[:-1]],
                    zg + za, zg + za + .24, top=False, color="#6a6250")
        if lod == 0:
            carve_band(m, wring, zg + za, zg + zb, "t", r, dense)
        elif lod == 1:
            m.panel("plaster", Wall(wring[0], wring[1], zg + za, zg + zb), .2, .4, 1, 1, .05, FRIEZE)  # keep cheap
    # NE frieze slab (the big carved panel block)
    slab = [P(28, 44.5), P(40, 44.5), P(40, 52.4), P(28, 52.4)]
    m.prism("plaster", slab, zg + SLAB[0], zg + SLAB[1], top=False, color=drum_c)
    if lod == 0:
        carve_band(m, slab, zg + SLAB[0], zg + SLAB[1], "s", r, 1.2)
    # tower on top
    g = orient(part.buffer(-12.5), 1.0)
    trr = [P(u, w) for u, w in list(g.exterior.coords)[:-1]]
    m.prism("plaster", trr, zg + TOWER[0], zg + TOWER[1], top=True, color=_tint(drum_c, 1.02))
    if lod == 0:
        carve_band(m, trr, zg + TOWER[0], zg + TOWER[1], "w", r, .8)
        gcap = orient(part.buffer(-12.4), 1.0)
        capr = [P(u, w) for u, w in list(gcap.exterior.coords)[:-1]]
        m.prism("plaster", capr, zg + TOWER[1] - .22, zg + TOWER[1] + .02, color=_tint(drum_c, .92))

    # ============================================================ sculpture on the plaza
    if lod == 0:
        sculpture(m, 29.5, -2.6, ground(*P(29.5, -2.6)))