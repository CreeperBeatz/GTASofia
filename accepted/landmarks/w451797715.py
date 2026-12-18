"""Зала България / annekс on Аксаков 1 (w451797715, c25_17): the 1930s neoclassicist
annex of the National Museum of Natural History that houses the concert hall
"Зала България". From the panoramio photos (cityphotos/w451797715_4/5.jpg):
four storeys, whitish sun-faded plaster, a tall rusticated ground storey with
small barred windows and horizontal grooving that wraps the corner pilasters,
a string course over the ground floor, three upper floors with tall windows in
plain white surrounds, a big dentil cornice under the eaves and a low parapet.
Flat roof. The main portal (data: edge 1, Аксаков, at 6.59 m) has a stone frame,
dark gated double doors reached by a stone stair down the slope, and above it
the two-line sign "НАЦИОНАЛЕН ПРИРОДОНАУЧЕН МУЗЕЙ / NATIONAL MUSEUM OF NATURAL
HISTORY" in dark block letters, exactly as on the photo, plus a small plate
"ЗАЛА БЪЛГАРИЯ" beside the door.

Params: wall_color, accent (sign letters), roof_color."""
import math
from ks import Wall, Opening, ground
from parts.windows import window, GLASS
from arch.utility import _tint, _ccw

WALL = "#e5e0d0"          # whitish sun-faded plaster
RUST = "#c9c2b0"          # rusticated ground storey, a shade greyer
RUST_D = "#a9a291"        # groove shadow
TRIM = "#efece0"          # surrounds, string course, cornice
SIGN = "#272c31"          # dark sign letters
GOLD = "#b99a55"          # hall plate letters
PLATE = "#3d4147"
GRILLE = "#2e3338"        # window bars, gate
DOOR = "#2c3a38"          # dark green-black door leaves
ROOF = "#57554f"
STONE = "#b6b0a2"         # stair, cheek walls

GF = 4.35                 # ground storey height, m
FT = (4.35, 8.05, 11.75, 15.45)      # floor levels above zg
COR0, COR1 = 15.62, 17.06            # cornice bed/dentils/corona, above zg
MAIN = 1                            # entrance edge (Аксаков), from the data
ENT_U = 6.59                          # entrance position along edge 1

LINES = ("НАЦИОНАЛЕН ПРИРОДОНАУЧЕН МУЗЕЙ", "NATIONAL MUSEUM OF NATURAL HISTORY")


