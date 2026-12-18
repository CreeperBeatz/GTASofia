"""Sofia Central Station (Централна гара София), бул. Княгиня Мария Луиза 102 (1980s).

A long, low, 1980s hall: a dark glass curtain wall wraps the plaza side (edge 0,
212 m) under a massive white cantilevered roof band that carries the dark letters
"ЦЕНТРАЛНА ГАРА СОФИЯ   SOFIA CENTRAL STATION"; thin steel columns stand in front
of the glass. The platform side (edge 2) is limestone panelling with two punched
window rows over a glazed ground band, and a white projecting volume with the
blue letters "СОФИЯ / ЦЕНТРАЛНА / ГАРА" stands near its middle. The SE end
(edge 1) has the Billa supermarket with big yellow letters and a yellow advert
on the roof band. The NE end (edge 3) is a blank party wall.

Params: wall_color (plaza cladding), accent (band letters), roof_color (deck)."""
import math
from ks import Wall, Opening
from parts.shops import shopfront

DARK = "#2f353a"          # dark plastic wall behind the curtain glass
MULL = "#666c72"          # curtain-wall mullions
GLASS_D = "#2b3841"       # dark curtain glass
GLASS_L = "#41525c"       # a few panes catching the sky
STONE = "#c0b7a6"         # limestone panelling, platform side
STONE2 = "#b8af9e"
WIN = "#39464e"           # recessed window glass
WHITE = "#d8d5cb"         # roof band
DECK = "#7f7b74"           # roof deck: clearly darker than the band so the edge reads from above
INK = "#3a3f45"           # letters on the white band
BLUE = "#33549b"          # letters on the white volume
BYEL = "#e8c31c"          # Billa yellow
RED = "#c23a2e"
ADV = "#d8d67e"           # advert board on the band

VZ_TOP = 7.15             # glass top / band bottom, above ground
OFF = (4.5, 1.5, 1.2, 1.5)   # roof-band overhang per edge (plaza, SE, platform, NE)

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
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7), (0, 0, 5, 1)],
    "С": [(0, 0, 1, 7), (0, 6, 5, 7), (0, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(0, 0), (1.4, 0), (5, 7), (3.6, 7)]],
    "Г": [(0, 0, 1, 7), (0, 6, 4.6, 7)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(0.2, 7), (1.4, 7), (2.9, 3.2), (2.1, 3.2)],
          [(3.6, 7), (4.8, 7), (2.9, 3.2), (2.1, 3.2)]],
    "Ф": [(2.05, 0, 2.95, 7), (0, 1.5, 1, 5.5), (4, 1.5, 5, 5.5), (0, 4.7, 5, 5.5), (0, 1.5, 5, 2.3)],
    "Я": [(4, 0, 5, 7), (0.8, 6, 5, 7), (0.8, 3.2, 4.4, 4.2), (0.1, 0, 1.1, 3.2)],
    # latin
    "S": [(0, 6, 5, 7), (0, 3.4, 1, 7), (0, 3.1, 5, 4.1), (4, 0, 5, 3.6), (0, 0, 5, 1)],
    "O": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7), (0, 0, 5, 1)],
    "F": [(0, 0, 1, 7), (0, 6, 4.6, 7), (0, 3.2, 4.2, 4.2)],
    "I": [(2, 0, 3, 7)],
    "A": [[(0, 0), (1.3, 0), (3.0, 7), (2.0, 7)], [(3.7, 0), (5, 0), (3.0, 7), (2.0, 7)],
          (1.0, 2.6, 4.0, 3.6)],
    "C": [(0, 0, 1, 7), (0, 6, 5, 7), (0, 0, 5, 1)],
    "E": [(0, 0, 1, 7), (0, 6, 4.6, 7), (0, 3.2, 4.2, 4.2), (0, 0, 4.6, 1)],
    "N": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 3, 5, 4)],
    "T": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "R": [(0, 0, 1, 7), (0, 6, 4.4, 7), (0, 3.2, 4.4, 4.2), (3.4, 3.2, 4.4, 7)],
    "L": [(0, 0, 1, 7), (0, 0, 4.6, 1)],
}


def _ccw(q):
    a = sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q)))
    return q if a > 0 else q[::-1]


def _text(m, w, u, v, h, s, color, n=.06):
    """Block letters, flat, on wall w at offset n. u, v = lower-left."""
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


def _off_ring(S, offs):
    """Offset a convex CCW ring outward, per-edge distances, mitred corners."""
    n = len(S)
    res = []
    for i in range(n):
        p0, q0 = S[i - 1], S[i]
        p1, q1 = S[i], S[(i + 1) % n]
        d0 = (q0[0] - p0[0], q0[1] - p0[1]); l0 = math.hypot(*d0); d0 = (d0[0] / l0, d0[1] / l0)
        d1 = (q1[0] - p1[0], q1[1] - p1[1]); l1 = math.hypot(*d1); d1 = (d1[0] / l1, d1[1] / l1)
        a = (p0[0] - d0[1] * offs[i - 1], p0[1] + d0[0] * offs[i - 1])
        b = (p1[0] - d1[1] * offs[i], p1[1] + d1[0] * offs[i])
        det = d0[0] * d1[1] - d0[1] * d1[0]
        t = ((b[0] - a[0]) * d1[1] - (b[1] - a[1]) * d1[0]) / det
        res.append((a[0] + t * d0[0], a[1] + t * d0[1]))
    return res


