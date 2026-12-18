"""Търговско представителство на Русия (Russian Trade Representation), Krasno Selo,
corner of Жетварка / бул. Фредерик Жолио-Кюри.

A free-standing 3-storey institutional block (1611 m2 jagged outline, 11.4 m to
the eaves, 3 x 3.8 m storeys) on sloping ground that falls ~2.3 m from the
Жолио-Кюри side to the Жетварка back. Sun-faded pale plaster over a darker
stuccoed basement band, a regular grid of white PVC windows, and the landmark
part: the grand entrance on the long Жолио-Кюри face - a slate-blue portal with
pilasters and lintel, recessed dark-glass double doors under a thin concrete
canopy, the two-line name board above it and two flagpoles (BG, RU) flanking
the steps. The Жетварка side gets a smaller side door reached by a 7-step
exterior stair where the terrain drops 1.1 m. String courses mark the floor
lines, a few AC units and two subtle repaint patches keep it human.

Params: wall_color, accent (portal), board_color, roof_color, name, name2."""
import math
from ks import Wall, Opening, ground, rng
from arch.utility import _ccw, _tint
from parts.windows import window
from parts.clutter import ac_unit, downpipe, patch
from parts.roofs import flat_roof

# ------------------------------------------------------------------ palette
WALL = "#cdc8ba"          # sun-faded pale plaster
BASE = "#a8a294"          # basement band, dustier stucco
TRIM = "#dad5c8"          # string courses, a shade lighter
SLATE = "#4d5866"         # entrance portal
BOARD = "#2e4658"         # name board, dark blue
LETTER = "#e9e7df"        # sign letters
GLASS = "#6c7f90"         # sky glass, same at every lod
DOORG = "#2c3a43"         # door glass, dark
DOORF = "#3a4148"         # door frame
ROOF = "#6b6862"          # roof membrane
CONC = "#aaa69b"          # steps, canopy, landing
CAP = "#b2ac9e"           # plinth cap course

BG = ("#e9e6dc", "#1f7a4d", "#b03a30")     # Bulgarian tricolour, top to bottom
RU = ("#e9e6dc", "#2a4d8f", "#b03a30")     # Russian tricolour

# ------------------------------------------------------------------ dimensions
MAIN_E, SIDE_E = 11, 10   # Жолио-Кюри face (grand entrance), Жетварка (side door)
PORT_W, PORT_H = 5.9, 3.55        # portal overall width, pilaster height
PIL_W = 0.6                       # pilaster width
DOOR_W, DOOR_H = 3.6, 2.85        # main door opening
CAN_W, CAN_V, CAN_D = 4.6, 2.88, 1.15   # canopy width, level, projection
SIGN_W, SIGN_V0, SIGN_V1 = 7.0, 1.0, 2.35   # name board on the upper wall (band coords)
SIGN_H = 0.32                     # letter cap height
SKIP_MAIN, SKIP_SIDE = 3.95, 1.6  # window-free half-width around the doors
SIDE_DOOR_W, SIDE_DOOR_H = 1.8, 2.45
GF_SILL, GF_H, GF_W = 0.95, 1.95, 1.6
UP_SILL, UP_H, UP_W = 0.95, 1.6, 1.55

