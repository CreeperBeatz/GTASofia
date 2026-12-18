"""Домостроителен комбинат (Home-Building Combine) - a huge socialist-era prefab-house
industrial plant: one long 129 x 90 m block. Modelled as
  - a 6-storey office / administrative wing (16.6 m) along the south-east service road,
    painted concrete-panel walls, punched windows, glazed entrance with a name board;
  - behind it the production hall (11.4 m walls) in pale green-grey metal cladding with
    concrete pilasters, a high clerestory band and big truck gates;
  - flat roofs: the hall carries two glazed monitor (заломи) strips running along its
    length; three concrete cement silos and one brick chimney rise behind the hall.
Params: wall_color (office), wall_color2 (hall), roof_color, sign (sign text)."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall
from parts.windows import facade
from parts.clutter import vent
from signs import sign_uv

# ---- named sizes (m) ----
OFF_DEPTH = 20.0        # office wing depth from the SE facade
OFF_TOP = 16.6          # office eaves above ground (6 levels)
HALL_TOP = 11.4         # hall eaves above ground
MON_W, MON_H = 8.0, 2.3     # monitor strip width / height
MON_V = ((32.0, 40.0), (54.0, 62.0))   # monitor positions across the hall
SILO_R, SILO_TOP = 4.2, 15.2           # cement silos above ground
CHIM_R, CHIM_TOP = 1.5, 24.0           # brick chimney above ground

OFF_WALL = "#c8c2b3"    # sun-faded painted concrete panel
HALL_WALL = "#98a09a"   # pale green-grey metal cladding
TRIM = "#a9a59b"        # concrete pilasters / sills
ROOF_C = "#8b8a86"
GLASS = "#5d6c78"
DARK = "#43474b"        # gates, frames
DOOR = "#4a4238"


def _frame(b):
    """Local frame: u along the long facade (NE), v across it (NW), origin at ring[0]."""
    O = np.asarray(b.ring[0], float)
    u = np.asarray(b.ring[1], float) - O
    u /= np.hypot(*u)
    v = np.array([-u[1], u[0]])
    Lu = math.dist(b.ring[0], b.ring[1])
    Lv = math.dist(b.ring[0], b.ring[3])
    return O, u, v, Lu, Lv


def build(b, m, lod, r, P):
    O, u, v, Lu, Lv = _frame(b)
    zg, z0 = b.zg, b.z0
    off_top, hall_top = zg + OFF_TOP, zg + HALL_TOP
    col_off = P.get("wall_color") or OFF_WALL
    col_hall = P.get("wall_color2") or HALL_WALL
    roof_c = P.get("roof_color") or ROOF_C
    sign_key = P.get("sign") or "Строителни материали"
    W = lambda a, c: tuple(O + u * a + v * c)          # local (u, v) -> world

    # ===================================================== office wing (SE strip)
    off_ring = [W(0, 0), W(Lu, 0), W(Lu, OFF_DEPTH), W(0, OFF_DEPTH)]
    hall_ring = [W(0, OFF_DEPTH), W(Lu, OFF_DEPTH), W(Lu, Lv), W(0, Lv)]
    if lod == 2:
        # far: just the two masses in their colours
        m.prism("flat", off_ring, z0, off_top, color=col_off, top=True)
        m.prism("flat", hall_ring, z0, hall_top, color=col_hall, top=True)
        return
    off_storey = OFF_TOP / 6.0                         # 6 levels, even storeys
    v0_off = (zg - z0) - .15
    main = Wall(*off_ring[0:2], z0, off_top)           # SE facade, 129 m
    n_bay = max(1, round(main.L / 3.3))
    mid = n_bay // 2
    facade(m, main, lod, r, "concrete_panel", col_off, 6, n_bay, off_storey, v0_off,
           ww=min(2.0, main.L / n_bay - 1.2), wh=1.75, sillh=.85, style="dark",
           skip=lambda f, k: k in (mid, mid - 1) and f == 0)
    # office ends (u = 0 and u = Lu, 20 m deep) and the blank wall facing the yard
    for w in (Wall(W(0, OFF_DEPTH), W(0, 0), z0, off_top),
              Wall(W(Lu, 0), W(Lu, OFF_DEPTH), z0, off_top)):
        nb = max(1, round(OFF_DEPTH / 3.3))
        facade(m, w, lod, r, "concrete_panel", col_off, 6, nb, off_storey, v0_off,
               ww=1.7, wh=1.7, sillh=.85, style="dark")
    m.wall("concrete_panel", Wall(W(Lu, OFF_DEPTH), W(0, OFF_DEPTH), z0, off_top), color=col_off)
    # ---- entrance: glazed vestibule, canopy, name board
    w = main
    cu, gw = (mid + .5) * (main.L / n_bay), zg - z0
    if lod == 1:
        m.panel("door", w, cu - 1.0, gw, 2.0, 2.4, .02, DOOR)
        m.block("concrete", w, cu - 2.0, gw + 3.1, 4.0, .18, 0, 1.5, TRIM)
    else:
        m.panel("glass", w, cu - 2.4, gw, 4.8, 3.2, 1.1, "#54626e")   # vestibule box
        for u0 in (cu - 1.0, cu + .05):                # two glass door leaves
            m.panel("glass", w, u0, gw + .05, .95, 2.35, 1.14, "#39434b")
            m.block("metal_dark", w, u0 - .04, gw, .08, 2.5, 1.08, 1.18, DARK)
        for s in (-1, 1):                              # canopy on two posts
            m.block("metal_dark", w, cu + s * 2.9 - .07, gw, .14, 3.26, 0, 2.6, DARK)
        m.block("concrete", w, cu - 3.2, gw + 3.3, 6.4, .2, 0, 2.9, TRIM)
        # name board above the entrance
        bw, bh = 7.2, 1.7
        m.block("flat", w, cu - bw / 2 - .12, gw + 4.9, bw + .24, bh + .24, .02, .28, "#e8e6e0")
        m.quad("sign", w.at(cu - bw / 2, gw + 5.02, .30), w.at(cu + bw / 2, gw + 5.02, .30),
               w.at(cu + bw / 2, gw + 5.02 + bh, .30), w.at(cu - bw / 2, gw + 5.02 + bh, .30),
               uv=sign_uv(sign_key))
    # office roof: bitumen + parapet + stair house
    m.polygon("roof_bitumen", off_ring, off_top, color=roof_c)
    P0 = Polygon(off_ring); q = P0.buffer(-.28, join_style=2)
    m.shape("concrete", P0.difference(q), off_top + .5, TRIM)
    m.prism("concrete", list(P0.exterior.coords)[:-1], off_top, off_top + .5, top=False, color=TRIM)
    if lod == 0:
        ang = math.degrees(math.atan2(u[1], u[0]))
        p = P0.representative_point()
        m.box("concrete", (p.x, p.y, off_top + 1.4), (4.2, 3.0, 2.6), ang, "#a5a196")      # stair / lift housing
        c2 = (p.x + u[0] * 6.5, p.y + u[1] * 6.5)
        m.box("concrete", (c2[0], c2[1], off_top + .85), (2.0, 1.5, 1.7), ang, "#9b978c")  # second unit
        m.tube("metal_dark", [(p.x + u[0] * 2.1, p.y + u[1] * 2.1, off_top + .35),
                              (p.x + u[0] * 5.4, p.y + u[1] * 5.4, off_top + .35)], .09, sides=6, color="#565b60")
        vent(m, p.x + 5, p.y - 3, off_top, r)
        vent(m, p.x - 6, p.y + 4, off_top, r)

    # ===================================================== production hall (NW of the office)
    vg = zg - z0                                       # ground level on the wall
    vh = 1.25                                          # clerestory glass band height
    # north wall (v = Lv, facing the NW service road) and the two end walls (u = 0, Lu)
    for w, gates in ((Wall(W(Lu, Lv), W(0, Lv), z0, hall_top), (0.30, 0.70)),
                     (Wall(W(Lu, OFF_DEPTH), W(Lu, Lv), z0, hall_top), (0.5,)),
                     (Wall(W(0, Lv), W(0, OFF_DEPTH), z0, hall_top), (0.5,))):
        m.wall("metal", w, color=col_hall)
        v0c = hall_top - z0 - vh - .8                  # clerestory band starts here
        gate_us = [t * w.L for t in gates]
        # concrete pilasters every ~6.4 m, stopping below the clerestory band
        npl = max(2, round(w.L / 6.45))
        for k in range(npl + 1):
            up = min(max(k * w.L / npl, .3), w.L - .3)
            if any(abs(up - gu) < 3.4 for gu in gate_us): continue
            m.block("concrete", w, up - .27, vg, .54, v0c - .1 - vg, 0, .18, TRIM)
        # clerestory glass band under the eaves
        m.panel("glass", w, .6, v0c, w.L - 1.2, vh, .05, GLASS)
        if lod == 0:
            nd = max(1, int((w.L - 1.2) // 1.7))
            for k in range(nd + 1):
                m.panel("metal_dark", w, .6 + k * (w.L - 1.2) / nd - .05, v0c - .05, .1, vh + .1, .07, "#6f7671")
            m.block("concrete", w, .4, v0c + vh + .1, w.L - .8, .25, 0, .12, TRIM)
        # truck gates
        for gu in gate_us:
            gwd, ghh = 5.2, 4.4
            m.panel("metal_dark", w, gu - gwd / 2 - .25, vg, gwd + .5, ghh + .3, .04, TRIM)
            m.panel("metal_dark", w, gu - gwd / 2, vg, gwd, ghh, .07, DARK)
            if lod == 0:
                for k in range(1, 6):                  # shutter ribs
                    m.panel("metal", w, gu - gwd / 2, vg + k * ghh / 6, gwd, .06, .10, "#565b60")
                m.block("concrete", w, gu - gwd / 2 - .6, vg + ghh + .3, gwd + 1.2, .18, 0, 1.1, TRIM)
    # hall roof + parapet
    m.polygon("roof_bitumen", hall_ring, hall_top, color=roof_c)
    H0 = Polygon(hall_ring); q = H0.buffer(-.28, join_style=2)
    m.shape("concrete", H0.difference(q), hall_top + .45, TRIM)
    m.prism("concrete", list(H0.exterior.coords)[:-1], hall_top, hall_top + .45, top=False, color=TRIM)
    # roof-top kit so the big flat roof doesn't read as an empty grey sheet
    if lod == 0:
        ang = math.degrees(math.atan2(u[1], u[0]))
        zR = hall_top
        vp = OFF_DEPTH + 6.0                           # pipe run line, clear of the monitors
        m.tube("metal_dark", [(*W(6, vp), zR + .55), (*W(Lu - 6, vp), zR + .55)], .17, sides=6, color="#5a5f63")
        for k in range(11):                            # pipe saddles every ~11 m
            c = W(8 + k * (Lu - 16) / 10, vp)
            m.box("concrete", (c[0], c[1], zR + .22), (.4, .55, .44), ang, TRIM)
        for cu2, cv in ((20, OFF_DEPTH + 3.0), (52, OFF_DEPTH + 3.0), (86, OFF_DEPTH + 3.0),
                        (30, Lv - 8), (72, Lv - 8), (108, Lv - 8)):
            c = W(cu2, cv)                             # extract cowls on short pipes
            m.revolve("metal", [(.3, zR), (.3, zR + 1.1)], (c[0], c[1], 0), sides=8, color="#7d827c")
            m.revolve("metal", [(.62, zR + 1.1), (.62, zR + 1.3), (.12, zR + 1.62)],
                      (c[0], c[1], 0), sides=8, color="#8b9089")
        for hu in (24, 64, 102):                       # roof hatches near the north parapet
            c = W(hu, Lv - 2.2)
            m.box("concrete", (c[0], c[1], zR + .3), (1.3, 1.0, .6), ang, "#9b978c")
            m.box("metal_dark", (c[0], c[1], zR + .66), (1.42, 1.12, .12), ang, "#565b60")
    # two glazed monitor strips along the hall
    if lod < 2:
        ang = math.degrees(math.atan2(u[1], u[0]))
        for v0, v1 in MON_V:
            ring = [W(8, v0), W(Lu - 8, v0), W(Lu - 8, v1), W(8, v1)]
            curb = [W(7.75, v0 - .25), W(Lu - 7.75, v0 - .25), W(Lu - 7.75, v1 + .25), W(7.75, v1 + .25)]
            m.prism("concrete", curb, hall_top, hall_top + .24, color=TRIM)     # sits solid on the roof
            zM = hall_top + .22
            m.prism("metal", ring, zM, zM + MON_H, color="#8f9791")             # weathered, not white
            for a, b2 in ((0, 1), (2, 3)):             # glass on both long sides
                w = Wall(ring[a], ring[b2], zM, zM + MON_H)
                m.panel("glass", w, 1.0, .75, w.L - 2.0, MON_H - 1.35, .05, GLASS)
                if lod == 0:
                    nd = int((w.L - 2.0) // 3.2)
                    for k in range(nd + 1):
                        m.panel("metal", w, 1.0 + k * (w.L - 2.0) / max(1, nd) - .05, .7, .1, MON_H - 1.25, .07, "#7d827c")
            cx = (W(8, v0)[0] + W(Lu - 8, v1)[0]) / 2
            cy = (W(8, v0)[1] + W(Lu - 8, v1)[1]) / 2
            m.box("concrete", (cx, cy, zM + MON_H + .12),
                  (Lu - 16 + .3, v1 - v0 + .3, .24), ang, "#9d998f", bottom=False)
    # ---- cement silos and brick chimney behind the hall (inside the plot)
    for dv in (-8.5, 0, 8.5):
        c = W(Lu - 13, Lv - 12 + dv)
        m.revolve("concrete", [(SILO_R, z0), (SILO_R, zg + SILO_TOP), (SILO_R * .55, zg + SILO_TOP + 1.6), (.04, zg + SILO_TOP + 2.3)],
                  (c[0], c[1], 0), sides=12 if lod == 0 else 8, color="#c9c5bb")
        if lod == 0:
            for zb in (zg + 3, zg + 7, zg + 11):
                m.revolve("concrete", [(SILO_R + .07, zb), (SILO_R + .07, zb + .28)], (c[0], c[1], 0), sides=12, color="#b6b2a8")
    cc = W(7.5, Lv - 6.5)
    m.revolve("brick", [(CHIM_R + .5, z0), (CHIM_R + .5, zg + 1.6), (CHIM_R * .72, zg + CHIM_TOP), (.04, zg + CHIM_TOP)],
              (cc[0], cc[1], 0), sides=10 if lod == 0 else 6, color="#9d5a44")
    if lod == 0:
        m.revolve("metal_dark", [(CHIM_R * .74, zg + CHIM_TOP - .9), (CHIM_R * .74, zg + CHIM_TOP)],
                  (cc[0], cc[1], 0), sides=10, color="#3a3d40")