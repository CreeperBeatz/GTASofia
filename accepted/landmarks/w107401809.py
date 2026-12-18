"""Mall of Sofia (bul. Gen. Skobelev / Aleksandar Stamboliyski): the 2007 dark-red-brick
mall box on the ring footprint. Three storeys, 11.4 m to the eaves: red-brown brick, a
full-height glass atrium wrapping the south-east corner (ring[1], where the two
boulevards meet), a black fascia band with red "Mall of Sofia" lettering over the
glass, a projecting dark roof slab over the corner, ground-floor shop fronts with the
real tenant names from the map data, a first-floor terrace with metal railing along the
street facades, the coloured "Mall / Sofia" block logo on the brick piers beside the
atrium and "CINEMA CITY" letters on the back facade. The tall glass Sofia Tower behind
is a separate building and is NOT modelled here.

Params: wall_color, roof_color, height."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, Opening, rng
from arch.utility import _ccw, walls, _tint
from parts.shops import shopfront

BRICK = "#875043"          # dark red-brown mall brick, sun-faded
BAND = "#232529"           # black fascia band over the atrium glass
RED = "#d2242e"            # "Mall of Sofia" lettering
SLAB = "#3a3d41"           # dark projecting roof slab over the corner
FRAME = "#34383c"          # curtain-wall mullions
GLASS = "#54697a"          # sky-reflecting atrium glass
SHOPGL = "#46565f"         # shop-front glass
WINGL = "#3d4a53"          # upper-floor window glass
DOORGL = "#41525c"
CONC = "#8f8a80"           # terrace slab / steps
RAIL = "#565b60"           # terrace railing metal
ROOF = "#55524c"           # flat roof deck
TRIM = "#cfcbc2"           # pale coping
# the block logo: white condensed letters on stacked colour blocks
LOGO_W = "#efece2"
LOGO_B = "#27498c"         # top block, left  (blue)
LOGO_R = "#bf2823"         # top block, right (red)
LOGO_Y = "#e0af2b"         # bottom block, left (yellow)
LOGO_G = "#3f7d46"         # bottom block, right (green)
LOGO_N = "#23306b"         # the "f" of Sofia
CINEMA = "#7c3a2e"         # Cinema City letters on the back facade

ATRIUM = 13.0              # metres of glass each side of the corner
BAND_V0, BAND_V1 = 8.2, 9.7    # black band above the glass (metres above zg)
SLAB_V0, SLAB_V1 = 9.7, 10.6   # projecting roof slab
TERR = 3.8                 # terrace / first-floor level above zg
UP0, UP1 = 4.9, 8.05       # the one row of tall upper windows (above zg)
CORNER = (1712.5, 2325.33)     # the atrium corner (Stamboliyski x Skobelev)


# ------------------------------------------------------------------ stroke lettering
# glyphs as (x0, y0, x1, y1) strokes; cap height 1, x-height .72, box width .62
GLYPHS = {
    "a": [(.50, 0, .50, .72), (.50, 0, .14, 0), (.14, 0, 0, .16), (0, .16, 0, .56),
          (0, .56, .14, .72), (.14, .72, .50, .72)],
    "f": [(.22, 0, .22, .88), (.22, .88, .42, 1.0), (.02, .60, .46, .60)],
    "i": [(.15, 0, .15, .72), (.15, .88, .15, 1.0)],
    "l": [(.16, 0, .16, 1.0)],
    "o": [(.25, 0, 0, .20), (0, .20, 0, .52), (0, .52, .25, .72), (.25, .72, .50, .52),
          (.50, .52, .50, .20), (.50, .20, .25, 0)],
    "A": [(0, 0, .31, .98), (.31, .98, .62, 0), (.12, .38, .50, .38)],
    "C": [(.58, .80, .30, .98), (.30, .98, .08, .80), (.08, .80, 0, .50), (0, .50, .08, .20),
          (.08, .20, .30, .02), (.30, .02, .58, .20)],
    "E": [(0, .02, 0, .98), (0, .98, .56, .98), (0, .50, .46, .50), (0, .02, .56, .02)],
    "I": [(.10, .02, .10, .98)],
    "M": [(0, .02, 0, .98), (0, .98, .31, .10), (.31, .10, .62, .98), (.62, .98, .62, .02)],
    "N": [(0, .02, 0, .98), (0, .98, .62, .02), (.62, .02, .62, .98)],
    "S": [(.56, .80, .10, .98), (.10, .98, 0, .72), (0, .72, .14, .53), (.14, .53, .44, .42),
          (.44, .42, .60, .22), (.60, .22, .44, 0), (.44, 0, .02, .14)],
    "T": [(0, .98, .62, .98), (.31, .98, .31, .02)],
    "Y": [(0, .98, .31, .52), (.62, .98, .31, .52), (.31, .52, .31, .02)],
}
WIDE = {"M": .82}
NARROW = {"i": .40, "l": .40, "f": .40}


def _seg(m, mat, w, x0, y0, x1, y1, t, n0, n1, color):
    """One stroke as a thin box on wall w, from (x0, y0) to (x1, y1)."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    px, py = -dy / L * t / 2, dx / L * t / 2
    A, B, C, D = (x0 + px, y0 + py), (x1 + px, y1 + py), (x1 - px, y1 - py), (x0 - px, y0 - py)
    lo = [w.at(a[0], a[1], n0) for a in (A, B, C, D)]
    hi = [w.at(a[0], a[1], n1) for a in (A, B, C, D)]
    P = lo + hi
    c = np.mean(np.asarray(P), axis=0)
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        q = [P[i] for i in f]
        n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
        if np.dot(n, np.subtract(np.mean(q, axis=0), c)) < 0:
            q = q[::-1]
        m.quad(mat, q[0], q[1], q[2], q[3], color)


