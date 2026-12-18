"""Плиска / Централна Кооперативна Банка, бул. Цариградско шосе 87 (1990s).

A 1990s office slab on a two-storey podium: the podium wraps the whole lot
(light grey panel cladding, two bands of dark shop glass, a cantilevered glass
canopy on posts and a "ХОТЕЛ ПЛИСКА" fascia at the NW entrance); on it an
18-storey tower whose two LONG faces (36.6 m) are a blue glass curtain wall -
a grid of ~1.5 x 2.9 m mirror panes with a few darker ones scattered through -
while the short ends are blank pale concrete. A white crown band with open
louver slots tops the tower on all sides, carrying the blue letters
"Централна Кооперативна Банка" on the two long faces; a small mast on the roof.

Params: wall_color (cladding), accent (crown letters), roof_color (deck)."""
import math
from ks import Wall, Opening

CLAD = "#d9d5cb"          # podium + tower end cladding, light grey panel
CLAD2 = "#cdc9bf"
CROWN = "#e5e1d7"         # white crown band
MULL = "#8f979e"          # mullions
G1, G2, G3, G4, G5 = "#4a6f9e", "#3d5f8c", "#35547e", "#2c476c", "#243a5a"
SHOP = "#37474f"
BACK = "#232a30"          # shadow box behind the curtain wall
FASCIA = "#232f52"
INKW = "#e8e6e0"
CBLUE = "#2b3f8f"
DECK = "#9a9790"
SLOT = "#26282a"          # louver slot interior

POD = 7.4                 # podium height above ground
TOP = 52.7                # tower top above ground
CROWNB = 49.2             # crown band bottom above ground
ROWS, COLS = 28, 24       # curtain-wall grid on the long faces (~1.5 m square panes)
NW = (-.72, .694)         # direction of the entrance / bank side

# --------------------------------------------------------------- block letters
GL = {
    "Ц": [(0, 0, 1, 7), (4, 0, 5, 6), (0, 0, 5, 1), [(3.8, 0), (5.0, 0), (5.8, -1.3), (4.6, -1.3)]],
    "Е": [(0, 0, 1, 7), (0, 6, 4.6, 7), (0, 3.2, 4.2, 4.2), (0, 0, 4.6, 1)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 3, 5, 4)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "Р": [(0, 0, 1, 7), (0, 6, 4.4, 7), (0, 3.2, 4.4, 4.2), (3.4, 3.2, 4.4, 7)],
    "А": [[(0, 0), (1.3, 0), (3.0, 7), (2.0, 7)], [(3.7, 0), (5, 0), (3.0, 7), (2.0, 7)],
          (1.0, 2.6, 4.0, 3.6)],
    "Л": [(4, 0, 5, 7), (1.0, 6, 5, 7), [(0, 0), (1.2, 0), (2.1, 7), (0.9, 7)]],
    "К": [(0, 0, 1, 7), [(0.9, 3.2), (2.0, 3.2), (4.4, 7), (3.3, 7)], [(0.9, 3.8), (2.0, 3.8), (4.4, 0), (3.3, 0)]],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7), (0, 0, 5, 1)],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7)],
    "Б": [(0, 0, 1, 7), (0, 6, 4.6, 7), (0, 3.2, 4.6, 4.2), (0, 0, 4.6, 1), (3.6, 0, 4.6, 4.2)],
    "Х": [[(0, 0), (1.3, 0), (5, 7), (3.7, 7)], [(3.7, 0), (5, 0), (1.3, 7), (0, 7)]],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(0, 0), (1.4, 0), (5, 7), (3.6, 7)]],
    "С": [(0, 0, 1, 7), (0, 6, 5, 7), (0, 0, 5, 1)],
    "В": [(0, 0, 1, 7), (3.6, 0, 4.6, 7), (0, 6, 4.6, 7), (0, 3.2, 4.6, 4.2), (0, 0, 4.6, 1)],
}


def _ccw(q):
    a = sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q)))
    return q if a > 0 else q[::-1]


def _text(m, w, u, v, h, s, color, n=.06):
    """Block Cyrillic letters, flat, on wall w at offset n. u, v = lower-left."""
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch) or GL.get(ch.upper())
        if g:
            for st in g:
                if isinstance(st, tuple):
                    st = [(st[0], st[1]), (st[2], st[1]), (st[2], st[3]), (st[0], st[3])]
                q = _ccw([(x + p[0] * sc, v + p[1] * sc) for p in st])
                m.quad("plastic", w.at(*q[0], n), w.at(*q[1], n), w.at(*q[2], n), w.at(*q[3], n), color)
        x += sc * (2.7 if ch == " " else 5.9)
    return x - u


