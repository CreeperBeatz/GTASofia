"""Св. Пантелеймон (St Pantaleon), Boyana - parish church on the village square.

A small single-storey hall (14.5 x 12 m, eaves 6.5 m) with polygonal apsidal
bulges at west and east end, clad in cream rough-cast ashlar blocks on a dark
fieldstone plinth. A white moulded cornice with a dark bronze gutter runs
around the whole ring; the apses keep a flat roof behind it. The west bay of
the hall carries a mono-pitch metal roof that starts at the south-west corner
and rises steeply east into the bell tower; a white bargeboard trims its
rising south edge (the gutter crosses in front of it). The tower is a square
ashlar block set 0.15 m behind the south facade plane: arched icon niche on
the south face, arched window on the west face, string course, belfry stage
with arched openings and white clock discs on all four faces, belfry cornice,
dark fascia, low pyramid cap and a metal Orthodox cross (~16 m above the
plaza). Main entrance: round-arched portal with cream trim, oak double doors,
radial-muntin fanlight and a two-step semicircular granite platform on the
south facade just east of the tower. Arched windows (0.85 m, cream arch
trim, oak frames, projecting sills) on the facades; side door and blind niche
on the south-west apse facets.

Params: wall_color (ashlar cream), accent (trim cream), roof_color."""
import math
import numpy as np
from ks import Wall, Opening, rng

ASH = "#cfc4b0"          # cream/tan rough ashlar
ASH2 = "#c2b6a2"         # a shade for patches
PLINTH = "#6f675e"       # dark multicolour fieldstone
TRIM = "#e9e4d8"         # painted moulded cream (cornice, arch bands, pilasters)
GUT = "#3a332c"          # dark bronze gutter / fascia
ROOF = "#453a33"         # dark brown metal roof
CAP = "#3a332c"          # tower cap metal
CROSS = "#2e2a26"        # metal cross
GLASS = "#262c30"        # dark glass
OAK = "#a8834e"          # oak joinery
OAK2 = "#8d6a3c"
DARK = "#241f1b"         # deep shade inside openings
GRAN = "#55504a"         # granite steps
ICON_G = "#b98d55"       # icon ground ochre
ICON_R = "#8d3a34"       # saint robe red
ICON_H = "#d8b45a"       # halo
WHITE = "#e8e6e0"        # clock face


def _edges(b):
    """Wall objects for every outer edge, in ring order."""
    ring = [tuple(p) for p in b.ring]
    return [Wall(ring[i], ring[(i + 1) % len(ring)], b.z0, b.z1) for i in range(len(ring))], ring


def _band(m, ring, z, h, n0, n1, mat, col):
    """Continuous band (cornice / gutter / plinth) around a polygon ring."""
    for i in range(len(ring)):
        w = Wall(ring[i], ring[(i + 1) % len(ring)], z, z + h)
        m.block(mat, w, -.02, 0, w.L + .04, h, n0, n1, col)


def _arch_band(m, w, cu, cv, R, band, n, col, seg=12):
    """Semicircular trim band (arch surround) around centre (cu, cv), radius R."""
    ab = np.linspace(0, math.pi, seg + 1)
    for i in range(seg):
        m.quad("plaster",
               w.at(cu + R * math.cos(ab[i]), cv + R * math.sin(ab[i]), n),
               w.at(cu + (R + band) * math.cos(ab[i]), cv + (R + band) * math.sin(ab[i]), n),
               w.at(cu + (R + band) * math.cos(ab[i + 1]), cv + (R + band) * math.sin(ab[i + 1]), n),
               w.at(cu + R * math.cos(ab[i + 1]), cv + R * math.sin(ab[i + 1]), n), col)


def _fan(m, mat, w, cu, cv, R, n, col, seg=8, a0=0.0, a1=math.pi):
    """Flat semicircular / circular fan (glass, icon ground) as triangle fan."""
    aa = np.linspace(a0, a1, seg + 1)
    for i in range(seg):
        m.tri(mat, np.array([w.at(cu, cv, n),
                             w.at(cu + R * math.cos(aa[i]), cv + R * math.sin(aa[i]), n),
                             w.at(cu + R * math.cos(aa[i + 1]), cv + R * math.sin(aa[i + 1]), n)]), None, col)


