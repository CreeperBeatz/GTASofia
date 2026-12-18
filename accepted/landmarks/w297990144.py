"""Посолство на Чешката република (Embassy of the Czech Republic),
Георги С. Раковски 100, Sofia.

A 1970s-80s four-storey diplomatic office block (Q41588706) on the wedge
between Rakovski street and ul. Aksakov, modelled from photo
cityphotos/w297990144_1.jpg:
  - light warm-grey stone-look cladding (large panels, vertical joints) over
    the whole height, flat roof with a slim metal coping;
  - regular grid of wide dark-framed windows (2.0 m) with half-drawn blinds,
    5 bays on the Rakovski facade, 3 per side facade;
  - a recessed clerestory band of wide strip windows under the roof edge;
  - ground floor fully glazed behind slim metal mullions, a grey fascia band
    carrying "VELVYSLANECTVÍ ČESKÉ REPUBLIKY" and "ПОСОЛСТВО НА ЧЕШКАТА
    РЕПУБЛИКА", a flat canopy over the entrance and two flag poles with the
    Czech flag; stone bollards on the pavement (ground/props domain).
Params: wall_color (cladding), roof_color, accent (fascia)."""
import math
import numpy as np
from ks import Wall, Opening, ground
from parts.windows import window
from parts.roofs import flat_roof

# ------------------------------------------------------------------ colours (muted)
CLAD = "#d9cdb6"         # warm pinkish-beige stone-look cladding (photo)
JOINT = "#c0b39d"        # recessed panel joints, a shade darker
FRM = "#3f4448"          # dark aluminium window frames
GLASS = "#5a6a74"        # dusty sky glass
GFGL = "#3c464e"         # ground-floor shop glass: near-black in the photo
GFBK = "#31363a"         # dark recess behind the GF glazing
SPAND = "#4b5054"        # spandrel / clerestory recess
METAL = "#a9adaf"        # ground-floor metal fascia and canopy
DARKM = "#4b5054"        # mullions
ROOF = "#8f8b82"         # roof deck
COP = "#9aa0a3"          # metal coping
WHITE = "#e8e6df"        # flag white / letters
RED = "#c73636"          # flag red
BLUE = "#27466f"         # flag blue / letters
INK = "#2e3236"          # fascia letters

# ------------------------------------------------------------------ levels above b.zg
GF_T = 4.20              # top of ground floor
F1_T = 7.60
F2_T = 11.00
F3_T = 13.60             # top of office floors = bottom of clerestory
CLER_T = 14.62           # top of clerestory glass band
# bays: Rakovski facade (edge 1) and the three side facades
RAK_N, SIDE_N = 5, 3
WW, WH = 2.00, 1.70      # office window
WH3 = 1.45               # top floor window
SILL = 0.90
CLER_H = 0.85            # clerestory glass height