# ---------------------------------------------------------------- block letters
# glyphs on a 5 x 7 unit grid (baseline y=0), stroke 1; a stroke is a rect
# (x0,y0,x1,y1) or a list of 3-4 CCW points. All letters share the ADV advance.
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Б": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1), (4, 1, 5, 4)],
    "В": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4.5, 5, 6.5), (1, 3.2, 4, 4.2), (1, 0, 5, 1), (4, 0.5, 5, 2.5)],
    "Г": [(0, 0, 1, 7), (1, 6, 5, 7)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4, 4), (1, 0, 5, 1)],
    "Ж": [(2, 0, 3, 7), [(1.8, 4.4), (0.2, 6.8), (0, 5.9), (1.5, 3.7)], [(1.5, 3.3), (0, 1.1), (0.2, 0.2), (1.8, 2.6)],
          [(3.2, 4.4), (4.8, 6.8), (5, 5.9), (3.5, 3.7)], [(3.5, 3.3), (5, 1.1), (4.8, 0.2), (3.2, 2.6)]],
    "З": [(1, 6, 5, 7), (4, 5, 5, 7), (2, 3, 4, 4), (4, 0, 5, 2), (1, 0, 4, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "Й": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)],
          [(1.3, 7.3), (2.5, 8.1), (3.7, 7.3), (2.5, 7.7)]],
    "К": [(0, 0, 1, 7), [(1, 4.4), (5, 7), (4, 7), (1, 3.5)], [(1, 3.5), (1, 2.6), (4, 0), (5, 0)]],
    "Л": [[(0, 0), (1.4, 0), (1.1, 6), (0, 6)], (0, 6, 5, 7), (4, 0, 5, 6)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 7), (1, 5.4), (2.5, 3.4), (2.5, 5.0)],
          [(4, 7), (2.5, 5.0), (2.5, 3.4), (4, 5.4)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "С": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "У": [[(0, 7), (1.8, 3.8), (3.0, 3.8), (1.2, 7)], (2.0, 0, 3.0, 3.8)],
    "Ф": [(2, 0, 3, 7), (0, 2, 1, 5), (1, 5, 2, 6), (1, 2, 2, 3),
          (3, 5, 4, 6), (3, 2, 4, 3), (4, 2, 5, 5)],
    "Х": [[(0, 0), (1.3, 0), (5, 7), (3.7, 7)], [(3.7, 0), (5, 0), (1.3, 7), (0, 7)]],
    "Ц": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 0, 5, 1), (3.6, -1.8, 5, 0.8)],
    "Ч": [(0, 4, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Ш": [(0, 0, 1, 7), (2, 0, 3, 7), (4, 0, 5, 7), (0, 0, 5, 1)],
    "Щ": [(0, 0, 1, 7), (2, 0, 3, 7), (4, 0, 5, 7), (0, 0, 5, 1), (3.6, -1.8, 5, 0.8)],
    "Ъ": [(0, 6, 2.6, 7), (0, 0, 1, 7), (2.6, 0, 3.6, 7), (3.6, 6, 5, 7), (3.6, 3.2, 4.8, 4.2), (3.6, 0, 5, 1)],
    "Ь": [(0, 0, 1, 7), (1, 6, 4, 7), (3, 3, 4, 5), (1, 3, 3, 4), (1, 0, 4, 1), (3, 1, 4, 3)],
    "Ь_": None,
    "Ю": [(0, 0, 1, 7), (0, 3, 1.6, 4), (2.6, 6, 5, 7), (2.6, 0, 3.6, 7), (4, 4.5, 5, 6.5), (4, 0.5, 5, 2.5), (2.6, 0, 5, 1)],
    "Я": [(4, 0, 5, 7), (1, 6, 5, 7), (0, 3, 1, 7), (0, 0, 1, 3), (1, 3, 4, 4)],
    "A": [[(0, 0), (1.15, 0), (2.55, 7), (1.4, 7)], [(3.85, 0), (5, 0), (3.6, 7), (2.45, 7)],
          [(1.25, 2.3), (3.75, 2.3), (3.75, 3.3), (1.25, 3.3)]],
    "F": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3.2, 4.2, 4.2)],
    "H": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "I": [(2, 0, 3, 7)],
    "L": [(0, 0, 1, 7), (1, 0, 5, 1)],
    "N": [(0, 0, 1, 7), (4, 0, 5, 7), [(0.9, 7), (2.2, 7), (4.1, 0), (2.8, 0)]],
    "R": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3.4, 5, 6), (1, 3.2, 4, 4.2), [(2.4, 3.2), (3.6, 3.2), (5, 0), (3.7, 0)]],
    "S": [(1, 6, 5, 7), (0, 4.4, 1, 6.4), (1, 3.1, 4, 4.1), (4, 0.6, 5, 2.6), (1, 0, 4, 1)],
    "T": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "U": [(0, 1.6, 1, 7), (4, 1.6, 5, 7), (1, 0, 4, 1)],
    "X": [[(0, 0), (1.3, 0), (5, 7), (3.7, 7)], [(3.7, 0), (5, 0), (1.3, 7), (0, 7)]],
    "Y": [[(0, 7), (1.3, 7), (2.9, 3.9), (1.9, 3.9)], [(3.7, 7), (5, 7), (3.1, 3.9), (2.1, 3.9)], (2, 0, 3, 4)],
    "0": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "1": [(2, 0, 3, 7), [(2, 5.6), (2, 7), (0.8, 5.8)]],
    "2": [(0, 6, 5, 7), (4, 4, 5, 6), (1, 1, 4, 4), (0, 0, 5, 1)],
    "3": [(0, 6, 5, 7), (2, 3, 5, 6), (1, 0, 4, 1), (4, 0, 5, 3), (4, 3, 5, 4)],
    "4": [(0, 3, 1, 7), (0, 3, 5, 4), (4, 0, 5, 7)],
    "5": [(0, 6, 5, 7), (0, 3, 1, 6), (1, 3, 4, 4), (4, 0, 5, 3), (1, 0, 4, 1)],
    "6": [(0, 6, 5, 7), (0, 0, 1, 6), (1, 0, 4, 1), (4, 1, 5, 3), (1, 3, 4, 4)],
    "7": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "8": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 3, 4, 4), (1, 0, 4, 1)],
    "9": [(1, 6, 5, 7), (4, 1, 5, 7), (0, 0, 1, 6), (1, 0, 4, 1), (1, 3, 4, 4)],
    ".": [(0, 0, 1.2, 1.2)],
}
del GL["Ь_"]
ADV = 6.0


