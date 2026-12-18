"""Държавна консолидационна компания (State Consolidation Company), Krasno Selo,
Тинтява street, next to the service yard.

A free-standing 4-storey office block (574 m2 near-rectangular outline, 14.9 m to
the eaves, 4 x 3.725 m storeys) on gently sloping ground that falls ~0.5 m from
the Тинтява side. Dusty grey-green plaster over a darker plinth band, a regular
grid of dark aluminium windows with sills and occasional blinds, and the landmark
part: the entrance on the long Тинтява face - a recessed dark-glass double door
under a thin dark canopy carried on two posts, the one-line name board above it,
a three-step stair where the terrain drops, and a Bulgarian flagpole to the side.
String courses mark the floor lines; a few AC units sit under the upper windows.
The east face is a party wall and stays blank.

Params: wall_color, board_color, roof_color, name."""
import math
from ks import Wall, Opening, ground, rng
from arch.utility import _ccw, _tint
from parts.windows import window
from parts.clutter import ac_unit, downpipe
from parts.roofs import flat_roof

# ------------------------------------------------------------------ palette
WALL = "#b7b3a5"          # dusty grey-green plaster, cooler than the trade rep
BASE = "#9b9789"          # plinth band, dustier
TRIM = "#c6c2b4"          # string courses, a shade lighter
BOARD = "#33383d"         # canopy + name board, dark grey steel
LETTER = "#e9e7df"        # sign letters
GLASS = "#6c7f90"         # sky glass, same at every lod
DOORG = "#2c3a43"         # door glass, dark
DOORF = "#3a4148"         # door frame
ROOF = "#716e66"          # roof membrane
CONC = "#a5a49c"          # steps, landing
CAP = "#b0aca0"           # plinth cap course

BG = ("#e9e6dc", "#1f7a4d", "#b03a30")     # Bulgarian tricolour, top to bottom

# ------------------------------------------------------------------ dimensions
MAIN_E = 2                # Тинтява face with the entrance
PARTY_E = 3               # east party wall: no windows, pipes or AC
DOOR_W, DOOR_H = 2.6, 2.62        # door opening, depth .22
CAN_W, CAN_V0, CAN_V1, CAN_D = 4.4, 2.6, 2.74, 1.5   # canopy width, levels, projection
POST_U, POST_N = 1.9, (1.31, 1.39)                  # canopy posts, u offset, n band
STEP_W = 3.4              # stair width (narrower than the post span on purpose)
SIGN_W, SIGN_V0, SIGN_V1 = 8.8, 2.82, 3.54   # name board on the GF wall
SIGN_H = 0.32                     # letter cap height
SKIP = 4.6                 # window-free half-width around the entrance
GF_SILL, GF_H, GF_W = 0.8, 1.95, 1.6
UP_SILL, UP_H, UP_W = 0.95, 1.6, 1.55
POLE_DU, POLE_N, POLE_H = -3.6, 1.4, 6.2    # flagpole position on the facade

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
    """Fill drawn openings with varied dark aluminium windows (lod 0)."""
    fstyle = {}
    for u, v, wd, h in drawn:
        key = round(v, 2)
        if key not in fstyle:
            p = rng(r, "st", key).random()
            fstyle[key] = "old" if p < .07 else ("brown" if p < .16 else style)
    for u, v, wd, h in drawn:
        rr = rng(r, "win", round(u, 2), round(v, 2))
        window(m, w, u, v, wd, h, 0, fstyle[round(v, 2)], rr, sill=rr.random() < .8,
               blind=rr.random() < .2 and rr.uniform(.15, .5))


# ------------------------------------------------------------------ entrance
def _sign(m, w, uc, lod, BOARDC, NAME, LETTER):
    """The one-line name board on the ground-floor wall above the canopy."""
    m.block("metal", w, uc - SIGN_W / 2, SIGN_V0, SIGN_W, SIGN_V1 - SIGN_V0, 0, .05, BOARDC)
    u0 = uc - _text_width(NAME, SIGN_H) / 2
    b = SIGN_V0 + (SIGN_V1 - SIGN_V0 - SIGN_H) / 2
    if lod:
        _text_flat(m, w, u0, b, NAME, SIGN_H, LETTER, .06)
    else:
        _text3d(m, w, u0, b, NAME, SIGN_H, LETTER, .06, .10)


