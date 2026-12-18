"""НЧ „Роден край - 1931“ (w167324950, ул. Попчево 20): the village reading-house.

A single-storey 1931 chitalishte, the big hall-plan kind: a 21 x 20 m whitewashed
cream-plaster box on a grey stone plinth under a wide hipped terracotta-tile roof.
The Popchevo street front (edge 1, the near side) carries a row of tall windows
with plaster lintel heads, corner pilasters, a white cornice with small dentils
under the eaves, and in the middle a projecting portal: plaster pilasters, an
entablature, recessed dark-green double doors with a fanlight, steps down to the
concrete apron. The club name is painted in dark-red block letters on the frieze
above the entablature. One Bulgarian flag on a pole by the entrance. Side and
rear walls: a regular grid of tall windows. Hipped roof 23 degrees, 70 cm
overhang, one chimney.

Params: wall_color, roof_color, height."""
import math
import numpy as np
from shapely.geometry import Polygon, Point
from ks import Wall, Opening, ground, rng
from arch.utility import _ccw, _weather, _tint
from parts.windows import window, GLASS
from parts.clutter import downpipe, wall_lamp
from parts.roofs import _prep, _roof_geom, _ridge_segs, _merge_segs, _minplane

WALL = "#e3dcc8"          # whitewashed cream plaster, sun-faded
PLINTH = "#96907f"        # grey stone base
TRIM = "#efeada"          # white cornice, pilasters, lintel heads, dentils
ROOF = "#9a4f3a"          # terracotta tile
APRON = "#9b968b"
DOORG = "#3f5347"         # dark green door leaves
LETTER = "#7c352b"        # dark red painted letters
STEP = "#aca89e"
PILASTER = "#eae3cf"      # corner pilasters, a shade lighter than the wall
FLAG = ("#e8e6e0", "#2f7d52", "#b03a30")

FRONT = 1                 # the Popchevo street front (ring edge 1)
WW, WH = 1.35, 2.15       # tall front windows
SILL = .95                # above the floor line (b.zg)
PORT_W = 2.0              # door opening width
PORT_U = None             # set from the wall length: middle bay centre
ENT_W = 3.0               # portal overall width

# ------------------------------------------------------------------ block letters
# Glyphs on a 5 x 7 unit grid (baseline y=0), stroke 1; copied into this standalone
# file. A stroke is a rect (x0,y0,x1,y1) or a list of 3-4 CCW points.
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (0, 6, 5, 7), (1, 3, 4, 4)],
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
    "Л": [[(1.4, 7), (0.1, 0), (1.4, 0), (2.6, 7)], (0.9, 6, 5, 7), (4, 0, 5, 7)],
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
    "Ю": [(0, 0, 1, 7), (0, 3, 1.6, 4), (2.6, 6, 5, 7), (2.6, 0, 3.6, 7), (4, 4.5, 5, 6.5), (4, 0.5, 5, 2.5), (2.6, 0, 5, 1)],
    "Я": [(4, 0, 5, 7), (1, 6, 5, 7), (0, 3, 1, 7), (0, 0, 1, 3), (1, 3, 4, 4)],
    "1": [(2, 0, 3, 7), [(2, 5.6), (2, 7), (0.8, 5.8)]],
    "3": [(0, 6, 5, 7), (2, 3, 5, 6), (1, 0, 4, 1), (4, 0, 5, 3), (4, 3, 5, 4)],
    "9": [(1, 6, 5, 7), (0, 0, 1, 6), (1, 0, 4, 1), (4, 1, 5, 3), (1, 3, 4, 4)],
    "„": [(0, 0, 1, 2.2), (2.6, 0, 3.6, 2.2)],
    "\"": [(0, 4.8, 1, 7), (2.6, 4.8, 3.6, 7)],
    "–": [(0, 3, 5, 4)],
    ".": [(0, 0, 1.2, 1.2)],
}
GL["C"] = GL["С"]
GL["B"] = GL["В"]
GL["P"] = GL["Р"]
GL["K"] = GL["К"]
GL["M"] = GL["М"]
GL["O"] = GL["О"]
GL["E"] = GL["Е"]
GL["A"] = GL["А"]
GL["H"] = GL["Н"]
ADV = 6.0


