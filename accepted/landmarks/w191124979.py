"""w191124979 — The Mall, Mladost 1 SE / Tsarigradsko шосе (cell c47_-2).

The real building (five reference photos, 2010-2020) is a three-storey grey
concrete retail slab with: a projecting curved barrel-vaulted glass atrium at
the WSW entrance carrying the "the Mall" logo (orange M, grey "all", rainbow
stripe bar); two blue-green glass curtain-wall office towers at the SW end
(the taller one wears a Carrefour roof sign in the 2010 photos, a bank on its
podium later); vertical red/orange/yellow/grey stripe panels and brand fascia
rows (H&M, ZARA, Peek&Cloppenburg, TECHNOPLIS...) along the entrance facade
and the SE flank; a low wavy grey canopy over the plaza; flat roof with
parapet and raked masts at the NE end.

The OSM way carries six interior parts.  The two SW tower parts (w339118780
16 fl / 46.9 m, w191149025 13 fl / 38.2 m) are the visible towers and are
built at their data heights.  The four mid-bar parts (7-9 fl) do NOT appear in
any photo - the bar reads three storeys everywhere else - so they are folded
into the slab; the western part gets a low glass clerestory over its hall.

Wall-local frame: u along the wall, v up from b.z0 (metres), n out from the
wall face.  Ground (zg) sits at BASE = zg - z0 above the wall base.
"""
import math
import numpy as np
from ks import Wall
from signs import sign_uv

# ---- palette (sun-faded greys; saturated colour only on signs)
CONC    = "#b6b1a6"     # grey concrete panel facade
CONC_D  = "#9d988d"     # shaded panels, plinth, parapet
CONC_P  = "#c4bfb2"     # sun-bleached panel patches
GLASS   = "#5d6d7a"     # blue-green curtain wall
GLASS_D = "#303c46"     # lobby / entrance glass
SHOPG   = "#3c4850"     # shopfront film
SPAND   = "#39434d"     # dark spandrel / ribbon glass above stripes
METAL   = "#565a5e"     # mullions, frames, railing
METAL_D = "#33363a"     # transoms, canopy edge, masts
ROOF    = "#7e7a72"     # medium sun-faded roof (photo 2)
FASCIA  = "#ddd8ca"     # fascia light-box
STRIPE  = ["#a03830", "#bf7430", "#c8a13c", "#97948c", "#cfcabf"]
ORANGE  = ["#b3402a", "#c07a2e", "#a03830", "#bf7430"]
MALL_OR = "#e87d1e"     # logo orange M
MALL_GY = "#e9e6df"     # logo white "all"
RAINBOW = ["#d43a2f", "#e87d1e", "#e8c33a", "#7fb03a", "#3aa0c8", "#4858c0",
           "#8a4ab0", "#d43a6a", "#e87d1e", "#7fb03a", "#e8c33a", "#3aa0c8"]
CARREF  = "#2b4ea2"     # Carrefour blue
MIXED   = "#8b9096"     # lod2 flat

# ---- masses (metres)
BAR_H   = 11.72              # eaves of the 3-storey slab (b.z1)
GFH     = 4.2                # ground-floor shopfront height above zg
BAY   = (7, 8, 9, 10, 11, 12)  # projecting glazed entrance bay (ring walls e7..e12, photo 3)
LOG_T0, LOG_T1 = 54.6, 70.6    # flat logo chord across the bay apex (m along the entrance line)
LOG_OFF = 7.55                 # logo chord offset (clears the apex corner at +7.44 by >2 cm)
ATR_RISE = 6.2               # arc rise of the bay crown above the eaves
SIGN_SZ = (2.3, .58)         # fascia sign size (4:1 atlas cells)


def _tint(c, k):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


def _edge_wall(ring, i, z0, z1):
    return Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1)