def _entrance(m, w, uc, lod, BOARDC, NAME, LETTER):
    """Door + canopy on posts + steps + name board + flagpole (Тинтява face)."""
    if lod:
        m.panel("glass", w, uc - DOOR_W / 2 + .1, .05, DOOR_W - .2, DOOR_H - .15, .03, DOORG)
        m.block("metal_dark", w, uc - .04, 0, .08, DOOR_H - .1, .03, .08, DOORF)
    else:
        for a in (uc - DOOR_W / 2 - .12, uc + DOOR_W / 2):                      # steel jambs
            m.block("metal", w, a, 0, .12, DOOR_H - .02, 0, .06, DOORF)
        _door(m, w, uc, DOOR_W, DOOR_H, 0)
    m.block("metal", w, uc - CAN_W / 2, CAN_V0, CAN_W, CAN_V1 - CAN_V0, 0, CAN_D, BOARDC)
    for s2 in (-1, 1):                                                          # canopy posts
        p = w.at(uc + s2 * POST_U, 0, sum(POST_N) / 2)
        g = float(ground(p[0], p[1]))
        v0 = g - w.z0 - .15
        m.block("metal", w, uc + s2 * POST_U - .04, v0, .08, CAN_V0 - v0, POST_N[0], POST_N[1], BOARDC)
    _steps(m, w, uc, STEP_W)
    _sign(m, w, uc, lod, BOARDC, NAME, LETTER)
    p = w.at(uc + POLE_DU, 0, POLE_N)
    g = float(ground(p[0], p[1]))
    _flagpole(m, p[0], p[1], g, POLE_H, BG, float(w.n[0]), float(w.n[1]))


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw([tuple(p) for p in b.ring])
    z0, zg, z1 = b.z0, b.zg, b.z1
    F = b.storey or 3.725
    Hg = zg - z0
    WALLC = P.get("wall_color") or WALL
    BOARDC = P.get("board_color") or BOARD
    ROOFC = P.get("roof_color") or ROOF
    NAME = P.get("name") or "ДЪРЖАВНА КОНСОЛИДАЦИОННА КОМПАНИЯ"
    n = len(ring)

    if lod == 2:
        m.prism("flat", ring, z0, z1, [], top_mat="flat", color=WALLC, top_color=ROOFC)
        return

    wm = Wall(ring[MAIN_E], ring[(MAIN_E + 1) % n], zg, zg + F)
    uc = wm.L / 2

    if lod == 1:
        m.prism("plaster", ring, z0, z1, [], top=False, color=WALLC)
        for i in range(n):
            if i == PARTY_E:                                       # party wall stays blank
                continue
            w = Wall(ring[i], ring[(i + 1) % n], z0, z1)
            if w.L < 1.2:
                continue
            rows = [(Hg + GF_SILL, GF_H,
                     [(uc - SKIP, uc + SKIP)] if i == MAIN_E else []),
                    (Hg + F + UP_SILL, UP_H, []),
                    (Hg + 2 * F + UP_SILL, UP_H, []),
                    (Hg + 3 * F + UP_SILL, UP_H, [])]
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
        _entrance(m, wm, uc, 1, BOARDC, NAME, LETTER)
        flat_roof(m, b, z1, 1, r, parapet=.5, color=ROOFC)
        return

    # ------------------------------------------------------------------ lod 0: three bands
    wb = [Wall(ring[i], ring[(i + 1) % n], z0, zg) for i in range(n)]
    wg = [Wall(ring[i], ring[(i + 1) % n], zg, zg + F) for i in range(n)]
    wu = [Wall(ring[i], ring[(i + 1) % n], zg + F, z1) for i in range(n)]

    for i in range(n):
        party = (i == PARTY_E)                       # east party wall: blank, no openings
        # ---- plinth band: darker stucco, cap course at the top (no windows:
        #      the terrain never drops below the cap here)
        w = wb[i]
        m.wall("plaster", w, color=BASE)
        if w.L >= 1.2:
            m.block("concrete", w, 0, Hg - .28, w.L, .28, 0, .07, CAP)

        # ---- ground floor: taller windows, entrance zone left blank on MAIN_E
        w = wg[i]
        skips = [(uc - SKIP, uc + SKIP)] if i == MAIN_E else []
        ops, drawn = ([], []) if party else _row(r, w, GF_SILL, GF_H, GF_W, skips, 0.0)
        if i == MAIN_E:
            ops.append(Opening(uc - DOOR_W / 2, 0, DOOR_W, DOOR_H, .22))
        m.wall("plaster", w, ops, color=WALLC)
        _fill(m, r, w, "dark", drawn)

        # ---- upper band: three rows + string courses at the floor lines
        w = wu[i]
        ops, drawn = [], []
        if not party:
            for k in range(3):
                o, d = _row(r, w, UP_SILL, UP_H, UP_W, [], k * F)
                ops += o
                drawn += d
        m.wall("plaster", w, ops, color=WALLC)
        _fill(m, r, w, "dark", drawn)
        if w.L >= 1.2:
            for k in range(3):
                m.block("plaster", w, 0, k * F - .11, w.L, .22, 0, .05, TRIM)

    # ------------------------------------------------------------------ entrance
    _entrance(m, wm, uc, 0, BOARDC, NAME, LETTER)

    # ---- downpipes on the three open faces, one per face
    for i in (0, 1, 2):
        downpipe(m, wg[i], .3, .1, F - .05)
        downpipe(m, wu[i], .3, .05, z1 - zg - F - .1)

    # ---- a few AC units under the second-row windows on the quiet sides
    for i, cnt in ((1, 2), (0, 1)):
        w = wu[i]
        for k in range(cnt):
            rr = rng(r, "ac", i, k)
            ac_unit(m, w, 1.2 + rr.random() * (w.L - 2.6), F + .20, rng(r, "acd", i, k))

    flat_roof(m, b, z1, 0, r, parapet=.5, color=ROOFC)