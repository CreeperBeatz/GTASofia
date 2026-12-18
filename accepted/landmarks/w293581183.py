"""Българска национална филмотека (Bulgarian National Film Archive), Ген. Гурко 36.

A 1930s one-storey villa (262 m2 parallelogram, data 4.0 m to the eaves) that people
recognise by its street face (photo w293581183_1, from the NE on Ген. Гурко):
  - sun-faded ochre plaster, low hipped red-tile roof with wide eaves (pitch ~26),
  - a terracotta band across the WHOLE street facade with a recessed square in the middle,
  - four white fluted pilasters carrying a white entablature over a central bay that
    projects 0.85 m and rises through the eaves: three attic windows under a top cornice,
  - brown wooden double door with a tricolour transom (white-green-red) on the flat wall,
  - tall white-framed windows on the wings, small dark name plates by the door.
The data outline stays the main mass; the bay projects 0.85 m in front of it and the main
hip roof butts into its flanks (the eaves gutter is interrupted there by the bay face).

Params: wall_color, roof_color, accent."""
import math
from ks import Wall, Opening
from parts.roofs import pitched_roof
from parts.windows import window

WALL = "#c8b183"        # sun-faded ochre plaster
WALL_D = "#b09a70"      # plinth / shade
WHITE = "#e9e4d4"       # pilasters, surrounds, cornices
WHITE_D = "#d5cfbc"     # flute grooves
RED = "#9c5a45"         # terracotta band
RED_D = "#874a38"       # recessed square
TILE = "#8a4632"        # roof tiles
WOOD = "#5d4030"
WOOD_D = "#4a3325"
GLASS_D = "#39424c"
STONE = "#a89e8c"
FLAG = ("#e9e7de", "#3e7a4e", "#b53732")     # white, green, red

BAND_V0, BAND_V1 = 3.05, 3.65    # terracotta band across the whole street facade
ENT_V0, ENT_V1 = 3.65, 3.92      # white entablature over the bay
PIV_W, PIV_OUT = 0.50, 0.20      # pilaster width / projection
PIV_V0 = 0.75                    # pilasters start at the plinth head
PIV_D = (1.40, 3.25)             # pilaster offsets from the door centre
BAY_HW, BAY_OUT = 3.50, 0.85     # bay half width / projection
BAY_V0, BAY_TOP = ENT_V1, 6.15   # bay volume: from the entablature up, past the eaves
BAY_CORN = 6.35                  # top of the bay cornice
EAVE = 4.0                       # main roof eaves above ground
FLUTES = 3


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _wall_out(a, b, cx, cy, z0, z1):
    """Wall a->b facing away from the plan centre (cx, cy)."""
    w = Wall(a, b, z0, z1)
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    if w.n[0] * (cx - mx) + w.n[1] * (cy - my) < 0:
        w = Wall(b, a, z0, z1)
    return w


def _surround(m, w, u, v, ww, hh, t=.13, out=.06, col=WHITE):
    """White trim around an opening: jambs, head, sill."""
    m.block("plaster", w, u - t, v, t, hh + t, 0, out, col)
    m.block("plaster", w, u + ww, v, t, hh + t, 0, out, col)
    m.block("plaster", w, u - t, v + hh, ww + 2 * t, t, 0, out, col)
    m.block("concrete", w, u - t - .04, v - .09, ww + 2 * t + .08, .09, 0, out + .03, "#b6b0a2")