def build(b, m, lod, r, P):
    S = [tuple(p[:2]) for p in b.ring]               # podium / lot outline
    T = [tuple(p[:2]) for p in b.parts[0]["ring"]]   # tower outline
    z0, zg = b.z0, b.zg
    vz = zg - z0                                     # v of street level on the podium walls
    wc = P.get("wall_color") or CLAD
    ink = P.get("accent") or CBLUE
    deck = P.get("roof_color") or DECK
    pt, cz0, cz1 = zg + POD, zg + CROWNB, zg + TOP

    # ------------------------------------------------------- far away: massing
    if lod == 2:
        m.prism("flat", S, z0, pt, color=wc, top_mat="flat", top_color=DECK)
        m.prism("flat", T, pt, cz0, color=G2, top=False)
        m.prism("flat", T, cz0, cz1, color=CROWN, top_mat="flat", top_color=DECK)
        return

    # ------------------------------------------------------------ the podium
    m.prism("concrete", S, z0, pt, color=wc, top_mat="flat", top_color=deck)
    sw = [Wall(S[i], S[(i + 1) % len(S)], z0, pt) for i in range(len(S))]
    ie = max(range(len(sw)), key=lambda i: sw[i].n[0] * NW[0] + sw[i].n[1] * NW[1])
    uc0, uc1 = 25.2, 32.0                             # entrance portal zone on edge ie
    for i, w in enumerate(sw):
        if w.L < 1.4:
            continue
        m.block("concrete", w, 0, w.H - .38, w.L, .38, -.02, .10, CLAD2)   # pale fascia at the podium roof edge
        if lod == 0:
            m.block("concrete", w, 0, w.H, w.L, .85, -.02, .20, CLAD2)     # parapet above the podium roof
        nb = max(1, round(w.L / 3.05))
        bw = w.L / nb - .5
        for v0, h in ((vz + .25, 3.05), (vz + 4.15, 1.55)):
            for j in range(nb):
                cu = (j + .5) * w.L / nb
                if i == ie and cu + bw / 2 > uc0 - 3.6 and cu - bw / 2 < uc1 + 3.6:
                    continue                          # entrance portal takes this zone
                m.panel("plastic", w, cu - bw / 2, v0, bw, h, .06, SHOP)
                if lod == 0:
                    m.block("metal", w, cu - bw / 2 - .16, v0 - .06, .14, h + .12, .06, .16, MULL)
                    m.block("metal", w, cu + bw / 2 + .02, v0 - .06, .14, h + .12, .06, .16, MULL)
        if lod == 1:                                 # one strip per floor instead
            m.panel("plastic", w, .3, vz + .25, w.L - .6, 3.05, .06, SHOP)
            m.panel("plastic", w, .3, vz + 4.15, w.L - .6, 1.55, .06, SHOP)
    # entrance on the NW edge (the bank's side), 28.6 m along it
    we = sw[ie]
    uc = (uc0 + uc1) / 2
    m.panel("plastic", we, uc - 3.4, vz + .15, 6.8, 3.35, .10, "#2c3a42")
    for k in range(5):
        m.block("metal", we, uc - 3.4 + k * 1.7 - .06, vz + .15, .12, 3.35, .10, .20, MULL)
    a, c = we.at(uc - 2.8, 0, 2.5), we.at(uc + 2.8, 0, 2.5)
    for p in (a, c):
        m.tube("metal", [(p[0], p[1], p[2]), (p[0], p[1], zg + 3.5)], .07, 6)
    mid = we.at(uc, 0, 0)
    m.box("metal", (mid[0] + we.n[0] * 1.35, mid[1] + we.n[1] * 1.35, zg + 3.55),
          (7.0, 2.7, .14), we.angle, "#c9ccce")
    m.block("plastic", we, uc - 6, vz + 3.75, 12.0, 1.0, .04, .14, FASCIA)
    s = "ХОТЕЛ ПЛИСКА"
    twd = sum(2.7 if ch == " " else 5.9 for ch in s) * .62 / 7.0
    _text(m, we, uc - twd / 2, vz + 3.95, .62, s, INKW, n=.18)

    # -------------------------------------------------------------- the tower
    ch = cz0 - pt                                    # curtain-wall height
    tw = [Wall(T[i], T[(i + 1) % 4], pt, cz0) for i in range(4)]
    for i, w in enumerate(tw):
        if w.L < 30:                                 # short ends: blank cladding
            if lod == 0:
                ops = [Opening(.1, k * 2.9 - .045, w.L - .2, .09, depth=.13)
                       for k in range(1, int(ch // 2.9) + 1) if k * 2.9 < ch - 1]
                m.wall("concrete", w, ops, color=wc if i in (0, 2) else CLAD2, reveal_color="#8d897f")
            else:
                m.wall("concrete", w, color=wc if i in (0, 2) else CLAD2)
            continue
        L = w.L
        cw, rh = L / COLS, ch / ROWS
        m.panel("plastic", w, 0, 0, L, ch, -.17, BACK)      # glass recessed: crown and ends read proud
        if lod == 0:
            for j in range(ROWS):
                for k in range(COLS):
                    x = r.random()
                    if j == 0:
                        t = "#22334a"                        # dark spandrel at the tower foot
                    elif x < .045:
                        t = G5
                    elif j > ROWS * .66:
                        t = G1 if x > .55 else G3            # upper panes catch the sky
                    elif j > ROWS * .33:
                        t = G3 if x > .75 else G2
                    else:
                        t = G4 if x > .70 else G3            # foot: darker, ground side
                    m.panel("plastic", w, k * cw + .04, j * rh + .04, cw - .08, rh - .08, -.12, t)
            for k in range(COLS + 1):
                m.block("metal", w, k * cw - .045, 0, .09, ch, -.17, -.03, MULL)
            for j in range(ROWS + 1):
                m.block("metal", w, 0, j * rh - .05, L, .10, -.17, -.03, MULL)
        else:
            m.panel("glass_curtain", w, .1, .1, L - .2, ch - .2, -.12, G2)
        m.block("concrete", w, -.05, 0, .55, ch, -.02, .14, CLAD2)
        m.block("concrete", w, L - .50, 0, .55, ch, -.02, .14, CLAD2)
    # crown band on all four sides; thin recessed louver strips high up,
    # bank letters stand on the roofline of the two long faces
    for i, w0 in enumerate(tw):
        w = Wall(w0.p, w0.q, cz0, cz1)
        h = cz1 - cz0
        if lod == 0 and w.L > 1.4:
            ops = [Opening(.35, h - 1.25 - k * .62, w.L - .7, .26, depth=.45) for k in range(3)]
            m.wall("concrete", w, ops, color=CROWN, reveal_color="#6e6b64")
            for o in ops:
                m.panel("metal_dark", w, o.u, o.v, o.w, o.h, -.42, SLOT)
            m.block("concrete", w, -.06, h - .14, w.L + .12, .22, -.02, .10, CROWN)
        else:
            m.wall("concrete", w, color=CROWN)
        if lod == 0 and w.L > 30:                    # letters stand on the roofline
            s = "Централна Кооперативна Банка"
            twd = sum(2.7 if ch_ == " " else 5.9 for ch_ in s) * 1.4 / 7.0
            _text(m, w, (w.L - twd) / 2, h + .12, 1.4, s, ink, n=.05)
    m.polygon("flat", T, cz1 - .35, color=deck)
    if lod == 0:
        cx = sum(p[0] for p in T) / 4
        cy = sum(p[1] for p in T) / 4
        m.tube("metal_dark", [(cx, cy, cz1 - .3), (cx, cy, cz1 + 2.6)], .07, 6)
        m.tube("metal_dark", [(cx - .8, cy, cz1 + 1.5), (cx + .8, cy, cz1 + 1.5)], .04, 5)
        # small service penthouse on the podium roof, hugging one tower end
        Tc = (cx, cy)
        a, b2 = T[0], T[1]
        mid = ((a[0] + b2[0]) / 2, (a[1] + b2[1]) / 2)
        dx, dy = b2[0] - a[0], b2[1] - a[1]
        Ln = math.hypot(dx, dy) or 1.0
        nx, ny = dy / Ln, -dx / Ln
        if nx * (mid[0] - Tc[0]) + ny * (mid[1] - Tc[1]) < 0:
            nx, ny = -nx, -ny                            # away from the tower centre
        m.box("concrete", (mid[0] + nx * 2.6, mid[1] + ny * 2.6, pt + 1.3),
              (Ln * .35, 2.2, 2.6), math.atan2(dy, dx), CLAD2)