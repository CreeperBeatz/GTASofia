"""Арена Младост (Arena Mladost) - бизнес / развлекателен център в Бизнес парк „София",
ж.к. Младост 4 (data: 4 етажа, 14.9 m, kind=commercial, name:en "Arena Mladost").

Неточна снимка няма, така че форматът следва данните и духа на една early-2000s бизнес-паркова
сграда: ниска плоча със стъпаловиден план и закръглен ъгел на юг, светли плочи/мазилка по
фасадите, ленти прозорци на трите горни етажа, стъклен партер с тъмни стоманени пилони,
двуетажен стъклен атриум- вход с cantilever корниз и голяма табела „АРЕНА МЛАДОСТ" с бели
главки върху тъмносиня fascia; плосък покрив с парупет и климатични инсталации. Теренът пада
~3 m на югоизток: бетонен цокъл е открит на юг/изток, на източния приченkapak има външно
стълбище към вторичен вход.

Params: wall_color, wall_color2 (стъкло), roof_color, accent.
"""
import math
import numpy as np
from ks import Wall, ground, rng
from parts.roofs import flat_roof
from parts.clutter import vent

# ---- colours: light composite panels, dark steel, blue-grey glass, navy sign
PANEL = "#c8c3b7"
PANEL2 = "#b1aca0"
BAND = "#8e8a80"
STEEL = "#4a4f55"
GLASS = "#4f5f69"          # ribbon glass, a touch darker than the panels for contrast
GLASS2 = "#4a5a64"
GLASS3 = "#536470"
REFL = "#667883"           # the odd pane catching the sky
KICK = "#42474d"           # dark kick band under the shopfront glass
PLINTH = "#98948c"
SILL = "#aba79e"
SIGNBG = "#25384d"
WHITE = "#f2f1ec"
CONC = "#a8a49c"
CONC2 = "#9b978f"
FL = 3.725                    # floor height (14.9 / 4)