# ---------------------------------------------------------------- block letters
GLYPHS = {
    # M as four solid quads (two stems + two diagonals meeting at mid) - reads at distance
    "M": [(0, 0, 1.2, 7), (3.6, 0, 4.8, 7),
          [(0.6, 7), (1.8, 7), (2.8, 2.2), (1.95, 2.2)], [(3.0, 7), (4.2, 7), (2.85, 2.2), (2.0, 2.2)]],
    "a": [(0, 0, 4.4, 1), (0, 1, 1.1, 4.6), (3.3, 0, 4.4, 5), (1.1, 3.4, 4.4, 4.4), (1.1, 4.6, 3.3, 5.4)],
    "l": [(3.0, 0, 4.1, 7)],
    "t": [(1.6, 1.6, 2.7, 7), (0.4, 1.6, 4.0, 2.6)],
    "h": [(0, 0, 1.1, 7), (1.1, 3.2, 2.2, 4.2), (2.2, 0, 3.3, 4.2), (1.1, .8, 2.2, 1.6)],
    "e": [(0, 1, 4.4, 2), (0, 1, 1.1, 4.6), (0, 4.4, 4.4, 5.4), (0, 0, 4.4, 1), (3.3, 2, 4.4, 4.6)],
    "C": [(0, 1, 4.4, 2), (0, 1, 1.1, 6), (0, 6, 4.4, 7)],
    "r": [(0, 0, 1.1, 5), (1.1, 3.6, 3.4, 5)],
    "f": [(1.6, 0, 2.7, 7), (0.4, 4.6, 4.0, 5.6)],
    "o": [(0, 1, 4.4, 2), (0, 1, 1.1, 4.6), (3.3, 1, 4.4, 4.6), (0, 4.4, 4.4, 5.4)],
    "u": [(0, 2.4, 1.1, 5), (3.3, 0, 4.4, 5), (1.1, 0, 2.2, 1), (2.2, 3.4, 3.3, 4.4)],
}
ADV = {"M": 5.6, "a": 5.0, "l": 4.6, "t": 4.2, "h": 4.8, "e": 4.8,
       "C": 5.0, "r": 3.6, "f": 3.6, "o": 5.0, "u": 5.0}


def _stroke(m, w, q, n0, n1, color, mat="flat"):
    """One letter stroke as a thin prism on the wall (q in wall-local u,v)."""
    (ax, ay), (bx, by), (cx, cy) = q[0], q[1], q[2]
    if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) < 0: q = (q[0], q[3], q[2], q[1])
    out = [w.at(a, bb, n1) for a, bb in q]
    inn = [w.at(a, bb, n0) for a, bb in q]
    for i in range(1, 3):
        m.tri(mat, np.array([out[0], out[i], out[i + 1]]), None, color)
        m.tri(mat, np.array([inn[0], inn[i + 1], inn[i]]), None, color)
    for i in range(4):
        j = (i + 1) % 4
        m.quad(mat, out[i], out[j], inn[j], inn[i], color)


def block_text(m, w, u, v, text, h, color, n=0.0, depth=.12, mat="flat"):
    s = h / 7.0
    for ch in text:
        g = GLYPHS.get(ch)
        if g:
            for st in g:
                q = st if len(st) == 4 and isinstance(st[0], tuple) else \
                    [(st[0], st[1]), (st[2], st[1]), (st[2], st[3]), (st[0], st[3])] if len(st) == 4 else st
                q = [(u + a * s, v + b * s) for a, b in q]
                _stroke(m, w, q, n, n + depth, color, mat)
        u += ADV.get(ch, 5.0) * s
    return u


def text_width(text, h):
    return sum(ADV.get(c, 5.0) for c in text) * h / 7.0


