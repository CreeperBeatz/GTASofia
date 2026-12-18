"""West Mall (бул. Царица Йоанна 15) - a modern large-box shopping centre on the
western approach to Sofia. The data gives a 170 x 68 m diagonal retail block: a
16 m main box (two shop levels + clerestory over an underground car park) and a
37.4 x 10.6 m anthracite volume at the north-west end that rises to 25.4 m right
on the boulevard line. That tower face is the landmark: a full-height glass
entrance portal with a dark canopy at the bottom and big white "WEST MALL"
letters near the top. The terrain falls ~4.7 m from the boulevard side to the
south-east, so the south-east facades stand on a bare concrete plinth and a wide
exterior stair runs down to the street at the south-west; the north-west
entrance is at grade. Light warm-grey fibre-cement panels with dark joint lines
wrap the box, ribbon glazing runs above the ground floor, tenant shopfronts
(the real names from the map data) line the long north-east facade, and the flat
roof carries strip skylights and HVAC units.

Params: wall_color (light cladding), accent (anthracite tower), roof_color,
height (uniform scale of all vertical dimensions)."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon
from ks import Wall, Opening, rng, ground
from arch.utility import _ccw, walls, _tint
from parts.shops import shopfront

# ------------------------------------------------------------------ palette
LIGHT = "#c6c7c1"          # light warm-grey fibre-cement cladding
DARK = "#3c4146"           # anthracite: the tower volume
JOINT = "#8f9189"          # recessed-look joint lines on the light cladding
JOINT_D = "#2c3136"        # joint lines on the anthracite
GLASS = "#5d7078"          # blue-grey sky-reflecting glass
GLASS2 = "#4e5f68"         # darker panes (doors)
FRAME = "#2e3338"          # curtain-wall mullions
PLINTH = "#98958c"         # bare concrete plinth under the sloping side
ROOF = "#7a7870"           # roof membrane (grey, like the real ones)
TRIM = "#d4d5d0"           # pale coping
WHITE = "#eef0ea"          # the WEST MALL letters
CONC = "#a5a29a"           # steps
STEEL = "#565b60"          # railings, HVAC casings
SKYW = "#55656e"           # skylight glass (darker so the caps read from above)

# ------------------------------------------------------------------ dimensions (metres above the ground floor)
BOX_H = 16.0               # top of the main box
TWR_H = 25.4               # top of the boulevard tower volume
GF_H = 4.8                 # ground-floor glazing height
BANDS = ((5.9, 8.9), (10.0, 13.0))    # the two ribbon-window bands
PORT_W = 24.0              # entrance portal width on the tower face
PORT_H = 9.5               # ... and its height
CAN_V, CAN_T, CAN_D = 10.0, .5, 4.0   # canopy level, thickness, projection
SIGN_H = 3.0               # WEST MALL letter height
SIGN_V = 18.2              # ... its base above the ground floor
TERR_D = 2.6               # depth of the raised walkway along the sunken facades
STAIR_U = 78.1             # exterior stair position on the south-west facade (EasyPay)
S5A_U, S5B_U = 20.0, 116.0 # the two stairs down from the tenant walkway (service side)
DOOR_W = 6.0               # ... and its width

GL = {  # stroke letters, cap height 1, box ~.62 wide
    "A": [(0, 0, .31, .98), (.31, .98, .62, 0), (.12, .38, .50, .38)],
    "E": [(0, .02, 0, .98), (0, .98, .56, .98), (0, .50, .46, .50), (0, .02, .56, .02)],
    "L": [(0, .02, 0, .98), (0, .02, .52, .02)],
    "M": [(0, .02, 0, .98), (0, .98, .31, .10), (.31, .10, .62, .98), (.62, .98, .62, .02)],
    "S": [(.56, .80, .10, .98), (.10, .98, 0, .72), (0, .72, .14, .53), (.14, .53, .44, .42),
          (.44, .42, .60, .22), (.60, .22, .44, 0), (.44, 0, .02, .14)],
    "T": [(0, .98, .62, .98), (.31, .98, .31, .02)],
    "W": [(0, .98, .17, .02), (.17, .02, .35, .60), (.35, .60, .53, .02), (.53, .02, .70, .98)],
}
WIDE = {"M": .82, "W": .92}


def _seg(m, mat, w, x0, y0, x1, y1, t, n0, n1, color):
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
    return sum(.42 * h if ch == " " else WIDE.get(ch, .68) * h for ch in s)


def _text(m, w, u, v, h, s, color, n0, n1, mat="plastic"):
    t = .15 * h
    x = 0.0
    for ch in s:
        if ch == " ":
            x += .42 * h
            continue
        for x0, y0, x1, y1 in GL[ch]:
            _seg(m, mat, w, u + x + x0 * h, v + y0 * h, u + x + x1 * h, v + y1 * h, t, n0, n1, color)
        x += WIDE.get(ch, .68) * h
    return x


def _named(pois, i):
    return sorted([p for p in (pois or [])
                   if p.get("edge") == i and str(p.get("level") or "0").split(";")[0] in ("0", "")
                   and p.get("name")], key=lambda p: p["at"])


# ------------------------------------------------------------------ facade pieces (all v in wall coords, vg = floor level)
def _joints(m, w, vg, s, v0, v1, color):
    """Thin dark joint lines: vertical on the light cladding."""
    L = w.L
    n = max(1, round(L / 2.7))
    for k in range(1, n):
        u = k * L / n
        m.block("metal_dark", w, u - .03, vg + v0, .06, v1 - v0, .0, .03, color)


def _bands(m, w, lod, vg, s, skip=()):
    """Ribbon glazing above the ground floor + clerestory. The wall is drawn by the caller."""
    L = w.L
    if L < 1.2:
        return
    for (b0, b1) in BANDS:
        v0, v1 = vg + b0 * s, vg + b1 * s
        h = v1 - v0
        nb = max(1, round(L / 3.4))
        sw = L / nb
        gw = min(3.05, sw - .35)
        if gw < .6:
            continue
        for k in range(nb):
            c = k * sw + sw / 2
            if any(a - 1.2 < c < b + 1.2 for a, b in skip):
                continue
            u = k * sw + (sw - gw) / 2
            m.panel("glass", w, u, v0, gw, h, .04, _tint(GLASS, 1.0 + .04 * math.sin(c * 1.7 + b0)))
            if lod == 0:
                m.block("metal_dark", w, u - .05, v0 - .06, gw + .1, .06, .0, .08, FRAME)
                m.block("metal_dark", w, u - .05, v1, gw + .1, .06, .0, .08, FRAME)
                m.block("metal_dark", w, u + gw / 2 - .03, v0, .06, h, .0, .07, FRAME)


def _gf_glass(m, w, lod, vg, s, door_at=None, skip=()):
    """Ground-floor shop glazing: curtain bays ~3.4 m with dark mullions."""
    L = w.L
    if L < 2.5:
        return
    nb = max(1, round(L / 3.4))
    sw = L / nb
    for k in range(nb):
        u0, u1 = k * sw + .45, (k + 1) * sw - .45
        c = (u0 + u1) / 2
        if u1 - u0 < .8:
            continue
        if any(a - .2 < c < b + .2 for a, b in skip):
            continue
        if door_at is not None and abs(c - door_at) < 1.6:
            u0, u1 = door_at - 1.3, door_at + 1.3
        m.panel("glass_curtain", w, u0, vg + .12, u1 - u0, GF_H * s - .5, .05, _tint(GLASS, 1.0 + .03 * math.sin(c * .9)))
        if lod == 0:
            m.block("metal_dark", w, u0 - .07, vg, .09, GF_H * s - .25, .0, .12, FRAME)
            m.block("metal_dark", w, u1 - .02, vg, .09, GF_H * s - .25, .0, .12, FRAME)
            m.block("metal_dark", w, u0 - .07, vg + GF_H * s - .33, u1 - u0 + .14, .1, .0, .12, FRAME)
    if lod == 0 and door_at is not None:
        u = door_at
        m.block("metal_dark", w, u - 1.42, vg, .12, 2.85, .0, .16, FRAME)
        m.block("metal_dark", w, u + 1.30, vg, .12, 2.85, .0, .16, FRAME)
        m.block("metal_dark", w, u - 1.42, vg + 2.73, 2.84, .12, .0, .16, FRAME)
        for lu in (u - 1.26, u + .06):
            m.panel("glass", w, lu, vg + .06, 1.2, 2.6, .07, GLASS2)
        m.block("metal", w, u - .05, vg, .1, 2.7, .05, .11, FRAME)


def _plinth(m, w, vg, lod):
    """Bare concrete band from the wall bottom to the ground floor."""
    if w.L < 1.2 or vg <= .2:
        return
    m.panel("concrete", w, 0, 0, w.L, vg, .03, PLINTH)
    if lod == 0:
        n = max(1, round(w.L / 6.0))
        for k in range(1, n):
            m.panel("concrete", w, k * w.L / n - .03, .1, .06, vg - .2, .05, _tint(PLINTH, .85))


def _shops_row(m, w, shops, vg, s, r):
    """Tenant shopfronts from the real POIs; plain curtain glass in between."""
    L = w.L
    if not shops:
        _gf_glass(m, w, 0, vg, s)
        return
    h = min(GF_H - .25, 4.4)
    bounds = [0.0] + [(a["at"] + c["at"]) / 2 for a, c in zip(shops, shops[1:])] + [L]
    covered = []
    for k, p in enumerate(shops):
        u0, u1 = bounds[k], bounds[k + 1]
        if u1 - u0 < 1.6:
            continue
        a, c = u0 + (.3 if k else .15), u1 - (.3 if k < len(shops) - 1 else .15)
        if c - a < 1.8:
            continue
        covered.append((a, c))
        shopfront(m, w, a, c, vg + .02, h, 0, rng(r, "shop", p["name"]), p["name"], p.get("kind"))
    xs = sorted({0.0, L} | {x for seg in covered for x in seg})
    for a, c in zip(xs, xs[1:]):
        if any(s0 - .01 < a and c < s1 + .01 for s0, s1 in covered):
            continue
        if c - a > 1.4:
            m.panel("glass_curtain", w, a + .25, vg + .12, c - a - .5, GF_H * s - .5, .05, GLASS)


def _portal(m, w, lod, vg, s):
    """Glass entrance portal + canopy on the tower face."""
    L = w.L
    pw = PORT_W * s
    u0, u1 = (L - pw) / 2, (L + pw) / 2
    ph = PORT_H * s
    wa = w.sub(u0, u1)
    if lod == 0:
        nb = 8
        sw = pw / nb
        for k in range(nb + 1):
            u = min(max(k * sw, .06), pw - .06)
            m.block("metal_dark", wa, u - .06, vg, .12, ph, .0, .18, FRAME)
        for vv in (2.9 * s, 5.9 * s, ph - .1):
            m.block("metal_dark", wa, 0, vg + vv, pw, .1, .0, .18, FRAME)
        for k in range(nb):
            m.panel("glass_curtain", wa, k * sw + .07, vg + .1, sw - .14, ph - .22, .06, GLASS)
        for uc in (pw / 2 - 2.2, pw / 2 + 2.2):                 # entrance doors
            m.block("metal_dark", wa, uc - 1.3, vg, .1, 2.6, .18, .3, FRAME)
            m.block("metal_dark", wa, uc + 1.2, vg, .1, 2.6, .18, .3, FRAME)
            m.block("metal_dark", wa, uc - 1.3, vg + 2.5, 2.6, .1, .18, .3, FRAME)
            m.panel("glass", wa, uc - 1.2, vg + .05, 2.4, 2.4, .22, GLASS2)
        m.block("plaster", wa, -1.6, vg + CAN_V * s, pw + 3.2, CAN_T * s, -.1, CAN_D, DARK)
        m.block("plaster", wa, -1.6, vg + CAN_V * s + CAN_T * s - .06, pw + 3.2, .06, CAN_D - .12, CAN_D, _tint(DARK, 1.3))
        for uu in (-.6, pw + .1):                                 # pale jambs
            m.block("plaster", wa, uu, vg, .5, ph + .3, .0, .12, TRIM)
    else:
        m.panel("glass_curtain", wa, .1, vg + .1, pw - .2, ph - .2, .06, GLASS)
        m.block("plaster", wa, -1.6, vg + CAN_V * s, pw + 3.2, CAN_T * s, -.1, CAN_D, DARK)


def _lower_row(m, w, vg, lod):
    """Street-level shop glazing in the plinth, on the sides where the ground
    falls away below the floor (the mall has a lower level at -20.8 m)."""
    L = w.L
    if L < 2.5:
        return
    n = max(1, round(L / 6.0))
    for k in range(n):
        u0, u1 = k * L / n + .25, (k + 1) * L / n - .25
        c = (u0 + u1) / 2
        p = w.at(c, 0, .5)[:2]
        g = float(ground(p[0], p[1]))
        v0 = (g - w.z0) + .18
        v1 = min(v0 + 3.2, vg - .45)
        if v1 - v0 < 1.2:
            continue
        m.panel("glass_shop", w, u0, v0, u1 - u0, v1 - v0, .06, _tint(GLASS, 1.0 + .04 * math.sin(c * .7)))
        if lod == 0:
            for uu in (u0 - .06, u1 - .04):
                m.block("metal_dark", w, uu, v0 - .05, .1, v1 - v0 + .1, .0, .12, FRAME)
            m.block("metal_dark", w, u0 - .06, v1 - .05, u1 - u0 + .12, .1, .0, .12, FRAME)


def _terrace(m, w, vg, lod, gaps=()):
    """Raised walkway at floor level in front of a facade whose terrain falls away:
    a concrete slab on slim columns, with a steel railing (gaps = stair openings)."""
    L = w.L
    if L < 2.0:
        return
    m.block("concrete", w, 0, vg - .32, L, .30, .05, TERR_D, _tint(CONC, .97))
    if lod != 0:
        return
    n = max(1, round(L / 4.2))
    for k in range(n + 1):                                       # columns down to the terrain
        u = min(max(k * L / n, .4), L - .4)
        p = w.at(u, 0, TERR_D - .4)[:2]
        depth = (w.z0 + vg - .32) - float(ground(p[0], p[1]))
        if depth > .35:
            m.block("concrete", w, u - .20, vg - .32 - depth, .40, depth, TERR_D - .62, TERR_D - .15, _tint(CONC, .88))
    nr = TERR_D - .12
    segs, a = [], 0.0
    for g0, g1 in sorted(gaps):
        if g0 > a:
            segs.append((a, min(g0, L)))
        a = max(a, g1)
    if a < L:
        segs.append((a, L))
    for (u0, u1) in segs:                                        # railing with gaps at the stairs
        if u1 - u0 < .5:
            continue
        for vv, rr in ((1.05, .035), (.55, .022)):
            m.tube("metal", [w.at(u0, vg + vv, nr), w.at(u1, vg + vv, nr)], rr, 6, STEEL)
        nk = max(1, round((u1 - u0) / 2.0))
        for k in range(nk + 1):
            u = u0 + (u1 - u0) * k / nk
            m.tube("metal", [w.at(u, vg - .02, nr), w.at(u, vg + 1.05, nr)], .025, 5, STEEL)


def _stair(m, w, vg, lod, u, sw, n0):
    """Wide exterior stair from the walkway edge (n0) down to the street below."""
    p = w.at(u, 0, n0 + 1.0)[:2]
    g = float(ground(p[0], p[1]))
    drop = (w.z0 + vg) - g
    if drop < .8 or drop > 6.5:
        return
    n = int(math.ceil(drop / .167))
    riser, tread = drop / n, .3
    for k in range(n):
        v = vg - (k + 1) * riser
        m.block("concrete", w, u - sw / 2, v, sw, riser + .02, n0 + k * tread, n0 + (k + 1) * tread, CONC)
    vbot = vg - n * riser
    m.block("concrete", w, u - sw / 2 - .4, vbot - .25, sw + .8, .27, n0 + n * tread, n0 + n * tread + 1.6, _tint(CONC, .96))
    if lod == 0:
        for uu in (u - sw / 2 + .1, u + sw / 2 - .1):
            m.tube("metal", [w.at(uu, vg + 1.0, n0 + .05), w.at(uu, vbot + 1.0, n0 + n * tread + .2)], .035, 6, STEEL)
            for k in range(0, n + 1, 3):
                vv = vg - k * riser
                m.tube("metal", [w.at(uu, vv, n0 + min(k, n) * tread), w.at(uu, vv + 1.0, n0 + min(k, n) * tread)], .025, 5, STEEL)


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    zg, z0 = b.zg, b.z0
    s = float(P.get("height") or TWR_H) / TWR_H
    wc = P.get("wall_color") or LIGHT
    ac = P.get("accent") or DARK
    rc = P.get("roof_color") or ROOF
    box_top, twr_top = zg + BOX_H * s, zg + TWR_H * s
    vg = zg - z0
    E = {e["i"]: e for e in (b.get("edges") or [])}
    pois = b.get("pois") or []
    twr_ring = None
    for p in (b.get("parts") or []):
        if (p.get("height") or 0) > BOX_H * s + 1:
            twr_ring = _ccw(p["ring"])
    n = len(ring)

    if lod == 2:
        m.prism("flat", ring, z0, box_top, [], top_mat="flat", color=wc, top_color=rc)
        if twr_ring:
            tp = list(Polygon(twr_ring).buffer(.08, join_style=2).exterior.coords)[:-1]
            m.prism("flat", tp, z0, twr_top, [], top_mat="flat", color=ac, top_color=rc)
        w6 = Wall(ring[6], ring[7], z0, twr_top)
        u0 = (w6.L - PORT_W) / 2
        m.panel("flat", w6, u0, vg, PORT_W, PORT_H - .3, .10, GLASS)
        m.panel("flat", w6, u0 - 1.5, vg + SIGN_V - .8, _tw(SIGN_H, "WEST MALL") + 3, SIGN_H + .9, .10, WHITE)
        return

    ws = walls(ring, None, z0, box_top)

    # ---- the tower: ring edge 6 is its boulevard face, up to 25.4 m
    tw = Wall(ring[6], ring[7], z0, twr_top)
    if lod == 0:
        m.wall("metal", tw, color=ac)
        for k in range(1, 8):                                   # recessed-look courses
            v = vg + k * 3.55 * s
            if v > (twr_top - z0) - .8:
                break
            m.block("metal_dark", tw, .05, v, tw.L - .1, .07, .0, .035, JOINT_D)
        for k in range(1, 12):                                   # vertical panel joints
            m.block("metal_dark", tw, k * tw.L / 12 - .03, vg + .8, .06, (twr_top - z0) - vg - 2.0, .0, .035, JOINT_D)
        _portal(m, tw, lod, vg, s)
        sgn = "WEST MALL"
        hgt = SIGN_H * s
        _text(m, tw, (tw.L - _tw(hgt, sgn)) / 2, vg + SIGN_V * s, hgt, sgn, WHITE, .04, .16)
        if twr_ring:
            for i in range(len(twr_ring) - 1):                  # sides above the box roof
                p, q = twr_ring[i], twr_ring[(i + 1) % len(twr_ring)]
                wt = Wall(p, q, box_top - .3, twr_top)
                if wt.L < 1.2:
                    continue
                m.wall("metal", wt, color=_tint(ac, .94 + .04 * (i % 2)))
            m.polygon("roof_bitumen", twr_ring, twr_top, color=rc)
            m.sweep("metal_dark", [(-.02, 0), (-.02, .5), (-.16, .5), (-.16, .6), (-.02, .6)],
                    twr_ring, twr_top, closed=True, color=_tint(ac, .9))
            m.sweep("metal", [(-.18, .56), (-.18, .64), (.05, .64), (.05, .56)],
                    twr_ring, twr_top, closed=True, color=TRIM)
            cx = sum(p[0] for p in twr_ring) / len(twr_ring)
            cy = sum(p[1] for p in twr_ring) / len(twr_ring)
            for f in (-8.0, 0.0, 8.0):
                m.box("metal", (cx + f * .93, cy - f * .37, twr_top + .8), (3.0, 2.0, 1.6), 21.0, _tint(STEEL, .95))
    else:
        m.wall("flat", tw, color=ac)
        u0 = (tw.L - PORT_W) / 2
        m.panel("glass", tw, u0, vg + .1, PORT_W, PORT_H - .2, .06, GLASS)
        m.block("plaster", tw, u0 - 1.6, vg + CAN_V * s, PORT_W + 3.2, CAN_T * s, -.1, CAN_D, DARK)
        _text(m, tw, (tw.L - _tw(SIGN_H, "WEST MALL")) / 2, vg + SIGN_V * s, SIGN_H, "WEST MALL", WHITE, .04, .10)
        if twr_ring:
            for i in range(len(twr_ring) - 1):
                p, q = twr_ring[i], twr_ring[(i + 1) % len(twr_ring)]
                wt = Wall(p, q, box_top - .3, twr_top)
                if wt.L >= 1.2:
                    m.wall("flat", wt, color=_tint(ac, .94 + .04 * (i % 2)))
            m.polygon("roof_bitumen", twr_ring, twr_top, color=rc)

    # ---- the main box
    for i in range(n):
        if i == 6:
            continue
        e, w = ws[i]
        if w.L < 1.2:
            m.wall("flat" if lod else "metal", w, color=wc)
            continue
        col = _tint(wc, 1.0 if i % 2 else .965)
        m.wall("metal" if lod == 0 else "flat", w, color=col)
        if lod == 2:
            continue
        _plinth(m, w, vg, lod)
        _lower_row(m, w, vg, lod)
        if lod == 0:
            _joints(m, w, vg, s, GF_H * s + .5, BOX_H * s - .9, _tint(col, .8))
        _bands(m, w, lod, vg, s, skip=((STAIR_U - 2.5, STAIR_U + 2.5),) if i == 0 else ())
        if lod == 0:
            if i == 5:
                _shops_row(m, w, _named(pois, 5), vg, s, r)
            elif i == 0:
                _gf_glass(m, w, lod, vg, s, skip=((STAIR_U - 3.6, STAIR_U + 3.6),))
                shopfront(m, w, STAIR_U - 3.5, STAIR_U + 3.5, vg + .02, min(GF_H - .25, 4.4), 0,
                          rng(r, "shop", "EasyPay"), "EasyPay", "amenity=payment_centre")
            elif i in (3, 4):
                _gf_glass(m, w, lod, vg, s, door_at=(w.L / 2 if i == 4 else None))
                if i == 4:                                       # a roller shutter for the loading
                    m.block("metal_dark", w, w.L * .16, vg + .05, 3.6, 3.3, .02, .1, _tint(FRAME, 1.35))
                    for k in range(9):
                        m.panel("metal", w, w.L * .16 + .12, vg + .35 + k * .33, 3.36, .06, .12, STEEL)
            else:
                _gf_glass(m, w, lod, vg, s)
        if i == 0:                                               # walkway + stair, SW facade
            _terrace(m, w, vg, lod, ((STAIR_U - 3.4, STAIR_U + 3.4),))
            _stair(m, w, vg, lod, STAIR_U, DOOR_W, TERR_D)
        elif i == 5:                                             # tenant walkway, service side
            _terrace(m, w, vg, lod, ((S5A_U - 2.6, S5A_U + 2.6), (S5B_U - 2.6, S5B_U + 2.6)))
            _stair(m, w, vg, lod, S5A_U, 4.5, TERR_D)
            _stair(m, w, vg, lod, S5B_U, 4.5, TERR_D)

    # ---- parapet along the box top, open where the tower stands
    if lod == 0:
        for pts in ([ring[i] for i in range(7)], [ring[7], ring[0]]):
            m.sweep("plaster", [(-.02, 0), (-.02, .5), (-.16, .5), (-.16, .62), (-.02, .62)],
                    pts, box_top, color=_tint(wc, .96))
            m.sweep("metal_dark", [(-.20, .58), (-.20, .66), (.06, .66), (.06, .58)],
                    pts, box_top, closed=False, color=TRIM)
    else:
        for i in range(n):
            if i != 6:
                m.block("metal", ws[i][1], 0, box_top - z0 - .55, ws[i][1].L, .55, -.02, .14, _tint(wc, .96))
                m.block("metal", ws[i][1], -.02, box_top - z0 - .06, ws[i][1].L + .04, .06, -.18, .18, TRIM)

    # ---- roof of the main box
    hole = []
    if twr_ring:
        hole = list(Polygon(twr_ring).buffer(-.12, join_style=2).exterior.coords)[:-1]
    m.polygon("roof_bitumen", ring, box_top, hole, color=rc)
    if lod == 0:
        Pp = Polygon(ring, [hole] if hole else [])
        band = Pp.difference(Pp.buffer(-.9, join_style=2))
        if not band.is_empty and band.area > .5:
            m.shape("gravel", band, box_top + .02, "#74716a")
        F, G = np.array(ring[5]), np.array(ring[6])
        al = (G - F) / np.linalg.norm(G - F)                     # along the service facade, towards the tower
        ni = np.array([-al[1], al[0]])                           # ... and inwards from it
        L5 = float(np.linalg.norm(G - F))
        rot = math.degrees(math.atan2(al[1], al[0]))
        for off in (12.0, 26.0, 40.0):                           # strip skylight monitors
            c = F + al * (L5 * .48) + ni * off
            m.box("glass", (c[0], c[1], box_top + .62), (30.0, 4.6, 1.24), rot, SKYW)
            m.box("metal", (c[0], c[1], box_top + 1.31), (30.3, 4.9, .14), rot, _tint(STEEL, 1.06))
            for ds in (-12.0, -6.0, 0.0, 6.0, 12.0):             # mullion ribs on both flanks
                for sd in (-2.28, 2.28):
                    q = c + al * ds + ni * sd
                    m.box("metal", (q[0], q[1], box_top + .62), (.14, .1, 1.24), rot, STEEL)
        for fr, off in ((.16, 12.0), (.26, 24.0)):               # plant in the empty SE bay
            c = F + al * (L5 * fr) + ni * off
            m.box("metal", (c[0], c[1], box_top + .9), (4.2, 2.6, 1.8), rot, _tint(STEEL, .95))
            m.box("metal_dark", (c[0], c[1], box_top + 1.86), (4.3, 2.7, .1), rot, FRAME)
        for k in range(6):                                       # HVAC row between tower and monitors
            c = F + al * (L5 * .88) + ni * (7.0 + k * 4.4)
            m.box("metal", (c[0], c[1], box_top + .9), (4.2, 2.6, 1.8), rot, _tint(STEEL, .9 + .12 * (k % 3)))
            m.box("metal_dark", (c[0], c[1], box_top + 1.86), (4.3, 2.7, .1), rot, FRAME)