"""Народна библиотека "Св. св. Кирил и Методий" (National Library, 1932).

Large neoclassical block (72.75 x ~57 m plan) with the monument MAIN FACADE
on the west (edge 1, the OSM entrance): a 14-column free-standing Ionic
colonnade on a high podium with a central staircase, a giant-order
entablature whose frieze carries the spaced letters
"НАРОДНА БИБЛИОТЕКА КИРИЛ И МЕТОДИЙ", a low parapet and a flat roof.
Two bronze statues (Sts Cyril and Methodius) stand on a pedestal in front
of the central doors; two flag poles stand at the plaza edge.
Sides and rear: two storeys of tall windows in the same 4.45 m rhythm.

Params: wall_color, accent."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening

# ---- colours (muted, sun-faded cream stone)
WALL = "#d9d2c0"        # main plastered facade
TRIM = "#e9e4d5"        # window surrounds, cornices
PLINTH = "#c6beaa"      # base band, podium
SHADE = "#b9b2a0"       # soffits, recesses
ROOF = "#7b7870"
GLASS = "#3a4149"
DOOR = "#5b4630"
DOOR2 = "#483722"
LETTER = "#3a3a3c"
BRONZE = "#414f45"
PEDESTAL = "#b3aa98"
PLAQUE = "#4c4c48"
POLE = "#ccccC6"
FLAG_W = "#e8e6e0"
FLAG_G = "#37694a"
FLAG_R = "#a63a32"

# ---- plan / heights above ground (metres)
FRONT_L = 72.75         # main facade length (edge 1)
TOP = 12.30             # parapet top (b.height)
POD_H = 0.64            # podium top
COL_V = 1.95            # colonnade axis, out from the wall face
ENT0 = 8.95             # architrave soffit / column top
ENT1, FZ1 = 9.50, 10.70  # architrave top, frieze top
CORN1 = 11.28           # cornice top
BAY = 4.45              # bay rhythm
DOOR_UC = (31.925, 36.375, 40.825)

# ---- stroke font for the frieze inscription (unit height 1, y up)
_G = {
    "А": [((.03, 0), (.33, 1)), ((.63, 0), (.33, 1)), ((.145, .32), (.515, .32))],
    "Б": [((.15, 0), (.15, 1)), ((.15, 1), (.52, 1)), ((.15, .46), (.48, .46)),
          ((.48, .46), (.58, .34)), ((.58, .34), (.58, .14)), ((.58, .14), (.48, .02)),
          ((.48, .02), (.15, .02))],
    "Д": [((.16, .85), (.50, .85)), ((.16, .85), (.16, .18)), ((.50, .85), (.50, .18)),
          ((.16, .18), (.50, .18)), ((.16, .18), (.08, .02)), ((.50, .18), (.58, .02))],
    "Е": [((.16, 0), (.16, 1)), ((.16, 1), (.55, 1)), ((.16, .52), (.46, .52)), ((.16, 0), (.55, 0))],
    "И": [((.12, 0), (.12, 1)), ((.54, 0), (.54, 1)), ((.12, 0), (.54, 1))],
    "Й": [((.12, 0), (.12, 1)), ((.54, 0), (.54, 1)), ((.12, 0), (.54, 1)),
          ((.20, 1.10), (.27, 1.20)), ((.27, 1.20), (.39, 1.20)), ((.39, 1.20), (.46, 1.10))],
    "К": [((.15, 0), (.15, 1)), ((.15, .52), (.55, 1)), ((.15, .52), (.55, 0))],
    "Л": [((.54, 0), (.54, 1)), ((.24, 1), (.54, 1)), ((.10, 0), (.24, 1))],
    "М": [((.06, 0), (.06, 1)), ((.60, 0), (.60, 1)), ((.06, 1), (.33, .18)), ((.33, .18), (.60, 1))],
    "Н": [((.12, 0), (.12, 1)), ((.54, 0), (.54, 1)), ((.12, .5), (.54, .5))],
    "О": [((.33 + .27 * math.cos(a), .5 + .50 * math.sin(a)),
           (.33 + .27 * math.cos(b), .50 + .50 * math.sin(b)))
          for a, b in [((22.5 + 45 * k) * math.pi / 180, (67.5 + 45 * k) * math.pi / 180) for k in range(8)]],
    "Р": [((.15, 0), (.15, 1)), ((.15, 1), (.48, 1)), ((.48, 1), (.58, .88)),
          ((.58, .88), (.58, .62)), ((.58, .62), (.48, .50)), ((.48, .50), (.15, .50))],
    "Т": [((.05, 1), (.61, 1)), ((.33, 1), (.33, 0))],
}
TEXT = "НАРОДНА БИБЛИОТЕКА КИРИЛ И МЕТОДИЙ"


def _tint(c, f):
    c = c.lstrip("#")
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (min(255, int(r * f)), min(255, int(g * f)), min(255, int(b * f)))


def _seg(m, w, a, b, t, n, color):
    """One stroke in a wall frame: line a->b, width t, flat at offset n."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("sign", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def _col(m, cx, cy, z0, z1, rad, color, sides=14):
    m.prism("plaster", [(cx + rad * math.cos(t), cy + rad * math.sin(t)) for t in
                        np.linspace(0, 2 * math.pi, sides, endpoint=False)], z0, z1, top=False, color=color)