# ---------------------------------------------------------------- block letters (Cyrillic caps)
GLY = {
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 3, 4, 4)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 4, 4, 5)],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4.6, 4), (1, 0, 5, 1)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 5, 2, 7), (3, 5, 4, 7), (2, 3, 3, 5)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "О": [(0, 6, 5, 7), (0, 0, 5, 1), (0, 1, 1, 6), (4, 1, 5, 6)],
    "С": [(0, 6, 5, 7), (0, 1, 1, 6), (0, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "Л": [(0, 6, 5, 7), (0, 0, 1, 6), (4, 0, 5, 6)],
}
GLYW = {c: 5 for c in GLY}


def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def _prism(m, mat, w, q, n0, n1, color):
    """Closed solid prism of a CCW (u,v) polygon extruded n0..n1 out of the wall."""
    out = [w.at(a, b, n1) for a, b in q]
    inn = [w.at(a, b, n0) for a, b in q]
    n = len(q)
    for i in range(1, n - 1):
        m.tri(mat, np.array([out[0], out[i], out[i + 1]]), None, color)
    for i in range(1, n - 1):
        m.tri(mat, np.array([inn[0], inn[i + 1], inn[i]]), None, color)
    for i in range(n):
        j = (i + 1) % n
        ao, bo, ai, bi = np.array(out[i]), np.array(out[j]), np.array(inn[i]), np.array(inn[j])
        du, dv = q[j][0] - q[i][0], q[j][1] - q[i][1]
        L = math.hypot(du, dv) or 1.0
        du, dv = dv / L, -du / L
        des = np.array([w.d[0] * du, w.d[1] * du, dv])
        nrm = np.cross(bo - ao, bi - ao)
        m.quad(mat, *(ao, bo, bi, ai) if nrm @ des > 0 else (ai, bi, bo, ao), color)


def block_text(m, w, u, v, text, h, color, n=0.0, mat="flat", depth=.10, flat=False):
    s = h / 7.0
    for ch in text:
        g = GLY.get(ch)
        if g:
            for (u0, v0, u1, v1) in g:
                if flat:
                    m.panel(mat, w, u + u0 * s, v + v0 * s, (u1 - u0) * s, (v1 - v0) * s, n, color)
                else:
                    q = _quad_ccw([(u + a * s, v + b * s) for a, b in
                                   ((u0, v0), (u1, v0), (u1, v1), (u0, v1))])
                    _prism(m, mat, w, q, n, n + depth, color)
        u += (GLYW.get(ch, 4) + 1.2) * s


def text_width(text, h):
    s = h / 7.0
    return sum((GLYW.get(c, 4) + 1.2) for c in text) * s - 1.2 * s


# ---------------------------------------------------------------- build
def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    n_e = len(ring)
    zg, z0, z1 = b.zg, b.z0, b.z1
    levels = max(1, int(b.levels or 4))
    panel = P.get("wall_color") or PANEL
    glass = P.get("wall_color2") or GLASS
    accent = P.get("accent") or SIGNBG
    vg = zg - z0
    rp = rng(b.id, "panes")
    RPANE = (GLASS, GLASS2, GLASS3)
    ROUND = set(range(13, 19))          # the rounded corner: full-height glass facets
    ENT_E, ENT_AT = 12, None            # main entrance on the south facade at ground level
    for e in (b.entrances or []):
        if e.get("edge") == ENT_E:
            ENT_AT = e.get("at")

    if lod == 2:
        m.prism("flat", ring, z0, z1, top_color=P.get("roof_color") or "#8f9aa0", color=panel)
        return

    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        w = Wall(p, q, z0, z1)
        L = w.L
        # ---- panel wall, concrete plinth over the buried part
        m.wall("plaster", w, [], color=panel)
        if L <= 1.2:
            continue
        m.panel("plaster", w, 0, 0, L, vg, .05, PLINTH)
        m.panel("concrete", w, 0, vg - .18, L, .20, .07, SILL)
        rnd = i in ROUND
        if rnd:
            # ---- rounded corner: full-height glass curtain, glazed floor by floor so the
            # viewer's per-cell glass jitter stays inside one pane instead of spanning facets
            for f in range(levels):
                zf = vg + f * FL
                m.panel("car_glass", w, .08, zf + .12, L - .16, FL - .24, .04,
                        REFL if rp.random() < .10 else rp.choice(RPANE))
            nb = max(1, int(L // 1.6))
            for k in range(nb + 1):
                u = min(max(k * L / nb, .06), L - .06)
                m.panel("metal_dark", w, u - .05, vg, .10, z1 - 1.0 - zg, .12, STEEL) if lod == 1 else \
                    m.block("metal_dark", w, u - .05, vg, .10, z1 - 1.0 - zg, 0, .12, STEEL)
            for f in range(1, levels):                          # steel band at every floor line
                m.panel("metal_dark", w, 0, vg + f * FL - .12, L, .24, .12, STEEL)
        else:
            # ground floor: shopfront glazing with steel piers, kick band, transom and doors
            m.panel("car_glass", w, .3, vg + .15, L - .6, 3.2, .04, glass)
            nbg = max(2, round(L / (3.0 if lod == 0 else 3.6)))
            for k in range(nbg + 1):
                u = min(max(k * L / nbg, .09), L - .09)
                m.panel("metal_dark", w, u - .09, vg, .18, 3.45, .10, STEEL) if lod == 1 else \
                    m.block("metal_dark", w, u - .09, vg, .18, 3.45, 0, .10, STEEL)
            m.panel("metal_dark", w, 0, vg + 3.45, L, .55, .12, BAND) if lod == 1 else \
                m.block("metal_dark", w, 0, vg + 3.45, L, .55, 0, .12, BAND)
            if lod == 0:
                m.panel("flat", w, 0, vg, L, .30, .05, KICK)               # kick band
                m.panel("metal_dark", w, 0, vg + 2.55, L, .06, .06, STEEL)  # transom line
                if i != ENT_E:                                             # the atrium is the entrance here
                    ndo = max(1, int(L // 10.))
                    for k in range(ndo):
                        u = L * (k + .5) / ndo
                        m.panel("car_glass", w, u - .95, vg + .32, 1.9, 2.2, .07, "#7e8d86")   # lit lobby behind glass
                        m.panel("metal_dark", w, u - 1.03, vg + .30, .08, 2.26, .09, STEEL)
                        m.panel("metal_dark", w, u + .95, vg + .30, .08, 2.26, .09, STEEL)
                        m.panel("metal_dark", w, u - 1.03, vg + 2.48, 2.06, .08, .09, STEEL)
            # upper floors: ribbon window per floor, glazed bay by bay
            for f in range(1, levels):
                zf = vg + f * FL
                m.panel("flat", w, 0, zf + .78, L, .09, .06, "#3a3f45")     # sill shadow line
                nbay = max(1, int((L - .6) // (1.55 if lod == 0 else 2.6)))
                bwid = (L - .6) / nbay
                for k in range(nbay):
                    # every 8th bay is real "glass" (lit at night); the rest car_glass so the
                    # viewer's per-cell glass jitter does not checkerbomb the facade
                    mat = "glass" if k % 8 == 3 else "car_glass"
                    m.panel(mat, w, .3 + k * bwid + .05, zf + .85, bwid - .10, 1.75, .04,
                            REFL if rp.random() < .08 else rp.choice(RPANE))
                for k in range(nbay + 1):
                    u = min(max(.3 + k * bwid, .09), L - .09)
                    m.panel("metal_dark", w, u - .05, zf + .85, .10, 1.75, .10, STEEL) if lod == 1 else \
                        m.block("metal_dark", w, u - .05, zf + .85, .10, 1.75, 0, .10, STEEL)
                if lod == 0:
                    m.panel("plaster", w, 0, zf + 2.6, L, min(FL - 2.6, z1 - .95 - z0 - (zf + 2.6)), .05, PANEL2)
        # ---- cornice band at the parapet
        m.panel("metal_dark", w, 0, z1 - .95 - z0, L, .95, .12, STEEL) if lod == 1 else \
            m.block("metal_dark", w, 0, z1 - .95 - z0, L, .95, 0, .12, STEEL)

    # ---- main entrance: two-storey glass atrium on the south facade (edge 12)
    if lod < 2:
        w = Wall(ring[ENT_E], ring[(ENT_E + 1) % n_e], z0, z1)
        eu = min(max(ENT_AT if ENT_AT is not None else w.L / 2, 4.0), w.L - 4.0)
        g = ground(*w.at(eu, 0)[:2])
        wide, hh = 8.0, 2 * FL + .3
        m.panel("glass_curtain", w, eu - wide / 2, vg, wide, hh, .06, GLASS2)
        nb = 5 if lod == 0 else 3
        for k in range(nb + 1):
            u = eu - wide / 2 + k * wide / nb
            m.block("metal_dark", w, u - .06, vg, .12, hh, .02, .14, STEEL)
        for f in range(1, 3):
            m.block("metal_dark", w, eu - wide / 2, vg + f * FL - .25, wide, .12, .02, .14, STEEL)
        m.panel("car_glass", w, eu - 1.1, vg + .05, 1.05, 2.5, .10, "#39434b")
        m.panel("car_glass", w, eu + .05, vg + .05, 1.05, 2.5, .10, "#39434b")
        m.block("concrete", w, eu - wide / 2 - 1.0, vg + 3.6, wide + 2.0, .18, 0, 2.6, "#b3afa6")  # canopy
        if lod == 0:
            drop = vg - (g - z0)
            if drop > .15:
                ns = max(1, int(round(drop / .16)))
                for k in range(ns):
                    za = z0 + (g - z0) + drop * (k + 1) / ns
                    m.box("concrete", tuple(np.asarray(w.at(eu, 0, .5))[:2]) + (za - drop / ns / 2 - .08,),
                          (3.4, .35, drop / ns + .16), w.angle, CONC, bottom=False)
        # ---- the name sign above the entrance
        txt = "АРЕНА МЛАДОСТ"
        h = 1.15
        tw = text_width(txt, h)
        m.block("flat", w, eu - tw / 2 - .9, vg + 4.35, tw + 1.8, h + .8, .02, .18, accent)
        block_text(m, w, eu - tw / 2, vg + 4.75, txt, h, WHITE,
                   .21 if lod == 0 else .22, depth=.09, flat=(lod == 1))
        # ---- secondary entrance + stair on the east wing (edge 3, road side)
        w3 = Wall(ring[3], ring[4], z0, z1)
        u3 = w3.L / 2
        g3 = ground(*w3.at(u3, 0)[:2])
        drop3 = vg - (g3 - z0)
        if drop3 > .8:
            ns = max(2, int(round(drop3 / .17)))
            run = .30
            u0 = u3 - ns * run
            for k in range(ns):
                za = g3 + drop3 * (k + 1) / ns
                zp = g3 + drop3 * k / ns
                a, b2 = w3.at(u0 + run * k, 0, .25), w3.at(u0 + run * (k + 1), 0, .25)
                c, d = w3.at(u0 + run * (k + 1), 0, 1.65), w3.at(u0 + run * k, 0, 1.65)
                m.quad("concrete", (*a[:2], za), (*b2[:2], za), (*c[:2], za), (*d[:2], za), CONC)
                m.quad("concrete", (*b2[:2], zp), (*b2[:2], za), (*c[:2], za), (*c[:2], zp), CONC2)
                m.quad("concrete", (*a[:2], zp), (*a[:2], za), (*b2[:2], za), (*b2[:2], zp), CONC2)
                m.quad("concrete", (*a[:2], zp), (*d[:2], zp), (*d[:2], za), (*a[:2], za), CONC2)
                m.quad("concrete", (*a[:2], g3 - .4), (*a[:2], za), (*d[:2], za), (*d[:2], g3 - .4), CONC2)
                m.quad("concrete", (*b2[:2], g3 - .4), (*b2[:2], za), (*c[:2], za), (*c[:2], g3 - .4), CONC2)
            m.block("concrete", w3, u3 - .1, (g3 - z0) - .12, 2.0, .12, .25, 1.65, "#aaa69d")
            m.panel("car_glass", w3, u3 - .95, vg + .02, 1.9, 2.45, .14, GLASS2)
            m.block("concrete", w3, u3 - 1.2, vg + 2.7, 2.4, .14, 0, 1.8, "#b3afa6")
        # ---- downpipes on three corners
        if lod == 0:
            for i in (2, 7, 10):
                wd = Wall(ring[i], ring[(i + 1) % n_e], z0, z1)
                u = wd.L - .3
                m.tube("metal", [wd.at(u, .2, .10), wd.at(u, z1 - .5 - z0, .10)], .07,
                       sides=6, color=STEEL)

    # ---- roof: cool deck, dark zinc fascia over the plaster parapet
    flat_roof(m, b, z1, lod, rng(b.id, "arena"), parapet=.5,
              color=P.get("roof_color") or "#6e747a")
    if lod < 2:
        for p, q in zip(ring, ring[1:] + ring[:1]):
            wf = Wall(p, q, z0, z1)
            m.panel("metal_dark", wf, 0, z1 - z0 - .02, wf.L, .46, .18, "#43474c")
    if lod == 0:
        from shapely.geometry import Point
        q = b.poly().buffer(-4.0)
        c = q.representative_point()
        rr = rng(b.id, "ar")
        for k, off in enumerate(((-22, -12), (10, 6), (30, -14), (-6, 16))):
            x, y = c.x + off[0], c.y + off[1]
            if not q.contains(Point(x, y)):
                continue
            m.box("roof_metal", (x, y, z1 + .95), (3.8, 2.4, 1.9), rr.uniform(0, 30), "#9aa0a4")
            m.box("metal_dark", (x, y, z1 + 1.96), (4.0, 2.6, .12), 0, "#7e8489")
            vent(m, x + 2.6, y - 1.2, z1, rng(b.id, "vent", k), lod)