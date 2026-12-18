"""Paradise Center (бул. Черни връх 100, Krasno Selo): one of Sofia's biggest
shopping malls (2006) on a huge diagonal footprint. A 3-storey box (eaves ~14 m
above the upper plaza) clad in warm-beige panel on the south-east side and
silvery standing-seam metal on the north-west side, a fully glazed ground floor
with shop light-boxes, ribbon glass above. The north-east tip carries the main
entrance: a giant burnt-orange portal frame with recessed blue-green glass and a
bronze louver band, above it a white sign wall with the gold PARADISE / green
CENTER letters and the round teal logo. A bronze louvered cinema box stands on
the roof at the south-west end; two huge orange picture-frames hang on the
north-west facade.

Params: wall_color, roof_color, accent (sign letters)."""
import math
import numpy as np
from ks import Wall, rng
from arch.utility import _ccw
from parts.shops import shopfront

# ------------------------------------------------------------------ colours
SILVER = "#b2b3ae"       # NW facade: silvery metal panel
SEAM = "#989994"         # standing seams
BEIGE = "#c7c0af"        # SE/S/E facade: warm beige panel
BEIGE_D = "#b6ae9c"      # spandrel, a shade darker
ORANGE = "#ab6a3a"       # portal frame / picture frames (burnt orange panel)
ORANGE_D = "#8d5530"     # frame returns in shadow
WHITE = "#d9d6cd"        # sign wall
GOLD = "#c39445"         # PARADISE letters
GREEN = "#3e8a5c"        # CENTER letters
TEAL = "#2c8a6e"         # logo disc
PG = "#31434a"           # portal / curtain glass (blue-green, dark)
RIB = "#3a5058"          # ribbon glass
MULL = "#565b5e"         # mullions
LOUV = "#6a523c"         # bronze louvers over the portal
BRONZE = "#5e4936"       # cinema box
BRONZE_D = "#493827"
ROOF = "#8f8b84"
CAP = "#c9c5bb"          # sun-lit parapet coping
STEEL = "#4a4e52"
CC = "#d96f28"           # Cinema City lettering

VG = 0.0                 # ground-floor level offset (absolute zg handled below)
FL = 4.6                 # floor height
ZE = 13.8                # eaves above ground floor
PT = 18.0                # portal top above ground floor
BAND0, BAND1 = 16.2, 23.9   # white sign wall, above ground floor
CANOPY = 4.45            # top of the ground-floor glazing