def _arch_open(m, w, u, v, ww, rh, trim, glass, band=.13, band_n=.08, sill=True, recess=TRIM):
    """Arched opening applied on a wall: recess panel, dark or glass infill,
    trim band round the arch, jambs, sill. v = sill level, rh = rect height."""
    R = ww / 2
    cu, cv = u + ww / 2, v + rh
    m.panel("flat", w, u, v, ww, rh, .02, recess)
    _fan(m, "flat", w, cu, cv, R, .02, recess, seg=8)
    if glass:
        m.panel("glass", w, u + .05, v + .05, ww - .1, rh - .05, .04, glass)
        _fan(m, "glass", w, cu, cv, R - .05, .04, glass, seg=8)
    if trim:
        _arch_band(m, w, cu, cv, R, band, band_n, trim)
        m.block("plaster", w, u - band, v, band, rh, .02, band_n, trim)
        m.block("plaster", w, u + ww, v, band, rh, .02, band_n, trim)
    if sill:
        m.block("plaster", w, u - .18, v - .07, ww + .36, .1, 0, .12, TRIM)


def _spandrel(m, p, q, ztop_p, ztop_q, col):
    """Vertical triangle/quad band between wall top z and a sloping roof edge."""
    a = np.array([p[0], p[1], ztop_p])
    b = np.array([q[0], q[1], ztop_p])
    c = np.array([q[0], q[1], ztop_q])
    d = np.array([p[0], p[1], ztop_q])
    m.tri("stone", np.array([a, b, c]), None, col)
    m.tri("stone", np.array([a, c, d]), None, col)


def _bar(m, centre, length, thick, width, tilt, col):
    """Straight bar tilted in the vertical x-z plane (cross arms)."""
    cx, cy, cz = centre
    c, s = math.cos(tilt), math.sin(tilt)
    ax = np.array([c * length / 2, 0, s * length / 2])       # along bar
    nz = np.array([-s * thick / 2, 0, c * thick / 2])        # thickness dir
    ny = np.array([0, width / 2, 0])
    P = [np.array([cx, cy, cz]) + sa * ax + sb * nz + sc * ny
         for sa in (-1, 1) for sb in (-1, 1) for sc in (-1, 1)]
    q = [(0, 4, 6, 2), (1, 3, 7, 5), (0, 1, 5, 4), (2, 6, 7, 3), (0, 2, 3, 1), (4, 5, 7, 6)]
    for a, b, c2, d in q:
        m.tri("metal_dark", np.array([P[a], P[b], P[c2]]), None, col)
        m.tri("metal_dark", np.array([P[a], P[c2], P[d]]), None, col)