# ------------------------------------------------------------------ stroke lettering (Cyrillic)
# Segments in units of the cap height: x 0..1 scaled by .62, y 0..1.
GLYPHS = {
    "А": [(0, 0, .5, 1), (.5, 1, 1, 0), (.24, .36, .76, .36)],
    "Б": [(0, 0, 0, 1), (0, 1, .82, 1), (0, .55, .78, .55), (.78, .55, .78, 0), (.78, 0, 0, 0)],
    "В": [(0, 0, 0, 1), (0, 1, .8, 1), (0, .5, .8, .5), (0, 0, .8, 0), (.8, 1, .8, .5), (.8, .5, .8, 0)],
    "Г": [(0, 0, 0, 1), (0, 1, .82, 1)],
    "Д": [(0, .12, 0, .85), (0, .85, 1, .85), (1, .85, 1, .12), (0, .12, 1, .12), (0, .12, -.12, 0), (1, .12, 1.12, 0)],
    "Е": [(0, 0, 0, 1), (0, 1, .8, 1), (0, .5, .62, .5), (0, 0, .8, 0)],
    "Ж": [(.5, 0, .5, 1), (0, .92, .5, .5), (.5, .5, 1, .92), (0, .08, .5, .5), (.5, .5, 1, .08)],
    "З": [(0, 1, .72, 1), (.72, 1, .72, .5), (.15, .5, .72, .5), (.72, .5, .72, 0), (0, 0, .72, 0)],
    "И": [(0, 0, 0, 1), (0, 0, 1, 1), (1, 1, 1, 0)],
    "К": [(0, 0, 0, 1), (0, .5, .82, 1), (0, .5, .82, 0)],
    "Л": [(0, 0, .32, 1), (.32, 1, 1, 1), (1, 1, 1, 0)],
    "М": [(0, 0, 0, 1), (0, 1, .5, .3), (.5, .3, 1, 1), (1, 1, 1, 0)],
    "Н": [(0, 0, 0, 1), (1, 0, 1, 1), (0, .5, 1, .5)],
    "О": [(0, 0, 0, 1), (0, 1, 1, 1), (1, 1, 1, 0), (1, 0, 0, 0)],
    "П": [(0, 0, 0, 1), (0, 1, 1, 1), (1, 1, 1, 0)],
    "Р": [(0, 0, 0, 1), (0, 1, .88, 1), (.88, 1, .88, .52), (0, .52, .88, .52)],
    "С": [(1, 1, 0, 1), (0, 1, 0, 0), (0, 0, 1, 0)],
    "Т": [(0, 1, 1, 1), (.5, 1, .5, 0)],
    "У": [(0, 1, .52, .32), (1, 1, .2, -.1)],
    "Ц": [(0, 0, 0, 1), (0, 0, 1, 0), (1, 0, 1, 1), (1, 0, 1.14, -.14)],
    "Ъ": [(0, 1, .4, 1), (.2, 1, .2, 0), (.2, .5, .78, .5), (.78, .5, .78, 0), (.78, 0, .2, 0)],
    "Я": [(1, 0, 1, 1), (1, 1, .15, 1), (.15, 1, .15, .55), (.15, .55, 1, .55), (.5, .55, 1, 0)],
}


def _adv(c):
    return .42 if c == " " else .78


def _text_width(s, h):
    return sum(h * _adv(c) for c in s) - h * .16


def _seg3d(m, w, x0, y0, x1, y1, t, n0, n1, color):
    """One letter stroke as a 6-faced bar, faces auto-oriented outwards."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    px, py = -dy / L * t / 2, dx / L * t / 2
    A, B, C, D = (x0 + px, y0 + py), (x1 + px, y1 + py), (x1 - px, y1 - py), (x0 - px, y0 - py)
    P = [w.at(a[0], a[1], n0) for a in (A, B, C, D)] + [w.at(a[0], a[1], n1) for a in (A, B, C, D)]
    c = [sum(p[k] for p in P) / 8 for k in range(3)]
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        q = [P[i] for i in f]
        n = ((q[1][1] - q[0][1]) * (q[2][2] - q[0][2]) - (q[1][2] - q[0][2]) * (q[2][1] - q[0][1]),
             (q[1][2] - q[0][2]) * (q[2][0] - q[0][0]) - (q[1][0] - q[0][0]) * (q[2][2] - q[0][2]),
             (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[0][0]))
        d = [sum(p[k] for p in q) / 4 - c[k] for k in range(3)]
        if sum(n[k] * d[k] for k in range(3)) < 0:
            q = q[::-1]
        m.quad("plastic", q[0], q[1], q[2], q[3], color)


def _text3d(m, w, u0, v0, s, h, color, n0, n1):
    """Solid stroke lettering along the wall (lod 0)."""
    u, t = u0, .16 * h
    for ch in s:
        g = GLYPHS.get(ch)
        if g:
            for a, b, c, d in g:
                _seg3d(m, w, u + a * h * .62, v0 + b * h, u + c * h * .62, v0 + d * h, t, n0, n1, color)
        u += h * _adv(ch)


def _text_flat(m, w, u0, v0, s, h, color, n):
    """Flat stroke lettering (lod 1): one quad per stroke."""
    u, t = u0, .16 * h
    for ch in s:
        g = GLYPHS.get(ch)
        if g:
            for a, b, c, d in g:
                x0, y0 = u + a * h * .62, v0 + b * h
                x1, y1 = u + c * h * .62, v0 + d * h
                dd = math.hypot(x1 - x0, y1 - y0)
                if dd < 1e-6:
                    continue
                pu, pv = -(y1 - y0) / dd * t / 2, (x1 - x0) / dd * t / 2
                m.quad("plastic", w.at(x0 - pu, y0 - pv, n), w.at(x1 - pu, y1 - pv, n),
                       w.at(x1 + pu, y1 + pv, n), w.at(x0 + pu, y0 + pv, n), color)
        u += h * _adv(ch)


# ------------------------------------------------------------------ shared pieces
def _steps(m, w, uc, sw, land=.9, tread=.32):
    """Landing + steps from the wall's floor level (w.z0) down to the terrain."""
    zg = w.z0
    cx, cy = w.at(uc, 0, 0)[:2]
    g = float(ground(cx + w.n[0] * (land * .6), cy + w.n[1] * (land * .6)))
    drop = zg - g
    if drop <= .04:
        return
    n = max(1, round(drop / .165))
    riser = drop / n
    nx, ny = float(w.n[0]), float(w.n[1])
    rot, zb = w.angle, g - .45
    m.box("concrete", (cx + nx * land / 2, cy + ny * land / 2, (zg + zb) / 2), (sw, land, zg - zb), rot, CONC)
    for k in range(1, n + 1):
        top = zg - k * riser
        d0 = land + (k - 1) * tread
        m.box("concrete", (cx + nx * (d0 + tread / 2), cy + ny * (d0 + tread / 2), (top + zb) / 2),
              (sw, tread, top - zb), rot, _tint(CONC, .97))