def build(b, m, lod, r, P):
    S = _ccw([tuple(p[:2]) for p in b.ring])
    z0, zg, z1 = b.z0, b.zg, b.z1
    vz = zg - z0
    GT = zg + VZ_TOP                 # glass head / roof-band bottom
    band = P.get("roof_color") or DECK
    wallc = P.get("wall_color") or DARK
    ink = P.get("accent") or INK
    R = _off_ring(S, OFF)
    ws = [Wall(S[i], S[(i + 1) % 4], z0, GT) for i in range(4)]

    # ------------------------------------------------------- far away: massing
    if lod == 2:
        m.prism("flat", S, z0, GT, color="#c6bfb0", top=False)
        m.prism("flat", R, GT, z1, color=WHITE, top_mat="flat", top_color=band)
        return

    # ------------------------------------------------------------- the walls
    for i, w in enumerate(ws):
        if i == 0:                                   # plaza: dark glass curtain wall
            m.wall("plastic", w, color=wallc)
            nb = max(1, round(w.L / 1.85))
            bw = w.L / nb
            for k in range(nb):
                x = r.random()
                c = "#374750" if x < .12 else "#2e3c46"           # barely-there pane variation
                if 49.0 < (k + .5) * bw < 61.0: c = "#20282e"     # entrance portal
                m.panel("glass_curtain", w, k * bw + .05, vz + .15, bw - .10, 6.8, .04, c)
            m.panel("glass_curtain", w, .4, vz + 5.55, w.L - .8, .6, .05, "#4a575f")   # sky-sheen line
            if lod == 0:
                for k in range(nb + 1):
                    m.block("metal", w, k * bw - .05, vz, .10, 7.0, .04, .17, MULL)
                for vt in (3.55, 5.85):
                    m.block("metal", w, 0, vz + vt, w.L, .12, .04, .16, MULL)
                # entrance: recessed darker doors + thin canopy
                m.panel("glass_curtain", w, 49.5, vz, 11.0, 3.3, .09, "#1d262b")
                for k in range(6):
                    m.block("metal", w, 49.5 + k * 2.2 - .05, vz, .10, 3.3, .09, .16, MULL)
                m.block("metal", w, 48.8, vz + 3.5, 12.4, .16, .05, 1.35, "#9aa0a3")
                # slim columns under the cantilever, in front of the glass
                nc = 27
                for k in range(1, nc):
                    u = k * w.L / nc
                    if 47 < u < 63: continue
                    p = w.at(u, 0, 1.15)
                    m.box("metal", (p[0], p[1], (zg - .15 + GT - .03) / 2),
                          (.36, .36, GT - .03 - zg + .15), w.angle, "#4a4f54")
        elif i == 1:                                 # SE end: stone + Billa
            ops = []
            m.wall("stone", w, ops, color=STONE)
            shopfront(m, w, 2.5, 33.5, vz, 3.6, lod, r, name="Billa", kind="shop=supermarket")
            if lod == 0:
                twd = _text(m, w, 14.0, vz + 4.0, 2.2, "BILLA", BYEL, n=.06)
        elif i == 2:                                 # platform: stone, windows, white volume
            ops = [Opening(3.0, vz, w.L - 6.0, 3.05, depth=.20)]       # ground glass band
            for row, (vs, wh, ww) in enumerate(((4.05, 1.55, 1.7), (5.95, 1.05, 1.5))):
                nb = max(1, round(w.L / 4.62))
                for k in range(nb):
                    cu = (k + .5) * w.L / nb
                    if 141.0 < cu < 160.0: continue        # the white volume covers this
                    ops.append(Opening(cu - ww / 2, vz + vs, ww, wh, depth=.16))
            m.wall("stone", w, ops, color=STONE if lod == 0 else STONE, reveal_color="#8f877a")
            m.panel("glass_curtain", w, 3.1, vz + .05, w.L - 6.2, 2.95, -.16, "#31404a")
            for du in (150.1, 176.25):                     # platform doors in the glass band
                m.panel("glass", w, du - 1.0, vz, 2.0, 2.5, -.10, "#222d34")
                m.block("metal", w, du - 1.1, vz, .1, 2.6, -.14, -.02, MULL)
                m.block("metal", w, du + 1.0, vz, .1, 2.6, -.14, -.02, MULL)
                m.block("metal", w, du - 1.1, vz + 2.5, 2.2, .1, -.14, -.02, MULL)
            if lod == 0:
                nb = max(1, round(w.L / 4.62))
                for row, (vs, wh, ww) in enumerate(((4.05, 1.55, 1.7), (5.95, 1.05, 1.5))):
                    for k in range(nb):
                        cu = (k + .5) * w.L / nb
                        if 141.0 < cu < 160.0: continue
                        m.panel("glass", w, cu - ww / 2 + .06, vz + vs + .06, ww - .12, wh - .12, -.14, WIN)
                        if r.random() < .75:
                            m.block("concrete", w, cu - ww / 2 - .07, vz + vs - .06, ww + .14, .07, -.02, .09, "#9d968a")
                if lod == 0:
                    for k in range(round(w.L / 3.1) + 1):     # mullions in the ground band
                        u = 3.0 + k * (w.L - 6.0) / round(w.L / 3.1)
                        if u > w.L - 3.0: break
                        m.block("metal", w, u - .05, vz, .10, 3.0, -.18, -.04, MULL)
            # the white projecting volume with blue letters
            m.block("plastic", w, 143.0, vz, 15.0, GT - z0 - vz - .06, -.05, 1.8, WHITE)
            if lod == 0:
                p1, p2 = w.at(143, 0, 1.8), w.at(158, 0, 1.8)
                Vf = Wall(p1[:2], p2[:2], z0, GT)
                for s, v in (("СОФИЯ", 5.80), ("ЦЕНТРАЛНА", 4.25), ("ГАРА", 2.70)):
                    twd = sum(2.7 if ch == " " else 5.9 for ch in s) * 1.2 / 7.0
                    _text(m, Vf, 7.5 - twd / 2, vz + v, 1.2, s, BLUE, n=.05)
        else:                                        # NE end: blank party wall
            m.wall("stone", w, color=STONE2)

    # ------------------------------------------------- the cantilevered band
    m.prism("plastic", R, GT, z1, color=WHITE, top_mat="flat", top_color=band, bottom=True)
    if lod == 0:
        # parapet upstand around the band edge + rooftop kit so the roof reads from above
        ax = math.atan2(S[1][1] - S[0][1], S[1][0] - S[0][0])       # long-axis heading
        ux, uy = math.cos(ax), math.sin(ax)
        px, py = -uy, ux                                            # toward the platform side
        cx = (S[0][0] + S[2][0]) / 2; cy = (S[0][1] + S[2][1]) / 2
        for i in range(4):
            Bk = Wall(R[i], R[(i + 1) % 4], GT, z1)
            m.block("plastic", Bk, 0, z1 - GT, Bk.L, .18, -.02, .14, WHITE)
        for du, ln in ((-62.0, 45.0), (0.0, 45.0), (62.0, 45.0)):   # ticket-hall skylights
            m.box("glass", (cx + ux * du + px * 7, cy + uy * du + py * 7, z1 + .22),
                  (ln, 2.4, .44), ax, "#697680")
        for du, dv in ((74.0, -7.0), (79.0, 3.0)):                  # plant boxes
            m.box("metal", (cx + ux * du + px * dv, cy + uy * du + py * dv, z1 + .5),
                  (3.0, 2.2, 1.0), ax, "#8a8781")
        m.box("plastic", (cx - ux * 78 + px * 2, cy - uy * 78 + py * 2, z1 + .85),
              (4.5, 3.0, 1.7), ax, "#b9b5ab")                       # stair bulkhead
        B0 = Wall(R[0], R[1], GT, z1)
        s1, s2 = "ЦЕНТРАЛНА ГАРА СОФИЯ", "SOFIA CENTRAL STATION"
        w1 = sum(2.7 if ch == " " else 5.9 for ch in s1) * 1.55 / 7.0
        w2 = sum(2.7 if ch == " " else 5.9 for ch in s2) * 1.55 / 7.0
        _text(m, B0, 104.0 - w1, .45, 1.55, s1, ink, n=.06)
        _text(m, B0, 108.0, .45, 1.55, s2, ink, n=.06)
        B1 = Wall(R[1], R[2], GT, z1)                # Billa advert on the road side
        m.quad("plastic", B1.at(14, .18, .04), B1.at(50, .18, .04), B1.at(50, 2.17, .04),
               B1.at(14, 2.17, .04), ADV)
        w3 = sum(2.7 if ch == " " else 5.9 for ch in "BILLA") * 1.35 / 7.0
        _text(m, B1, 32.0 - w3 / 2, .55, 1.35, "BILLA", RED, n=.09)
    elif lod == 1:                                   # far: glass strips only
        for i, c in ((0, "#2e3d47"), (2, "#33424c")):
            w = ws[i]
            m.panel("glass_curtain", w, .2, vz + .15, w.L - .4, 6.8, .02, c)
        w = ws[2]
        m.panel("glass", w, .2, vz + 4.05, w.L - .4, 1.55, .02, "#3a464e")