def sign_width(s, h):
    return sum(3.0 if c == " " else 2.6 if c == "." else ADV for c in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.04):
    """Flat block Cyrillic/Latin letters on a wall at offset n. u, v = lower-left."""
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    x0, y0, x1, y1 = x + st[0] * sc, v + st[1] * sc, x + st[2] * sc, v + st[3] * sc
                    m.tri("flat", [w.at(x0, y0, n), w.at(x1, y0, n), w.at(x1, y1, n), w.at(x0, y0, n),
                                   w.at(x1, y1, n), w.at(x0, y1, n)], color=color)
                else:
                    P = [w.at(x + px * sc, v + py * sc, n) for px, py in st]
                    for k in range(1, len(P) - 1):
                        m.tri("flat", [P[0], P[k], P[k + 1]], color=color)
        x += (3.0 if ch == " " else 2.6 if ch == "." else ADV) * sc
    return x - u


def walls(b):
    """(edge record or None, Wall) for the outline; every Wall faces outwards."""
    R = b.ring; E = {e["i"]: e for e in b.edges}
    for i in range(len(R)):
        yield E.get(i), Wall(R[i], R[(i + 1) % len(R)], b.z0, b.z1)


def build(b, m, lod, r, P):
    col = P.get("wall_color") or WALL
    trim = _tint(col, 1.05)
    rust = P.get("rust_color") or RUST
    sig = P.get("accent") or SIGN
    zg, z1, z0 = b.zg, b.z1, b.z0
    gv = zg - z0                                    # wall v of the ground level
    H = z1 - z0
    m.cover(b["id"])

    if lod == 2:                                    # far: flat blocks only
        for e, w in walls(b):
            if w.L < .05: continue
            m.wall("flat", w, color=rust if w.z1 - z0 < GF + 1 else col)
        return

    for e, w in walls(b):
        L, i = w.L, (e or {}).get("i", -1)
        if L < .4: continue
        street = (e is None or e["party"] < .5) and L > 2.2
        ent = (i == MAIN and e and e["party"] < .5)
        # ------------------------------------------------ ground storey: rusticated
        gw = Wall(w.p, w.q, z0, zg + GF)
        ops = []
        if street and L > 3.2 and not ent:
            n = max(1, round(L / 3.4)); s = L / n
            for k in range(n):
                cu = (k + .5) * s
                ops.append(Opening(cu - .575, gv + 1.15, 1.15, 1.95, depth=.22))
        if ent:
            ops.append(Opening(ENT_U - 1.5, gv, 3.0, 3.5, depth=.3))
        cut = m.wall("plaster", gw, ops, color=rust, reveal_color=_tint(rust, .8))
        if lod == 0 and street:
            v = 0.0
            while v < GF - .1:                      # horizontal rustication grooves
                m.panel("plaster", gw, .03, gv + v, L - .06, .055, .022, _tint(rust, .82))
                v += .62
        for o in cut:                               # barred ground-floor windows
            u, v, wd, h = o.u, o.v, o.w, o.h
            if h > 3: continue                      # the portal
            window(m, gw, u, v, wd, h, lod, style="dark", r=r, sill=True)
            if lod == 0:                            # iron grille
                for k in range(1, 5):
                    m.panel("metal_dark", gw, u + k * wd / 5 - .012, v + .05, .024, h - .1, .07, GRILLE)
                for k in range(1, 4):
                    m.panel("metal_dark", gw, u + .05, v + k * h / 4 - .012, wd - .1, .024, .07, GRILLE)
        if ent:
            _portal(m, gw, ENT_U, gv, lod, r, col, trim, sig, zg)

        # ------------------------------------------------ upper storeys
        uw = Wall(w.p, w.q, zg + GF, z1)
        ops = []
        if street and L > 3.2:
            n = max(1, round(L / 3.3)); s = L / n
            ww, wh = min(1.45, s - 1.5), 2.45
            for f in range(3):
                fl = FT[f + 1] - GF - wh - .72      # uw starts at the top of the ground storey
                for k in range(n):
                    cu = (k + .5) * s
                    ops.append(Opening(cu - ww / 2, fl, ww, wh, depth=.2))
        m.wall("plaster", uw, ops, color=col)
        if lod == 0:
            for o in ops:
                _surround(m, uw, o.u, o.v, o.w, o.h, trim)
                window(m, uw, o.u, o.v, o.w, o.h, lod, style="white", r=r, sill=True)
        elif lod == 1:
            for o in ops:
                m.panel("glass", uw, o.u, o.v, o.w, o.h, .02, GLASS)
        # string course over the ground storey
        m.block("plaster", w, 0, gv + GF - .10, L, .22, 0, .08, trim)

        if street and lod == 0:
            # dentil cornice: bed, teeth, corona, all around the street front
            c0, c1 = gv + COR0, gv + COR1
            m.block("plaster", w, 0, c0, L, .28, 0, .10, trim)
            u = .18
            while u < L - .4:
                m.block("plaster", w, u, c0 + .30, .26, .58, .04, .17, trim)
                u += .58
            m.block("plaster", w, 0, c0 + .92, L, .62, 0, .30, trim)
            m.panel("plaster", w, 0, c0 + .86, L, .06, .30, _tint(trim, .8))

    # ------------------------------------------------ flat roof
    m.polygon("roof_bitumen", _ccw(b.ring), z1 - .18, color=P.get("roof_color") or ROOF)


