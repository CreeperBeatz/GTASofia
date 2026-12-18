"""Баня баши (Banya Bashi Mosque, 1566, Sofia's only Ottoman-era mosque).

A 16-gon prayer hall in rough granite with a red-brick upper band, a big
ribbed lead dome, an attached low annex band on the NW-W-S sides, a pink
plaster portico with three round arches on marble columns and two small
lead domes, and the free-standing brick minaret with a white muqarnas
balcony, orange upper shaft and grey cone. Heights follow the photos
(hall eaves ~9.5 m, dome ~16 m, minaret ~25 m), not the OSM part heights.

Params: wall_color, accent."""
import math
import numpy as np
from shapely.geometry import Polygon, LineString
from ks import Wall, Opening

# ---- colours (muted, sun-faded)
GRANITE = "#b5a392"       # rough granite blocks of the lower hall
MOSBRICK = "#9a604e"      # red brick of the upper band and minaret
UPBRICK = "#a86a52"       # orange brick above the balcony
PLASTER = "#d2ab98"       # dusty rose plaster of the annex and portico
TRIMW = "#ece7da"         # painted white trim, string course, screens
LEAD = "#8f979b"          # weathered lead dome
CONEG = "#788083"         # grey minaret cone
VERD = "#79a89a"          # verdigris finials
GLASS = "#39424a"         # dark window recess
FENCE = "#2e3236"         # black iron
MARBLE = "#e6e0d2"        # marble columns and door frame
STONE2 = "#b9a795"        # plinths, piers
PAVE = "#b8b2a6"          # forecourt paving
ROOF = "#4b4a45"

# ---- plan (real OSM coordinates, metres)
HALL = [(2793.94, 2436.46), (2797.10, 2437.15), (2799.76, 2439.00), (2801.50, 2441.72),
        (2802.07, 2444.90), (2801.37, 2448.04), (2799.52, 2450.69), (2796.79, 2452.43),
        (2793.60, 2452.99), (2790.44, 2452.30), (2787.79, 2450.46), (2786.04, 2447.73),
        (2785.48, 2444.56), (2786.18, 2441.41), (2788.03, 2438.76), (2790.75, 2437.03)]
A, B, C, D = (2790.21, 2463.46), (2778.29, 2453.00), (2776.12, 2442.54), (2790.15, 2426.70)
E2 = (2808.49, 2442.82)
BI, CI, DI, AI = (2783.31, 2450.09), (2782.07, 2444.12), (2794.28, 2430.33), (2793.85, 2459.35)
MNC = (2775.60, 2448.30)          # minaret centre
PORT_U = (1.90, 6.50, 11.10, 14.90)   # portico column stations along A->B
ARCH_U = (4.20, 8.80, 13.00)         # arch centres
ARCH_R = 1.72                          # clear arch radius
BAND = 0.44                            # white archivolt width
SPR = 3.30                             # arch springing height

# ---- heights above ground (metres)
STONE1 = 4.60            # granite top / string course bottom
STR1 = 4.95              # string course top / brick starts
EAVES = 9.00             # brick top / main cornice bottom
CORN1 = 9.55             # cornice top = dome springing
DOME_R, DOME_H = 7.40, 5.30
PORT1 = 6.30             # portico wall top / cornice bottom
PCORN1 = 6.72
PAR1 = 7.14              # parapet top / coping bottom
COP1 = 7.30              # coping top
ANN1 = 4.15              # annex wall top
ACORN1 = 4.50
ACOP1 = 4.80
# minaret
MIN_TOP = 16.50          # brick shaft top = muqarnas flare
MBAL = 18.50             # balcony top / orange shaft bottom
MCONE = 22.60            # cone base
MTOP = 25.20             # cone top


def _tint(c, f):
    c = c.lstrip("#")
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (min(255, int(r * f)), min(255, int(g * f)), min(255, int(b * f)))


def _fan(m, w, cu, cv, r0, r1, n, color, a0=0.0, a1=math.pi, seg=12, mat="plaster"):
    """Semi-annular band (full ring when a1-a0 = 2pi) in a wall frame."""
    for i in range(seg):
        t0 = a0 + (a1 - a0) * i / seg
        t1 = a0 + (a1 - a0) * (i + 1) / seg
        m.quad(mat, w.at(cu + r0 * math.cos(t0), cv + r0 * math.sin(t0), n),
               w.at(cu + r1 * math.cos(t0), cv + r1 * math.sin(t0), n),
               w.at(cu + r1 * math.cos(t1), cv + r1 * math.sin(t1), n),
               w.at(cu + r0 * math.cos(t1), cv + r0 * math.sin(t1), n), color)