def _flagpole(m, x, y, g, h, stripes, dx, dy):
    """Pole on a concrete base with the tricolour hanging from the top."""
    m.box("concrete", (x, y, g + .12), (.36, .36, .6), 0, _tint(CONC, .96))
    m.tube("metal", [(x, y, g + .05), (x, y, g + h)], .05, 8, "#b9bcc0")
    m.box("metal", (x, y, g + h + .05), (.1, .1, .1), 0, "#c9ccd0")
    L, sh, dr = 1.7, .34, .1
    zt = g + h - .12
    for k, col in enumerate(stripes):
        za, zb = zt - k * sh, zt - (k + 1) * sh
        p1 = (x + dx * .05, y + dy * .05, za)
        p2 = (x + dx * L, y + dy * L, za - dr)
        p3 = (x + dx * L, y + dy * L, zb - dr)
        p4 = (x + dx * .05, y + dy * .05, zb)
        m.quad("fabric", p1, p2, p3, p4, col)


def _door(m, w, uc, wd, h, lod):
    """Recessed dark-glass double door inside an opening already cut."""
    u0, u1 = uc - wd / 2, uc + wd / 2
    m.panel("glass", w, u0 + .08, .04, wd - .16, h - .12, -.14, DOORG)
    m.block("metal_dark", w, uc - .04, 0, .08, h - .06, -.12, -.02, DOORF)      # mullion
    m.block("metal_dark", w, u0, h - .1, wd, .1, -.12, -.02, DOORF)             # head rail
    for a in (u0, u1 - .08):                                                     # stiles
        m.block("metal_dark", w, a, 0, .08, h - .06, -.12, -.02, DOORF)
    if lod == 0:                                                                 # handles
        for s2 in (-1, 1):
            m.block("metal", w, uc + s2 * .16 - .02, .95, .04, .5, -.02, .04, "#8f9294")


