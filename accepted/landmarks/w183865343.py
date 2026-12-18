"""Asics Arena, Sofia - single-storey sports hall (leisure=sports_centre, Q60193665).

No street photos exist, so the design follows the data (136.5 x 61 m irregular hexagon,
eaves 9.0 m, service roads all round) and the typical look of Sofia's 1970-80s sports
halls: long low concrete-panel volumes on a dark clinker plinth, a continuous dark
clerestory ribbon between pale pilasters, a thin metal cornice, and a gently hipped
grey-metal roof. The main entrance is on the south face (edge 1, 10.8 m from corner B):
a glazed vestibule with a flat canopy and a white "АСИС АРЕНА" name sign built from
stroke-letter geometry (no invented logos). A small restaurant front sits on the north
face where the register lists one (Sweet Bar & Grill), plus plain service doors.

Params: wall_color, roof_color, accent.
"""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall
from parts.roofs import pitched_roof

# ---- colours (muted, sun-faded) ----
WALL = "#bab4a6"      # dusty concrete-panel cladding
PIL = "#aca698"       # pilaster strips, a shade darker than the wall
PLINTH = "#6a3f31"    # dark clinker plinth
RIBBON = "#2c3438"    # dark clerestory glass
CORNI = "#565b5f"     # metal cornice / fascia
ROOF = "#8b9093"      # grey metal roof
CANOP = "#4c5155"
DOOR = "#33302c"
SVC = "#6e7377"       # service doors, grey metal
SHOP = "#3a4147"
WHITE = "#e8e6df"

# ---- plan anchors ----
RING = [(6291.04, 771.83), (6353.51, 736.18), (6425.16, 744.36),
        (6430.86, 763.42), (6365.76, 799.06), (6294.76, 790.45)]
ENT_U = 10.84         # entrance centre along the south edge (from B)
ENT_W = 10.0          # vestibule width
VSTD = 3.2            # vestibule depth out from the wall
# heights above zg
PLT, WR_T = 0.9, 8.3  # plinth top / wall top
CORN_T = 8.65
RIB0, RIB1 = 6.4, 8.0


# ---------------------------------------------------------------- stroke lettering
GLYPHS = {
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "С": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, 0), (.55, 0))],
    "И": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, 0), (.59, .93))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .46), (.59, .93)), ((0, .46), (.59, .46))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .45), (.50, .45)), ((0, 0), (.55, 0))],
    "Н": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .45), (.59, .45))],
}


