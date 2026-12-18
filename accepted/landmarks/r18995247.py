"""Посолство на Германия (German embassy), c33_03, Фредерик Жолио-Кюри / Жетварка.

The OSM ring is a V-shaped chancery block with a courtyard hole. From the photo
(cityphotos/r18995247_1.jpg, camera at the NW looking ESE):
  - the street arm (edge 1, 70 m) plus its SW end (edges 2-3) is a 5-level
    office block in a dark bronze aluminium curtain wall: ~1.5 m bays, thin
    mullions, 4 office floors over a recessed dark ground floor with a bronze
    bar screen and round columns;
  - a deep dark canopy fascia runs over the ground floor along the street;
  - bronze vertical fins stand in front of the middle of the street facade and
    run ~1.8 m above the roof line;
  - thin light parapet, flat bitumen roof;
  - the compound is fenced at the pavement: grey steel palisade ~2 m with razor
    coil on top, stainless bollards outside it, and past the SW corner a bare
    concrete security wall. At the gate (near the SW end): guard cabin, info
    board and three flag poles (EU, Bulgaria, Germany).
The cadastre height (9 m, 1 floor) does not fit this 2000s glass block - the
photo shows 5 levels - so the eaves are built at ~15.4 m.
Params: wall_color (glass tint), accent (fin/mullion bronze), roof_color."""
import math
import numpy as np
from shapely.geometry import Polygon, Point
from ks import Wall, ground, rng

GF = 3.6               # ground-floor height
OF = 2.95              # office floor height
NF = 4                 # office floors above ground
TOP = GF + NF * OF     # eaves 15.4
PAR = 0.5              # parapet above eaves
FIN_TOP = TOP + 1.8    # fins above roof
BAY = 1.5              # curtain-wall bay

GLASS = "#4b565c"      # bronze-tinted reflective glass
BASE = "#20242a"       # shadowed interior behind the glass
SPAND = "#493e35"      # spandrel bands, bronze-brown
CANOP = "#3a3f45"      # canopy fascia dark grey
FRAME = "#6d573d"      # mullions, dark bronze
FIN = "#8a6f4e"        # sun-lit bronze fins
SCREEN = "#77603f"     # ground-floor bar screen
PAR_C = "#c9c7c0"      # parapet, light
CONC = "#b3aea2"       # security wall concrete
ROOF_C = "#8f8d88"
FENCE = "#6e7478"      # galvanised palisade
BOLL = "#9aa0a4"

EU = "#24408e"
BG = ("#e8e6df", "#2e7d43", "#b3352b")
DE = ("#191919", "#b3352b", "#e8b83a")


def _walls(b, z_top):
    """(edge index or None, Wall) for outline and courtyard; walls face outwards."""
    R = b.ring
    E = {e["i"]: e for e in b.edges}
    out = []
    for i in range(len(R)):
        out.append((i, Wall(R[i], R[(i + 1) % len(R)], b.z0, z_top)))
    for h in b.holes:
        a = sum(h[i][0] * h[(i + 1) % len(h)][1] - h[(i + 1) % len(h)][0] * h[i][1] for i in range(len(h)))
        h = h if a < 0 else h[::-1]
        for i in range(len(h)):
            out.append((None, Wall(h[i], h[(i + 1) % len(h)], b.z0, z_top)))
    return out


def _curtain(m, w, vgf, lod, tint, frame_c):
    """Bronze curtain wall: dark base, glass strips, spandrels, mullions."""
    L = w.L
    if L < 1.2:
        m.wall("flat", w, color=tint)
        return
    if lod == 2:
        return
    cheap = lod == 1
    m.panel("flat", w, 0, 0, L, vgf + GF + .4, -.95, color=BASE)   # dark shadow zone at GF
    for f in range(1, NF):
        v0 = vgf + f * OF
        m.panel("glass_curtain", w, 0, v0 + .22, L, OF - .5, -.12, color=tint)
        m.block("flat", w, 0, v0 - .28, L, .5, .0, .10, color=SPAND)
    m.block("flat", w, 0, vgf + GF - .35, L, .45, .0, .12, color=SPAND)   # band over GF
    step = 3.0 if cheap else BAY
    n = max(1, round(L / step))
    s = L / n
    for k in range(n + 1):
        m.block("metal", w, k * s - .05, vgf + GF, .10, TOP - GF, .0, .16, color=frame_c)
    if cheap:
        return
    # recessed ground floor: bronze bars in front of the dark wall, columns
    nb = max(1, round(L / .5))
    for k in range(nb):
        m.panel("metal", w, k * L / nb + .1, vgf + .15, .10, GF - .6, -.85, color=SCREEN)
    nc = max(1, round(L / 6.0))
    for k in range(nc + 1):
        u = k * L / nc
        p = w.at(u, .0, -.55)
        m.tube("concrete", [(p[0], p[1], p[2]), (p[0], p[1], p[2] + GF - .3)], .22, sides=6, color=CONC)