def _tw(h, s):
    return sum(.42 * h if ch == " " else NARROW.get(ch, WIDE.get(ch, .74)) * h for ch in s)


def _text(m, w, u, v, h, s, color, n0, n1, mat="plastic"):
    """Stroke-letter text on wall w with its lower-left at (u, v); returns width."""
    t = .16 * h
    x = 0.0
    for ch in s:
        if ch == " ":
            x += .42 * h
            continue
        for x0, y0, x1, y1 in GLYPHS[ch]:
            _seg(m, mat, w, u + x + x0 * h, v + y0 * h, u + x + x1 * h, v + y1 * h, t, n0, n1, color)
        x += NARROW.get(ch, WIDE.get(ch, .74)) * h
    return x


# ------------------------------------------------------------------ helpers
def _identify(R):
    """(corner index, edge indices of the two street walls meeting at the corner)."""
    ci = min(range(len(R)), key=lambda i: math.dist(R[i], CORNER))
    n = len(R)
    e_se = e_ne = None
    for i in range(n):
        p, q = np.array(R[i]), np.array(R[(i + 1) % n])
        nrm = np.array([q[1] - p[1], p[0] - q[0]], float)
        nrm /= np.linalg.norm(nrm)
        if nrm @ np.array([.978, -.207]) > .99:
            e_se = i                      # Skobelev, ends at the corner
        if nrm @ np.array([.207, .978]) > .99:
            e_ne = i                      # Stamboliyski, starts at the corner
    return ci, e_se, e_ne


def _door(m, w, uc, gv, wd=2.6, h=2.6):
    """Glass entrance portal on a brick wall: frame, two leaves, head, canopy."""
    u0 = uc - wd / 2
    m.block("metal_dark", w, u0 - .16, gv, .16, h + .16, 0, .14, FRAME)
    m.block("metal_dark", w, u0 + wd, gv, .16, h + .16, 0, .14, FRAME)
    m.block("metal_dark", w, u0 - .16, gv + h, wd + .32, .16, 0, .14, FRAME)
    for lu in (u0 + .06, u0 + wd / 2 + .02):
        m.panel("glass", w, lu, gv + .04, wd / 2 - .08, h - .1, .05, DOORGL)
    m.block("metal_dark", w, u0 + wd / 2 - .04, gv, .08, h, .04, .10, FRAME)
    m.block("metal", w, u0 - .5, gv + h + .3, wd + 1.0, .10, 0, .95, RAIL)      # canopy
    if gv > .5:
        m.block("concrete", w, u0 - .3, gv - .17, wd + .6, .17, 0, .5, CONC)