def _sign(m, w, uc, lod, BOARDC, NAME, NAME2, LETTER):
    """The two-line name board on the upper wall above the portal."""
    m.block("metal", w, uc - SIGN_W / 2, SIGN_V0, SIGN_W, SIGN_V1 - SIGN_V0, 0, .06, BOARDC)
    m.block("metal", w, uc - SIGN_W / 2, SIGN_V0, SIGN_W, .05, .06, .09, _tint(BOARDC, 1.5))
    m.block("metal", w, uc - SIGN_W / 2, SIGN_V1 - .05, SIGN_W, .05, .06, .09, _tint(BOARDC, 1.5))
    # two lines, optically centred on the board
    gap = .16
    tot = 2 * SIGN_H + gap
    b2 = SIGN_V0 + (SIGN_V1 - SIGN_V0 - tot) / 2          # lower line baseline
    b1 = b2 + SIGN_H + gap
    if lod:
        _text_flat(m, w, uc - _text_width(NAME, SIGN_H) / 2, b1, NAME, SIGN_H, LETTER, .075)
        _text_flat(m, w, uc - _text_width(NAME2, SIGN_H) / 2, b2, NAME2, SIGN_H, LETTER, .075)
    else:
        _text3d(m, w, uc - _text_width(NAME, SIGN_H) / 2, b1, NAME, SIGN_H, LETTER, .07, .115)
        _text3d(m, w, uc - _text_width(NAME2, SIGN_H) / 2, b2, NAME2, SIGN_H, LETTER, .07, .115)


def _portal(m, w, uc, lod, ACC, wu, BOARDC, NAME, NAME2, LETTER):
    """Slate portal + canopy + steps + flags + name board (main entrance)."""
    m.block("plaster", w, uc - PORT_W / 2, 0, PIL_W, PORT_H, 0, .4, ACC)
    m.block("plaster", w, uc + PORT_W / 2 - PIL_W, 0, PIL_W, PORT_H, 0, .4, ACC)
    m.block("plaster", w, uc - PORT_W / 2, PORT_H - .5, PORT_W, .5, 0, .4, ACC)
    m.block("plaster", w, uc - PORT_W / 2 - .15, PORT_H, PORT_W + .3, .12, 0, .46, _tint(ACC, 1.25))
    if lod:
        m.panel("glass", w, uc - DOOR_W / 2 + .1, .05, DOOR_W - .2, DOOR_H - .15, .03, DOORG)
        m.block("metal_dark", w, uc - .04, 0, .08, DOOR_H - .1, .03, .08, DOORF)
    else:
        _door(m, w, uc, DOOR_W - .2, DOOR_H - .1, 0)
    m.block("concrete", w, uc - CAN_W / 2, CAN_V, CAN_W, .13, 0, CAN_D, CONC)
    m.block("concrete", w, uc - CAN_W / 2, CAN_V + .13, CAN_W, .05, CAN_D - .1, CAN_D, _tint(CONC, 1.12))
    _steps(m, w, uc, 4.6)
    _sign(m, wu, uc, lod, BOARDC, NAME, NAME2, LETTER)
    for du, stripes in ((-3.9, BG), (3.9, RU)):
        p = w.at(uc + du, 0, 1.0)
        g = float(ground(p[0], p[1]))
        _flagpole(m, p[0], p[1], g, 6.4, stripes, -w.d[0] if du < 0 else w.d[0],
                  -w.d[1] if du < 0 else w.d[1])


def _side_door(m, w, uc, lod):
    """Smaller side door on the Жетварка face with its exterior stair."""
    m.block("metal_dark", w, uc - SIDE_DOOR_W / 2 - .1, 0, .1, SIDE_DOOR_H + .1, 0, .1, DOORF)
    m.block("metal_dark", w, uc + SIDE_DOOR_W / 2, 0, .1, SIDE_DOOR_H + .1, 0, .1, DOORF)
    m.block("metal_dark", w, uc - SIDE_DOOR_W / 2 - .1, SIDE_DOOR_H, SIDE_DOOR_W + .2, .1, 0, .1, DOORF)
    if lod:
        m.panel("glass", w, uc - SIDE_DOOR_W / 2 + .08, .05, SIDE_DOOR_W - .16, SIDE_DOOR_H - .15, .03, DOORG)
    else:
        _door(m, w, uc, SIDE_DOOR_W - .16, SIDE_DOOR_H - .1, 0)
    m.block("concrete", w, uc - 1.3, 2.5, 2.6, .12, 0, .85, CONC)
    _steps(m, w, uc, 2.6, land=.8)