def _tint(c, f):
    c = c.lstrip("#"); v = [int(c[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{max(0, min(255, int(x * f))):02x}" for x in v)

# ------------------------------------------------------------------ stroke lettering (Latin caps)
_G = {
    "P": (.63, [(.07, 0, .07, .95), (.07, .95, .63, .95), (.63, .50, .63, .95), (.07, .50, .63, .50)]),
    "A": (.68, [(.07, 0, .375, .95), (.68, 0, .375, .95), (.179, .34, .571, .34)]),
    "R": (.66, [(.07, 0, .07, .95), (.07, .95, .66, .95), (.66, .50, .66, .95), (.07, .50, .66, .50), (.33, .50, .66, 0)]),
    "D": (.66, [(.07, 0, .07, .95), (.07, .95, .42, .95), (.42, .95, .66, .70), (.66, .70, .66, .25), (.66, .25, .42, 0), (.42, 0, .07, 0)]),
    "I": (.30, [(.15, 0, .15, .95)]),
    "S": (.63, [(.06, .95, .63, .95), (.07, .52, .07, .95), (.07, .50, .63, .50), (.63, 0, .63, .48), (0, 0, .57, 0)]),
    "E": (.60, [(.07, 0, .07, .95), (.07, .95, .60, .95), (.07, .50, .54, .50), (.07, 0, .60, 0)]),
    "C": (.63, [(.07, 0, .07, .95), (.07, .95, .63, .95), (.07, 0, .63, 0)]),
    "N": (.68, [(.07, 0, .07, .95), (.07, .95, .68, 0), (.68, 0, .68, .95)]),
    "T": (.60, [(.335, 0, .335, .95), (0, .95, .60, .95)]),
    "M": (.86, [(.07, 0, .07, .95), (.79, 0, .79, .95), (.07, .95, .43, .32), (.43, .32, .79, .95)]),
    "Y": (.66, [(.04, .95, .33, .44), (.62, .95, .33, .44), (.33, 0, .33, .44)]),
}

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

def _clip(gx0, gy0, gx1, gy1, a, b):
    dx = gx1 - gx0
    if abs(dx) < 1e-9:
        return (gx0, gy0, gx1, gy1) if a - 1e-9 <= gx0 <= b + 1e-9 else None
    t = sorted(((a - gx0) / dx, (b - gx0) / dx))
    t0, t1 = max(0.0, t[0]), min(1.0, t[1])
    if t1 - t0 < 1e-4: return None
    return (gx0 + t0 * dx, gy0 + t0 * (gy1 - gy0), gx0 + t1 * dx, gy0 + t1 * (gy1 - gy0))

def _cw(ch):
    return .45 if ch == " " else _G[ch][0]

def text_width(s, h, track=.18):
    return sum((_cw(c) + track) * h for c in s) - track * h

def text(m, walls, xc, v, h, s, color, n0, n1, track=.18, lod=0):
    """3D stroke letters along a chain of walls; xc = centre, in chain coordinates."""
    cum = [0.0]
    for w in walls: cum.append(cum[-1] + w.L)
    wid = text_width(s, h, track)
    pen = xc - wid / 2
    t = (.26 if lod else .17) * h
    for ch in s:
        if ch == " ": pen += (.45 + track) * h; continue
        for (ax, ay, bx, by) in _G[ch][1]:
            gx0, gx1 = pen + ax * h, pen + bx * h
            gy0, gy1 = v + ay * h, v + by * h
            for j in range(len(walls)):
                seg = _clip(gx0, gy0, gx1, gy1, cum[j], cum[j + 1])
                if seg: _bar(m, walls[j], _rect(seg[0] - cum[j], seg[1], seg[2] - cum[j], seg[3], t), n0, n1, color)
        pen += (_cw(ch) + track) * h

# ------------------------------------------------------------------ logo disc
def _qf(m, mat, a, b, c, d, want, color=None):
    n = np.cross(np.subtract(b, a), np.subtract(c, b))
    if n[0] * want[0] + n[1] * want[1] + n[2] * want[2] < 0: b, c = c, b
    m.quad(mat, a, b, c, d, color)

def logo(m, w, u, v, rad, lod):
    """Round teal disc with a white pinwheel figure, standing on the sign wall."""
    nrm = w.n; n3 = (float(nrm[0]), float(nrm[1]), 0.0)
    t3 = (float(nrm[1]), -float(nrm[0]), 0.0)
    up = (0.0, 0.0, 1.0)
    c = np.array(w.at(u, v, 0.0)) + np.array(n3) * .26
    K = 18 if not lod else 12
    th = np.linspace(0, 2 * math.pi, K, endpoint=False)
    def P(r, a, off):
        return c + np.array(t3) * (r * math.cos(a)) + np.array(up) * (r * math.sin(a)) + np.array(n3) * off
    cf, cb = c + np.array(n3) * .10, c + np.array(n3) * -.06
    for k in range(K):
        a0, a1 = th[k], th[(k + 1) % K]
        _qf(m, "plastic", cf, P(rad, a0, .10), P(rad, a1, .10), cf, n3, TEAL)
        _qf(m, "plastic", cb, P(rad, a1, -.06), P(rad, a0, -.06), cb, (-n3[0], -n3[1], 0), TEAL)
        _qf(m, "plastic", P(rad, a0, -.06), P(rad, a1, -.06), P(rad, a1, .10), P(rad, a0, .10),
            (t3[0] * math.cos((a0 + a1) / 2) + up[0] * math.sin((a0 + a1) / 2),
             t3[1] * math.cos((a0 + a1) / 2) + up[1] * math.sin((a0 + a1) / 2),
             math.sin((a0 + a1) / 2)), TEAL)
    if not lod:                                        # white pinwheel: 4 swept arms
        for k in range(4):
            a = k * math.pi / 2 + .26
            q = [P(.16, a - .30, .115), P(.16, a + .34, .115), P(rad * .78, a + .95, .115), P(rad * .78, a + .38, .115)]
            _qf(m, "plastic", q[0], q[1], q[2], q[3], n3, "#f2f1ec")
            q = [P(rad * .78, a + .38, .115), P(rad * .78, a + .95, .115), P(rad * .97, a + 1.55, .115), P(rad * .97, a + .85, .115)]
            _qf(m, "plastic", q[0], q[1], q[2], q[3], n3, "#f2f1ec")

# ------------------------------------------------------------------ shop bays from POIs
def _bays(w, pois, spans, L):
    sel = []
    for p in pois:
        lv = str(p.get("level") or "")
        kind = p.get("kind") or ""
        ok0 = "0" in [s for s in lv.split(";") if s] or "-1" in [s for s in lv.split(";") if s]
        okN = lv == "" and (kind.startswith("shop=") or kind in
                            ("amenity=cafe", "amenity=fast_food", "amenity=restaurant", "amenity=ice_cream"))
        if ok0 or okN: sel.append((p["at"], p))
    sel.sort(key=lambda t: t[0])
    merged = []
    for at, p in sel:
        if merged and at - merged[-1][0] < 3.0: continue
        merged.append((at, p))
    out = []
    for i, (at, p) in enumerate(merged):
        lo = max(0.0, at - 4.0) if i == 0 else (merged[i - 1][0] + at) / 2
        hi = min(L, at + 4.0) if i == len(merged) - 1 else (at + merged[i + 1][0]) / 2
        if hi - lo < 1.6: continue
        if any(not (hi < a - .3 or lo > b + .3) for a, b in spans): continue
        out.append((lo, hi, p))
    return out

# ------------------------------------------------------------------ facade pieces
def ribbon(m, w, va, vb, lod, glass=RIB):
    if lod:
        m.panel("glass_curtain", w, .05, va, w.L - .1, vb - va, .04, glass); return
    n = max(1, round(w.L / 3.1)); bw = w.L / n
    for j in range(n):
        m.panel("glass_curtain", w, j * bw + .06, va, bw - .12, vb - va, .04, glass)
    for j in range(n + 1):
        m.block("metal", w, min(w.L - .12, max(0, j * bw - .06)), va - .12, .12, vb - va + .24, 0, .10, MULL)

def ground(m, w, ei, lod, r, pois, spans, shop=True):
    """Glazed ground floor: shopfronts on the POI bays, plain glass between."""
    m.panel("glass_shop", w, .05, VG_ + .15, w.L - .1, CANOPY - .15, .03, "#54686f")
    if shop and not lod:
        for (u0, u1, p) in _bays(w, [q for q in pois if q.get("edge") == ei], spans, w.L):
            shopfront(m, w, u0, u1, .15, CANOPY - .2, lod,
                      rng("w175928333", "shop", ei, round(u0, 1)),
                      name=p.get("name"), kind=(p.get("kind") or "").split("=", 1)[-1])
    elif lod == 1 and shop:
        for (u0, u1, p) in _bays(w, [q for q in pois if q.get("edge") == ei], spans, w.L):
            shopfront(m, w, u0, u1, .15, CANOPY - .2, lod, None, name=p.get("name"))
    if not lod:
        n = max(1, round(w.L / 2.9)); bw = w.L / n
        for j in range(n + 1):
            m.block("metal", w, min(w.L - .1, max(0, j * bw - .05)), .15, .10, CANOPY - .15, .03, .12, MULL)

def picture_frame(m, w, u0, u1, v0, v1, lod):
    """Huge burnt-orange frame standing proud of the NW facade: a deep open
    loggia, dark matte interior, light soffit and slab edges inside."""
    mb, p = 2.0, 1.5
    m.panel("plastic", w, u0, v0, u1 - u0, v1 - v0, .03, "#333e44")   # dark interior
    if not lod:
        m.panel("concrete_panel", w, u0, v1 - .55, u1 - u0, .55, .04, "#cfccc2")     # soffit
        m.panel("concrete_panel", w, u0, v0, u1 - u0, .45, .04, "#c4c0b4")           # slab edge
        m.panel("glass", w, u0 + .3, v0 + 1.0, u1 - u0 - .6, 1.05, .05, "#8fa5ab")   # railing
        m.block("metal", w, u0 + .3, v0 + 2.05, u1 - u0 - .6, .06, .04, .10, "#787e82")
    bars = [(u0 - mb, v1, u1 + mb, v1 + mb), (u0 - mb, v0 - mb, u1 + mb, v0),
            (u0 - mb, v0 - mb, u0, v1 + mb), (u1, v0 - mb, u1 + mb, v1 + mb)]
    if lod:
        for (a, b, c, d) in bars:
            m.panel("plastic", w, a, b, c - a, d - b, p - .02, ORANGE)
    else:
        for (a, b, c, d) in bars:
            m.block("plastic", w, a, b, c - a, d - b, .02, p, ORANGE)
            m.block("plastic", w, a, b, c - a, d - b, p - .02, p, _tint(ORANGE, 1.06))

# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    global VG_
    ring = _ccw(b.ring)
    z0, zg = b.z0, b.zg
    VG_ = zg - z0                      # ground floor in wall-local v
    vg = VG_
    wc = P.get("wall_color") or BEIGE
    rc = P.get("roof_color") or ROOF
    ac = P.get("accent") or GOLD
    ZEa, PTa = z0 + vg + ZE, z0 + vg + PT
    pois = b.get("pois") or []
    spans = {}
    for e in b.get("entrances") or []:
        wdt = 8.0 if e["kind"] == "main" else 5.0
        u0 = max(0.0, e["at"] - wdt / 2)
        spans.setdefault(e["edge"], []).append((u0, u0 + wdt))

    if lod == 2:
        m.prism("flat", ring, z0, ZEa + .9, color="#bfb9ab", top_mat="flat", top_color=rc)
        cx, cy = 2241.0, -2079.0
        m.box("flat", (cx + .5, cy + .6, z0 + vg + (PT - 2.3)), (23.5, 1.6, 4.6), 141.0, ORANGE)
        m.box("flat", (2251.9, -2082.3, z0 + vg + (BAND0 + BAND1) / 2 + 2.0), (12.0, 1.0, BAND1 - BAND0 - 3.0), 217.2, WHITE)
        m.box("flat", (cx - 6.0, cy - 4.4, z0 + vg + 21.4), (17.0, .7, 3.2), 141.0, ac)
        m.box("flat", (2052.0, -2252.0, ZEa + 5.25), (34.0, 24.0, 10.5), 15.0, BRONZE)
        return

    ws = [Wall(ring[i], ring[(i + 1) % len(ring)], z0, ZEa) for i in range(len(ring))]
    PORTAL = (43, 44)
    def is_nw(w):
        return w.n[1] > .25 and w.n[0] < -.15
    CURTAIN = (38, 39, 40, 41)

    for i, w in enumerate(ws):
        if w.L < 1.2:
            m.wall("concrete_panel", w, color=wc); continue
        if i in PORTAL:
            continue                                   # drawn separately
        # ---- wall body
        nw = is_nw(w)
        m.wall("metal" if nw else "concrete_panel", w, color=SILVER if nw else wc)
        # ---- ground floor
        ground(m, w, i, lod, r, pois, spans.get(i, []), shop=(i not in CURTAIN))
        # continuous canopy / fascia over the shopfronts
        m.block("metal", w, 0, vg + CANOPY, w.L, .40, 0, 1.0, _tint(ORANGE, 1.02))
        m.block("metal_dark", w, 0, vg + CANOPY - .12, w.L, .14, 0, .10, "#3f4347")
        # ---- upper bands
        if i in CURTAIN:
            if lod:
                m.panel("glass_curtain", w, .05, vg + .3, w.L - .1, ZE - .9 - .3, .04, PG)
            else:
                m.panel("glass_curtain", w, .05, vg + .3, w.L - .1, ZE - 1.2, .04, PG)
                n = max(1, round(w.L / 1.7))
                for j in range(n + 1):
                    m.block("metal", w, min(w.L - .1, max(0, j * w.L / n - .05)), vg + .3, .10, ZE - 1.2, .04, .14, MULL)
                for k in range(1, 3):
                    m.block("concrete_panel", w, 0, vg + k * FL - .3, w.L, .6, .04, .12, BEIGE_D)
        elif nw:
            ribbon(m, w, vg + 5.3, vg + 8.5, lod)
            if not lod:
                x = 1.55
                while x < w.L - 1.0:
                    if not (5.0 < x < 9.0 and i == 9):   # leave the Cinema City sign clear
                        m.block("metal", w, x, vg + 4.95, .05, ZE - 5.85, 0, .05, SEAM)
                    x += 1.55
        else:
            ribbon(m, w, vg + 5.3, vg + 8.5, lod)
            ribbon(m, w, vg + 9.9, vg + 12.9, lod)
            if not lod:
                m.block("concrete_panel", w, 0, vg + 8.7, w.L, 1.0, 0, .06, BEIGE_D)
                m.block("concrete_panel", w, 0, vg + 13.1, w.L, .7, 0, .06, BEIGE_D)
        # ---- parapet + coping
        m.block("metal" if nw else "concrete_panel", w, 0, w.H, w.L, .9, -.40, -.02, _tint(SILVER if nw else wc, .97))
        m.block("concrete", w, 0, w.H + .9, w.L, .12, -.45, .03, CAP)

    # ---- roof deck
    m.polygon("roof_bitumen", ring, ZEa, color=rc)

    # ---- north-west picture frames (photo: two giant orange frames)
    picture_frame(m, ws[4], 3.0, 27.6, vg + 5.6, vg + 13.4, lod)
    picture_frame(m, ws[7], 8.0, 36.0, vg + 5.6, vg + 13.4, lod)
    # ---- Cinema City lettering on the far NW wall
    text(m, [ws[9]], 14.0, vg + 5.5, 1.5, "CINEMA CITY", CC, .03, .40, lod=lod)

    # ---- south-facade entrance (edge 21) and garage doors (edges 22, 28)
    w = ws[21]
    m.panel("glass_shop", w, 24.3, vg + .15, 5.4, 3.9, .06, "#41565e")
    m.block("metal", w, 23.9, vg + 4.05, 6.2, .22, 0, 2.3, "#cfcbc2")
    m.block("metal_dark", w, 23.9, vg + 3.95, 6.2, .12, 0, .10, STEEL)
    for ei in (22, 28):
        w = ws[ei]
        m.panel("metal_dark", w, 1.0, vg + .1, 5.2, 3.3, .05, "#3a3d40")
        m.block("metal", w, .8, vg + 3.45, 5.6, .18, 0, .8, "#8d9094")

    # ---- the entrance portal, edges 43 + 44 ------------------------------
    w43, w44 = ws[43], ws[44]
    for i, w in ((43, w43), (44, w44)):
        m.panel("glass_curtain", w, 0, vg, w.L, 13.4, -.45, PG)          # recessed glass
        if not lod:
            n = max(1, round(w.L / 2.35))
            for j in range(n + 1):
                m.block("metal", w, min(w.L - .1, max(0, j * w.L / n - .05)), vg, .10, 13.4, -.42, -.30, MULL)
            for k in range(1, 3):
                m.block("metal", w, 0, vg + k * FL - .06, w.L, .12, -.42, -.30, MULL)
            rr = rng("w175928333", "gfx", i)                             # white poster squares on the glass
            for k in range(3):
                gu = 1.2 + rr.random() * (w.L - 4.2); gv = vg + 6.0 + rr.random() * 5.2; g = 1.7; t = .09
                for (a, b, c, d) in ((gu, gv, gu + g, gv + t), (gu, gv + g - t, gu + g, gv + g),
                                     (gu, gv, gu + t, gv + g), (gu + g - t, gv, gu + g, gv + g)):
                    m.block("plastic", w, a, b, c - a, d - b, -.41, -.38, "#e7e5dc")
        z = vg + 13.3
        while z < PT - 1.9:
            m.block("metal", w, 0, z, w.L, .32, -.34, -.02, LOUV if int((z - vg) * 2) % 2 else _tint(LOUV, 1.22))
            z += .52
        # orange cladding: top beam, orange band over the ground-floor glass
        m.block("plastic", w, -.8, PT - 2.0, w.L + 1.0, 2.0, -.50, .85, ORANGE)
        m.block("plastic", w, -.8, PT - .12, w.L + 1.0, .12, -.50, .87, _tint(ORANGE, 1.1))
        m.block("plastic", w, 0, vg + CANOPY - .1, w.L, 1.15, -.50, .9, ORANGE)
    m.block("plastic", w43, -1.0, vg, 2.6, PT - 2.0, -.50, .85, ORANGE)
    m.block("plastic", w44, w44.L - 1.6, vg, 2.6, PT - 2.0, -.50, .85, ORANGE)
    # restaurant terrace at L1 inside the portal
    for w in (w43, w44):
        m.block("concrete", w, 0, vg + FL - .35, w.L, .5, -.45, .06, "#c9c5ba")
        m.panel("glass", w, .3, vg + FL + .15, w.L - .6, 1.15, -.02, "#9fb4ba")
        m.block("metal", w, .3, vg + FL + 1.30, w.L - .6, .07, -.04, .02, "#7c8286")
    # entrance doors under the portal
    w = w44
    m.panel("glass_shop", w, .4, vg + .1, 4.6, 3.1, -.30, "#37474f")
    m.block("metal", w, .2, vg + 3.2, 5.0, .16, -.40, .10, "#d8d5cd")
    m.block("metal", w, 2.55, vg + .1, .12, 3.1, -.30, -.18, STEEL)

    # ---- white sign screen on the wing (edge 42); letters stand free -------
    w = ws[42]
    b0 = vg + ZE + .1
    m.block("plastic", w, 0, b0, w.L, vg + BAND1 - b0, -.60, .10, WHITE)
    m.block("plastic", w, 0, vg + BAND1, w.L, .14, -.62, .12, _tint(WHITE, .94))
    # letters + logo
    chain = (ws[43], ws[44])
    xc = chain[0].L
    wp = text_width("PARADISE", 2.9)
    wc_ = text_width("CENTER", 1.55, track=.45)
    wid = max(wp, wc_)
    Lc = sum(w.L for w in chain)
    f0, f1 = max(.3, xc - wid / 2 - .9), min(Lc - .3, xc + wid / 2 + .9)
    if not lod:                                     # slim steel frame the letters stand on
        cum = [0.0]
        for w in chain: cum.append(cum[-1] + w.L)
        for j, w in enumerate(chain):
            a, b = max(f0, cum[j]) - cum[j], min(f1, cum[j + 1]) - cum[j]   # local u on this wall
            if b - a < .3: continue
            m.block("metal", w, a, vg + PT - .1, b - a, .16, -.05, .06, STEEL)
            m.block("metal", w, a, vg + 22.92, b - a, .16, -.05, .06, STEEL)
            u = a + .5
            while u < b - .2:
                m.block("metal", w, u, vg + PT - .1, .12, 22.92 - PT + .22, -.04, .05, STEEL)
                u += 4.3
    text(m, chain, xc, vg + 19.9, 2.9, "PARADISE", ac, .12, .44, lod=lod)
    text(m, chain, xc, vg + 18.15, 1.55, "CENTER", GREEN, .12, .40, track=.45, lod=lod)
    logo(m, ws[42], 8.3, vg + 21.2, 2.0, lod)

    # ---- bronze cinema box on the roof, SW end ----------------------------
    cx, cy, rot = 2052.0, -2252.0, 15.0
    a, bb = 17.0, 12.0
    rc_ = math.radians(rot); C, S = math.cos(rc_), math.sin(rc_)
    corners = [(cx + u * C - v * S, cy + u * S + v * C) for u, v in ((-a, -bb), (a, -bb), (a, bb), (-a, bb))]
    zb, zt = ZEa, ZEa + 10.5
    for k in range(4):
        p, q = corners[k], corners[(k + 1) % 4]
        m.quad("metal", (*p, zb), (*q, zb), (*q, zt), (*p, zt), BRONZE)
        if not lod:
            z = zb + .35
            while z < zt - .3:
                m.quad("metal", (*p, z), (*q, z), (*q, min(z + .26, zt - .2)), (*p, min(z + .26, zt - .2)), _tint(BRONZE, 1.3))
                z += .55
    m.polygon("metal", corners, zt, color=_tint(BRONZE, 1.15))
    if not lod:
        for k in range(4):
            p, q = corners[k], corners[(k + 1) % 4]
            m.quad("metal", (*p, zt), (*q, zt), (*q, zt + .3), (*p, zt + .3), _tint(BRONZE, .8))

    # ---- roof units and skylight monitors along the spine (lod 0)
    if not lod:
        for (fx, fy) in ((2150.0, -2230.0), (2185.0, -2205.0), (2120.0, -2248.0), (2205.0, -2160.0)):
            m.box("metal", (fx, fy, ZEa + 1.1), (6.0, 3.0, 2.2), 42.0, "#8d9094")
            m.box("metal_dark", (fx, fy, ZEa + 2.28), (6.2, 3.2, .16), 42.0, "#5a5e62")
        for (fx, fy) in ((2128.0, -2212.0), (2172.0, -2182.0)):
            m.box("concrete_panel", (fx, fy, ZEa + .8), (38.0, 4.6, 1.6), 42.0, "#b9b5aa")
            m.box("glass_curtain", (fx, fy, ZEa + 1.68), (37.0, 3.8, .3), 42.0, RIB)