def _terrace(m, w, gv):
    """Slab + metal railing along a street wall at the first-floor level."""
    if w.L < 3:
        return
    m.block("concrete", w, 0, gv + TERR - .18, w.L, .18, 0, .35, CONC)
    m.block("metal", w, 0, gv + TERR + .96, w.L, .07, .30, .38, RAIL)
    m.block("metal", w, 0, gv + TERR + .5, w.L, .05, .32, .37, RAIL)
    n = max(2, int(w.L / 1.7))
    for k in range(n + 1):
        u = min(max(k * w.L / n, .04), w.L - .04)
        m.block("metal", w, u - .03, gv + TERR, .06, 1.0, .31, .37, RAIL)


def _upper_windows(m, w, r, gv, skip, col=None):
    """The one row of tall dark window bays on the brick above the terrace."""
    col = col or BRICK
    n = max(1, round(w.L / 4.3))
    s = w.L / n
    ww = min(2.3, s - 1.5)
    if ww < .8:
        m.wall("brick", w, color=col)
        return
    op = []
    for k in range(n):
        uu = k * s + (s - ww) / 2
        c = uu + ww / 2
        if any(a - 1.4 < c < b + 1.4 for a, b in skip):
            continue
        op.append(Opening(uu, gv + UP0, ww, UP1 - UP0, .22))
    m.wall("brick", w, op, col)
    for o in op:
        m.panel("glass", w, o.u + .06, o.v + .06, o.w - .12, o.h - .12, -.12, _tint(WINGL, r.uniform(.85, 1.2)))
        m.block("metal_dark", w, o.u - .05, o.v - .05, o.w + .1, .1, -.02, .05, FRAME)      # head
        m.block("metal_dark", w, o.u - .06, o.v - .02, .08, o.h + .04, -.02, .05, FRAME)     # jambs
        m.block("metal_dark", w, o.u + o.w - .02, o.v - .02, .08, o.h + .04, -.02, .05, FRAME)
        m.block("concrete", w, o.u - .1, o.v - .16, o.w + .2, .1, -.02, .09, TRIM)           # sill
        m.block("concrete", w, o.u - .1, o.v + o.h + .04, o.w + .2, .12, -.02, .07, _tint(TRIM, .92))   # lintel
        m.panel("metal_dark", w, o.u + o.w / 2 - .03, o.v, .06, o.h, -.06, FRAME)           # centre mullion


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    wc = P.get("wall_color") or BRICK
    rc = P.get("roof_color") or ROOF
    gv = zg - z0
    ci, e_se, e_ne = _identify(ring)
    n = len(ring)
    E = {e["i"]: e for e in b.get("edges") or []}
    pois = b.get("pois") or []
    ents = [(e["edge"], e["at"]) for e in (b.get("entrances") or [])]

    if lod == 2:
        m.prism("flat", ring, z0, z1, [], color=wc, top_mat="flat", top_color=rc)
        for ei in (e_se, e_ne):                                   # atrium glass + black band
            p, q = np.array(ring[ei]), np.array(ring[(ei + 1) % n])
            d = (q - p) / np.linalg.norm(q - p)
            a, bb = (q - d * ATRIUM, q) if ei == e_se else (p, p + d * ATRIUM)
            w2 = Wall(a, bb, z0, z1)
            m.panel("flat", w2, 0, gv, w2.L, BAND_V0, .06, GLASS)
            m.panel("flat", w2, 0, gv + BAND_V0, w2.L, BAND_V1 - BAND_V0, .06, BAND)
        return

    ws = walls(ring, None, z0, z1)

    def atr_of(i):
        if i == e_se:
            return (ws[i][1].L - ATRIUM, ws[i][1].L)
        if i == e_ne:
            return (0.0, ATRIUM)
        return None

    def skip_of(i, w):
        skip = []
        atr = atr_of(i)
        if atr:
            skip.append(atr)
        if i == e_ne:
            skip.append((15.0, 19.6))                             # logo pier
        if i == e_se:
            skip.append((w.L - 19.9, w.L - 15.7))
        for ei, at in ents:
            if ei == i:
                skip.append((at - 1.8, at + 1.8))
        return skip

    # ------------------------------------------------------------------ facades
    for i in range(n):
        e, w = ws[i]
        if w.L < 1.2:
            m.wall("brick" if lod == 0 else "flat", w, color=wc)
            continue
        atr = atr_of(i)
        skip = skip_of(i, w)
        wcol = _tint(wc, r.uniform(.93, 1.07))                    # per-wall brick patching
        if atr:
            wb = w.sub(0, atr[0]) if i == e_se else w.sub(atr[1], w.L)
            if wb.L > .1:
                if lod == 0:
                    off = 0.0 if i == e_se else atr[1]
                    _upper_windows(m, wb, r, gv, [(a - off, bb - off) for a, bb in skip if bb - off > .1], col=wcol)
                else:
                    m.wall("flat", wb, color=wc)
        elif lod == 0:
            _upper_windows(m, w, r, gv, skip, col=wcol)           # draws the wall too
        else:
            m.wall("flat", w, color=wc)
        if lod >= 1:                                              # lod1: flat glass strip
            nb = max(1, round(w.L / 4.3))
            for k in range(nb):
                c = (k + .5) * w.L / nb
                if any(a - 1.4 < c < b + 1.4 for a, b in skip) or w.L / nb - 2.0 < .8:
                    continue
                m.panel("glass", w, k * w.L / nb + 1.0, gv + UP0, w.L / nb - 2.0, UP1 - UP0, .02, WINGL)
        # ---- ground floor
        if lod == 0:
            _ground(m, w, atr, i, pois, ents, gv, b)
        else:
            _ground_lod1(m, w, atr, i, pois, ents, gv)
        # ---- atrium curtain wall + band + slab (lod 0)
        if atr and lod == 0:
            _atrium(m, w, atr, i, ents, gv, wc)
        if lod == 0:
            if i == e_ne:
                _logo(m, w.sub(15.3, 19.3), gv)
            if i == e_se:
                _logo(m, w.sub(w.L - 19.8, w.L - 15.8), gv)
        elif lod == 1:
            pz = (15.3, 19.3) if i == e_ne else (w.L - 19.8, w.L - 15.8) if i == e_se else None
            if pz:
                m.panel("plastic", w, pz[0] + .9, gv + 6.9, 2.3, .78, .05, LOGO_B)
                m.panel("plastic", w, pz[0] + .9, gv + 7.68, 2.3, .78, .05, LOGO_Y)
        # terrace on the street facades, outside the atrium
        if lod == 0 and i in (e_se, e_ne, 2, 3):
            if atr:
                _terrace(m, w.sub(0, atr[0]) if i == e_se else w.sub(atr[1], w.L), gv)
            else:
                _terrace(m, w, gv)

    # back facade: Cinema City letters + service door
    for i in range(n):
        e, w = ws[i]
        if i != 3 and (E.get(i) or {}).get("road") != "service":
            continue
        if lod == 0 and w.L > 6:
            s = "CINEMA CITY"
            hgt = .95
            _text(m, w, (w.L - _tw(hgt, s)) / 2, gv + 8.5, hgt, s, CINEMA, .04, .16)
            for ei, at in ents:
                if ei == i:
                    _door(m, w, min(max(at, 2), w.L - 2), gv, 2.2, 2.4)

    # ------------------------------------------------------------------ roof
    m.polygon("roof_bitumen", ring, z1, color=rc)
    m.sweep("plaster", [(-.02, 0), (-.02, .5), (-.16, .5), (-.16, .62), (-.02, .62)], ring, z1, closed=True, color=_tint(wc, .96))
    m.sweep("metal_dark", [(-.20, .58), (-.20, .66), (.06, .66), (.06, .58)], ring, z1, closed=True, color=TRIM)
    if lod == 0:
        Ppoly = Polygon(ring)
        band = Ppoly.difference(Ppoly.buffer(-.8, join_style=2))
        if not band.is_empty and band.area > .5:
            m.shape("gravel", band, z1 + .02, "#6b675f")
        c = np.array(Ppoly.representative_point().coords[0])
        m.box("plaster", (c[0], c[1], z1 + 1.1), (4.0, 3.0, 2.2), 16.0, _tint(wc, .9))
        m.box("concrete", (c[0], c[1], z1 + 2.24), (4.14, 3.14, .08), 16.0, CONC)
        for f in (-3.2, 2.6):
            m.box("plastic", (c[0] + f, c[1] + 1.2, z1 + .45), (1.2, .9, .9), 16.0, RAIL)