# ---------------------------------------------------------------- build
def build(b, m, lod, r, P):
    z0, zg, z1 = b.z0, b.zg, b.z1
    ring = [tuple(p[:2]) for p in b["ring"]]
    N = len(ring)
    BASE = zg - z0                       # ground above the wall base (10.69)
    TOP = BAR_H - z0                     # eaves in wall frame (22.09)
    RIB0 = BASE + GFH + .5               # top ribbon glazing starts
    LOU_T = BASE + GFH + 3.2             # louver band starts
    parts = {p["id"]: p for p in b["parts"]}

    # entrance line A..B (e6..e13): one straight facade, verified same bearing
    A = ring[6]; B = ring[14]
    dl = (B[0] - A[0], B[1] - A[1]); LL = math.hypot(*dl); dl = (dl[0] / LL, dl[1] / LL)
    nn = (dl[1], -dl[0])                 # WSW, outward
    def line(t, off=0.0):
        return (A[0] + dl[0] * t + nn[0] * off, A[1] + dl[1] * t + nn[1] * off)
    ent = (7674.0, -1891.1)              # main-entrance POI point
    t_ent = (ent[0] - A[0]) * dl[0] + (ent[1] - A[1]) * dl[1]

    def t_of(p):
        return (p[0] - A[0]) * dl[0] + (p[1] - A[1]) * dl[1]
    BAY_T0, BAY_T1 = t_of(ring[8]), t_of(ring[13])     # crown springs at the bay ends
    ATR_V0 = TOP - 1.2
    def vtop(t):
        return ATR_V0 + ATR_RISE * math.sin(math.pi * min(max((t - BAY_T0) / (BAY_T1 - BAY_T0), 0), 1))

    # ============================== lod 2: flat prisms
    if lod == 2:
        m.prism("flat", ring, z0, BAR_H, [], top=True, color=MIXED)
        for pid in ("w339118780", "w191149025"):
            pr = parts.get(pid)
            if pr: m.prism("flat", [tuple(q[:2]) for q in pr["ring"]], z0, zg + pr["height"], [], top=True, color=MIXED)
        return

    # ============================== lod 1: prisms + bands
    if lod == 1:
        m.prism("concrete", ring, z0, BAR_H, [], top=True, color=CONC, top_color=ROOF)
        ws = [_edge_wall(ring, i, z0, BAR_H) for i in range(N)]
        for wi, w in enumerate(ws):
            if w.L < 1.2: continue
            m.panel("plastic", w, .3, BASE + .15, w.L - .6, GFH - .5, .05, _tint(SHOPG, .9 + .15 * r.random()))
            m.panel("plastic", w, .2, BASE + GFH - .35, w.L - .4, .75, .06, FASCIA)
            if wi in BAY:                      # glazed entrance bay + crown (photo 3)
                m.panel("glass", w, .4, RIB0, w.L - .8, TOP - 1.2 - RIB0, .04, GLASS)
                m.quad("plastic", w.at(0, TOP - 1.2, .05), w.at(w.L, TOP - 1.2, .05),
                       w.at(w.L, vtop(t_of(ring[(wi + 1) % N])) + .8, .05),
                       w.at(0, vtop(t_of(ring[wi])) + .8, .05), GLASS_D)
            else:
                m.panel("glass", w, .5, RIB0, w.L - 1.0, LOU_T - .2 - RIB0, .03, _tint(SPAND, .9 + .1 * r.random()))
                m.block("concrete", w, 0, TOP - .85, w.L, .85, -.1, .12, CONC_D)
        # towers: prism + one shadow line per floor
        for pid in ("w339118780", "w191149025"):
            pr = parts.get(pid)
            if not pr: continue
            rr = [tuple(q[:2]) for q in pr["ring"]]
            h, nf = pr["height"], int(pr["levels"])
            m.prism("glass_curtain", rr, z0, zg + h, [], top=True, color=GLASS, top_color=ROOF)
            for i in range(len(rr)):
                w = _edge_wall(rr, i, z0, zg + h)
                for f in range(1, nf):
                    v0 = BASE + GFH + (f - 1) * (h - GFH) / (nf - 1)
                    m.panel("metal_dark", w, 0, v0 + (h - GFH) / (nf - 1) - .18, w.L, .18, .07, METAL_D)
        return

    # ============================== lod 0 ==============================
    ws = [_edge_wall(ring, i, z0, BAR_H) for i in range(N)]
    tints = [.96 + .08 * r.random() for _ in range(N)]
    STRIPE_Z = {13: (3.0, 58.0, STRIPE), 0: (5.0, 50.0, ORANGE)}

    signs_by_edge = {}
    for poi in b.get("pois") or []:
        nm, kd, e, at = poi.get("name"), poi.get("kind"), poi.get("edge"), poi.get("at")
        if not nm or not kd or e is None or at is None: continue
        signs_by_edge.setdefault(e, []).append((at, kd))

    def ribbon_zone(w, wi, ua, ub):
        """default facade treatment (ribbon windows + louver band) over [ua, ub]"""
        if ub - ua < 1.2: return
        nb2 = max(1, int(round((ub - ua) / 3.2)))
        for k in range(nb2):
            uc = ua + (k + .5) * (ub - ua) / nb2
            ww = min(2.6, (ub - ua) / nb2 - .8)
            m.panel("glass", w, uc - ww / 2, RIB0, ww, LOU_T - .2 - RIB0, .045, _tint(GLASS, .9 + .15 * r.random()))
            m.panel("metal", w, uc - ww / 2 - .05, RIB0 - .05, .05, LOU_T - RIB0, .06, METAL)
            m.panel("metal", w, uc + ww / 2, RIB0 - .05, .05, LOU_T - RIB0, .06, METAL)
        m.panel("concrete", w, ua, LOU_T, ub - ua, TOP - .9 - LOU_T, .03, _tint(CONC_P, tints[wi]))
        for slv in range(4):
            m.panel("concrete", w, ua, LOU_T + .35 + slv * .75, ub - ua, .28, .06, _tint(CONC_D, .95))

    for wi, w in enumerate(ws):
        L = w.L
        if L < 1.2:
            m.wall("concrete", w, color=_tint(CONC, tints[wi])); continue
        m.wall("concrete", w, color=_tint(CONC, tints[wi]))
        # ---- ground floor: shopfront glass, mullions, fascia light-box
        m.panel("plastic", w, .35, BASE + .15, L - .7, GFH - .5, .045, _tint(SHOPG, .88 + .18 * r.random()))
        nb = max(2, int(round(L / 1.6)))
        for k in range(nb + 1):
            u = min(max(k * L / nb - .035, 0), L - .07)
            m.panel("metal", w, u, BASE + .15, .07, GFH - .5, .075, METAL)
        m.panel("plastic", w, .2, BASE + GFH - .35, L - .4, .75, .055, FASCIA)
        m.panel("metal_dark", w, 0, BASE + GFH + .4, L, .12, .07, METAL_D)
        # ---- stripe zone or ribbon windows / brand-sign wall + louver top band
        zst = STRIPE_Z.get(wi)
        stripe_on = bool(zst and L > zst[1] + 2)
        sl = sorted(signs_by_edge.get(wi, []))
        brand_wall = len(sl) >= 3 and not stripe_on
        bay_wall = wi in BAY
        if bay_wall:
            # glazed entrance bay (photo 3): 2nd/3rd floor curtain wall + arc crown over the bay
            m.panel("plastic", w, .25, BASE + GFH + .2, L - .5, LOU_T - .1 - BASE - GFH - .2, .05,
                    _tint(GLASS, .9 + .1 * r.random()))
            m.panel("plastic", w, .25, LOU_T, L - .5, TOP - 1.2 - LOU_T, .05, _tint(GLASS, .95 + .08 * r.random()))
            m.panel("metal_dark", w, 0, LOU_T - .15, L, .15, .08, METAL_D)
            m.panel("metal", w, .02, BASE + .1, .09, TOP - 1.2 - BASE - .1, .10, METAL)
            m.panel("metal", w, L - .11, BASE + .1, .09, TOP - 1.2 - BASE - .1, .10, METAL)
            tp, tq = t_of(ring[wi]), t_of(ring[(wi + 1) % N])
            m.quad("plastic", w.at(0, TOP - 1.2, .05), w.at(L, TOP - 1.2, .05),
                   w.at(L, vtop(tq), .05), w.at(0, vtop(tp), .05), _tint(GLASS, .92 + .08 * r.random()))
            m.quad("metal", w.at(0, vtop(tp) - .02, .10), w.at(L, vtop(tq) - .02, .10),
                   w.at(L, vtop(tq) + 1.15, .10), w.at(0, vtop(tp) + 1.15, .10), METAL_D)
            m.quad("metal", w.at(0, vtop(tp) + 1.15, .10), w.at(L, vtop(tq) + 1.15, .10),
                   w.at(L, vtop(tq) + 1.15, -.5), w.at(0, vtop(tp) + 1.15, -.5), "#4a4d50")
        elif stripe_on:
            u0, u1, pal = zst
            u1 = min(u1, L - 2)
            ns = max(2, int(round((u1 - u0) / 1.9)))
            for k in range(ns):
                uc = u0 + (k + .5) * (u1 - u0) / ns
                col = pal[k % len(pal)] if r.random() < .92 else _tint(pal[k % len(pal)], .8)
                m.panel("plastic", w, uc - .55, BASE + .2, 1.1, TOP - 1.25 - BASE, .06, col)
            m.panel("metal_dark", w, u0 - 1.5, TOP - 1.05, u1 - u0 + 3.0, .3, .08, METAL_D)
            for k in range(int((u1 - u0) / 2.4) + 1):          # roof terrace railing
                m.panel("metal", w, u0 + k * 2.4, TOP - .85, .06, 1.0, .05, METAL)
            m.tube("metal", [w.at(u0, TOP + .15, .02), w.at(u1, TOP + .15, .02)], .035, 5, METAL)
            ribbon_zone(w, wi, 0, u0 - 2)                  # the rest of a long striped edge
            ribbon_zone(w, wi, u1 + 2, L)                  # must not stay blank
        elif brand_wall:
            # grey sign field, two rows of big brand signs (photos 2/3: H&M, Peek&Cloppenburg, TECHNOPLIS...)
            m.panel("concrete", w, .2, BASE + GFH + .2, L - .4, LOU_T - .1 - BASE - GFH - .2, .03, _tint(CONC_P, tints[wi]))
            m.panel("metal_dark", w, 0, LOU_T - .18, L, .1, .06, METAL_D)
            for slv in range(4):                                  # louver band up to the parapet (no blank wall)
                m.panel("concrete", w, .2, LOU_T + .35 + slv * .75, L - .4, .28, .06, _tint(CONC_D, .95))
        else:
            ribbon_zone(w, wi, .2, L - .2)
        # ---- brand fascia signs from the POI list
        for i, (at, kd) in enumerate(sl):
            if at < .8 or at > L - .8: continue
            if brand_wall or bay_wall:
                wd, hh = 3.6, 1.15
                u0 = min(max(at - wd / 2, .3), L - wd - .3)
                v0 = BASE + GFH + .3 + (i % 2) * 1.45
            else:
                wd, hh = SIGN_SZ
                u0 = min(max(at - wd / 2, .3), L - wd - .3)
                v0 = BASE + GFH - .28
            m.quad("sign", w.at(u0, v0, .14), w.at(u0 + wd, v0, .14),
                   w.at(u0 + wd, v0 + hh, .14), w.at(u0, v0 + hh, .14),
                   uv=sign_uv(kd))
        # ---- parapet + coping (not on the bay: the crown glass takes over above the eaves)
        if not bay_wall:
            m.block("concrete", w, 0, TOP - .85, L, .85, 0, .12, CONC)
            m.block("metal", w, 0, TOP - .93, L, .10, 0, .16, METAL)

    # ================= logo chord at the bay apex (flat glass band + logo, photo 3) =================
    wl = Wall(line(LOG_T0, LOG_OFF), line(LOG_T1, LOG_OFF), z0, TOP + 1.0)
    for tp_, rp in ((LOG_T0, ring[9]), (LOG_T1, ring[11])):   # side returns closing the niche
        m.wall("concrete", Wall(line(tp_, LOG_OFF), rp, z0, TOP), color=_tint(CONC, .93))
    m.panel("plastic", wl, .05, BASE + .1, wl.L - .1, TOP - 1.4 - BASE - .1, .05, _tint(GLASS, .96))
    for k in range(int(wl.L / 2.5) + 1):
        m.panel("metal", wl, k * 2.5 - .04, BASE + .1, .08, TOP - 1.4 - BASE, .10, METAL)
    # entrance doors at the apex
    u_ent = (t_of(ent) - LOG_T0) / (LOG_T1 - LOG_T0) * wl.L
    m.panel("plastic", wl, u_ent - 3.2, BASE + .05, 6.4, 3.4, .12, GLASS_D)
    for s in (-3.2, -1.07, 1.07, 3.2):
        m.panel("metal", wl, u_ent + s - .04, BASE + .05, .08, 3.4, .16, METAL)
    m.block("metal_dark", wl, u_ent - 3.6, BASE + 3.5, 7.2, .18, .12, 1.0, METAL_D)
    # ---- the "the Mall" logo + rainbow bar (on the glass, high but under the crown)
    hM = 3.6
    tm = text_width("all", hM)
    u_l = (wl.L - (tm + 5.6 * hM / 7.0 + .8)) / 2
    v_l = TOP - 4.7
    block_text(m, wl, u_l, v_l, "M", hM, MALL_OR, .16, depth=.16)
    block_text(m, wl, u_l + 5.6 * hM / 7.0, v_l, "all", hM, MALL_GY, .16, depth=.16)
    block_text(m, wl, u_l + .2, v_l + hM + .3, "the", 1.3, MALL_GY, .16, depth=.14)
    barw = tm + 6.0
    for k, col in enumerate(RAINBOW):
        m.panel("plastic", wl, wl.L / 2 - barw / 2 + k * barw / len(RAINBOW), v_l - 1.0,
                barw / len(RAINBOW) * .62, .8, .18, col)

    # ================= office towers (SW end) =================
    def tower(pid, glass_col):
        pr = parts.get(pid)
        if not pr: return None
        rr = [tuple(q[:2]) for q in pr["ring"]]
        h, nf = pr["height"], int(pr["levels"])
        zr = zg + h
        tws = [_edge_wall(rr, i, z0, zr) for i in range(len(rr))]
        for w in tws:
            m.wall("glass_curtain", w, color=glass_col)
            m.panel("concrete", w, 0, 0, w.L, BASE + .2, .02, CONC_D)
            nmb = max(1, int(w.L / 2.4)); bay = w.L / nmb
            for f in range(nf):
                v0 = BASE + (.2 if f == 0 else GFH + (f - 1) * (h - GFH) / (nf - 1))
                hh = (GFH - .2) if f == 0 else (h - GFH) / (nf - 1)
                m.panel("glass", w, .08, v0, w.L - .16, hh - .15, .06, _tint(glass_col, .985 + .03 * r.random()))
                m.panel("metal_dark", w, 0, v0 + hh - .18, w.L, .18, .08, METAL_D)
            for k in range(1, nmb):
                m.panel("metal", w, k * bay - .05, BASE, .10, zr - z0 - .9 - BASE, .12, METAL)
            m.block("concrete", w, 0, zr - z0 - .9, w.L, .9, 0, .12, CONC_D)
        m.polygon("roof_bitumen", rr, zr, color=ROOF)
        return tws, zr
    resA = tower("w339118780", GLASS)
    prB = parts.get("w191149025")
    if prB:
        import shapely
        gA = shapely.Polygon([tuple(q[:2]) for q in parts["w339118780"]["ring"]])
        # 6 cm gap: a zero-gap difference leaves walls exactly coplanar with tower A -> z-flicker
        diff = shapely.Polygon([tuple(q[:2]) for q in prB["ring"]]).difference(gA.buffer(-.06))
        h, nf = prB["height"], int(prB["levels"])
        zr = zg + h
        geoms = list(diff.geoms) if diff.geom_type == "MultiPolygon" else [diff]
        for g in geoms:
            rr = list(g.exterior.coords)[:-1]
            m.prism("glass_curtain", rr, z0, zr, [], top=True, color=_tint(GLASS, .95), top_color=ROOF)
            for i in range(len(rr)):
                w = _edge_wall(rr, i, z0, zr)
                if w.L < 1.2: continue
                nmb = max(1, int(w.L / 2.4)); bay = w.L / nmb
                for f in range(nf):
                    v0 = BASE + (.2 if f == 0 else GFH + (f - 1) * (h - GFH) / (nf - 1))
                    hh = (GFH - .2) if f == 0 else (h - GFH) / (nf - 1)
                    m.panel("glass", w, .08, v0, w.L - .16, hh - .15, .06, _tint(GLASS, .985 + .03 * r.random()))
                    m.panel("metal_dark", w, 0, v0 + hh - .18, w.L, .18, .08, METAL_D)
                for k in range(1, nmb):
                    m.panel("metal", w, k * bay - .05, BASE, .10, zr - z0 - .9 - BASE, .12, METAL)
                m.block("concrete", w, 0, zr - z0 - .9, w.L, .9, 0, .12, CONC_D)
    # ---- Carrefour roof sign on the WSW-facing wall of tower A
    if resA:
        tws, zr = resA
        best, bd = None, -2
        for w in tws:
            if w.L < 12: continue
            d = w.n[0] * -.7 + w.n[1] * -.7
            if d > bd: bd, best = d, w
        if best is not None:
            w = best
            h = 3.0
            tw = text_width("Carrefour", h)
            u0 = (w.L - tw - 4.0) / 2
            v0 = zr - z0 - .05               # letters stand on the parapet line (photos 1/5)
            block_text(m, w, u0, v0, "Carrefour", h, CARREF, .15, depth=.2)
            d = h * .85                      # the C-mark: a red/blue diamond right of the word
            cu, cv = u0 + tw + 2.0, v0 + h * .55
            for col, rr in (("#c23a30", d * .5), (CARREF, d * .3)):
                m.quad("plastic", w.at(cu - rr, cv, .15), w.at(cu, cv + rr, .15),
                       w.at(cu + rr, cv, .15), w.at(cu, cv - rr, .15), col)

    # ---- western part: low hall volume over the slab (solid base + glass band + solid cap,
    #      so from above it reads as a roof pavilion, not a floating grid)
    prW = parts.get("w191149478")
    if prW:
        rr = [tuple(q[:2]) for q in prW["ring"]]
        m.prism("concrete", rr, BAR_H, BAR_H + 1.0, [], top=True, color=_tint(CONC, .97))
        m.prism("glass_curtain", rr, BAR_H + 1.0, BAR_H + 2.05, [], top=False, color=_tint(GLASS, .92))
        m.prism("concrete", rr, BAR_H + 2.05, BAR_H + 2.5, [], top=True, color=CONC_D, top_color=ROOF)
        for i in range(len(rr)):
            w = _edge_wall(rr, i, BAR_H + 1.0, BAR_H + 2.05)
            nb = max(1, int(w.L / 3.0))
            for k in range(1, nb):
                m.panel("metal", w, k * w.L / nb - .04, 0, .08, 1.05, .08, METAL)

    # ---- roof plant, raked masts at the NE end, AC rows, plant housings, skylights
    m.polygon("roof_bitumen", ring, BAR_H, color=ROOF)
    ang = math.degrees(math.atan2(dl[1], dl[0]))
    for k, (mx, my) in enumerate(((7862, -1812), (7852, -1802), (7842, -1792))):
        m.tube("metal_dark", [(mx, my, BAR_H + .2), (mx - 3.5, my + 3.5, BAR_H + 6.5 + k)], .10, 6, METAL_D)
    for k in range(6):                                     # AC row along the NE half of the roof
        ux = 7782 + k * 14.5
        uy = -1888 + k * 14.0
        for s in (-3.5, 3.5):
            m.box("metal", (ux + s * .7, uy - s * .7, BAR_H + .5), (1.7, 1.2, 1.0), ang, METAL)
    m.box("concrete", (7846, -1842, BAR_H + 1.1), (10, 5, 2.2), ang, CONC_D)     # stair/plant housing
    m.box("concrete", (7806, -1902, BAR_H + .9), (7, 4, 1.8), ang, CONC_D)
    for t in (38, 58, 78):                                 # skylight strips over the atrium hall
        sx, sy = line(t, -12)
        m.box("glass", (sx, sy, BAR_H + .3), (13, 2.6, .6), ang, _tint(GLASS, .95))
        m.box("metal", (sx, sy, BAR_H + .62), (13.4, 3.0, .08), ang, METAL)