def sign_width(s, h):
    return sum(3.0 if c == " " else 2.6 if c == "." else ADV for c in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.05):
    """Flat block Cyrillic letters on a wall at offset n. u, v = lower-left."""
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


NAME = 'НЧ „РОДЕН КРАЙ" – 1931'


def _patches(m, w, r, color, ops, v0):
    """Broad sun-faded / re-plastered patches: a few large soft quads, never over an opening."""
    if w.L < 2.4 or w.H < 2.:
        return

    def hit(u, v, pw, ph):
        return any(not (u + pw < o.u or u > o.u + o.w or v + ph < o.v or v > o.v + o.h) for o in ops)
    for _ in range(r.randint(2, 4)):
        pw = r.uniform(1.2, 3.2)
        ph = r.uniform(.8, min(2.2, w.H - v0 - .8))
        pu = r.uniform(.2, max(.3, w.L - .2 - pw))
        pv = r.uniform(v0 + .3, max(v0 + .4, w.H - .6 - ph))
        if hit(pu, pv, pw, ph):
            continue
        m.quad("plaster", w.at(pu, pv, .025), w.at(pu + pw, pv, .025),
               w.at(pu + pw, pv + ph, .025), w.at(pu, pv + ph, .025),
               _tint(color, r.choice([.95, .97, 1.04, 1.06, .92])))


def _steps(m, w, u, ww, gw, lod):
    """Steps (or a landing when the ground is flush) from ground up to floor level."""
    p = w.at(u, 0, 1.2)
    d = gw - (ground(p[0], p[1]) - w.z0)              # floor-to-ground drop, m
    if d < .06:
        m.block("concrete", w, u - ww / 2 - .2, gw - .10, ww + .4, .14, 0, 1.45, STEP)
        return
    if lod:
        m.block("concrete", w, u - ww / 2 - .2, gw - d - .1, ww + .4, d + .12, 0, 1.4, STEP)
        return
    nst = max(2, math.ceil(d / .17))
    h = d / nst
    t = .34
    for k in range(nst):                              # k=0: top tread nearest the door
        vt = gw - (k + 1) * h
        wd = ww + .5 - .22 * k
        m.block("concrete", w, u - wd / 2, gw - d - .12, wd, vt - (gw - d - .12),
                k * t, (k + 1) * t, STEP)


def _flagpole(m, w, u, n, hgt):
    """Ground flagpole on the apron, tricolour hanging from the top."""
    p = w.at(u, 0, n)
    gz = ground(p[0], p[1])
    top = gz + hgt
    m.tube("metal", [(p[0], p[1], gz - .3), (p[0], p[1], top)], .045, 6, "#8f8c84")
    E = np.array([w.d[0], w.d[1], 0.])
    for k in range(3):
        za = top - .05 - .26 * k
        zb = za - .25
        m.quad("fabric", (p[0], p[1], za), (p[0] + E[0] * .85, p[1] + E[1] * .85, za - .05),
               (p[0] + E[0] * .85, p[1] + E[1] * .85, zb - .05), (p[0], p[1], zb), color=FLAG[k])