# ------------------------------------------------------------------ ground floor
def _named(pois, i, atr):
    return sorted([p for p in pois
                   if p.get("edge") == i and (p.get("level") or "").split(";")[0] == "0"
                   and p.get("name") and not (atr and atr[0] < p["at"] < atr[1])],
                  key=lambda p: p["at"])


def _ground(m, w, atr, i, pois, ents, gv, b):
    """Shop fronts with the real tenant names; glass doors at the entrances."""
    names = _named(pois, i, atr)
    evs = sorted(p["at"] for p in names) + [at for ei, at in ents if ei == i]
    evs = [a for a in evs if not (atr and atr[0] < a < atr[1])]
    for p in names:
        at = p["at"]
        prev = max([a for a in evs if a < at - .3], default=(atr[1] if (atr and atr[1] < at) else .6))
        nxt = min([a for a in evs if a > at + .3], default=(atr[0] if (atr and atr[0] > at) else w.L - .6))
        u0, u1 = max(.4, (prev + at) / 2), min(w.L - .4, (at + nxt) / 2)
        if u1 - u0 < 1.6:
            continue
        shopfront(m, w, u0, u1, gv + .02, TERR - .12, 0, rng(b["id"], "shop", p["name"]), p["name"])
    pts = sorted(set([0.0, w.L] + ([atr[0], atr[1]] if atr else []) + evs))
    for a, bb in zip(pts, pts[1:]):
        if atr and a >= atr[0] - .01 and bb <= atr[1] + .01:
            continue
        if bb - a < 1.2:
            continue
        if bb - a < 2.6:                                          # a lone door
            _door(m, w, (a + bb) / 2, gv, min(2.2, bb - a - .4), 2.4)
        else:
            m.panel("glass_shop", w, a + .1, gv + .1, bb - a - .2, TERR - .9, .03, SHOPGL)
            m.block("metal_dark", w, a + .1, gv + TERR - .8, bb - a - .2, .12, .02, .12, FRAME)