# ------------------------------------------------------------------ stroke letters
_G = {
    "V": (.70, [(.00, 1, .35, .00), (.35, .00, .70, 1)]),
    "E": (.58, [(.00, .00, .00, 1), (.00, 1, .58, 1), (.00, .50, .48, .50), (.00, .00, .58, .00)]),
    "L": (.52, [(.00, 1, .00, .00), (.00, .00, .52, .00)]),
    "Y": (.70, [(.00, 1, .35, .42), (.70, 1, .35, .42), (.35, .42, .35, .00)]),
    "S": (.60, [(.60, .86, .40, 1), (.40, 1, .16, 1), (.16, 1, .00, .80), (.00, .80, .08, .62),
                (.08, .62, .50, .42), (.50, .42, .60, .22), (.60, .22, .46, .00), (.46, .00, .16, .00), (.16, .00, .00, .14)]),
    "A": (.72, [(.00, .00, .36, 1), (.36, 1, .72, .00), (.15, .32, .57, .32)]),
    "N": (.70, [(.00, .00, .00, 1), (.00, 1, .70, .00), (.70, .00, .70, 1)]),
    "C": (.62, [(.62, .88, .42, 1), (.42, 1, .18, 1), (.18, 1, .00, .72), (.00, .72, .00, .28),
                (.00, .28, .18, .00), (.18, .00, .42, .00), (.42, .00, .62, .12)]),
    "T": (.62, [(.00, 1, .62, 1), (.31, 1, .31, .00)]),
    "Т": (.62, [(.00, 1, .62, 1), (.31, 1, .31, .00)]),
    "I": (.20, [(.10, .00, .10, 1)]),
    "K": (.62, [(.00, .00, .00, 1), (.00, .42, .62, 1), (.00, .42, .62, .00)]),
    "R": (.62, [(.00, .00, .00, 1), (.00, 1, .48, 1), (.48, 1, .62, .82), (.62, .82, .62, .62),
                (.62, .62, .48, .50), (.48, .50, .00, .50), (.30, .50, .62, .00)]),
    "P": (.62, [(.00, .00, .00, 1), (.00, 1, .48, 1), (.48, 1, .62, .82), (.62, .82, .62, .62), (.62, .62, .48, .50), (.48, .50, .00, .50)]),
    "U": (.70, [(.00, 1, .00, .22), (.00, .22, .16, .00), (.16, .00, .54, .00), (.54, .00, .70, .22), (.70, .22, .70, 1)]),
    "B": (.62, [(.00, .00, .00, 1), (.00, 1, .50, 1), (.50, 1, .62, .82), (.62, .82, .62, .68),
                (.62, .68, .50, .50), (.00, .50, .50, .50), (.50, .50, .62, .32), (.62, .32, .62, .18),
                (.62, .18, .50, .00), (.50, .00, .00, .00)]),
    "Í": (.20, [(.10, .00, .10, 1), (.10, 1.06, .30, 1.20)]),
    "Č": (.62, [(.62, .88, .42, 1), (.42, 1, .18, 1), (.18, 1, .00, .72), (.00, .72, .00, .28),
                (.00, .28, .18, .00), (.18, .00, .42, .00), (.42, .00, .62, .12),
                (.20, 1.16, .31, 1.04), (.31, 1.04, .42, 1.16)]),
    "É": (.58, [(.00, .00, .00, 1), (.00, 1, .58, 1), (.00, .50, .48, .50), (.00, .00, .58, .00),
                (.20, 1.10, .40, 1.24)]),
    "П": (.70, [(.00, .00, .00, 1), (.00, 1, .70, 1), (.70, 1, .70, .00)]),
    "С": (.62, [(.62, .88, .42, 1), (.42, 1, .18, 1), (.18, 1, .00, .72), (.00, .72, .00, .28),
                (.00, .28, .18, .00), (.18, .00, .42, .00), (.42, .00, .62, .12)]),
    "О": (.72, [(.20, 1, .52, 1), (.52, 1, .72, .78), (.72, .78, .72, .22), (.72, .22, .52, .00),
                (.52, .00, .20, .00), (.20, .00, .00, .22), (.00, .22, .00, .78), (.00, .78, .20, 1)]),
    "Л": (.78, [(.78, 1, .78, .00), (.24, 1, .78, 1), (.24, 1, .04, .00)]),
    "В": (.62, [(.00, .00, .00, 1), (.00, 1, .50, 1), (.50, 1, .62, .82), (.62, .82, .62, .68),
                (.62, .68, .50, .50), (.00, .50, .50, .50), (.50, .50, .62, .32), (.62, .32, .62, .18),
                (.62, .18, .50, .00), (.50, .00, .00, .00)]),
    "Н": (.70, [(.00, .00, .00, 1), (.70, .00, .70, 1), (.00, .48, .70, .48)]),
    "А": (.72, [(.00, .00, .36, 1), (.36, 1, .72, .00), (.15, .32, .57, .32)]),
    "Ч": (.70, [(.00, 1, .00, .50), (.00, .50, .18, .36), (.18, .36, .70, .42), (.70, .42, .70, .00)]),
    "Е": (.58, [(.00, .00, .00, 1), (.00, 1, .58, 1), (.00, .50, .48, .50), (.00, .00, .58, .00)]),
    "Ш": (.86, [(.00, .00, .00, 1), (.43, .00, .43, 1), (.86, .00, .86, 1), (.00, .00, .86, .00)]),
    "К": (.66, [(.00, .00, .00, 1), (.00, .48, .66, 1), (.00, .48, .66, .00)]),
    "Р": (.62, [(.00, .00, .00, 1), (.00, 1, .48, 1), (.48, 1, .62, .82), (.62, .82, .62, .62), (.62, .62, .48, .50), (.48, .50, .00, .50)]),
    "У": (.70, [(.00, 1, .35, .28), (.70, 1, .35, .28), (.35, .28, .28, .00)]),
    "Б": (.62, [(.00, .00, .00, 1), (.00, 1, .60, 1), (.00, .52, .50, .52), (.50, .52, .62, .36),
                (.62, .36, .62, .16), (.62, .16, .50, .00), (.50, .00, .00, .00)]),
    "И": (.70, [(.00, .00, .00, 1), (.70, .00, .70, 1), (.00, .00, .70, 1)]),
    " ": (.35, []),
}


