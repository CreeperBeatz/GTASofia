"""Astoria Grand Hotel (ex "Hotel Rodina"), Krasno Selo, бул. Ген. Тотлебен 8.

Data gives 3 volumes: the 8-vertex zigzag tower slab (23 fl / 104 m in the part
data; modelled at the building height 88.4 m = ~25 fl as in the photos) and two
2-level, 10 m podium wings (SW and NE). Photos w142240389_1..5: cream concrete
panel tower with deep-set bronze glass grids between wide grooved corner piers,
a crown band with punched windows and a red name sign on a white roof plinth;
the podium wears a mint-green ribbed parapet band, a dark ribbon glazing at the
second floor with flower troughs, dark shopfronts below, blue-and-white columns
and a tan entrance canopy with white lettering.

Params: wall_color, roof_color, accent, height, levels."""
import math
from shapely.geometry import LineString, Point
from ks import Wall, Opening
from arch.utility import _ccw

C_CREAM = "#d8d2c4"          # sun-faded cream concrete panels
GROOVE = "#c2bbab"         # panel joint shadow lines
BRONZE = "#6b5a44"         # window reveal frames
TGLASS = "#4a4238"         # dark bronze tower glass
PGLASS = "#3c4a44"         # podium ribbon glass (dark green-grey)
GLASS0 = "#2f3639"         # ground floor shop glass
MINT = "#b6c9ab"           # podium parapet band
MINT_D = "#a3b79a"         # ribs, caps, tabs
TAN = "#c6b99f"            # entrance canopy
BLUE = "#2e6cb8"           # entrance columns
WHITE = "#eceae2"          # letters, bands, roof plant
RED = "#c22f2f"            # roof name sign
DARK = "#33383b"           # tenant fascias
LEAF = "#5d7a4a"           # flower troughs

GLYPHS = {
    "А": [(0, 0, .5, 1), (.5, 1, 1, 0), (.24, .36, .76, .36)],
    "С": [(1, 1, 0, 1), (0, 1, 0, 0), (0, 0, 1, 0)],
    "Т": [(0, 1, 1, 1), (.5, 1, .5, 0)],
    "О": [(0, 0, 0, 1), (0, 1, 1, 1), (1, 1, 1, 0), (1, 0, 0, 0)],
    "Р": [(0, 0, 0, 1), (0, 1, .9, 1), (.9, 1, .9, .5), (0, .5, .9, .5)],
    "И": [(0, 0, 0, 1), (0, 0, 1, 1), (1, 1, 1, 0)],
    "Я": [(1, 0, 1, 1), (1, 1, .15, 1), (.15, 1, .15, .55), (.15, .55, 1, .55), (.5, .55, 1, 0)],
    "Г": [(0, 0, 0, 1), (0, 1, .9, 1)],
    "Н": [(0, 0, 0, 1), (1, 0, 1, 1), (0, .5, 1, .5)],
    "Д": [(0, .12, 0, .85), (0, .85, 1, .85), (1, .85, 1, .12), (0, .12, 1, .12), (0, .12, -.12, 0), (1, .12, 1.12, 0)],
    "H": [(0, 0, 0, 1), (1, 0, 1, 1), (0, .5, 1, .5)],
    "E": [(0, 0, 0, 1), (0, 1, .9, 1), (0, .5, .7, .5), (0, 0, .9, 0)],
    "L": [(0, 0, 0, 1), (0, 0, .9, 0)],
    "J": [(0, 1, 1, 1), (.7, 1, .7, .2), (.7, .2, .2, .2)],
    "M": [(0, 0, 0, 1), (0, 1, .5, .3), (.5, .3, 1, 1), (1, 1, 1, 0)],
    "S": [(1, 1, .1, 1), (.1, 1, .1, .55), (.1, .55, .9, .55), (.9, .55, .9, 0), (.9, 0, 0, 0)],
    "K": [(0, 0, 0, 1), (0, .5, .9, 1), (0, .5, .9, 0)],
    "Y": [(0, 1, .5, .5), (1, 1, .5, .5), (.5, .5, .5, 0)],
    "U": [(0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 1, 1)],
    "B": [(0, 0, 0, 1), (0, 1, .85, 1), (.85, 1, .85, .55), (0, .55, .85, .55), (.85, .55, .9, .5), (.9, .5, .9, .05), (.9, .05, 0, 0)],
    "C": [(1, 1, 0, 1), (0, 1, 0, 0), (0, 0, 1, 0)],
    "D": [(0, 0, 0, 1), (0, 1, .75, 1), (.75, 1, 1, .7), (1, .7, 1, .3), (1, .3, .75, 0), (.75, 0, 0, 0)],
    "G": [(1, 1, 0, 1), (0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 1, .5), (1, .5, .55, .5)],
    "N": [(0, 0, 0, 1), (0, 1, 1, 0), (1, 0, 1, 1)],
    "R": [(0, 0, 0, 1), (0, 1, .9, 1), (.9, 1, .9, .5), (0, .5, .9, .5), (.45, .5, 1, 0)],
}