def _bar(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def _sign(m, w, u, v, h, s, color, n):
    x = u
    for ch in s:
        if ch == " ":
            x += .38 * h
            continue
        for a, b in GLYPHS[ch]:
            _bar(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .13 * h, n, color)
        x += .72 * h
    return x - u


def _sign_w(s, h):
    return sum((.38 if ch == " " else .72) * h for ch in s[:-1]) + .59 * h


def _q2(m, mat, a, b, c, d, color):
    """double-sided quad"""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _walls(z0, z1):
    n = len(RING)
    return [Wall(RING[i], RING[(i + 1) % n], z0, z1) for i in range(n)]


def _vestibule(m, zg, H, with_sign=True):
    """glazed entrance vestibule with canopy and name fascia on the south edge"""
    wv = Wall(RING[1], RING[2], H(0.0), H(6.4))
    u0, u1 = ENT_U - ENT_W / 2, ENT_U + ENT_W / 2
    ang = math.radians(wv.angle)
    VG = "#41525c"    # vestibule glass, a shade lighter than the ribbon
    # glazed front + two sides
    wf = wv.sub(u0, u1, H(0.15), H(4.9), n=VSTD)
    m.panel("glass_curtain", wf, 0, 0, ENT_W, 4.75, 0.0, VG)
    for k in range(5):  # front posts
        u = u0 + ENT_W * k / 4.0
        m.box("metal", wv.at(u, 2.52, VSTD), (0.14, 0.14, 5.0), rot=ang, color=CORNI)
    for u in (u0, u1):  # side glass
        _q2(m, "glass_curtain", wv.at(u, 0.15, 0), wv.at(u, 4.9, 0), wv.at(u, 4.9, VSTD), wv.at(u, 0.15, VSTD), VG)
    # flat canopy
    m.box("metal", wv.at(ENT_U, 5.12, VSTD / 2 + 0.1), (ENT_W + 1.1, VSTD + 0.8, 0.26), rot=ang, color=CANOP)
    if not with_sign:
        return
    # name fascia + stroke-letter sign
    ff = wv.sub(u0 - 0.4, u1 + 0.4, H(5.25), H(6.45), n=VSTD + 0.5)
    m.panel("metal", ff, 0, 0, ENT_W + 0.8, 1.2, 0.0, CORNI)
    s = "АСИС АРЕНА"
    tw = _sign_w(s, 0.82)
    _sign(m, ff, ENT_U - tw / 2, 0.19, 0.82, s, WHITE, 0.03)


def build(b, m, lod, r, P):
    zg, z0 = b.zg, b.z0
    wall_c = P.get("wall_color") or WALL
    roof_c = P.get("roof_color") or ROOF
    H = lambda v: zg + v
    ring = list(b.ring)
    if lod == 2:
        return _lod2(b, m, wall_c, roof_c)
    # apron paving around the hall (within the 6 m landmark allowance)
    m.polygon("paving", list(Polygon(ring).buffer(3.2, join_style=2).exterior.coords)[:-1], H(0.03), (), "#b3ac9e")
    if lod == 1:
        return _lod1(b, m, zg, wall_c, roof_c, H, r)

    # ================= volumes =================
    m.prism("clinker", ring, z0, H(PLT), top=True, color=PLINTH)          # plinth, 6 cm out
    m.prism("plaster", list(Polygon(ring).buffer(0.06, join_style=2).exterior.coords)[:-1], z0, H(PLT), top=False, color=PLINTH)
    m.prism("concrete_panel", ring, H(PLT), H(WR_T), top=False, color=wall_c)
    m.prism("metal", list(Polygon(ring).buffer(0.12, join_style=2).exterior.coords)[:-1], H(WR_T), H(CORN_T), top=False, color=CORNI)
    # ================= clerestory ribbon + pilasters on every face =================
    for wi, w in enumerate(_walls(H(PLT), H(WR_T))):
        L = w.L
        if L < 1.2:
            continue
        n = max(1, round(L / 4.8))
        s = L / n
        for k in range(n):
            a, bb = k * s, (k + 1) * s
            if wi == 1 and bb > ENT_U - ENT_W / 2 - 0.6 and a < ENT_U + ENT_W / 2 + 0.6:
                continue                                  # no ribbon behind the vestibule
            m.panel("glass_curtain", w, a + 0.28, RIB0 - PLT, bb - a - 0.56, RIB1 - RIB0, 0.03, RIBBON)
            m.panel("metal", w, a + 0.28, RIB0 - PLT - 0.07, bb - a - 0.56, 0.07, 0.05, CORNI)
            m.panel("metal", w, a + 0.28, RIB1 - PLT, bb - a - 0.56, 0.07, 0.05, CORNI)
        for k in range(1, n):                            # pilaster strips
            m.box("plaster", w.at(k * s, (WR_T - PLT) / 2, 0.07), (0.34, 0.2, WR_T - PLT), rot=math.radians(w.angle), color=PIL)
        for zs in (2.9, 4.8):                            # panel joint shadow lines
            m.panel("metal", w, 0, zs - PLT - 0.03, L, 0.06, 0.015, "#a9a396")
    # ================= entrance (south face) =================
    wd = Wall(RING[1], RING[2], H(0.0), H(3.0))
    m.panel("door", wd, ENT_U - 2.4, 0.02, 4.8, 2.5, 0.08, DOOR)          # inner double doors
    m.panel("glass", wd, ENT_U - 2.2, 1.1, 4.4, 1.2, 0.1, SHOP)
    _vestibule(m, zg, H)
    # ================= service doors + north shopfront =================
    w0 = Wall(ring[0], ring[1], H(0.0), H(3.6))
    m.panel("metal", w0, 30.0, 0.05, 3.4, 3.4, 0.04, SVC)
    m.panel("metal", w0, 30.0, 3.4, 3.4, 0.12, 0.06, CORNI)
    w3 = Wall(ring[3], ring[4], H(0.0), H(3.6))
    m.panel("metal", w3, 34.0, 0.05, 3.4, 3.4, 0.04, SVC)
    m.panel("metal", w3, 34.0, 3.4, 3.4, 0.12, 0.06, CORNI)
    w5 = Wall(ring[5], ring[0], H(0.0), H(3.2))
    m.panel("metal", w5, 8.0, 0.05, 2.4, 3.0, 0.04, SVC)
    w4 = Wall(ring[4], ring[5], H(0.0), H(4.0))
    m.panel("glass_shop", w4, 44.0, 0.1, 8.0, 3.0, 0.04, SHOP)            # restaurant front
    m.panel("metal", w4, 43.6, 3.2, 8.8, 0.7, 0.06, "#8a4a3a")
    m.panel("door", w4, 29.5, 0.05, 1.6, 2.3, 0.05, DOOR)                 # north emergency door
    for u in (18.0, 55.0):                            # two AC units on the plinth
        m.box("metal", w4.at(u, 0.62, 0.5), (1.4, 0.9, 1.1), rot=math.radians(w4.angle), color=SVC)
    # ================= roof =================
    pitched_roof(m, b, H(CORN_T - 0.05), lod, r, kind="hipped", pitch=8, overhang=0.4, color=roof_c, dormers=0, chimneys=0)
    return m


# ===================================================================== lod 1
def _lod1(b, m, zg, wall_c, roof_c, H, r):
    ring = list(b.ring)
    m.polygon("paving", list(Polygon(ring).buffer(3.2, join_style=2).exterior.coords)[:-1], H(0.03), (), "#b3ac9e")
    m.prism("clinker", ring, b.z0, H(PLT), top=True, color=PLINTH)
    m.prism("concrete_panel", ring, H(PLT), H(WR_T), top=False, color=wall_c)
    m.prism("metal", list(Polygon(ring).buffer(0.12, join_style=2).exterior.coords)[:-1], H(WR_T), H(CORN_T), top=False, color=CORNI)
    for wi, w in enumerate(_walls(H(PLT), H(WR_T))):
        if w.L < 1.2:
            continue
        if wi == 1:  # split the ribbon around the vestibule
            u0, u1 = ENT_U - ENT_W / 2 - 0.6, ENT_U + ENT_W / 2 + 0.6
            m.panel("glass_curtain", w, 0.3, RIB0 - PLT, u0 - 0.3, RIB1 - RIB0, 0.03, RIBBON)
            m.panel("glass_curtain", w, u1, RIB0 - PLT, w.L - u1 - 0.3, RIB1 - RIB0, 0.03, RIBBON)
        else:
            m.panel("glass_curtain", w, 0.3, RIB0 - PLT, w.L - 0.6, RIB1 - RIB0, 0.03, RIBBON)
    _vestibule(m, zg, H)
    pitched_roof(m, b, H(CORN_T - 0.05), 1, r, kind="hipped", pitch=8, overhang=0.4, color=roof_c, dormers=0, chimneys=0)
    return m


# ===================================================================== lod 2
def _lod2(b, m, wall_c, roof_c):
    ring = list(b.ring)
    m.polygon("flat", list(Polygon(ring).buffer(3.2, join_style=2).exterior.coords)[:-1], b.zg + 0.03, (), "#b3ac9e")
    m.prism("flat", ring, b.z0, b.zg + CORN_T, top=False, color=wall_c)
    m.polygon("flat", ring, b.zg + 8.7, (), roof_c)
    return m