# ------------------------------------------------------------------ window rows
def _row(r, w, sill, h, wd, skips, base):
    """One window row: bay centres, opening list, drawn list. skips: [(u0, u1)]."""
    ops, out = [], []
    L = w.L
    if L < 1.2:
        return ops, out
    n = max(1, round(L / 3.2))
    s = L / n
    ww = min(wd, s - .7)
    if ww < .6:
        return ops, out
    for k in range(n):
        uc = (k + .5) * s
        u0 = uc - ww / 2
        if u0 < .35 or u0 + ww > L - .35:
            continue
        if any(a - .2 < uc < b + .2 for a, b in skips):
            continue
        ops.append(Opening(u0, base + sill, ww, h, .16))
        out.append((u0, base + sill, ww, h))
    return ops, out


def _fill(m, r, w, style, drawn):
    """Fill drawn openings with varied white windows (lod 0)."""
    fstyle = {}
    for u, v, wd, h in drawn:
        key = round(v, 2)
        if key not in fstyle:
            p = rng(r, "st", key).random()
            fstyle[key] = "old" if p < .06 else ("brown" if p < .12 else style)
    for u, v, wd, h in drawn:
        rr = rng(r, "win", round(u, 2), round(v, 2))
        window(m, w, u, v, wd, h, 0, fstyle[round(v, 2)], rr, sill=rr.random() < .8,
               blind=rr.random() < .2 and rr.uniform(.15, .5))


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw([tuple(p) for p in b.ring])
    z0, zg, z1 = b.z0, b.zg, b.z1
    F = b.storey or 3.8
    Hg = zg - z0
    WALLC = P.get("wall_color") or WALL
    ACC = P.get("accent") or SLATE
    BOARDC = P.get("board_color") or BOARD
    ROOFC = P.get("roof_color") or ROOF
    NAME = P.get("name") or "ТЪРГОВСКО ПРЕДСТАВИТЕЛСТВО"
    NAME2 = P.get("name2") or "НА РУСИЯ"
    n = len(ring)

    if lod == 2:
        m.prism("flat", ring, z0, z1, [], top_mat="flat", color=WALLC, top_color=ROOFC)
        return

    wm = Wall(ring[MAIN_E], ring[(MAIN_E + 1) % n], zg, zg + F)
    ws = Wall(ring[SIDE_E], ring[(SIDE_E + 1) % n], zg, zg + F)
    wum = Wall(ring[MAIN_E], ring[(MAIN_E + 1) % n], zg + F, z1)
    uc_m, uc_s = wm.L / 2, ws.L / 2

    if lod == 1:
        m.prism("plaster", ring, z0, z1, [], top=False, color=WALLC)
        for i in range(n):
            w = Wall(ring[i], ring[(i + 1) % n], z0, z1)
            if w.L < 1.2:
                continue
            rows = [(Hg + GF_SILL, GF_H,
                     [(uc_m - SKIP_MAIN, uc_m + SKIP_MAIN)] if i == MAIN_E else
                     ([(uc_s - SKIP_SIDE, uc_s + SKIP_SIDE)] if i == SIDE_E else [])),
                    (Hg + F + UP_SILL, UP_H, [(uc_m - SKIP_MAIN, uc_m + SKIP_MAIN)] if i == MAIN_E else []),
                    (Hg + 2 * F + UP_SILL, UP_H, [])]
            for v0, h, skips in rows:
                segs, a = [], 0.0
                for s0, s1 in sorted(skips):
                    if s0 > a:
                        segs.append((a, min(s0, w.L)))
                    a = max(a, s1)
                if a < w.L:
                    segs.append((a, w.L))
                for a0, a1 in segs:
                    if a1 - a0 > .5:
                        m.panel("glass", w, a0, v0, a1 - a0, h, .03, GLASS)
        _portal(m, wm, uc_m, 1, ACC, wum, BOARDC, NAME, NAME2, LETTER)
        _side_door(m, ws, uc_s, 1)
        flat_roof(m, b, z1, 1, r, parapet=.55, color=ROOFC)
        return

    # ------------------------------------------------------------------ lod 0: three bands
    wb = [Wall(ring[i], ring[(i + 1) % n], z0, zg) for i in range(n)]
    wg = [Wall(ring[i], ring[(i +1) % n], zg, zg + F) for i in range(n)]
    wu = [Wall(ring[i], ring[(i + 1) % n], zg + F, z1) for i in range(n)]

    for i in range(n):
        # ---- basement band: dark stucco, windows only where the terrain is low
        w = wb[i]
        ops, drawn = [], []
        if w.L >= 1.2:
            nn = max(1, round(w.L / 3.2))
            s = w.L / nn
            for k in range(nn):
                ucc = (k + .5) * s
                p = w.at(ucc, 0, .3)[:2]
                g = float(ground(*p))
                if g > zg - .9:
                    continue
                vb = max(.25, (g - z0) + .45)
                vt = min(Hg - .5, vb + 1.35)
                u0 = ucc - .55
                if vt - vb < .8 or u0 < .3 or u0 + 1.1 > w.L - .3:
                    continue
                ops.append(Opening(u0, vb, 1.1, vt - vb, .14))
                drawn.append((u0, vb, 1.1, vt - vb))
        m.wall("plaster", w, ops, color=BASE)
        for u, v, wd, h in drawn:
            window(m, w, u, v, wd, h, 0, "white", rng(r, "bw", i, round(u, 1)), sill=False)
        if w.L >= 1.2:
            m.block("concrete", w, 0, Hg - .28, w.L, .28, 0, .07, CAP)     # plinth cap

        # ---- ground floor
        w = wg[i]
        skips = []
        if i == MAIN_E:
            skips.append((uc_m - SKIP_MAIN, uc_m + SKIP_MAIN))
        if i == SIDE_E:
            skips.append((uc_s - SKIP_SIDE, uc_s + SKIP_SIDE))
        ops, drawn = _row(r, w, GF_SILL, GF_H, GF_W, skips, 0.0)
        if i == MAIN_E:
            ops.append(Opening(uc_m - DOOR_W / 2, 0, DOOR_W, DOOR_H, .22))
        if i == SIDE_E:
            ops.append(Opening(uc_s - SIDE_DOOR_W / 2, 0, SIDE_DOOR_W, SIDE_DOOR_H, .2))
        m.wall("plaster", w, ops, color=WALLC)
        _fill(m, r, w, "white", drawn)

        # ---- upper band: two rows + string courses at the floor lines
        w = wu[i]
        skips = [(uc_m - SKIP_MAIN, uc_m + SKIP_MAIN)] if i == MAIN_E else []
        ops1, dr1 = _row(r, w, UP_SILL, UP_H, UP_W, skips, 0.0)
        ops2, dr2 = _row(r, w, UP_SILL, UP_H, UP_W, [], F)
        m.wall("plaster", w, ops1 + ops2, color=WALLC)
        _fill(m, r, w, "white", dr1 + dr2)
        if w.L >= 1.2:
            m.block("plaster", w, 0, -.11, w.L, .22, 0, .05, TRIM)
            m.block("plaster", w, 0, F - .11, w.L, .22, 0, .05, TRIM)

    # ------------------------------------------------------------------ entrances
    _portal(m, wm, uc_m, 0, ACC, wum, BOARDC, NAME, NAME2, LETTER)
    _side_door(m, ws, uc_s, 0)

    # ---- downpipes: main face both ends, back face both ends, one west corner
    for i, us in ((MAIN_E, (.35, wm.L - .35)), (7, (.35, wb[7].L - .35)), (0, (.35,))):
        for u in us:
            downpipe(m, wg[i], u, .1, F - .05)
            downpipe(m, wu[i], u, .05, z1 - zg - F - .1)

    # ---- a few AC units under the top-row windows on the quiet sides
    for i in (0, 4, 6):
        w = wu[i]
        if w.L < 4:
            continue
        for k in range(2 if w.L > 15 else 1):
            rr = rng(r, "ac", i, k)
            ac_unit(m, w, 1.2 + rr.random() * (w.L - 2.6), F + .33, rng(r, "acd", i, k))

    # ---- two subtle repaint patches below the windows, east and back faces
    for i, (a, bnd) in ((0, (.28, .42)), (7, (.55, .72))):
        patch(m, wg[i], wg[i].L * a, wg[i].L * bnd, .18, .82,
              _tint(WALLC, 1.06 if i == 0 else .95), t=.05)

    flat_roof(m, b, z1, 0, r, parapet=.55, color=ROOFC)