def _disc(m, w, cu, cv, r, n, color, seg=12, mat="glass"):
    for i in range(seg):
        t0 = 2 * math.pi * i / seg
        t1 = 2 * math.pi * (i + 1) / seg
        m.tri(mat, [w.at(cu, cv, n), w.at(cu + r * math.cos(t0), cv + r * math.sin(t0), n),
                    w.at(cu + r * math.cos(t1), cv + r * math.sin(t1), n)], None, color)


def _col(m, x, y, z0, z1, rad, color, sides=8):
    m.prism("plaster", [(x + rad * math.cos(t), y + rad * math.sin(t)) for t in
                        np.linspace(0, 2 * math.pi, sides, endpoint=False)], z0, z1, top=False, color=color)


def _dome(m, cx, cy, z, r, h, sides, color, rib=0, finial=0.0, verd=False):
    """Ribbed lead dome: revolve + meridian ribs + spike finial."""
    prof = [(r, 0), (r * .985, h * .22), (r * .93, h * .45), (r * .80, h * .66),
            (r * .58, h * .84), (r * .30, h * .95), (r * .05, h)]
    m.revolve("roof_metal", prof, (cx, cy, z), sides=sides, color=color, smooth=False)
    if rib:
        for k in range(rib):
            a = 2 * math.pi * k / rib
            pts = [(cx + (rr - .04) * math.cos(a), cy + (rr - .04) * math.sin(a), z + hh + .02)
                   for rr, hh in prof]
            m.tube("roof_metal", pts, .04, 4, _tint(color, .88))
    if finial:
        m.tube("metal", [(cx, cy, z + h - .05), (cx, cy, z + h + finial)], .045, 5,
               VERD if verd else TRIMW)
        m.prism("metal", [(cx + .16 * math.cos(t), cy + .16 * math.sin(t)) for t in
                          np.linspace(0, 2 * math.pi, 8, endpoint=False)],
                z + h + finial * .45, z + h + finial * .45 + .3, top=True, color=VERD if verd else TRIMW)


def _perf(m, w, cu, cv, wd, hh, n, mat="plaster"):
    """White perforated screen: panel + grid of dark diamond holes."""
    m.block(mat, w, cu - wd / 2, cv, wd, hh, n, n + .05, TRIMW)
    nu, nv = max(2, int(wd / .28)), max(3, int(hh / .30))
    for i in range(nu):
        for j in range(nv):
            hu = cu - wd / 2 + (i + .5) * wd / nu
            hv = cv + (j + .5) * hh / nv
            r = min(wd / nu, hh / nv) * .40
            m.quad("glass", w.at(hu - r, hv, n + .06), w.at(hu, hv - r, n + .06),
                   w.at(hu + r, hv, n + .06), w.at(hu, hv + r, n + .06), _tint(GLASS, .7))


def _oculus(m, w, cu, cv, r, n):
    """Round perforated window: white ring, dark glass, two white bars."""
    _fan(m, w, cu, cv, r, r + .17, n, TRIMW, 0, 2 * math.pi, 12)
    _disc(m, w, cu, cv, r, n - .02, GLASS, 12)
    for a in (math.pi / 4, -math.pi / 4):
        dx, dy = r * math.cos(a), r * math.sin(a)
        m.quad("plaster", w.at(cu - dx, cv - dy, n), w.at(cu + dx, cv + dy, n),
               w.at(cu + dx, cv + dy, n + .03), w.at(cu - dx, cv - dy, n + .03), TRIMW)