def build(b, m, lod, r, P):
    ring = [tuple(p) for p in b.ring]
    n = len(ring)
    z0, zg = b.z0, b.zg
    gv = zg - z0
    Z = lambda h: zg + h
    wc = P.get("wall_color") or WALL
    ac = P.get("accent") or TRIM
    walls = [Wall(ring[i], ring[(i + 1) % n], z0, Z(TOP)) for i in range(n)]
    Wf = walls[1]                                   # main facade, u: north end -> south end
    fq = lambda u, nn: np.array(Wf.at(u, 0))[:2] + np.array(Wf.n) * nn   # plan point
    ang = Wf.angle

    if lod == 2:
        m.prism("flat", ring, z0, Z(TOP), top=False, color=wc)
        m.prism("flat", list(Polygon(ring).buffer(.3, join_style=2).exterior.coords)[:-1],
                Z(ENT1), Z(CORN1), top=False, color=ac)
        m.polygon("flat", ring, Z(11.9), (), ROOF)
        m.prism("flat", [fq(0, 0), fq(FRONT_L, 0), fq(FRONT_L, 2.7), fq(0, 2.7)], z0, Z(POD_H), color=PLINTH)
        s = fq(36.375, 9.6)
        m.box("flat", (*s, Z(1.2)), (2.5, 1.35, 2.4), ang, PEDESTAL)
        for su in (-1, 1):
            q = s + np.array(Wf.d) * su * .45
            m.box("flat", (*q, Z(3.4)), (.5, .4, 2.4), ang, BRONZE)
        m.cover(b.id)
        return

    cuts = [[] for _ in range(n)]

    def rwin(wi, w, uc, v0, wd, hh, frame=True):
        """Rectangular window: opening, recessed glass, surround, sill, mullions."""
        cuts[wi].append(Opening(uc - wd / 2, v0, wd, hh, .22))
        m.panel("glass", w, uc - wd / 2 + .03, v0 + .03, wd - .06, hh - .06, -.12, GLASS)
        if frame and lod == 0:
            m.block("plaster", w, uc - wd / 2 - .13, v0 - .02, .13, hh + .04, 0, .05, ac)
            m.block("plaster", w, uc + wd / 2, v0 - .02, .13, hh + .04, 0, .05, ac)
            m.block("plaster", w, uc - wd / 2 - .13, v0 + hh, wd + .26, .15, 0, .06, ac)
            m.block("stone", w, uc - wd / 2 - .17, v0 - .10, wd + .34, .10, 0, .12, _tint(ac, .97))
            m.block("plaster", w, uc - .035, v0 + .03, .07, hh - .06, -.09, -.05, _tint(ac, .96))
            m.block("plaster", w, uc - wd / 2 + .03, v0 + hh * .66, wd - .06, .08, -.09, -.05, _tint(ac, .96))

    # ---- front facade: 15 bays, giant-order colonnade between them
    ubay = [5.225 + BAY * k for k in range(15)]
    ucol = [7.45 + BAY * k for k in range(14)]
    for uc in ubay:
        if any(abs(uc - d) < .1 for d in DOOR_UC):
            cuts[1].append(Opening(uc - .95, gv + POD_H, 1.9, 3.36, .25))
            m.panel("door", Wf, uc - .87, gv + POD_H + .02, 1.74, 3.30, -.10, DOOR)
            if lod == 0:
                for su in (-1, 1):
                    for vz, vh in ((.42, 1.25), (1.95, 1.15)):
                        m.quad("door", Wf.at(uc + su * .43 - .34, gv + POD_H + vz, -.085),
                               Wf.at(uc + su * .43 + .34, gv + POD_H + vz, -.085),
                               Wf.at(uc + su * .43 + .34, gv + POD_H + vz + vh, -.085),
                               Wf.at(uc + su * .43 - .34, gv + POD_H + vz + vh, -.085), DOOR2)
                m.block("stone", Wf, uc - 1.17, gv + POD_H, .22, 3.58, 0, .09, ac)
                m.block("stone", Wf, uc + .95, gv + POD_H, .22, 3.58, 0, .09, ac)
                m.block("stone", Wf, uc - 1.17, gv + POD_H + 3.36, 2.34, .22, 0, .11, ac)
                m.block("stone", Wf, uc - .16, gv + POD_H + 3.36, .32, .30, 0, .14, _tint(ac, .95))
            # blank panel on the upper storey above each door
            if lod == 0:
                m.quad("plaster", Wf.at(uc - .85, gv + 4.85, -.05), Wf.at(uc + .85, gv + 4.85, -.05),
                       Wf.at(uc + .85, gv + 8.35, -.05), Wf.at(uc - .85, gv + 8.35, -.05), _tint(wc, .965))
                m.block("plaster", Wf, uc - .98, gv + 4.72, .13, 3.76, 0, .05, ac)
                m.block("plaster", Wf, uc + .85, gv + 4.72, .13, 3.76, 0, .05, ac)
                m.block("plaster", Wf, uc - .98, gv + 8.35, 1.96, .13, 0, .06, ac)
        else:
            rwin(1, Wf, uc, gv + 1.35, 1.7, 2.7)
            rwin(1, Wf, uc, gv + 4.85, 1.7, 3.5)

    # ---- sides and rear: two storeys in the same rhythm
    for wi in (0, 2, 3, 4, 5, 6, 7):
        w = walls[wi]
        nb = max(1, round(w.L / BAY))
        for k in range(nb):
            uc = (k + .5) * w.L / nb
            wd = min(1.55, w.L / nb - 1.2)
            if wd < .8:
                continue
            rwin(wi, w, uc, gv + 1.35, wd, 2.6)
            rwin(wi, w, uc, gv + 4.85, wd, 3.3)

    # ---- walls, plinth band, vents
    for wi in range(n):
        m.wall("plaster", walls[wi], cuts[wi], color=wc)
        m.block("stone", walls[wi], 0, gv, walls[wi].L, 1.15, 0, .07, PLINTH)
    for uc in ucol:
        m.quad("plaster", Wf.at(uc - .28, gv + .72, .075), Wf.at(uc + .28, gv + .72, .075),
               Wf.at(uc + .28, gv + 1.04, .075), Wf.at(uc - .28, gv + 1.04, .075), "#54504a")

    # ---- podium with central staircase
    m.prism("stone", [fq(0, 0), fq(FRONT_L, 0), fq(FRONT_L, 2.7), fq(0, 2.7)], z0, Z(POD_H), color=PLINTH)
    su0, su1 = 36.375 - 7.5, 36.375 + 7.5
    tops = (0.0, .16, .32, .48)
    outs = (4.38, 3.96, 3.54, 3.12)
    for tp, ot in zip(tops, outs):
        zb = z0 if tp == 0 else Z(tp - .16)
        m.prism("stone", [fq(su0, 2.7), fq(su1, 2.7), fq(su1, ot), fq(su0, ot)], zb, Z(tp), color=_tint(PLINTH, 1.02))

    # ---- colonnade: 14 free-standing Ionic columns
    for uc in ucol:
        cx, cy = fq(uc, COL_V)
        if lod == 0:
            m.box("plaster", (cx, cy, Z(.80)), (1.06, 1.06, .32), ang, _tint(ac, .97))
            m.revolve("plaster", [(.46, 0), (.445, .35), (.41, 2.6), (.375, 5.4), (.36, 7.35)],
                      (cx, cy, Z(.96)), sides=14, color=wc, smooth=True)
            m.revolve("plaster", [(.36, 0), (.47, .13), (.50, .22)], (cx, cy, Z(8.31)), sides=14, color=ac)
            for su in (-1, 1):
                q = np.array([cx, cy]) + np.array(Wf.d) * su * .40
                m.box("plaster", (*q, Z(8.62)), (.22, .58, .20), ang, ac)
            m.box("plaster", (cx, cy, Z(8.845)), (1.02, .74, .21), ang, ac)
        else:
            _col(m, cx, cy, Z(.96), Z(8.55), .40, wc, 8)
            m.box("plaster", (cx, cy, Z(.80)), (1.06, 1.06, .32), ang, _tint(ac, .97))
            m.box("plaster", (cx, cy, Z(8.75)), (1.0, .72, .40), ang, ac)

    # ---- entablature across the colonnade, letters on the frieze
    m.block("plaster", Wf, 0, gv + ENT0, FRONT_L, ENT1 - ENT0, 0, 2.32, _tint(ac, .985))
    m.block("plaster", Wf, 0, gv + ENT1, FRONT_L, FZ1 - ENT1, 0, 2.32, ac)
    m.block("plaster", Wf, 0, gv + FZ1, FRONT_L, .20, 0, 2.40, _tint(ac, 1.0))
    m.block("plaster", Wf, 0, gv + FZ1 + .20, FRONT_L, CORN1 - FZ1 - .20, 0, 2.58, ac)
    m.polygon("plaster", [fq(0, .06), fq(FRONT_L, .06), fq(FRONT_L, 2.32), fq(0, 2.32)], Z(ENT0), (), SHADE, up=False)
    # simpler bands on the other walls
    for wi in (0, 2, 3, 4, 5, 6, 7):
        w = walls[wi]
        m.block("plaster", w, 0, gv + ENT0, w.L, ENT1 - ENT0, 0, .14, _tint(ac, .985))
        m.block("plaster", w, 0, gv + ENT1, w.L, FZ1 - ENT1, 0, .08, ac)
        m.block("plaster", w, 0, gv + FZ1, w.L, CORN1 - FZ1, 0, .32, ac)
    # parapet + coping + flat roof
    for wi in range(n):
        w = walls[wi]
        m.block("plaster", w, 0, gv + CORN1, w.L, TOP - CORN1 - .16, 0, .02, _tint(wc, .99))
        m.block("stone", w, 0, gv + TOP - .16, w.L, .16, -.30, .12, _tint(ac, .97))
    m.polygon("roof_bitumen", ring, Z(11.90), (), ROOF)

    if lod == 0:
        # inscription, widely spaced letters on the frieze face
        S, adv, t = .72, 1.97, .095
        u0 = 36.375 - (adv * (len(TEXT) - 1) + .475) / 2
        for k, ch in enumerate(TEXT):
            if ch == " ":
                continue
            for (a, bb) in _G[ch]:
                _seg(m, Wf, (u0 + k * adv + a[0] * S, gv + 9.74 + a[1] * S),
                     (u0 + k * adv + bb[0] * S, gv + 9.74 + bb[1] * S), t, 2.345, LETTER)

        # ---- statues of Sts Cyril and Methodius on a pedestal
        s = fq(36.375, 9.6)
        m.box("stone", (*s, Z(.10)), (3.6, 2.3, .30), ang, _tint(PEDESTAL, .92))
        m.box("stone", (*s, Z(1.22)), (2.5, 1.35, 1.95), ang, PEDESTAL)
        m.box("stone", (*s, Z(2.26)), (2.72, 1.55, .14), ang, _tint(PEDESTAL, 1.04))
        nrm = np.array(Wf.n)
        pq = np.array(s) - nrm * .685
        m.quad("sign", (*pq, Z(.75)), (*(pq + np.array(Wf.d) * .9), Z(.75)),
               (*(pq + np.array(Wf.d) * .9), Z(1.62)), (*pq, Z(1.62)), PLAQUE)
        for su in (-1, 1):
            q = np.array(s) + np.array(Wf.d) * su * .44
            br = _tint(BRONZE, .95 if su < 0 else 1.06)
            # fused monastic robes: the two bodies overlap into one mass
            m.revolve("metal", [(.46, 0), (.42, .8), (.35, 1.55), (.30, 2.05)],
                      (*q, Z(2.33)), sides=12, color=br, smooth=True)
            m.revolve("metal", [(.30, 0), (.31, .14), (.26, .32), (.10, .40)],
                      (*q, Z(4.38)), sides=12, color=br, smooth=True)
            m.revolve("metal", [(.10, 0), (.15, .07), (.16, .17), (.13, .27), (.04, .33)],
                      (*q, Z(4.74)), sides=12, color=br, smooth=True)
        # the shared book held between the two saints
        m.box("metal", (*s, Z(3.75)), (.34, .44, .28), ang, _tint(BRONZE, .9))

        # ---- flag poles with tricolours at the plaza edge
        for uc in (13.5, 59.2):
            px, py = fq(uc, 6.8)
            m.tube("metal", [(px, py, Z(-.05)), (px, py, Z(9.6))], .055, 6, POLE)
            for zc, fc in ((8.78, FLAG_W), (8.38, FLAG_G), (7.98, FLAG_R)):
                a0 = Wf.at(uc + .07, 0)
                q1 = np.array([px, py, Z(zc)])
                q2 = np.array([px, py, Z(zc + .36)])
                d3 = np.array([*np.array(Wf.d) * 1.15, 0])
                m.quad("fabric", q1, q1 + d3, q2 + d3, q2, fc)
                m.quad("fabric", q2, q2 + d3, q1 + d3, q1, fc)

    m.cover(b.id)