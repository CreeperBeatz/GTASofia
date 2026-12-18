"""Мол България (Bulgaria Mall, бул. България 69, Krasno Selo): a 2010s mall complex on a
boomerang footprint - a 3-level, 25 m podium of light-grey panel with a fully glazed
ground floor, two glazed upper bands and a tall sign crown; a 22-storey glass tower
(85 m) on the west tip, a 16-storey one (56 m) at the east end, a 14-storey slab (41 m)
running along the north-east facade, and a glass barrel-vault skylight over the central
atrium crescent. Muted greys and blue-grey curtain wall; the only saturated colour is
the deep-red "МОЛ БЪЛГАРИЯ" lettering on the crown.

Params: wall_color, roof_color, accent (sign letters)."""
import math
import numpy as np
from ks import Wall, ground, rng
from arch.utility import _ccw
from parts.shops import shopfront

NAME = "МОЛ БЪЛГАРИЯ"
PANEL = "#b7b3aa"        # light warm-grey panel cladding (podium + crown)
CROWN = "#aaa69d"        # crown band, a touch darker
PLINTH = "#8e8a81"       # dusty base band
DARK = "#43474b"         # shadow-gap bands, spandrels
MULL = "#5a5f63"         # mullions
RIBG = "#7d92a0"         # podium ribbon glass (blue-grey)
TOWG = "#7f95a2"         # tower curtain-wall glass
TOWS = "#5d656c"         # tower spandrel (lighter: shadow sides stay readable)
SLBG = "#93a7b2"         # slab glass
SLBP = "#b3afa6"         # slab spandrel panel (lighter, no black voids in shade)
ROOF = "#9b968d"         # roof deck
CAP = "#c6c2b9"          # sun-lit parapet coping, reads from above
VAULT = "#8fa6b4"        # atrium skylight glass
SIGN = "#a03a2e"         # deep muted red letters
STEEL = "#3a3e42"        # entrance steel

ZG_D = 5.5               # ground-floor shopfront height
RIB = 4.5                # podium ribbon-glass band height
GAP = 1.0                # shadow gap under the crown