def _archface(m, w, cu, cv, r, tb, n, pink, white, seg=14):
    """Round arch head: white band ring (proud) + pink spandrel up to a square box."""
    s = r + tb
    for i in range(seg):
        t0, t1 = math.pi * i / seg, math.pi * (i + 1) / seg
        c0, s0, c1, s1 = math.cos(t0), math.sin(t0), math.cos(t1), math.sin(t1)
        m.quad("plaster", w.at(cu + r * c0, cv + r * s0, n), w.at(cu + s * c0, cv + s * s0, n),
               w.at(cu + s * c1, cv + s * s1, n), w.at(cu + r * c1, cv + r * s1, n), white)
        R0 = s / max(abs(c0), abs(s0))
        R1 = s / max(abs(c1), abs(s1))
        m.quad("plaster", w.at(cu + s * c0, cv + s * s0, n - .04), w.at(cu + R0 * c0, cv + R0 * s0, n - .04),
               w.at(cu + R1 * c1, cv + R1 * s1, n - .04), w.at(cu + s * c1, cv + s * s1, n - .04), pink)
        m.quad("plaster", w.at(cu + r * c0, cv + r * s0, n - .02), w.at(cu + r * c1, cv + r * s1, n - .02),
               w.at(cu + r * c1, cv + r * s1, n - .30), w.at(cu + r * c0, cv + r * s0, n - .30), _tint(pink, .5))