def _walls(b):
    """(edge record or None, Wall) for the outline; every Wall faces outwards."""
    R = _ccw(b.ring)
    E = {e["i"]: e for e in b.edges or []}
    for i in range(len(R)):
        yield E.get(i), Wall(R[i], R[(i + 1) % len(R)], b.z0, b.z1)


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    R = _ccw(b.ring)
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or WALL
    rc = P.get("roof_color") or ROOF
    v0 = zg - z0                        # floor line in wall coords
    H = z1 - z0
    n_ring = len(R)
    r_tiles = rng(b.id, "tiles")        # roof tones, tile patches, wall patches, chimney:
                                        # independent of the lod draw order, same every run

    if lod == 2:
        m.prism("flat", R, z0, z1, [], color=wc, top_mat="flat", top_color=rc)
        return

    ws = list(_walls(b))
    # the street front and its middle bay
    fw = ws[FRONT][1]
    uc = fw.L / 2

    for i, (e, w) in enumerate(ws):
        if w.L < .4:
            continue
        party = e is not None and e["party"] > .5
        is_front = (i == FRONT) and not party
        ops, wins = [], []
        if (not party) and w.L >= 1.2:
            if is_front:
                nb = max(5, round(w.L / 2.9))         # 7 bays: the middle one is the portal
                s = w.L / nb
                mid = nb // 2
                for k in range(nb):
                    if k == mid:
                        continue
                    cu = (k + .5) * s
                    u = cu - WW / 2
                    if u < .35 or u + WW > w.L - .35:
                        continue
                    wins.append((u, v0 + SILL, WW, WH))
                    if lod == 0:
                        ops.append(Opening(u, v0 + SILL, WW, WH, .16))
            else:
                nb = max(1, round(w.L / 3.2))
                s = w.L / nb
                ww = min(1.35, s - 1.0)
                if ww >= .8:
                    for k in range(nb):
                        u = k * s + (s - ww) / 2
                        if u < .3 or u + ww > w.L - .3:
                            continue
                        wins.append((u, v0 + SILL - .1, ww, 2.3))     # tall side windows, like the front
                        if lod == 0:
                            ops.append(Opening(u, v0 + SILL - .1, ww, 2.3, .16))
        if is_front:
            ops.append(Opening(uc - PORT_W / 2, v0, PORT_W, 2.5, .2))
        m.wall("plaster" if lod == 0 else "flat", w, ops, wc)

        for (u, sv, ww, wh) in wins:
            if lod == 0:
                style = "white" if r.random() < .7 else "old"
                window(m, w, u, sv, ww, wh, 0, style, r, sill=True, blind=r.random() < .15)
                if is_front:
                    # plaster lintel head over every street-front window
                    m.block("concrete", w, u - .10, sv + wh, ww + .20, .12, -.02, .06, TRIM)
                    m.block("concrete", w, u - .16, sv - .05, ww + .32, .05, -.02, .08, _tint(TRIM, .93))
            else:
                m.panel("glass", w, u, sv, ww, wh, .02, GLASS)

        if lod == 0 and not party:
            # grey plinth, split around the portal
            gaps = [(uc - 1.9, uc + 1.9)] if is_front else []
            segs, u = [], 0.0
            for (g0, g1) in sorted(gaps):
                if g0 > u:
                    segs.append((u, g0))
                u = max(u, g1)
            if u < w.L:
                segs.append((u, w.L))
            for (u0, u1) in segs:
                m.block("stone", w, u0, 0, u1 - u0, v0 + .5, 0, .05, PLINTH)
            # white cornice under the eaves, slim so the wall does not read as a blank board
            m.block("concrete", w, 0, H - .22, w.L, .22, -.02, .09, TRIM)
            if is_front:
                # small dentil blocks under the cornice + painted name zone stays clear
                nd = max(2, int(w.L / .85))
                for k in range(nd):
                    cu = (k + .5) * w.L / nd
                    if abs(cu - uc) < ENT_W / 2 + .25:
                        continue
                    m.block("concrete", w, cu - .09, H - .44, .18, .16, -.01, .11, TRIM)
            _weather(m, w, r, wc, zg, tuple(ops))
            _patches(m, w, r_tiles, wc, tuple(ops), v0)
        if lod == 0 and not party and w.L > 5 and r.random() < .55:
            downpipe(m, w, r.choice([.2, w.L - .3]), .1, H - .4, 0)

    # ---- corner pilasters: slightly lighter strips on the four corners
    if lod == 0:
        for i in range(n_ring):
            p, q = np.array(R[i], float), np.array(R[(i + 1) % n_ring], float)
            pp = np.array(R[(i - 1) % n_ring], float)
            w1 = Wall(p, q, z0, z1)
            d1 = (q - p) / (np.linalg.norm(q - p) or 1)
            a = w1.at(.12, v0 + .5, .03)
            b2 = w1.at(.12 + .5, v0 + .5, .03)
            c = w1.at(.12 + .5, H - .34, .03)
            d = w1.at(.12, H - .34, .03)
            m.quad("plaster", a, b2, c, d, PILASTER)

    # ---- entrance portal on the street front (lod 0 and 1; lod 2 is massing only)
    if lod <= 1:
        m.block("concrete", fw, uc - 1.5, v0, .42, 2.72, 0, .14, TRIM)          # pilasters
        m.block("concrete", fw, uc + 1.08, v0, .42, 2.72, 0, .14, TRIM)
        m.block("concrete", fw, uc - ENT_W / 2, v0 + 2.72, ENT_W, .34, 0, .18, TRIM)   # entablature
        m.block("concrete", fw, uc - ENT_W / 2 - .06, v0 + 3.06, ENT_W + .12, .10, 0, .22, _tint(TRIM, .9))
        if lod == 0:
            # recessed doors with a fanlight, door furniture, lamps
            m.panel("door", fw, uc - 1.0, v0, 1.0, 2.3, -.16, _tint(DOORG, 1.05))
            m.panel("door", fw, uc, v0, 1.0, 2.3, -.16, DOORG)
            m.block("metal_dark", fw, uc - .03, v0, .06, 2.3, -.17, -.09, "#2c3d33")
            m.block("metal_dark", fw, uc - 1.05, v0 + 2.3, 2.1, .10, -.17, -.09, "#37493e")
            m.panel("glass", fw, uc - 1.0, v0 + 2.40, 2.0, .30, -.16, GLASS)
            for sx in (-.14, .08):
                m.block("metal_dark", fw, uc + sx, v0 + .95, .05, .32, -.15, -.08, "#8e8b83")
            wall_lamp(m, fw, uc - 1.95, v0 + 2.45, r, 0)
            wall_lamp(m, fw, uc + 1.85, v0 + 2.45, r, 0)
        else:
            m.panel("door", fw, uc - .95, v0, .95, 2.3, .02, _tint(DOORG, 1.1))
            m.panel("door", fw, uc, v0, .95, 2.3, .02, DOORG)
        # the club name painted straight onto the plaster above the entablature
        tw = sign_width(NAME, .34)
        if uc - tw / 2 > .3 and uc + tw / 2 < fw.L - .3:
            sign_text(m, fw, uc - tw / 2, v0 + 3.32, .34, NAME, LETTER, .05)
        _steps(m, fw, uc, PORT_W + .4, v0, lod)
        _flagpole(m, fw, uc - 3.2, 2.6, 5.4)

    # ---- ground: concrete apron all round
    if lod == 0:
        m.drape("concrete", Polygon(R).buffer(.95), .13, 2.0, APRON)

    # ---- roof. lod 0: the tile roof built here (the part's single-colour planes read as one
    # plastic sheet): per-face tile tones, weathered tile patches, ridge and hip covers a shade
    # under the field, a gutter band and one muted plaster chimney. lod 1: the same hipped
    # planes minus the small parts (the part's stepped-lod1 rings do not tile this plan).
    t = math.tan(math.radians(23))
    geom = _roof_geom(_prep(Polygon(R)), z1, t, .7)
    if lod == 1:
        if geom:
            G, C = geom["G"], geom["C"]
            for poly, i in geom["faces"]:
                m.shape("roof_tile", poly, lambda xs, ys, i=i: C[i] + G[i, 0] * xs + G[i, 1] * ys, rc)
            for i in range(n_ring):                    # fascia strip closing the lifted-eave gap
                p, q = R[i], R[(i + 1) % n_ring]
                m.quad("wood", (*p, z1), (*q, z1), (*q, z1 + .31), (*p, z1 + .31), _tint(rc, .55))
        else:
            m.polygon("roof_tile", R, z1, [], rc)
    elif geom:
        G, C = geom["G"], geom["C"]
        tones = [rc, _tint(rc, 1.07), _tint(rc, .94), _tint(rc, 1.12)]
        for poly, i in geom["faces"]:                  # each face a slightly different tile batch
            m.shape("roof_tile", poly, lambda xs, ys, i=i: C[i] + G[i, 0] * xs + G[i, 1] * ys,
                    r_tiles.choice(tones))
        # weathered tile patches: small lighter / darker rectangles lying 3 cm on each face
        for poly, i in geom["faces"]:
            g = np.array(G[i], float)
            a = g / (np.linalg.norm(g) or 1)           # up-slope direction in plan
            u = np.array([-a[1], a[0]])                # along the eave
            x0, y0, x1, y1 = poly.bounds
            for _ in range(min(16, max(4, int(poly.area / 6)))):
                q = np.array([r_tiles.uniform(x0, x1), r_tiles.uniform(y0, y1)])
                if not poly.buffer(-.45).contains(Point(q)):
                    continue
                ln, wd = r_tiles.uniform(.7, 1.7), r_tiles.uniform(.35, .65)
                b0 = q - u * ln / 2 - a * wd / 2
                cs = [b0, b0 + a * wd, b0 + u * ln + a * wd, b0 + u * ln]      # CCW -> faces up
                m.quad("roof_tile", (*cs[0], C[i] + G[i] @ cs[0] + .03), (*cs[1], C[i] + G[i] @ cs[1] + .03),
                       (*cs[2], C[i] + G[i] @ cs[2] + .03), (*cs[3], C[i] + G[i] @ cs[3] + .03),
                       _tint(rc, r_tiles.choice([.8, .88, 1.12, 1.2])))
        # soffit under the overhang band
        band = geom["Q"].difference(Polygon(R))
        if not band.is_empty:
            m.shape("wood", band, lambda xs, ys: _minplane(geom, xs, ys) - .13, _tint(rc, .55), up=False)
        # gutter band around the eave ring, 0.7 m out from the wall
        ring = list(np.asarray(geom["Q"].exterior.simplify(.05).coords)[:-1])
        for k in range(len(ring)):
            p, q = ring[k], ring[(k + 1) % len(ring)]
            m.quad("metal_dark", (*p, z1 + .01), (*q, z1 + .01), (*q, z1 + .28), (*p, z1 + .28), "#66696d")
        for i in range(n_ring):                        # fascia strip at the wall
            p, q = R[i], R[(i + 1) % n_ring]
            m.quad("wood", (*p, z1), (*q, z1), (*q, z1 + .31), (*p, z1 + .31), _tint(rc, .55))
        # ridge and hip tile covers, one shade under the field tiles
        for p0, p1, i in _merge_segs(_ridge_segs(geom)):
            m.sweep("roof_tile", [(-.15, -.03), (0, .16), (.15, -.03)], [p0, p1],
                    z=lambda xs, ys, i=i: C[i] + G[i, 0] * xs + G[i, 1] * ys - .02, color=_tint(rc, .9))
        # one chimney: muted plaster shaft, stone cap, two terracotta pots
        poly, ci = max(geom["faces"], key=lambda f: f[0].area)
        x0, y0, x1, y1 = poly.bounds
        pc = None
        for _ in range(24):
            q = np.array([r_tiles.uniform(x0, x1), r_tiles.uniform(y0, y1)])
            if poly.buffer(-1.1).contains(Point(q)):
                pc = q
                break
        if pc is None:
            rp = poly.representative_point()
            pc = np.array([rp.x, rp.y])
        zc = C[ci] + G[ci] @ pc
        top = max(zc + .75, geom["ridge"] + .4)
        ang = math.degrees(math.atan2(geom["E"][ci]["d"][1], geom["E"][ci]["d"][0]))
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        m.box("plaster", (pc[0], pc[1], (zc - .5 + top) / 2), (.72, .54, top - (zc - .5)), ang, "#c6bcaa")
        m.box("concrete", (pc[0], pc[1], top + .05), (.9, .72, .12), ang, "#98938a")
        for k in (-.17, .17):
            m.box("brick", (pc[0] + ca * k, pc[1] + sa * k, top + .23), (.15, .15, .24), ang, "#9c5a44")
    else:
        m.polygon("roof_tile", R, z1, [], rc)