def _flag(m, x, y, z, ex, ey, cols):
    """Hanging flag of horizontal bands at a pole top, flying along (ex, ey)."""
    h = .55
    for i, c in enumerate(cols):
        m.quad("fabric", (x, y, z - i * h), (x + ex * 1.2, y + ey * 1.2, z - i * h),
               (x + ex * 1.2, y + ey * 1.2, z - (i + 1) * h), (x, y, z - (i + 1) * h), color=c)


def build(b, m, lod, r, P):
    tint = P.get("wall_color") or GLASS
    frame_c = P.get("accent") or FRAME
    fin = P.get("accent") or FIN
    roof_c = P.get("roof_color") or ROOF_C
    zg, z0 = b.zg, b.z0
    z_top = zg + TOP
    vgf = zg - z0
    walls = _walls(b, z_top)
    E = {e["i"]: e for e in b.edges}

    # ---- main volume -------------------------------------------------
    if lod == 2:
        for i, w in walls:
            if E.get(i) and E[i]["party"] > .5:
                continue
            m.wall("flat", w, color=tint)
        m.polygon("flat", list(b.ring), z_top, [list(h) for h in b.holes], "#a9adb2")
        return
    for i, w in walls:
        e = E.get(i)
        if e and e["party"] > .5:
            continue
        _curtain(m, w, vgf, lod, tint, frame_c)
        if i in (1, 0, 2, 3, 11):                      # canopy fascia, street side
            m.block("metal_dark", w, 0, vgf + GF - .8, w.L, .95, .0, .6, color=CANOP)
    # bronze fins above the roof, towards the SW end of the street facade (edge 1)
    for i2, w in walls:
        if i2 == 1:
            u = 52.0
            while u < 66.0:
                m.block("metal", w, u, vgf + GF, .10, FIN_TOP - GF, .05, .5, color=fin)
                u += 1.5
    # parapet + roof
    for i, w in walls:
        e = E.get(i)
        if e and e["party"] > .5:
            continue
        m.block("flat", w, 0, vgf + TOP, w.L, PAR, -.06, .16, color=PAR_C)
        m.block("metal_dark", w, 0, vgf + TOP + PAR - .06, w.L, .08, .16, .22, color="#6a6d70")
    m.polygon("roof_bitumen", list(b.ring), z_top, [list(h) for h in b.holes], roof_c)
    if lod == 0:
        poly = Polygon(b.ring, b.holes or [])
        rr = rng(b.id, "roof")
        x0, y0, x1, y1 = b.ring and min(p[0] for p in b.ring), min(p[1] for p in b.ring), max(p[0] for p in b.ring), max(p[1] for p in b.ring)
        made = 0
        for _ in range(12):
            x, y = rr.uniform(x0, x1), rr.uniform(y0, y1)
            if not poly.contains(Point(x, y)) or not poly.buffer(-4).contains(Point(x, y)):
                continue
            m.box("metal", (x, y, z_top + .5), (1.6, 1.1, 1.0), color="#9b9e9f")
            m.box("metal_dark", (x, y, z_top + 1.05), (1.2, .8, .12), color="#7c8083")
            made += 1
            if made == 5:
                break

    # ---- site: fence, bollards, gate, cabin, board, flags, wall -------
    R = b.ring
    cheap = lod == 1

    def edge_pts(i, off, step):
        p, q = np.asarray(R[i], float), np.asarray(R[(i + 1) % len(R)], float)
        d = q - p
        L = float(np.hypot(*d))
        nrm = np.array([d[1], -d[0]]) / L
        u = 0.0
        while u <= L - 1e-6:
            yield u, p + d * (u / L) + nrm * off, d / L, nrm
            u += step

    def fence_line(i, off, gate_at=None, step=.3):
        pts = list(edge_pts(i, off, 4.0))
        m.tube("metal_dark", [(x, y, ground(x, y) + 2.0) for _, (x, y), _, _ in pts], .03, sides=4, color=FENCE)
        m.tube("metal_dark", [(x, y, ground(x, y) + .15) for _, (x, y), _, _ in pts], .03, sides=4, color=FENCE)
        for u, (x, y), d, nrm in edge_pts(i, off, step if not cheap else 1.2):
            # dense palisade pickets
            if gate_at and gate_at[0] < u < gate_at[1]:
                continue
            z0_ = ground(x, y)
            m.quad("metal_dark", (x - d[0] * .03, y - d[1] * .03, z0_ + .1),
                   (x + d[0] * .03, y + d[1] * .03, z0_ + .1),
                   (x + d[0] * .03, y + d[1] * .03, z0_ + 2.0),
                   (x - d[0] * .03, y - d[1] * .03, z0_ + 2.0), color=FENCE)
        if not cheap:                                  # razor coil on top
            m.tube("metal", [(x, y, ground(x, y) + 2.12 + .12 * math.sin(u * 2.2))
                             for u, (x, y), _, _ in edge_pts(i, off, .6)], .028, sides=4, color="#a7abad")

    def bollards(i, off, gate_at=None, step=1.6):
        for u, (x, y), _, _ in edge_pts(i, off, step if not cheap else 3.0):
            if gate_at and gate_at[0] < u < gate_at[1]:
                continue
            z0_ = ground(x, y)
            m.tube("metal", [(x, y, z0_), (x, y, z0_ + .9)], .09, sides=6, color=BOLL)

    fence_line(1, -.4, gate_at=(55.0, 59.0))
    fence_line(11, -.4)
    bollards(1, 1.7, gate_at=(54.0, 60.0))
    bollards(11, 1.7)

    # concrete security wall past the SW corner (edges 2 + 3)
    for i in (2, 3):
        for u, (x, y), d, _ in edge_pts(i, -.15, 2.0):
            m.box("concrete", (x, y, ground(x, y) + 1.2), (2.0, .3, 2.4),
                  rot=math.degrees(math.atan2(d[1], d[0])), color=CONC)
        for u, (x, y), d, _ in edge_pts(i, -.15, 6.0):
            m.box("concrete", (x, y, ground(x, y) + 2.45), (6.0, .36, .1),
                  rot=math.degrees(math.atan2(d[1], d[0])), color="#c4c0b6")

    # gate area at the SW end of the street facade: cabin + board past the corner
    p1, q1 = np.asarray(R[1], float), np.asarray(R[2], float)
    d = (q1 - p1) / np.linalg.norm(q1 - p1)
    nrm = np.array([d[1], -d[0]])
    rot = math.degrees(math.atan2(d[1], d[0]))
    p2, q2 = q1, np.asarray(R[3], float)
    d2 = (q2 - p2) / np.linalg.norm(q2 - p2)
    nrm2 = np.array([d2[1], -d2[0]])
    rot2 = math.degrees(math.atan2(d2[1], d2[0]))
    x, y = p2 + d2 * 6.0 - nrm2 * 1.6
    z0_ = ground(x, y)
    m.box("plastic", (x, y, z0_ + 1.35), (3.0, 2.4, 2.7), rot=rot2, color="#b9bdbf")
    m.box("metal_dark", (x, y, z0_ + 2.75), (3.2, 2.6, .12), rot=rot2, color="#84888a")
    m.box("glass", (x + d2[0] * 1.5, y + d2[1] * 1.5, z0_ + 1.6), (.06, 1.2, 1.1), rot=rot2, color="#3d4a52")
    m.box("metal", (x - d2[0] * .6, y - d2[1] * .6, z0_ + 3.0), (1.0, .8, .5), rot=rot2, color="#a9adaf")
    x, y = p2 + d2 * 1.5 + nrm2 * 1.3
    z0_ = ground(x, y)
    for s in (-1.2, 1.2):
        m.tube("metal_dark", [(x + d2[0] * s, y + d2[1] * s, z0_), (x + d2[0] * s, y + d2[1] * s, z0_ + 1.1)], .05, sides=6, color=FENCE)
    m.box("plastic", (x, y, z0_ + 2.0), (3.0, .12, 1.8), rot=rot2, color="#e6e4dc")
    m.box("sign", (x + nrm2[0] * .07, y + nrm2[1] * .07, z0_ + 2.35), (2.8, .02, .8), rot=rot2, color="#2c5ea8")
    # three flag poles inside the fence near the gate
    for cols, uu in ((EU, 45.0), (BG, 48.0), (DE, 51.0)):
        x, y = p1 + d * uu + nrm * 1.2
        z0_ = ground(x, y)
        m.tube("metal", [(x, y, z0_), (x, y, z0_ + 8.5)], .06, sides=6, color="#cfd2d4")
        _flag(m, x, y, z0_ + 8.2, nrm[0], nrm[1], cols if isinstance(cols, tuple) else (cols, cols, cols))
    return m