def _text(m, w, u, v, h, s, color, n=.04):
    """Stroke letters on a wall frame, centred on u, baseline v, height h."""
    t = .13 * h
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


def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    n = len(ring)
    zg, z1, z0 = b.zg, b.z1, b.z0
    DZ = zg - z0          # wall v is measured from b.z0: heights above zg need + DZ
    clad = P.get("wall_color", CLAD)
    roofc = P.get("roof_color", ROOF)

    def wall(i, za, zb):
        return Wall(ring[i], ring[(i + 1) % n], za, zb)

    # facade ids: 1 = Rakovski front, 4/5/6 = sides, 0/2/7 party walls
    FRONT, SIDES = 1, (4, 5, 6)

    if lod >= 2:
        m.prism("flat", ring, z0, z1, color=clad)
        m.cover(b["id"])
        return

    # ---------------------------------------------------------------- walls
    for i in range(n):
        w = wall(i, zg + GF_T, z1)
        ops = []
        if i in (FRONT,) + SIDES:
            nb = RAK_N if i == FRONT else SIDE_N
            sp = w.L / nb
            for k in range(nb):
                u = sp * (k + .5)
                # sills on each floor's own height above zg: GF_T, F1_T, F2_T (tops F1_T..F3_T)
                ops += [Opening(u - WW / 2, SILL, WW, WH, .40),
                        Opening(u - WW / 2, F1_T - GF_T + SILL, WW, WH, .40),
                        Opening(u - WW / 2, F2_T - GF_T + SILL, WW, WH3, .40)]
            for k in range(nb):
                u = sp * (k + .5)
                ops.append(Opening(u - 1.20, F3_T - GF_T + .12, 2.40, CLER_H, .40))
        if i in (0, 2, 7):
            ops = []
        cut = m.wall("concrete_panel", w, ops, color=clad)
        for o in cut:
            blind = r.random() * .5 if r.random() < .5 else None
            window(m, w, o.u, o.v, o.w, o.h, lod, style="dark", r=r, blind=blind)
            if abs(o.h - CLER_H) < 1e-6:                 # clerestory band: dark recess behind the glass
                m.panel("plastic", w, o.u, o.v, o.w, o.h, -.45, color=SPAND)
        # vertical panel joints
        if i in (FRONT,) + SIDES + (3,):
            sp = w.L / (RAK_N if i == FRONT else SIDE_N)
            for k in range(1, RAK_N if i == FRONT else SIDE_N):
                m.block("concrete_panel", w, sp * k - .025, .10, .05, F3_T - GF_T - .1, .0, .03, color=JOINT)
        # horizontal shadow line at each floor
        if i in (FRONT,) + SIDES:
            for v in (F1_T - GF_T, F2_T - GF_T, F3_T - GF_T):
                m.block("concrete_panel", w, .02, v - .03, w.L - .04, .06, .0, .03, color=JOINT)

    # ---------------------------------------------------------------- ground floor
    for i in (FRONT,) + SIDES:
        w = wall(i, z0, zg + GF_T)
        m.panel("metal", w, .02, .12, w.L - .04, GF_T + DZ - .2, .03, color=GFBK)     # recessed dark back
        nb = RAK_N if i == FRONT else SIDE_N
        sp = w.L / nb
        for k in range(nb + 1):
            m.block("metal_dark", w, sp * k - .05, .12, .10, GF_T + DZ - .2, .03, .10, color=DARKM)
        for k in range(nb):
            u = sp * (k + .5)
            m.panel("glass_shop", w, u - sp / 2 + .12, .30, sp - .24, GF_T + DZ - .95, .06, color=GFGL)
        # fascia band with the two country names
        m.panel("metal", w, .02, GF_T + DZ - .62, w.L - .04, .62, .06, color=METAL)
        if i == FRONT:
            _text(m, w, w.L * .30, GF_T + DZ - .50, .22, "VELVYSLANECTVÍ ČESKÉ REPUBLIKY", INK, n=.08)
            _text(m, w, w.L * .74, GF_T + DZ - .50, .24, "ПОСОЛСТВО НА ЧЕШКАТА РЕПУБЛИКА", INK, n=.08)
    # entrance: door + canopy on the front facade
    w = wall(FRONT, z0, zg + GF_T)
    uc = w.L / RAK_N * 2.5
    m.block("metal_dark", w, uc - 1.05, .45, .12, 2.60, .06, .12, color=DARKM)
    m.block("metal_dark", w, uc + .93, .45, .12, 2.60, .06, .12, color=DARKM)
    m.block("metal_dark", w, uc - 1.05, 3.05, 2.10, .12, .06, .12, color=DARKM)
    m.panel("glass", w, uc - .93, .45, 1.86, 2.60, .08, color="#41525c")
    m.block("metal_dark", w, uc - .04, .45, .08, 2.60, .08, .10, color=DARKM)
    m.block("metal", w, uc - 2.60, 3.30 + DZ, 5.20, .14, .02, 1.20, color=METAL)        # canopy slab
    m.block("metal", w, uc - 2.60, 3.16 + DZ, 5.20, .14, 1.20, 1.24, color=METAL)
    for s in (-1, 1):
        m.tube("metal_dark", [w.at(uc + s * 2.2, 3.30 + DZ, .05), w.at(uc + s * 2.2, 4.35 + DZ, .02)], .03, sides=4, color=DARKM)
    # flag poles with the Czech flag
    for s, u in ((-1, w.L * .16), (1, w.L * .86)):
        p0 = np.asarray(w.at(u, 7.20 + DZ, .05))
        d = np.asarray([w.n[0], w.n[1], 0.0]) * .82 + np.asarray([0, 0, 1.0]) * .55
        d /= np.linalg.norm(d)
        tip = p0 + d * 3.0
        m.tube("metal", [p0, tip], .030, sides=6, color="#7d8286")
        e = np.asarray([-w.n[1], w.n[0], 0.0])        # flag flies along the facade
        e /= np.linalg.norm(e)
        down = np.asarray([0, 0, -1.0])
        FL, FH = 1.50, .90
        m.quad("fabric", tip, tip + e * FL, tip + e * FL + down * FH / 2, tip + down * FH / 2, color=WHITE)
        m.quad("fabric", tip + down * FH / 2, tip + e * FL + down * FH / 2, tip + e * FL + down * FH, tip + down * FH, color=RED)
        m.tri("fabric", [tip, tip + e * .55, tip + down * FH], color=BLUE)

    # ---------------------------------------------------------------- roof
    flat_roof(m, b, zg + CLER_T, lod, r, parapet=z1 - zg - CLER_T, color=roofc, details=(lod == 0))
    m.cover(b["id"])