def _ground_lod1(m, w, atr, i, pois, ents, gv):
    names = _named(pois, i, atr)
    evs = sorted(p["at"] for p in names) + [at for ei, at in ents if ei == i]
    evs = [a for a in evs if not (atr and atr[0] < a < atr[1])]
    for p in names:
        at = p["at"]
        prev = max([a for a in evs if a < at - .3], default=.6)
        nxt = min([a for a in evs if a > at + .3], default=w.L - .6)
        u0, u1 = max(.4, (prev + at) / 2), min(w.L - .4, (at + nxt) / 2)
        if u1 - u0 < 1.6:
            continue
        shopfront(m, w, u0, u1, gv + .02, TERR - .12, 1, None, p["name"])
    pts = sorted(set([0.0, w.L] + evs))
    for a, bb in zip(pts, pts[1:]):
        if atr and a >= atr[0] - .01 and bb <= atr[1] + .01:
            continue
        if bb - a >= 2.6:
            m.panel("glass_shop", w, a + .1, gv + .1, bb - a - .2, TERR - .9, .03, SHOPGL)


# ------------------------------------------------------------------ atrium
def _atrium(m, w, atr, i, ents, gv, wc):
    """Full-height glass curtain wall over the corner zone + black band + red text."""
    wa = w.sub(atr[0], atr[1])
    bay = 1.62
    nb = max(2, round(wa.L / bay))
    s = wa.L / nb
    for k in range(nb + 1):                                       # vertical mullions
        u = min(max(k * s, .05), wa.L - .05)
        m.block("metal_dark", wa, u - .045, gv, .09, BAND_V0, -.02, .09, FRAME)
    for v in (TERR, 6.0, BAND_V0 - .09):                          # transoms
        m.block("metal_dark", wa, 0, gv + v, wa.L, .09, -.02, .09, FRAME)
    for k in range(nb):
        u0 = k * s + .05
        uc = atr[0] + u0 + s / 2
        door = any(ei == i and abs(at - uc) < s / 2 for ei, at in ents)
        t = _tint(GLASS, 1.0 + .12 * math.sin(k * 2.7))
        if door:
            _door(m, w, uc, gv, 2.4, 2.5)
        m.panel("glass_curtain", wa, u0, gv + .12, s - .1, BAND_V0 - .21, -.05, t)
    m.block("plastic", wa, 0, gv + BAND_V0, wa.L, BAND_V1 - BAND_V0, 0, .14, BAND)
    s = "Mall of Sofia"
    hgt = 1.02
    _text(m, wa, (wa.L - _tw(hgt, s)) / 2, gv + BAND_V0 + .24, hgt, s, RED, .16, .30)
    # projecting roof slab over the corner + set-back parapet above it
    m.block("plastic", wa, -.1, gv + SLAB_V0, wa.L + .2, SLAB_V1 - SLAB_V0, -.35, .95, SLAB)
    m.block("plastic", wa, 0, gv + SLAB_V1, wa.L, (w.z1 - w.z0) - SLAB_V1, -.55, -.40, _tint(wc, .92))
    m.block("metal_dark", wa, 0, w.z1 - w.z0 - .06, wa.L, .06, -.60, -.36, TRIM)