def _surround(m, w, u, v, wd, h, trim):
    t = .13
    m.panel("plaster", w, u - t, v - .07, wd + 2 * t, t, .03, trim)          # lintel
    m.panel("plaster", w, u - t, v + h + .07 - t, wd + 2 * t, t, .03, trim)
    m.panel("plaster", w, u - t, v, t, h, .03, trim)
    m.panel("plaster", w, u + wd, v, t, h, .03, trim)


def _portal(m, gw, uc, gv, lod, r, col, trim, sig, zg):
    """Stone-framed gated entrance with the museum sign and the stair down the slope."""
    u0, pw, ph = uc - 1.5, 3.0, 3.5
    if lod == 0:
        # recessed dark doors with an iron gate
        m.panel("door", gw, u0 + .12, gv, pw - .24, ph - .15, -.28, DOOR)
        m.panel("glass", gw, u0 + .3, gv + 2.35, pw - .6, .9, -.27, "#4c565c")
        for k in range(1, 12):
            m.panel("metal_dark", gw, u0 + .1 + k * (pw - .2) / 12, gv, .03, ph - .2, -.22, GRILLE)
        for k in range(1, 5):
            m.panel("metal_dark", gw, u0 + .1, gv + k * (ph - .2) / 5, pw - .2, .035, -.22, GRILLE)
        m.block("metal_dark", gw, uc - .05, gv, .1, ph - .15, -.30, -.2, GRILLE)
        # stone portal frame
        m.block("plaster", gw, u0 - .38, gv, .38, ph + .35, 0, .12, trim)
        m.block("plaster", gw, u0 + pw, gv, .38, ph + .35, 0, .12, trim)
        m.block("plaster", gw, u0 - .38, gv + ph, pw + .76, .35, 0, .12, trim)
        # the two-line museum sign, as on the photo
        w1 = sign_width(LINES[0], .30)
        sign_text(m, gw, uc - w1 / 2, gv + ph + .62, .30, LINES[0], sig, .05)
        w2 = sign_width(LINES[1], .235)
        sign_text(m, gw, uc - w2 / 2, gv + ph + .28, .235, LINES[1], sig, .05)
        # small plate "ЗАЛА БЪЛГАРИЯ" right of the portal
        px, pv = u0 + pw + .62, gv + 1.55          # beside the door, on the pier
        pwid = sign_width("ЗАЛА БЪЛГАРИЯ", .17) + .3
        m.block("flat", gw, px, pv, pwid, .42, 0, .05, PLATE)
        sign_text(m, gw, px + .15, pv + .13, .17, "ЗАЛА БЪЛГАРИЯ", GOLD, .08)
        # house number 1
        sign_text(m, gw, u0 - .34, gv + 2.9, .22, "1", trim, .06)
    else:
        m.panel("door", gw, u0 + .12, gv, pw - .24, ph - .15, -.1, DOOR)
        m.block("plaster", gw, u0 - .38, gv, .38, ph + .35, 0, .12, trim)
        m.block("plaster", gw, u0 + pw, gv, .38, ph + .35, 0, .12, trim)
        m.block("plaster", gw, u0 - .38, gv + ph, pw + .76, .35, 0, .12, trim)
    # stair down the slope to the pavement
    gz = ground(gw.at(uc, 0, 1.2)[0], gw.at(uc, 0, 1.2)[1])
    drop = zg - gz
    if drop > .25:
        nst = max(2, min(9, round(drop / .30)))
        d, rise = .34, drop / nst
        a = gw.at(u0 - .55, 0, 0); bq = gw.at(u0 + pw + .55, 0, 0)
        dx, dy = (bq[0] - a[0]) / (pw + 1.1), (bq[1] - a[1]) / (pw + 1.1)
        nx, ny = gw.n[0], gw.n[1]
        for k in range(nst):
            n0, n1 = k * d, (k + 1) * d
            zt = zg - rise * (k + 1)
            p0 = (a[0] + nx * n0, a[1] + ny * n0); p1 = (a[0] + nx * n1, a[1] + ny * n1)
            q0 = (p0[0] + dx * (pw + 1.1), p0[1] + dy * (pw + 1.1)); q1 = (p1[0] + dx * (pw + 1.1), p1[1] + dy * (pw + 1.1))
            m.box("concrete", ((p0[0] + q0[0]) / 2, (p0[1] + q0[1]) / 2, zt - .09), (math.dist(p0, q0), math.dist(p0, p1), .18),
                  rot=math.degrees(math.atan2(dy, dx)), color=STONE, bottom=False)
        # low cheek walls
        for sgn in (-1, 1):
            cx, cy = a[0] + dx * (pw + 1.1) * (1 if sgn > 0 else 0), a[1] + dy * (pw + 1.1) * (1 if sgn > 0 else 0)
            m.box("plaster", (cx + nx * nst * d / 2, cy + ny * nst * d / 2, zg - drop / 2 + .45),
                 (.22, nst * d, 1.1), rot=math.degrees(math.atan2(ny, nx)) - 90, color=_tint(STONE, 1.05), bottom=False)