def _tint(c, f):
    c = c.lstrip("#"); v = [int(c[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{max(0, min(255, int(x * f))):02x}" for x in v)


# ------------------------------------------------------------------ stroke lettering
_GL = {}


def _init_glyphs():
    X0, X1, YB, YT = .07, .68, .05, .93
    V = lambda x, a, b: (x, a, x, b)

    def H(y, a=X0, b=X1):
        return (a, y, b, y)
    _GL.update({
        "М": (.75, [V(X0, 0, YT), V(.75, 0, YT), (X0, YT, .375, .50), (.75, YT, .375, .50)]),
        "О": (.72, [V(X0, 0, YT), V(.65, 0, YT), H(YT, X0, .65), H(YB, X0, .65)]),
        "Л": (.59, [H(YT), (X0, 0, X0 + .17, YT), V(X1, 0, YT)]),
        "Б": (.59, [H(YT), V(X0, 0, YT), H(.49), V(X1, 0, .49)]),
        "Ъ": (.62, [V(.10, 0, YT), (.10, YT, .52, YT), V(.52, .62, YT), (.10, .62, .52, .62)]),
        "Г": (.59, [H(YT), V(X0, 0, YT)]),
        "А": (.59, [V(X0, 0, YT), V(X1, 0, YT), (X0, .30, X1, .30)]),
        "Р": (.59, [V(X0, 0, YT), H(YT), V(X1, .49, YT), H(.49)]),
        "И": (.59, [V(X0, 0, YT), V(X1, 0, YT), (X0, .10, X1, .90)]),
        "Я": (.66, [V(.59, 0, YT), H(YT, X0, .59), V(X0, .45, YT), H(.45, X0, .59), (.59, .45, X0, .02)]),
    })


_init_glyphs()


def _rect(x0, y0, x1, y1, t):
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1e-9
    ex, ey = dx / L * t / 2, dy / L * t / 2
    px, py = -dy / L * t / 2, dx / L * t / 2
    ax, ay = x0 - ex, y0 - ey; bx, by = x1 + ex, y1 + ey
    return [(ax - px, ay - py), (bx - px, by - py), (bx + px, by + py), (ax + px, ay + py)]


def _bar(m, w, cs, n0, n1, color):
    K = [[w.at(x, y, n0), w.at(x, y, n1)] for x, y in cs]
    m.quad("plastic", K[0][1], K[1][1], K[2][1], K[3][1], color)
    m.quad("plastic", K[3][1], K[2][1], K[2][0], K[3][0], color)
    m.quad("plastic", K[0][0], K[1][0], K[1][1], K[0][1], color)
    m.quad("plastic", K[0][0], K[0][1], K[3][1], K[3][0], color)
    m.quad("plastic", K[1][1], K[1][0], K[2][0], K[2][1], color)


def sign_width(s, h):
    return sum(.40 * h if c == " " else (_GL[c][0] + .21) * h for c in s)


def sign_text(m, w, u, v, h, s, color, n0=.03, n1=.085, lod=0):
    t = (.24 if lod else .17) * h     # fatter strokes at lod1 so letters stay joined
    x = u
    for ch in s:
        if ch == " ":
            x += .40 * h; continue
        gw, segs = _GL[ch]
        for x0, y0, x1, y1 in segs:          # oriented stroke quads at every lod
            _bar(m, w, _rect(x + x0 * h, v + y0 * h, x + x1 * h, v + y1 * h, t), n0, n1, color)
        x += (gw + .21) * h
    return x - u


def _quad_out(m, mat, a, b, c, d, away, color=None):
    """quad a,b,c,d with the winding flipped so its normal points away from `away` (xy hint)."""
    n = np.cross(np.subtract(b, a), np.subtract(c, b))
    if n[0] * away[0] + n[1] * away[1] < 0:
        b, c = c, b
    m.quad(mat, a, b, c, d, color)


def _walllist(ring, z0, z1):
    R = _ccw(ring)
    return [Wall(R[i], R[(i + 1) % len(R)], z0, z1) for i in range(len(R))]


def curtain(m, ring, zbot, ztop, fh, bay, glass, spand, lod, skip=(), only=(), parapet=1.1):
    """Upper volume above the podium: spandrel band per floor, glass vision band,
    vertical mullions at lod 0, parapet and roof deck at the top."""
    ws = _walllist(ring, zbot, ztop)
    nf = max(1, round((ztop - zbot) / fh)); fh = (ztop - zbot) / nf
    for i, w in enumerate(ws):
        if w.L < 1.2 or (skip and i in skip) or (only and i not in only):
            continue
        sp = min(.95, fh * .30)
        if lod:
            m.wall("metal_dark", w, color=spand)   # one backing wall at lod1
        for f in range(nf):
            vb = f * fh
            if not lod:
                m.block("metal_dark", w, 0, vb, w.L, sp, 0, .09, spand)
            if lod == 0:
                nb = max(1, round(w.L / bay)); bw = w.L / nb
                for j in range(nb):
                    m.panel("glass_curtain", w, j * bw + .02, vb + sp, bw - .04, fh - sp, .04, glass)
            else:
                m.panel("glass_curtain", w, .02, vb + sp, w.L - .04, fh - sp, .04, glass)
        if lod == 0:
            nb = max(1, round(w.L / bay)); bw = w.L / nb
            for j in range(nb + 1):
                m.block("metal_dark", w, min(w.L - .14, max(0, j * bw - .07)), 0, .14, nf * fh, 0, .13, TOWS)
        m.block("metal_dark", w, 0, nf * fh - parapet, w.L, parapet, 0, .15, spand)
        m.block("concrete", w, 0, nf * fh, w.L, .16, -.06, .20, CAP)   # sun-lit coping
    m.polygon("roof_bitumen", ring, ztop, color=ROOF)


def portal(m, w, u0, u1, lod, big=False):
    """Glass entrance portal: steel frame, glazed door wall, projecting canopy."""
    if lod >= 2:
        return
    h = 5.2 if big else 4.6
    cn = 3.2 if big else 2.6
    m.panel("glass_shop", w, u0 + .22, 0, u1 - u0 - .44, h, .08, "#3e4e57")
    nl = 3 if big else 2
    for j in range(1, nl + 1):
        m.block("metal_dark", w, u0 + (u1 - u0) * j / (nl + 1) - .05, 0, .10, h, .08, .18, STEEL)
    m.block("metal_dark", w, u0, 0, .22, h + .4, .08, .20, STEEL)
    m.block("metal_dark", w, u1 - .22, 0, .22, h + .4, .08, .20, STEEL)
    m.block("metal_dark", w, u0, h, u1 - u0, .4, .08, .20, STEEL)
    if lod == 0:
        m.block("metal", w, u0 - .5, h + .4, u1 - u0 + 1.0, .16, .08, cn, "#4b4f53", back=True)
        m.block("metal_dark", w, u0 - .5, h + .4, .12, .16, cn - .12, cn, STEEL)
        m.block("metal_dark", w, u1 + .38, h + .4, .12, .16, cn - .12, cn, STEEL)
    else:
        m.block("metal", w, u0 - .5, h + .4, u1 - u0 + 1.0, .16, .08, cn, "#4b4f53")


def _bays(wall, pois, spans, L):
    """Ground-floor shop bays from level-0 POIs; merged if closer than 2.5 m,
    dropped where an entrance portal stands."""
    sel = []
    for p in pois:
        lv = str(p.get("level") or "")
        kind = p.get("kind") or ""
        ok0 = "0" in [s for s in lv.split(";") if s]
        okN = lv == "" and (kind.startswith("shop=") or kind in
                            ("amenity=cafe", "amenity=fast_food", "amenity=restaurant",
                             "amenity=ice_cream"))
        if ok0 or okN:
            sel.append((p["at"], p))
    sel.sort(key=lambda t: t[0])
    merged = []
    for at, p in sel:
        if merged and at - merged[-1][0] < 2.5:
            continue
        merged.append((at, p))
    out = []
    for i, (at, p) in enumerate(merged):
        lo = max(0.0, at - 3.5) if i == 0 else (merged[i - 1][0] + at) / 2
        hi = min(L, at + 3.5) if i == len(merged) - 1 else (at + merged[i + 1][0]) / 2
        if hi - lo < 1.2:
            continue
        if any(not (hi < a - .3 or lo > b + .3) for a, b in spans):
            continue
        out.append((lo, hi, p))
    return out


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    z0, zg, z1 = b.z0, b.zg, b.z1
    wc = P.get("wall_color") or PANEL
    rc = P.get("roof_color") or ROOF
    ac = P.get("accent") or SIGN
    # wall-local v is measured from the wall bottom (z0), so every band height
    # below is a relative value: zg-z0 puts the shopfronts at ground level
    vg = zg - z0                        # top of the plinth = ground floor
    gf = vg + ZG_D                      # top of the ground floor
    r1a, r1b = gf, gf + RIB
    s1a, s1b = r1b, r1b + .5
    r2a, r2b = s1b, s1b + RIB
    gap_a, gap_b = r2b, r2b + GAP
    ca, cb = gap_b, z1 - z0             # crown band up to the wall top

    if lod == 2:
        m.prism("flat", ring, z0, z1, color=wc, top_mat="flat", top_color=rc)
        for pid, col in (("w337188944", TOWG), ("w337188943", TOWG),
                         ("w700629900", SLBG), ("w337188946", VAULT)):
            p = next((q for q in b["parts"] if q["id"] == pid), None)
            if p:
                m.prism("flat", p["ring"], z1, zg + p["height"], color=col,
                        top_mat="flat", top_color=rc)
        return

    pois = b.get("pois") or []
    ent = b.get("entrances") or []
    spans = {}
    for e in ent:
        wdt = 7.5 if e["kind"] == "main" else 5.0
        at = 0.0 if e["kind"] == "main" else e["at"]
        u0 = 0.0 if e["kind"] == "main" else at - wdt / 2
        spans.setdefault(e["edge"], []).append((u0, u0 + wdt))

    ws = _walllist(ring, z0, z1)
    SIGNSPAN = {7: (52.0, 80.0), 14: (9.0, 18.4)}
    for ei, w in enumerate(ws):
        if w.L < 1.2:
            m.wall("concrete_panel", w, color=wc)
            continue
        m.wall("concrete_panel", w, color=wc)
        m.block("concrete", w, 0, 0, w.L, zg - z0, 0, .06, PLINTH)   # base band
        sp = spans.get(ei, [])
        epois = [p for p in pois if p.get("edge") == ei]
        for (u0, u1, p) in _bays(w, epois, sp, w.L):
            shopfront(m, w, u0, u1, vg, ZG_D, lod, rng(b["id"], "shop", ei, round(u0, 1)),
                      name=p.get("name"), kind=(p.get("kind") or "").split("=", 1)[-1])
        # continuous eave over the shopfronts: reads at distance, shades the glass
        m.block("metal", w, 0, vg + ZG_D, w.L, .12, 0, 1.1, "#4b4f53")
        # upper ribbon bands
        for (va, vb) in ((r1a, r1b), (r2a, r2b)):
            n = max(1, round(w.L / 3.2)); bw = w.L / n
            for j in range(n):
                m.panel("glass_curtain", w, j * bw + .03, va + .05, bw - .06, vb - va - .10, .03, RIBG)
            if lod == 0:
                for j in range(n + 1):
                    m.block("metal", w, min(w.L - .14, max(0, j * bw - .07)), va, .14, vb - va, 0, .10, MULL)
        m.block("metal_dark", w, 0, s1a, w.L, .5, 0, .08, DARK)      # spandrel between ribbons
        m.block("metal_dark", w, 0, gap_a, w.L, GAP, 0, .05, DARK)   # shadow gap under crown
        # crown band with fins and the name sign
        m.block("concrete_panel", w, 0, ca, w.L, cb - ca, 0, .05, CROWN)
        ssp = SIGNSPAN.get(ei)
        if lod == 0:
            x = 1.5
            while x < w.L - 1.5:
                if not (ssp and x + .25 > ssp[0] - .8 and x < ssp[1] + .8):
                    m.block("concrete_panel", w, x, ca + .4, .25, cb - ca - .8, .05, .20, _tint(CROWN, .92))
                x += 6.0
            if ssp:
                h = 2.6 if ei == 7 else 1.6
                sw = sign_width(NAME, h)
                sign_text(m, w, (ssp[0] + ssp[1]) / 2 - sw / 2, ca + (cb - ca - h) / 2,
                          h, NAME, ac, n0=.07, n1=.16, lod=0)
        elif lod == 1 and ssp:
            h = 2.6 if ei == 7 else 1.6
            sw = sign_width(NAME, h)
            sign_text(m, w, (ssp[0] + ssp[1]) / 2 - sw / 2, ca + (cb - ca - h) / 2,
                      h, NAME, ac, n0=.07, n1=.16, lod=1)
        # parapet upstand above the crown, with a sun-lit coping
        m.block("concrete", w, 0, w.H + .02, w.L, .70, -.45, -.06, CROWN)
        m.block("concrete", w, 0, w.H + .70, w.L, .12, -.47, -.04, CAP)

    # roof deck over the whole podium
    m.polygon("roof_bitumen", ring, z1, color=rc)

    # entrances
    for e in ent:
        w = ws[e["edge"]]
        big = e["kind"] == "main"
        wdt = 7.5 if big else 5.0
        u0 = 0.0 if big else max(0.0, e["at"] - wdt / 2)
        portal(m, w, u0, u0 + wdt, lod, big)

    # upper volumes: towers, slab, atrium vault
    parts = {p["id"]: p for p in b["parts"]}
    zt_w, zt_e, zt_s = zg + 85.0, zg + 56.0, zg + 41.1
    curtain(m, parts["w337188944"]["ring"], z1, zt_w, 3.86, 3.0, TOWG, TOWS, lod)
    curtain(m, parts["w337188943"]["ring"], z1, zt_e, 3.5, 3.2, TOWG, TOWS, lod, skip=(0, 1))
    curtain(m, parts["w700629900"]["ring"], z1, zt_s, 2.93, 3.4, SLBG, SLBP, lod, skip=(4, 5))
    # tower sides shared with the slab: drawn once, above the slab top
    curtain(m, parts["w337188943"]["ring"], zt_s, zt_e, 3.5, 3.2, TOWG, TOWS, lod, only=(0, 1))

    cr = _ccw(parts["w337188946"]["ring"])
    chain, q0, q1 = cr[:11], cr[11], cr[10]
    ux, uy = q1[0] - q0[0], q1[1] - q0[1]
    ul = math.hypot(ux, uy); ux, uy = ux / ul, uy / ul
    gv, pv = [], []
    for (x, y) in chain:
        t = max(0.0, min(ul, (x - q0[0]) * ux + (y - q0[1]) * uy))
        px, py = q0[0] + ux * t, q0[1] + uy * t
        pv.append((px, py))
        gv.append(((x + px) / 2, (y + py) / 2))
    ze, zr = z1, zg + 30.0
    for i in range(len(chain) - 1):
        (ax, ay), (bx, by) = chain[i], chain[i + 1]
        (gx0, gy0), (gx1, gy1) = gv[i], gv[i + 1]
        (px0, py0), (px1, py1) = pv[i], pv[i + 1]
        _quad_out(m, "glass", (ax, ay, ze), (bx, by, ze), (gx1, gy1, zr), (gx0, gy0, zr),
                  (ax + bx - gx0 - gx1, ay + by - gy0 - gy1), VAULT)
        _quad_out(m, "glass", (gx0, gy0, zr), (gx1, gy1, zr), (px1, py1, ze), (px0, py0, ze),
                  (gx0 + gx1 - px0 - px1, gy0 + gy1 - py0 - py1), VAULT)
    _quad_out(m, "glass", (chain[0][0], chain[0][1], ze), (pv[0][0], pv[0][1], ze),
              (gv[0][0], gv[0][1], zr), (gv[0][0], gv[0][1], zr), (-ux, -uy), VAULT)
    if lod == 0:
        m.tube("metal_dark", [(x, y, zr + .06) for x, y in gv], .12, 6, "#4b5054")
        for i in range(len(chain)):                      # arch ribs over the crescent
            m.tube("metal_dark", [(chain[i][0], chain[i][1], ze + .04),
                                  (gv[i][0], gv[i][1], zr + .04),
                                  (pv[i][0], pv[i][1], ze + .04)], .09, 5, "#4b5054")

    # roof clutter: HVAC boxes and vents on the open south-east roof
    if lod == 0:
        for j, (fx, fy) in enumerate(((40.0, -1540.0), (62.0, -1552.0), (50.0, -1562.0),
                                      (95.0, -1527.0), (88.0, -1534.0))):
            m.box("metal", (fx, fy, z1 + 1.1), (5.0, 2.6, 2.2), -35.0, "#8d9094")
            m.box("metal_dark", (fx, fy, z1 + 2.28), (5.2, 2.8, .16), -35.0, "#5a5e62")
            m.tube("metal", [(fx - 4, fy - 2, z1), (fx - 4, fy - 2, z1 + 2.4)], .07, 6, "#6a6e72")