def _logo(m, w, gv):
    """The coloured two-line 'Mall / Sofia' block logo on a brick pier."""
    h = .62
    pw = 2.3
    u0 = (w.L - pw) / 2
    v0 = gv + 6.9
    m.block("plastic", w, u0, v0, pw, 1.56, .02, .08, LOGO_W)     # backing plate
    m.panel("plastic", w, u0 + .05, v0 + .05, pw * .55 - .05, .73, .09, LOGO_B)
    m.panel("plastic", w, u0 + pw * .55, v0 + .05, pw * .45 - .05, .73, .09, LOGO_R)
    m.panel("plastic", w, u0 + .05, v0 + .80, pw * .68 - .05, .71, .09, LOGO_Y)
    m.panel("plastic", w, u0 + pw * .68, v0 + .80, pw * .32 - .05, .71, .09, LOGO_G)
    s1 = "Mall"
    _text(m, w, u0 + (pw - _tw(h, s1)) / 2, v0 + .12, h, s1, LOGO_W, .10, .16)
    x = u0 + (pw - _tw(h, "Sofia")) / 2
    _text(m, w, x, v0 + .85, h, "So", LOGO_W, .10, .16)
    x += _tw(h, "So")
    _text(m, w, x, v0 + .85, h, "f", LOGO_N, .10, .16)
    x += _tw(h, "f")
    _text(m, w, x, v0 + .85, h, "ia", LOGO_W, .10, .16)