def _stroke(m, w, u0, v0, u1, v1, t, mat, col, n):
    d = math.hypot(u1 - u0, v1 - v0)
    if d < 1e-6: return
    du, dv = (u1 - u0) / d, (v1 - v0) / d
    pu, pv = -dv * t / 2, du * t / 2
    m.quad(mat, w.at(u0 - pu, v0 - pv, n), w.at(u1 - pu, v1 - pv, n),
           w.at(u1 + pu, v1 + pv, n), w.at(u0 + pu, v0 + pv, n), col)


def text(m, w, u0, v0, s, h, t, mat, col, n=.06):
    """Stroke lettering along the wall, left to right, cap height h."""
    u = u0
    for c in s:
        g = GLYPHS.get(c)
        if g:
            for a, b, c2, d in g:
                _stroke(m, w, u + a * h * .62, v0 + b * h, u + c2 * h * .62, v0 + d * h, t, mat, col, n)
        u += h * (.42 if c == " " else .78)
    return u - u0


def _text_width(s, h):
    return sum(h * (.42 if c == " " else .78) for c in s) - h * .16


def _nrm(p, q):
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1
    return (dy / L, -dx / L)


def build(b, m, lod, r, P):
    CREAM = P.get("wall_color", C_CREAM)
    parts = {p["id"]: p for p in b.get("parts") or []}
    tow = parts.get("w516913634")
    tring = _ccw(tow["ring"]) if tow else _ccw(b["ring"])
    wings = [p for p in (b.get("parts") or []) if p["id"] != (tow or {}).get("id")]
    zg, z0 = b.zg, b.z0
    gv = zg - z0
    HT = (P.get("height") or b["height"]) - b["min_height"]
    ZT, ZP = zg + HT, zg + 10.0                          # tower parapet / podium roof
    NAME = P.get("name") or "АСТОРИЯ ГРАНД"
    tc = (sum(p[0] for p in tring) / len(tring), sum(p[1] for p in tring) / len(tring))
    tline = LineString([*tring, tring[0]])
    rows = int((ZT - 4.2 - (ZP + .6)) / 3.45)
    rv = lambda z: z - z0                                 # absolute z -> wall-local v (walls start at z0)
    swwing = min(wings, key=lambda p: sum(pt[0] for pt in p["ring"])) if wings else None

    def outer_wg(w):                                     # podium wall faces away from the tower
        return tline.distance(Point((w.p[0] + w.q[0]) / 2, (w.p[1] + w.q[1]) / 2)) > .4

    def face_of(wing, nvec, z1=ZP):
        """Longest outer face of a wing with the given outward normal."""
        wr = _ccw(wing["ring"])
        ws = [Wall(wr[i], wr[(i + 1) % len(wr)], z0, z1) for i in range(len(wr))]
        return max((w for w in ws if _nrm(w.p, w.q)[0] * nvec[0] + _nrm(w.p, w.q)[1] * nvec[1] > .9),
                   key=lambda w: w.L, default=None)

    if lod >= 2:
        for p in (b.get("parts") or [{"ring": b["ring"], "height": b["height"] - b["min_height"]}]):
            m.prism("flat", _ccw(p["ring"]), z0, zg + p["height"], color=CREAM)
        return

    # ---------------------------------------------------------------- tower
    if lod == 1:
        m.prism("concrete_panel", tring, z0, ZT, color=CREAM)
        for i in range(len(tring)):
            w = Wall(tring[i], tring[(i + 1) % len(tring)], z0, ZT)
            n = _nrm(w.p, w.q)
            if w.L > 28 or n[0] * .57 - n[1] * .822 > .9:
                for irow in range(rows):
                    m.panel("glass_curtain", w, 2.2, rv(ZP) + .6 + irow * 3.45 + .65, w.L - 4.4, 2.2, .02, TGLASS)
        m.box("concrete_panel", (tc[0], tc[1], ZT + 1.1), (10, 7, 2.6), color=CREAM)
        m.prism("plaster", _rect(tc, 6.5, .8, 0), ZT - .2, ZT + 1.5, color=WHITE)
        if swwing:
            fb1 = face_of(swwing, (-.82, -.572))
            if fb1: m.panel("sign", fb1, min(24.4, fb1.L - 8) - 6.5, gv + 4.4, 13, .45, .02, RED)
        for wg in wings:
            wr = _ccw(wg["ring"])
            for i in range(len(wr)):
                w = Wall(wr[i], wr[(i + 1) % len(wr)], z0, ZP)
                if w.L < 1.2 or not outer_wg(w): continue
                m.panel("plaster", w, 0, gv + 8.55, w.L, 1.45, .02, MINT)
                m.panel("glass_curtain", w, .5, gv + 4.6, w.L - 1.0, 2.3, .02, PGLASS)
                m.panel("glass_shop", w, .5, .3, w.L - 1.0, 3.2, .02, GLASS0)
        return
    for i in range(len(tring)):
        w = Wall(tring[i], tring[(i + 1) % len(tring)], z0, ZT)
        if w.L < 1.2: continue
        n = _nrm(w.p, w.q)
        grid = w.L > 28 or (n[0] * .57 - n[1] * .822 > .9)      # long faces + SE end
        op, glass = [], []
        if grid:
            zone = w.L - 4.4
            secs = [(2.2, zone)] if zone < 17 else [(2.2, (zone - 2.6) / 2), (2.2 + (zone + 2.6) / 2, (zone - 2.6) / 2)]
            for u0, L in secs:                                 # bay sections split by a mid pier
                nb = max(1, round(L / 1.9)); s = L / nb
                ww = min(1.4, s - .5)
                for irow in range(rows):
                    v = rv(ZP) + .6 + irow * 3.45
                    for jb in range(nb):
                        u = u0 + jb * s + (s - ww) / 2
                        op.append(Opening(u, v + .8, ww, 1.9, .30))
                        glass.append((u, v + .8, ww, 1.9))
            for irow in range(rows):                            # spandrel joint lines
                m.panel("concrete_panel", w, 0, rv(ZP) + .6 + irow * 3.45 + 2.95, w.L, .05, .02, GROOVE)
        else:
            v = .4
            while v < rv(ZT) - 4.6:                                 # grooved pier faces
                m.panel("concrete_panel", w, 0, v, w.L, .05, .02, GROOVE)
                v += .86
        nc = max(1, round(w.L / 2.4))                           # crown punched windows
        for jb in range(nc):
            u = w.L * (jb + .5) / nc - .45
            op.append(Opening(u, rv(ZT) - 3.3, .9, 1.2, .22))
            glass.append((u, rv(ZT) - 3.3, .9, 1.2))
        m.wall("concrete_panel", w, op, color=CREAM, reveal="metal", reveal_color=BRONZE)
        for u, v, wd, h in glass:
            m.panel("glass_curtain", w, u, v, wd, h, -.26, TGLASS)
    m.polygon("roof_bitumen", tring, ZT - .25, color="#7e7a72")
    m.box("concrete_panel", (tc[0], tc[1], ZT + 1.1), (10, 7, 2.6), rot=0, color=CREAM)
    # red name sign on a white roof plinth, facing both long axes
    lang = math.degrees(math.atan2(tring[2][1] - tring[1][1], tring[2][0] - tring[1][0]))
    cor = _rect(tc, 6.5, .8, lang)
    m.prism("plaster", cor, ZT - .2, ZT + 1.5, color=WHITE)
    for k in range(4):
        w = Wall(cor[k], cor[(k + 1) % 4], ZT - .2, ZT + 1.5)
        if w.L > 8:
            text(m, w, (w.L - _text_width(NAME, .95)) / 2, .3, NAME, .95, .09, "sign", RED, n=.06)

    # ---------------------------------------------------------------- podium wings
    for wg in wings:
        wr = _ccw(wg["ring"])
        for i in range(len(wr)):
            w = Wall(wr[i], wr[(i + 1) % len(wr)], z0, ZP)
            if w.L < 1.2: continue
            if not outer_wg(w): continue                       # shared with the tower shaft
            op = []
            nb = max(1, round(w.L / 3.2))
            for jb in range(nb):
                u = w.L * (jb + .5) / nb
                op.append(Opening(u - 1.3, .3, 2.6, 3.2, .20))
                m.panel("glass_shop", w, u - 1.3, .3, 2.6, 3.2, -.16, GLASS0)
                op.append(Opening(u - 1.1, gv + 4.6, 2.2, 2.3, .22))
                m.panel("glass_curtain", w, u - 1.1, gv + 4.6, 2.2, 2.3, -.20, PGLASS)
                m.block("leaf", w, u - .8, gv + 4.15, 1.6, .35, 0, .30, LEAF)
            m.panel("concrete_panel", w, 0, gv + 4.05, w.L, .55, .04, CREAM)      # slab band
            m.panel("plaster", w, 0, gv + 8.55, w.L, 1.45, .02, MINT)             # parapet band
            v = 1.35
            while v < w.L - .2:                                                # ribs
                m.panel("plaster", w, v, gv + 8.55, .07, 1.45, .06, MINT_D)
                v += 1.35
            m.block("plaster", w, 0, gv + 9.85, w.L, .18, 0, .10, MINT_D)        # cap rail
            v = 3.35
            while v < w.L - 1:                                                 # trapezoid tabs
                m.quad("plaster", w.at(v - .5, gv + 10.03, .06), w.at(v + .5, gv + 10.03, .06),
                       w.at(v + .72, gv + 10.42, .06), w.at(v - .72, gv + 10.42, .06), MINT_D)
                v += 6.7
            m.wall("concrete_panel", w, op, color=CREAM)
        m.polygon("roof_bitumen", wr, ZP - .15, color="#9a968c")

    # ---------------------------------------------------------------- entrance + tenants
    if not swwing: return
    fb = face_of(swwing, (-.82, -.572))
    fc = face_of(swwing, (.57, -.822))
    uc = min(24.4, fb.L - 8) if fb else 24.4
    if fb:
        m.block("concrete_panel", fb, uc - 6.5, gv + 4.35, 13, .5, 0, 3.4, TAN)          # canopy
        n = _nrm(fb.p, fb.q)
        w2 = Wall((fb.p[0] + 3.42 * n[0], fb.p[1] + 3.42 * n[1]),
                  (fb.q[0] + 3.42 * n[0], fb.q[1] + 3.42 * n[1]), z0, ZP)
        text(m, w2, uc - _text_width(NAME, .36) / 2, gv + 4.42, NAME, .36, .05, "sign", WHITE, n=.02)
        for k in range(5):                                                             # five stars
            u, v = uc - 1.2 + .6 * k, gv + 5.75
            m.quad("sign", fb.at(u, v + .09, .03), fb.at(u + .09, v, .03), fb.at(u, v - .09, .03), fb.at(u - .09, v, .03), WHITE)
        text(m, fb, uc - _text_width("HOTEL", .42) / 2, gv + 5.10, "HOTEL", .42, .06, "sign", WHITE, n=.03)
        m.panel("glass_shop", fb, uc - 3.0, .3, 6.0, 3.2, -.15, GLASS0)                # entrance doors
        for k in range(4):
            m.block("concrete_panel", fb, uc - 3.0 + 2.0 * k - .06, .3, .12, 3.2, -.16, -.02, TAN)
        for su in (-7.3, 7.3, -11.6, 11.6):                                            # blue columns
            px, py = fb.at(uc + su, 0, .42)[:2]
            h = gv + 8.55 - z0
            m.box("plastic", (px, py, z0 + h / 2), (.75, .75, h), rot=fb.angle, color=BLUE)
            for bz in (2.6, 5.0, 7.4):
                m.box("plastic", (px, py, gv + bz), (.80, .80, .22), rot=fb.angle, color=WHITE)
        if fb.L > 46:
            m.panel("plaster", fb, 39.5, gv + 5.5, 7.5, .55, .03, DARK)
            text(m, fb, 40.0, gv + 5.60, "DJANAM SKY CLUB", .32, .05, "sign", WHITE, n=.06)
    if fc and fc.L > 5:
        m.panel("plaster", fc, fc.L / 2 - 2.5, gv + 3.3, 5.0, .6, .03, DARK)
        text(m, fc, fc.L / 2 - _text_width("OLIGARCH", .34) / 2, gv + 3.42, "OLIGARCH", .34, .05, "sign", WHITE, n=.06)


def _rect(c, a, b, ang):
    """Axis-aligned-rotated rectangle corners: half-length a along ang, half-width b."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return [(c[0] + u * ca - v * sa, c[1] + u * sa + v * ca) for u, v in ((-a, -b), (a, -b), (a, b), (-a, b))]