def build(b, m, lod, r, P):
    z0, zg, z1 = b.z0, b.zg, b.z1
    ZG = zg - z0                      # facade walls start at z0: v is measured from there
    wall_c = P.get("wall_color") or ASH
    trim_c = P.get("accent") or TRIM
    roof_c = P.get("roof_color") or ROOF
    edges, ring = _edges(b)
    n = len(ring)

    # ---------------------------------------------------------------- lod 2
    if lod == 2:
        m.prism("flat", ring, z0, z1 + 2.3, color=wall_c)
        m.box("flat", (-2219.6, -3242.5, z1 + 5.5), (3.4, 3.4, 11.0), color=wall_c)
        m.cover(b.id)
        return

    # ---------------------------------------------------------------- mass
    m.prism("stone", ring, z0, z1, color=wall_c)
    _band(m, ring, z0, zg - z0 + .85, .0, .07, "stone", PLINTH)
    for i in range(0, n, 3):
        if r.random() < .45:
            w = edges[i]
            m.panel("stone", w, r.uniform(0, w.L * .4), zg + r.uniform(.5, 4.5),
                    r.uniform(1.0, 2.2), r.uniform(.7, 1.5), .012, ASH2)

    # cornice + gutter ring around the whole hall
    _band(m, ring, z1 - .55, .55, .0, .13, "plaster", trim_c)
    _band(m, ring, z1, .30, .0, .16, "roof_metal", GUT)
    # corner pilasters on every edge end
    for i in range(n):
        w = edges[i]
        for u in (.15, w.L - .15):
            m.block("plaster", w, u - .15, z1 - 6.0 - z0, .30, 5.45, .0, .06, trim_c)

    # ------------------------------------------------- mono-pitch roof, west bay
    XA, XB = -2223.68, -2221.30            # south-west corner / tower west face
    ZA, ZB = z1 + .45, z1 + 2.30           # roof edge heights at XA / XB
    lift = lambda x: ZA + (ZB - ZA) * min(1.0, max(0.0, (x - XA) / (XB - XA)))
    S_pt = (XB, -3244.31)                  # roof edge meets the south facade
    N_pt = (XB, -3232.44)                  # ... and the north facade
    cap = [ring[0], ring[8], S_pt, N_pt, ring[20]]
    cx, cy = -2222.6, -3238.6
    m.polygon("roof_metal", cap, z=lambda xs, ys: ZA + (ZB - ZA) *
              np.clip((xs - XA) / (XB - XA), 0, 1), color=roof_c)
    # spandrels: chord v0-v8 (west), south facade, north facade, east edge
    _spandrel(m, ring[0], ring[8], z1, lift(ring[0][0]), wall_c)
    _spandrel(m, ring[8], S_pt, z1, lift(ring[8][0]), wall_c)
    _spandrel(m, N_pt, ring[20], z1, lift(ring[20][0]), wall_c)
    m.quad("stone", (XB, -3240.76, z1), (XB, N_pt[1], z1),
           (XB, N_pt[1], ZB), (XB, -3240.76, ZB), wall_c)
    # dark fascia under the roof edge: north, east, west(chord)
    m.quad("roof_metal", (N_pt[0], N_pt[1], lift(N_pt[0])), (ring[20][0], ring[20][1], lift(ring[20][0])),
           (ring[20][0], ring[20][1], lift(ring[20][0]) - .15), (N_pt[0], N_pt[1], ZB - .15), GUT)
    m.quad("roof_metal", (XB, N_pt[1], ZB), (XB, -3240.76, ZB),
           (XB, -3240.76, ZB - .15), (XB, N_pt[1], ZB - .15), GUT)
    # white bargeboard along the rising south edge (hangs below the roof edge)
    bp, bq = ring[8], S_pt
    for p, q in ((bp, bq),):
        d = np.array([q[0] - p[0], q[1] - p[1]])
        L = np.hypot(*d)
        nx, ny = d[1] / L * .06, -d[0] / L * .06
        a = np.array([p[0] + nx, p[1] + ny, lift(p[0])])
        b2 = np.array([q[0] + nx, q[1] + ny, lift(q[0])])
        m.tri("plaster", np.array([a, b2, [b2[0], b2[1], b2[2] - .34]]), None, trim_c)
        m.tri("plaster", np.array([a, [b2[0], b2[1], b2[2] - .34], [a[0], a[1], a[2] - .34]]), None, trim_c)
    # louvered vent box on the slope
    vx, vy = -2222.3, -3241.6
    m.box("metal_dark", (vx, vy, lift(vx) + .16), (.8, .6, .34), rot=20, color=GUT)

    # ---------------------------------------------------------------- bell tower
    tx0, tx1, ty0, ty1 = -2221.3, -2217.9, -3244.16, -3240.76
    tring = [(tx0, ty0), (tx1, ty0), (tx1, ty1), (tx0, ty1)]
    T_STR, T_BEL, T_COR, T_FAS, T_APEX = z1 + 3.35, z1 + 3.57, z1 + 6.20, z1 + 6.78, z1 + 7.95
    m.prism("stone", tring, z0, T_COR, color=wall_c)
    for cx2, cy2 in ((tx0, ty0), (tx1, ty0), (tx1, ty1), (tx0, ty1)):
        m.box("plaster", (cx2, cy2, (z0 + T_COR) / 2), (.30, .30, T_COR - z0), color=trim_c)
    _band(m, tring, T_STR, .22, .0, .09, "plaster", trim_c)
    wS = Wall((tx0, ty0), (tx1, ty0), z1 - .4, T_BEL)
    wW = Wall((tx0, ty1), (tx0, ty0), z1 - .4, T_BEL)
    wN = Wall((tx1, ty1), (tx0, ty1), z1 - .4, T_BEL)
    wE = Wall((tx1, ty0), (tx1, ty1), z1 - .4, T_BEL)

    # icon niche on the south face
    iu, iv = 3.4 / 2 - .525, (z1 + .80) - (z1 - .4)
    m.panel("flat", wS, iu - .06, iv - .06, 1.17, 1.42, .02, "#d9c9a8")
    m.panel("flat", wS, iu, iv, 1.05, 1.30, .03, ICON_G)
    _fan(m, "flat", wS, iu + .525, iv + 1.30, .525, .03, ICON_G, seg=8)
    m.panel("flat", wS, iu + .18, iv, .69, .78, .04, ICON_R)
    m.tri("flat", np.array([np.array(wS.at(iu + .18, iv, .04)), np.array(wS.at(iu + .87, iv, .04)),
                            np.array(wS.at(iu + .52, iv + .78, .04))]), None, ICON_R)
    m.panel("flat", wS, iu + .38, iv + .72, .29, .34, .05, "#c9a284")
    _fan(m, "flat", wS, iu + .525, iv + .93, .21, .05, ICON_H, seg=10)
    m.panel("flat", wS, iu + .62, iv + .18, .26, .30, .04, "#7c6a48")
    _arch_band(m, wS, iu + .525, iv + 1.30, .525, .14, .07, trim_c)
    m.block("plaster", wS, iu - .14, iv, .14, 1.30, .02, .07, trim_c)
    m.block("plaster", wS, iu + 1.05, iv, .14, 1.30, .02, .07, trim_c)
    m.block("plaster", wS, iu - .16, iv - .12, 1.37, .1, 0, .10, trim_c)

    # arched window on the west face
    wu, wv = 3.4 / 2 - .35, (z1 + .35) - (z1 - .4)
    _arch_open(m, wW, wu, wv, .70, 1.75, trim_c, None, band=.13, band_n=.06, sill=False)
    m.panel("wood", wW, wu + .05, wv + .05, .60, 1.65, .04, OAK)
    m.panel("glass", wW, wu + .12, wv + .25, .46, 1.35, .06, GLASS)

    # belfry stage: arched recess, clock disc, dark slot - all four faces
    for w in (wS, wW, wN, wE):
        bu, bv = 3.4 / 2 - .50, (T_BEL + .20) - (z1 - .4)
        bh = 1.55
        m.panel("flat", w, bu, bv, 1.0, bh, .02, trim_c)          # cream recess
        _fan(m, "flat", w, bu + .5, bv + bh, .5, .02, trim_c, seg=8)
        m.panel("flat", w, bu + .37, bv + .05, .26, bh - .25, .04, DARK)   # slot
        ccu, ccv = bu + .5, bv + bh + .16
        _fan(m, "flat", w, ccu, ccv, .34, .05, WHITE, seg=12, a0=0, a1=2 * math.pi)
        m.tri("flat", np.array([np.array(w.at(ccu - .02, ccv, .06)), np.array(w.at(ccu + .02, ccv, .06)),
                                np.array(w.at(ccu + .04, ccv + .24, .06))]), None, DARK)
        m.tri("flat", np.array([np.array(w.at(ccu, ccv - .02, .06)), np.array(w.at(ccu, ccv + .02, .06)),
                                np.array(w.at(ccu - .20, ccv + .10, .06))]), None, DARK)
        _arch_band(m, w, bu + .5, bv + bh, .5, .13, .07, trim_c)
        m.block("plaster", w, bu - .13, bv, .13, bh, .02, .07, trim_c)
        m.block("plaster", w, bu + 1.0, bv, .13, bh, .02, .07, trim_c)

    # belfry cornice, fascia, cap, cross
    _band(m, tring, T_COR, .58, .0, .22, "plaster", trim_c)
    _band(m, tring, T_COR + .58, .20, .0, .24, "roof_metal", GUT)
    cx3, cy3 = (tx0 + tx1) / 2, (ty0 + ty1) / 2
    capb = [(tx0 - .26, ty0 - .26), (tx1 + .26, ty0 - .26), (tx1 + .26, ty1 + .26), (tx0 - .26, ty1 + .26)]
    for i in range(4):
        p, q = capb[i], capb[(i + 1) % 4]
        m.tri("roof_metal", np.array([[p[0], p[1], T_FAS], [q[0], q[1], T_FAS], [cx3, cy3, T_APEX]]), None, CAP)
    m.box("metal_dark", (cx3, cy3, T_APEX + .75), (.09, .09, 1.50), color=CROSS)
    _bar(m, (cx3, cy3, T_APEX + 1.32), .46, .07, .07, 0, CROSS)
    _bar(m, (cx3, cy3, T_APEX + 1.02), .82, .07, .07, 0, CROSS)
    _bar(m, (cx3, cy3, T_APEX + .52), .50, .06, .06, math.radians(35), CROSS)

    # ---------------------------------------------------------------- south facade
    def arched(w, uc, ww=.85, vs=ZG + 1.35, vrh=2.05):
        _arch_open(m, w, uc - ww / 2, vs - z0, ww, vrh, trim_c, None, band=.13, band_n=.08)
        m.panel("wood", w, uc - ww / 2 + .06, vs - z0 + .06, ww - .12, vrh - .06, .04, OAK)
        m.panel("glass", w, uc - ww / 2 + .13, vs - z0 + .25, ww - .26, vrh - .35, .06, GLASS)
        _fan(m, "glass", w, uc, vs - z0 + vrh, ww / 2 - .13, .06, GLASS, seg=8)

    wS8 = edges[8]
    arched(wS8, 1.2)
    arched(wS8, 10.1)
    # portal just east of the tower
    pu, pw, prh = 6.3, 1.9, 2.60
    pv = ZG - z0
    m.panel("flat", wS8, pu - pw / 2 - .1, pv, pw + .2, prh + pw / 2 + .1, .02, DARK)
    _fan(m, "flat", wS8, pu, pv + prh, pw / 2 + .1, .02, DARK, seg=10)
    _arch_band(m, wS8, pu, pv + prh, pw / 2, .16, .10, trim_c)
    m.block("plaster", wS8, pu - pw / 2 - .16, pv, .16, prh, .02, .10, trim_c)
    m.block("plaster", wS8, pu + pw / 2, pv, .16, prh, .02, .10, trim_c)
    m.panel("wood", wS8, pu - .85, pv + .02, 1.70, 2.30, .04, OAK)
    m.block("wood", wS8, pu - .03, pv + .02, .06, 2.30, .04, .07, OAK2)
    for su in (-.78, .10):
        m.panel("glass", wS8, pu + su, pv + 1.15, .68, 1.05, .06, GLASS)
        m.block("wood", wS8, pu + su + .32, pv + 1.15, .04, 1.05, .06, .07, OAK2)
    fcu, fcv, fR = pu, pv + prh, pw / 2
    for t in np.linspace(math.pi, 2 * math.pi, 7):
        m.tri("wood", np.array([np.array(wS8.at(fcu, fcv, .08)),
                                np.array(wS8.at(fcu + fR * math.cos(t), fcv - fR * math.sin(t), .08)),
                                np.array(wS8.at(fcu + fR * math.cos(t + .12), fcv - fR * math.sin(t + .12), .08))]),
              None, OAK)
    # paved apron: the terrain sinks into a drain trench along the south wall;
    # a paving slab at zg hides it and carries the entrance steps (as in the photo)
    off = 2.2
    ap = []
    for i in (5, 6, 7, 8):
        w = edges[i]
        ap.append(tuple(w.p + w.n * off))
    ap.append(tuple(edges[8].q + edges[8].n * off))
    ap += [tuple(edges[i].q) for i in (8, 7, 6, 5)]
    m.prism("paving", ap, 158.2, zg + .02, color="#8f887a")
    # semicircular granite steps on the apron
    sc = wS8.at(pu, 0, 0)
    for rad, hgt in [(2.5, .15), (2.1, .30)]:
        pts = [(sc[0] + rad * math.cos(t), sc[1] - rad * math.sin(t))
               for t in np.linspace(0, math.pi, 13)]
        m.prism("concrete", [sc[:2]] + pts, zg + .0, zg + hgt, color=GRAN)

    # ---------------------------------------------------------------- other facades
    for uc in (3.2, 7.4, 11.6):
        arched(edges[19], uc)
    arched(edges[3], edges[3].L / 2)
    arched(edges[7], edges[7].L / 2)
    arched(edges[12], edges[12].L / 2)
    arched(edges[15], edges[15].L / 2)
    wE5 = edges[5]
    du = wE5.L / 2 - .45
    m.panel("flat", wE5, du, ZG - z0, .90, 2.10, .02, DARK)
    m.panel("door", wE5, du + .05, ZG - z0 + .02, .80, 2.04, .04, OAK2)
    m.block("plaster", wE5, du - .10, ZG - z0, .10, 2.20, 0, .08, trim_c)
    m.block("plaster", wE5, du + .90, ZG - z0, .10, 2.20, 0, .08, trim_c)
    m.block("plaster", wE5, du - .10, ZG - z0 + 2.20, 1.10, .12, 0, .08, trim_c)
    wE6 = edges[6]
    nu = wE6.L / 2 - .35
    m.panel("flat", wE6, nu, ZG - z0 + 1.0, .70, 1.30, .02, DARK)
    _arch_band(m, wE6, nu + .35, ZG - z0 + 2.30 - .35, .35, .12, .06, trim_c)
    m.panel("flat", wE6, nu + .05, ZG - z0 + 1.05, .60, 1.20, .04, "#b7ab97")
    try:
        from parts.clutter import downpipe
        downpipe(m, edges[7], edges[7].L - .30, .2, z1 - z0 - .1)
        downpipe(m, edges[8], edges[8].L - .25, .2, z1 - z0 - .1)
    except Exception:
        pass

    m.cover(b.id)