def build(b, m, lod, r, P):
    z0, zg = b.z0, b.zg
    gv = zg - z0
    Z = lambda h: zg + h
    wc = P.get("wall_color") or PLASTER
    ac = P.get("accent") or TRIMW
    WV = lambda h: gv + h

    if lod == 2:
        m.prism("flat", HALL, z0, Z(EAVES), top=False, color=GRANITE)
        m.prism("flat", HALL, Z(EAVES), Z(CORN1), top=False, color=MOSBRICK)
        m.revolve("flat", [(DOME_R, 0), (DOME_R * .55, DOME_R * .7), (.05, DOME_R)],
                  (2793.7, 2444.7, Z(CORN1)), sides=6, color=LEAD)
        m.prism("flat", [A, B, C, D, DI, CI, BI, AI], z0, Z(ANN1), top=False, color=wc)
        m.prism("flat", [A, B, BI, AI], z0, Z(COP1), top=False, color=wc)
        m.prism("flat", [(MNC[0] + 1.8 * math.cos(t), MNC[1] + 1.8 * math.sin(t)) for t in
                         np.linspace(0, 2 * math.pi, 8, endpoint=False)], z0, Z(MIN_TOP),
                top=False, color=MOSBRICK)
        m.prism("flat", [(MNC[0] + 1.05 * math.cos(t), MNC[1] + 1.05 * math.sin(t)) for t in
                         np.linspace(0, 2 * math.pi, 8, endpoint=False)], Z(MBAL), Z(MCONE),
                top=False, color=UPBRICK)
        m.revolve("flat", [(1.05, 0), (.04, MTOP - MCONE)], (*MNC, Z(MCONE)), sides=8, color=CONEG)
        m.prism("flat", list(LineString([D, E2, A]).buffer(.35).exterior.coords)[:-1],
                z0, Z(.9), top=True, color=STONE2)
        m.cover(b.id)
        return

    # ================= hall: granite / string course / brick / cornice / dome
    hall = Polygon(HALL)
    hcen = np.array(hall.centroid.coords)[0]
    m.prism("stone", HALL, z0, Z(STONE1), top=False, color=GRANITE)
    m.prism("plaster", [tuple(hcen + (np.array(p) - hcen) * 1.035) for p in HALL],
            Z(STONE1), Z(STR1), top=False, color=ac)
    m.prism("brick", HALL, Z(STR1), Z(EAVES), top=False, color=MOSBRICK)
    m.prism("plaster", [tuple(hcen + (np.array(p) - hcen) * 1.045) for p in HALL],
            Z(EAVES), Z(CORN1), top=True, color=ac)
    m.polygon("roof_bitumen", HALL, Z(CORN1 - .02), (), ROOF)
    # free faces only: the annex abuts the NW-W-S half (normal angle 100..280)
    for i in range(len(HALL)):
        p, q = np.array(HALL[i]), np.array(HALL[(i + 1) % len(HALL)])
        d = q - p
        L = np.hypot(*d)
        nv = np.array([d[1], -d[0]]) / L
        th = math.degrees(math.atan2(nv[1], nv[0])) % 360
        if 100 < th < 280:
            continue
        w = Wall(p, q, z0, Z(EAVES))
        cu = L / 2
        if th > 300 or th < 60:                        # E / SE faces: two tall screens
            for s in (-1, 1):
                _perf(m, w, cu + s * L * .22, WV(5.85), .80, 1.90, .06)
        else:
            _perf(m, w, cu, WV(5.85), .80, 1.90, .06)
        _oculus(m, w, cu, WV(2.90), .55, .06)
        if th > 300 or th < 37.5:                      # east aisle tiers, as in the photos
            out = nv * 1.0
            m.prism("stone", [tuple(p), tuple(q), tuple(q + out), tuple(p + out)], z0, Z(6.60),
                    top=True, color=GRANITE)
            m.prism("plaster", [tuple(p), tuple(q), tuple(q + nv * 1.18), tuple(p + nv * 1.18)],
                    Z(6.60), Z(6.95), top=True, color=ac)
    _dome(m, hcen[0], hcen[1], Z(CORN1), DOME_R, DOME_H, 16, LEAD, rib=5, finial=1.5, verd=True)

    # ================= annex band: W/S low section (rough granite, as the photos)
    m.prism("stone", [B, C, D, CI, BI], z0, Z(ANN1), top=False, color=GRANITE)
    m.prism("stone", [B, C, D, CI, BI], Z(ANN1), Z(ACORN1), top=False, color=_tint(GRANITE, .92))
    m.prism("plaster", [B, C, D, CI, BI], Z(ACORN1), Z(ACOP1), top=False, color=STONE2)
    m.polygon("roof_bitumen", [B, C, D, CI, BI], Z(ACOP1 - .02), (), ROOF)
    for p, q in ((B, C), (C, D)):
        p, q = np.array(p), np.array(q)
        w = Wall(tuple(p), tuple(q), z0, Z(ANN1))
        _oculus(m, w, w.L / 2, WV(2.20), .50, .06)

    # ================= portico (NW face A-B): three open round arches
    wAB = Wall(A, B, z0, Z(SPR))
    dAB = np.array(B) - np.array(A)
    LAB = float(np.hypot(*dAB))
    dAB /= LAB
    nvAB = np.array([dAB[1], -dAB[0]])
    if nvAB[1] < 0:
        nvAB = -nvAB
    cuts = [Opening(cu - ARCH_R, gv, 2 * ARCH_R, SPR, .3) for cu in ARCH_U]
    m.wall("plaster", wAB, cuts, color=wc, reveal_color=_tint(wc, .45))
    s = ARCH_R + BAND
    for cu in ARCH_U:
        _archface(m, wAB, cu, WV(SPR), ARCH_R, BAND, .07, wc, ac)
    for u0, u1 in ((.0, ARCH_U[0] - s), (ARCH_U[0] + s, ARCH_U[1] - s),
                   (ARCH_U[1] + s, ARCH_U[2] - s), (ARCH_U[2] + s, LAB)):
        m.quad("plaster", wAB.at(u0, WV(SPR), 0), wAB.at(u1, WV(SPR), 0),
               wAB.at(u1, WV(SPR + s), 0), wAB.at(u0, WV(SPR + s), 0), wc)
    m.block("plaster", wAB, -.05, WV(SPR + s), LAB + .1, PORT1 - SPR - s, .0, .06, wc)
    m.block("plaster", wAB, -.05, WV(PORT1), LAB + .1, PCORN1 - PORT1, -.05, .16, ac)
    m.block("plaster", wAB, -.05, WV(PCORN1), LAB + .1, PAR1 - PCORN1, .0, .06, wc)
    m.block("plaster", wAB, -.05, WV(PAR1), LAB + .1, COP1 - PAR1, -.05, .14, ac)
    # end returns of the portico block
    wr = Wall(AI, A, z0, Z(PORT1))
    m.wall("plaster", wr, [], color=wc)
    m.block("plaster", wr, -.02, WV(PORT1), wr.L + .04, PCORN1 - PORT1, -.04, .14, ac)
    m.block("plaster", wr, -.02, WV(PCORN1), wr.L + .04, COP1 - PCORN1, .0, .10, wc)
    wr = Wall(D, DI, z0, Z(ANN1))
    m.wall("stone", wr, [], color=GRANITE)
    m.block("stone", wr, -.02, WV(ANN1), wr.L + .04, ACORN1 - ANN1, -.04, .14, _tint(GRANITE, .92))
    m.block("stone", wr, -.02, WV(ACORN1), wr.L + .04, ACOP1 - ACORN1, .0, .10, STONE2)
    Bd, Ad = tuple(np.array(B) - nvAB * 4.6), tuple(np.array(A) - nvAB * 4.6)
    m.polygon("roof_bitumen", [A, B, Bd, Ad], Z(COP1 - .02), (), ROOF)
    # marble columns, tie rods
    for u in PORT_U:
        q = np.array(A) + dAB * u
        _col(m, q[0], q[1], z0, Z(3.02), .30, _tint(MARBLE, .96))
        m.prism("plaster", [(q[0] + .42 * math.cos(t), q[1] + .42 * math.sin(t)) for t in
                            np.linspace(0, 2 * math.pi, 8, endpoint=False)], Z(3.02), Z(SPR),
                top=True, color=MARBLE)
        m.prism("plaster", [(q[0] + .40 * math.cos(t), q[1] + .40 * math.sin(t)) for t in
                            np.linspace(0, 2 * math.pi, 8, endpoint=False)], z0, Z(.35),
                top=False, color=STONE2)
    m.quad("metal_dark", wAB.at(-.05, WV(SPR - .35), .12), wAB.at(LAB + .05, WV(SPR - .35), .12),
           wAB.at(LAB + .05, WV(SPR - .27), .12), wAB.at(-.05, WV(SPR - .27), .12), FENCE)
    # recessed rose wall behind the portico
    nR = 4.20
    wR = Wall(tuple(np.array(A) - nvAB * nR), tuple(np.array(B) - nvAB * nR), z0, Z(COP1))
    m.wall("plaster", wR, [Opening(8.80 - .85, gv, 1.7, 2.55, .3)], color=_tint(wc, .72))
    # pointed (ogee) door portal in relief: dark panel up to the curve, marble frame
    du0, du1, dspr, R, FB = 7.95, 9.65, 2.30, 1.70, .26
    _arc = lambda cu, a0, a1, rr: [(cu + rr * math.cos(a), dspr + rr * math.sin(a))
                                   for a in np.linspace(a0, a1, 7)]
    Li, Lo = _arc(du1, math.pi, 2 * math.pi / 3, R), _arc(du1, math.pi, 2 * math.pi / 3, R + FB)
    Ri, Ro = _arc(du0, math.pi / 3, 0, R), _arc(du0, math.pi / 3, 0, R + FB)
    curve = Li + Ri[1:]
    for (u0, v0), (u1, v1) in zip(curve[:-1], curve[1:]):
        m.quad("door", wR.at(u0, WV(v0), .03), wR.at(u1, WV(v1), .03),
               wR.at(u1, WV(dspr - .02), .03), wR.at(u0, WV(dspr - .02), .03), _tint(GLASS, .9))
    m.quad("door", wR.at(du0, WV(.05), .03), wR.at(du1, WV(.05), .03),
           wR.at(du1, WV(dspr), .03), wR.at(du0, WV(dspr), .03), _tint(GLASS, .9))
    for inner, outer in ((Li, Lo), (Ri, Ro)):
        for (u0, v0), (u1, v1) in zip(inner[:-1], inner[1:]):
            m.quad("stone", wR.at(u0, WV(v0), .03), wR.at(u1, WV(v1), .03),
                   wR.at(u1, WV(v1), .11), wR.at(u0, WV(v0), .11), MARBLE)
    for s in (du0, du1):
        m.block("stone", wR, s - .13, WV(.05), .26, dspr - .05, .03, .11, MARBLE)
    m.block("stone", wR, 8.80 - .55, WV(4.10), 1.10, .45, .03, .09, MARBLE)
    _oculus(m, wR, 8.80, WV(5.10), .42, .04)
    for u in (4.20, 13.00):
        _perf(m, wR, u, WV(1.10), 1.10, 2.20, .04)
    # two small lead domes on the portico roof
    for u in (6.20, 11.00):
        q = np.array(A) + dAB * u - nvAB * 2.10
        m.prism("plaster", [(q[0] + 1.15 * math.cos(t), q[1] + 1.15 * math.sin(t)) for t in
                            np.linspace(0, 2 * math.pi, 8, endpoint=False)], Z(6.60), Z(7.00),
                top=False, color=ac)
        _dome(m, q[0], q[1], Z(7.00), 1.15, 1.50, 10, LEAD, finial=.9, verd=True)

    # ================= minaret
    oct8 = lambda rr: [(MNC[0] + rr * math.cos(t), MNC[1] + rr * math.sin(t)) for t in
                       np.linspace(0, 2 * math.pi, 8, endpoint=False)]
    m.prism("stone", oct8(1.80), z0, Z(1.25), top=False, color=STONE2)
    m.prism("brick", oct8(1.32), Z(1.25), Z(MIN_TOP), top=False, color=MOSBRICK)
    m.revolve("plaster", [(1.32, 0), (1.62, .45), (1.82, .90), (1.85, 1.15), (1.70, 1.20)],
              (*MNC, Z(MIN_TOP)), sides=8, color=TRIMW, smooth=False)
    m.prism("plaster", oct8(1.85), Z(MIN_TOP + 1.20), Z(MBAL), top=False, color=TRIMW)
    for k in range(8):
        a = 2 * math.pi * k / 8 + math.pi / 8
        w = Wall((MNC[0] + 1.85 * math.cos(a - .12), MNC[1] + 1.85 * math.sin(a - .12)),
                 (MNC[0] + 1.85 * math.cos(a + .12), MNC[1] + 1.85 * math.sin(a + .12)), z0, Z(1))
        m.block("glass", w, .02, WV(MIN_TOP + 1.40), w.L - .04, .55, -.02, .03, _tint(GLASS, .9))
    m.prism("brick", oct8(1.05), Z(MBAL), Z(MCONE), top=False, color=UPBRICK)
    m.revolve("roof_metal", [(1.05, 0), (.80, 1.1), (.45, 2.0), (.04, MTOP - MCONE)],
              (*MNC, Z(MCONE)), sides=8, color=CONEG, smooth=False)
    m.tube("metal", [(*MNC, Z(MTOP - .1)), (*MNC, Z(MTOP + .9))], .05, 5, TRIMW)

    # ================= forecourt: paving, boundary wall, iron fence
    court = Polygon([A, B, C, D, E2, A])
    m.polygon("paving", list(court.buffer(3.4).exterior.coords)[:-1], zg + .04, (), PAVE)
    fence = list(court.buffer(3.6, join_style=2).exterior.coords)[:-1]
    line = LineString(fence + [fence[0]])

    def _loop(step):
        ns = max(2, int(line.length / step))
        return [line.interpolate(t * line.length / ns) for t in range(ns + 1)]

    pts = _loop(.45)
    for p0, p1 in zip(pts[:-1], pts[1:]):
        mx, my = (p0.x + p1.x) / 2, (p0.y + p1.y) / 2
        tx, ty = (p1.x - p0.x), (p1.y - p0.y)
        tl = math.hypot(tx, ty) or 1
        hw = .03 * tx / tl, .03 * ty / tl
        m.quad("metal_dark", (mx - hw[0], my - hw[1], Z(.50)), (mx + hw[0], my + hw[1], Z(.50)),
               (mx + hw[0], my + hw[1], Z(1.90)), (mx - hw[0], my - hw[1], Z(1.90)), FENCE)
        m.quad("metal_dark", (mx + hw[0], my + hw[1], Z(.50)), (mx - hw[0], my - hw[1], Z(.50)),
               (mx - hw[0], my - hw[1], Z(1.90)), (mx + hw[0], my + hw[1], Z(1.90)), FENCE)
    for step, mat, z0f, z1f, col in ((.60, "stone", .02, .50, STONE2),
                                     (.90, "metal_dark", 1.86, 1.94, _tint(FENCE, 1.3))):
        rp = _loop(step)
        for p0, p1 in zip(rp[:-1], rp[1:]):
            m.quad(mat, (p0.x, p0.y, Z(z0f)), (p1.x, p1.y, Z(z0f)),
                   (p1.x, p1.y, Z(z1f)), (p0.x, p0.y, Z(z1f)), col)
            m.quad(mat, (p1.x, p1.y, Z(z0f)), (p0.x, p0.y, Z(z0f)),
                   (p0.x, p0.y, Z(z1f)), (p1.x, p1.y, Z(z1f)), col)
    for p in pts[::10]:
        m.prism("stone", [(p.x + .18 * math.cos(t), p.y + .18 * math.sin(t)) for t in
                          np.linspace(0, 2 * math.pi, 4, endpoint=False) + math.pi / 4],
                z0, Z(2.05), top=True, color=STONE2)
        m.prism("plaster", [(p.x + .22 * math.cos(t), p.y + .22 * math.sin(t)) for t in
                            np.linspace(0, 2 * math.pi, 4, endpoint=False) + math.pi / 4],
                Z(2.05), Z(2.17), top=True, color=ac)
    m.cover(b.id)