def build(b, m, lod, r, P):
    wall = P.get("wall_color", WALL)
    tile = P.get("roof_color", TILE)
    z0, zg, z1 = b.z0, b.zg, b.z1
    gv = zg - z0                       # ground level in wall-v
    V = lambda h: gv + h               # height above ground -> v
    R = _ccw(b.ring)
    cx = sum(p[0] for p in R) / len(R); cy = sum(p[1] for p in R) / len(R)

    # street wall: the edge on Ген. Гурко
    fe = None
    for e in b.edges:
        if e.get("road") == "Ген. Гурко":
            fe = e["i"]
    if fe is None:
        fe = min(b.edges, key=lambda e: e.get("road_dist", 99))["i"]
    F = Wall(R[fe], R[(fe + 1) % len(R)], z0, z1)
    uc = F.L / 2

    qpts = (F.at(uc - BAY_HW, 0, -0.25), F.at(uc - BAY_HW, 0, BAY_OUT),
            F.at(uc + BAY_HW, 0, BAY_OUT), F.at(uc + BAY_HW, 0, -0.25))
    qring = _ccw([(p[0], p[1]) for p in qpts])       # 2D: Bld() unpacks (x, y) pairs
    if lod == 2:
        m.prism("flat", R, z0, z1, color=wall)
        m.prism("flat", qring, z1 - .1, zg + BAY_CORN, color=wall)
        m.polygon("flat", R, zg + EAVE + .05, color=tile)
        m.polygon("flat", qring, zg + BAY_CORN + .05, color=tile)
        return

    # ---------------------------------------------------------------- main mass
    mat = "plaster"
    for i in range(len(R)):
        w = Wall(R[i], R[(i + 1) % len(R)], z0, z1)
        if w.L < 1.2:
            continue
        ops = []
        if i == fe:                                    # flanks of the bay + entrance
            for u in (1.55, w.L - 1.55):
                ops.append(Opening(u - .575, V(.95), 1.15, 1.75, .15))
            ops.append(Opening(uc - .85, V(.02), 1.7, 2.38, .20))    # entrance door
            ops.append(Opening(uc - .85, V(2.46), 1.7, .44, .20))    # tricolour transom
        elif w.L > 4:
            n = max(1, round(w.L / 4.2))
            for k in range(n):
                ops.append(Opening((k + .5) * w.L / n - .575, V(.95), 1.15, 1.75, .15))
        m.wall(mat, w, ops, color=wall)
        m.panel(mat, w, 0, 0, w.L, gv + .45, .03, WALL_D)    # plinth
        if lod == 0:
            if i == fe:
                for u in (1.55, w.L - 1.55):
                    window(m, w, u - .575, V(.95), 1.15, 1.75, 0, "white", r)
                    _surround(m, w, u - .575, V(.95), 1.15, 1.75)
            elif w.L > 4:
                n = max(1, round(w.L / 4.2))
                for k in range(n):
                    u = (k + .5) * w.L / n - .575
                    window(m, w, u, V(.95), 1.15, 1.75, 0, "white", r)
                    _surround(m, w, u, V(.95), 1.15, 1.75)
        else:
            for o in ops:
                m.panel("glass", w, o.u, o.v, o.w, o.h, .02, "#6c7f90")

    # ---------------------------------------------------------------- street face
    # terracotta band across the whole facade, white entablature over the bay
    m.block(mat, F, 0, V(BAND_V0), F.L, BAND_V1 - BAND_V0, 0, .08, RED)
    m.panel(mat, F, uc - .43, V(3.13), .86, .46, .10, RED_D)          # recessed square
    span = PIV_D[1] + PIV_W / 2 + .07
    m.block(mat, F, uc - span, V(ENT_V0), 2 * span, ENT_V1 - ENT_V0, 0, PIV_OUT + .06, WHITE)
    m.block(mat, F, uc - span - .05, V(ENT_V1 - .06), 2 * span + .10, .10, 0, PIV_OUT + .10, WHITE)
    # four fluted pilasters on the flat wall
    if lod == 0:
        for s in (-1, 1):
            for du in PIV_D:
                u = uc + s * du
                m.block(mat, F, u - PIV_W / 2, V(PIV_V0), PIV_W, BAND_V0 - PIV_V0, 0, PIV_OUT, WHITE)
                m.block(mat, F, u - PIV_W / 2 - .06, V(PIV_V0), PIV_W + .12, .18, 0, PIV_OUT + .04, WHITE)   # base
                m.block(mat, F, u - PIV_W / 2 - .07, V(BAND_V0 - .22), PIV_W + .14, .22, 0, PIV_OUT + .05, WHITE)  # capital
                for k in range(FLUTES):                # flute grooves
                    uf = u - .15 + k * .15
                    m.panel(mat, F, uf, V(PIV_V0 + .3), .055, BAND_V0 - PIV_V0 - .6, PIV_OUT + .02, WHITE_D)
        # ---- door with tricolour transom on the flat wall
        m.panel("door", F, uc - .85, V(.02), 1.7, 2.38, -.14, WOOD)
        m.block("door", F, uc - .04, V(.02), .08, 2.38, -.14, -.08, WOOD_D)
        for up0 in (uc - .72, uc + .12):               # recessed panels, two per leaf
            for v0, hh in ((.3, .9), (1.45, .75)):
                m.panel("door", F, up0, V(v0), .6, hh, -.13, WOOD_D)
        _surround(m, F, uc - .85, V(.02), 1.7, 2.88, t=.16, out=.08)
        m.panel("glass", F, uc - .85, V(2.48), 1.7, .42, -.10, GLASS_D)
        for k, c in enumerate(FLAG):                   # white-green-red behind the glass
            m.panel("flat", F, uc - .83 + k * .567, V(2.50), .55, .38, -.08, c)
        # ---- small dark name plates on the street wall, beside the door
        for u in (uc - 1.75, uc + 1.75):
            m.panel("flat", F, u, V(1.35), .32, .45, .04, "#2e2e33")
    else:
        m.panel("door", F, uc - .85, V(.02), 1.7, 2.38, -.02, WOOD_D)     # lod1: plain door
        m.panel("glass", F, uc - .85, V(2.46), 1.7, .44, -.02, GLASS_D)

    # ---------------------------------------------------------------- bay over the entablature
    VW = lambda h: h - BAY_V0                         # v on WB: its z0 sits at zg+BAY_V0
    WB = F.sub(uc - BAY_HW, uc + BAY_HW, zg + BAY_V0, zg + BAY_TOP, BAY_OUT)
    ops = [Opening(BAY_HW + du - ww / 2, VW(4.55), ww, 1.05, .14)    # u runs along WB
           for du, ww in ((-2.0, .9), (0, .75), (2.0, .9))]
    m.wall(mat, WB, ops, color=wall)
    m.block(mat, F, uc - BAY_HW, V(BAY_V0 - .08), 2 * BAY_HW, .08, 0, BAY_OUT, wall)   # bay soffit
    for s in (-1, 1):                                                     # bay side walls
        a = F.at(uc + s * BAY_HW, 0, -0.02); c = F.at(uc + s * BAY_HW, 0, BAY_OUT)
        m.wall(mat, _wall_out((a[0], a[1]), (c[0], c[1]), cx, cy, zg + BAY_V0, zg + BAY_TOP), color=wall)
    if lod == 0:
        for (du, ww) in ((-2.0, .9), (0, .75), (2.0, .9)):
            u = BAY_HW + du - ww / 2                   # u along WB
            window(m, WB, u, VW(4.55), ww, 1.05, 0, "white", r, sill=False)
            _surround(m, WB, u, VW(4.55), ww, 1.05, t=.11, out=.05)
    else:
        for (du, ww) in ((-2.0, .9), (0, .75), (2.0, .9)):
            u = BAY_HW + du - ww / 2
            m.panel("glass", WB, u, VW(4.55), ww, 1.05, .02, "#6c7f90")
    m.block(mat, F, uc - BAY_HW - .06, V(BAY_TOP), 2 * BAY_HW + .12, BAY_CORN - BAY_TOP, 0, BAY_OUT + .10, WHITE)  # bay top cornice

    # ---------------------------------------------------------------- main roof
    pitched_roof(m, b, zg + EAVE, lod, r, "hipped", 26, .55, tile, chimneys=1)