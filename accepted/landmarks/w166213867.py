"""МВР (Ministry of Interior office), Св. Теодосий Търновски 42, Lozenets.

A three-storey (11.4 m to the eaves) zig-zag government block (1126 m2) built on the
hillside: the terrain climbs from -0.4 m at the north end to +6.2 m at the south, and
the entrance floor sits at +6.17. So the north and west halves stand on a tall exposed
podium: rusticated grey stone with thin joint lines and a row of small basement
windows, topped by a water table; above it the office floors in sun-faded warm-beige
plaster with a regular 3 m bay rhythm (white frames, recessed glass, concrete sills),
a string course between the floors and a cornice under the flat roof (parapet, stair
house, vents). The main entrance is on the east street face near the high (south) end:
a recessed dark-glass portal with a double door under a thin canopy on two square
posts, a short stair, the house name "МВР" in dark stroke letters above, and two
flag poles with the Bulgarian trcolour. A plain service door with a small canopy sits
on the south face (Презвитер Козма).

No reference photo exists for this building; colours follow docs/SOFIA.md (muted,
sun-faded). Geometry comes from the cadastre ring and the terrain heights.

Params: wall_color, roof_color, accent.
"""
import math
import numpy as np
from ks import Wall, Opening, ground
from arch.utility import walls, _tint
from parts.roofs import flat_roof
from parts.clutter import ac_unit, downpipe

# ------------------------------------------------------------------ palette (muted)
PLASTER = "#c8c0ae"       # sun-faded warm beige plaster, the office floors
TRIM = "#d9d2c0"          # cream: string course, cornice, water table
BASE = "#8e897d"          # grey stone podium (rusticated)
BASE_D = "#7c776c"        # podium joint lines, a shade darker
FRAME = "#e4e0d4"         # white-painted window surrounds
GLASS_D = ("#3b464e", "#46525a", "#333d45")     # dark glass, three tones
DOOR = "#3d4a44"          # dark green entrance doors
CONC = "#b9b5a9"          # canopy, steps, sills
DARK = "#3a3f42"          # metal furniture
SIGN_TX = "#2c3644"       # dark slate-blue stroke lettering (МВР)
ROOF_C = "#8b8a86"        # flat roof deck

FL = 3.8                  # storey height ((z1 - zg) / 3)
GW, GH, GV = 1.6, 2.1, 0.95       # ground-floor window w, h, sill above zg
UW, UH, UV = 1.5, 1.7, 0.95       # upper-floor window
BW, BH = 0.9, 1.3         # basement window
PCU = 5.0                 # entrance centre along the east wall (u)
PW, PH = 3.4, 3.0         # portal width, height
RECESS = 0.22             # storefront stands this far behind the wall face

# ------------------------------------------------------------------ stroke lettering
GLYPHS = {
    "В": [((0, 0), (0, .93)), ((0, .93), (.50, .93)), ((0, .62), (.50, .62)),
          ((.50, .62), (.50, 0)), ((0, 0), (.50, 0))],
    "М": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .93), (.295, .30)),
          ((.295, .30), (.59, .93))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .46), (.59, .93)),
          ((0, .46), (.59, .46))],
}


def _text_width(s, h):
    adv = sum((.38 if c == " " else .72) * h for c in s[:-1])
    return adv + .62 * h


def _stroke(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def sign_text(m, w, u, v, h, s, color, n):
    x = u
    for ch in s:
        if ch == " ":
            x += .38 * h
            continue
        for a, b in GLYPHS[ch]:
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .13 * h, n, color)
        x += .72 * h


def win(m, w, u, v, wd, h, lod, r):
    """One window: flush white frame, deeply recessed dark glass, sill."""
    gc = r.choice(GLASS_D)
    if lod:
        m.panel("glass", w, u, v, wd, h, .02, gc)
        return
    f = .06
    m.block("pvc", w, u, v + h - f, wd, f, -.02, .02, FRAME)
    m.block("pvc", w, u, v, wd, f, -.02, .02, FRAME)
    m.block("pvc", w, u + f, v + f, f, h - 2 * f, -.02, .02, FRAME)
    m.block("pvc", w, u + wd - f, v + f, f, h - 2 * f, -.02, .02, FRAME)
    m.panel("glass", w, u + f, v + f, wd - 2 * f, h - 2 * f, -.16, gc)
    m.block("pvc", w, u + wd / 2 - .025, v + f, .05, h - 2 * f, -.02, .01, FRAME)
    m.block("pvc", w, u + f, v + h * .62, wd - 2 * f, .05, -.02, .01, FRAME)
    m.block("concrete", w, u - .06, v - .05, wd + .12, .05, 0, .08, "#b6b1a6")


def flagpole(m, x, y, z, ex, ey, r, h=8.5):
    """Pole with the Bulgarian tricolour as a hanging banner; both faces drawn."""
    m.tube("metal", [(x, y, z), (x, y, z + h)], .06, 6, "#9aa0a4")
    m.revolve("metal", [(.10, 0), (.10, .18), (.02, .30)], (x, y, z + h), sides=6, color="#8f959a")
    E = np.array([ex, ey], float)
    E = E / (np.linalg.norm(E) or 1)
    N = np.array([-E[1], E[0]])                     # banner normal (horizontal)
    L, zt = 1.7, z + h - .12
    for k, c in enumerate(("#e8e6df", "#2a7f62", "#b53233")):      # white, green, red
        za, zb = zt - .36 * k, zt - .36 * (k + 1)
        for s in (1, -1):                           # front and back of the cloth
            ox, oy = N[0] * .02 * s, N[1] * .02 * s
            p0 = (x + ox, y + oy, za)
            p1 = (x + E[0] * L + ox, y + E[1] * L + oy, za - .06)
            p2 = (x + E[0] * L + ox, y + E[1] * L + oy, zb - .06)
            p3 = (x + ox, y + oy, zb)
            m.quad("fabric", p0, p1, p2, p3, color=c) if s > 0 else m.quad("fabric", p3, p2, p1, p0, color=c)


def build(b, m, lod, r, P):
    ring = list(b.ring)
    holes = b.holes or []
    z0, zg, z1 = b.z0, b.zg, b.z1
    E = {e["i"]: e for e in (b.get("edges") or [])}
    ws = [w for _e, w in walls(ring, holes, z0, z1)]
    plaster = P.get("wall_color") or PLASTER
    roof_c = P.get("roof_color") or ROOF_C
    accent = P.get("accent") or SIGN_TX

    # ---------------------------------------------------------------- lod 2: flat colours only
    if lod == 2:
        m.prism("flat", ring, z0, zg, [], color=BASE)
        m.prism("flat", ring, zg, z1, [], color=plaster)
        return

    # ---------------------------------------------------------------- walls
    ops_all = {}
    for i, w in enumerate(ws):
        if w.L < 0.3:
            continue
        party = (E.get(i) or {}).get("party", 0.0) > 0.5
        ops = []
        n = max(1, round(w.L / 3.1)) if w.L >= 2.4 else 0
        s = w.L / n if n else 0.0
        for k in range(n):
            uc = (k + .5) * s
            p = w.at(uc, 0)
            gnd = ground(p[0], p[1])
            expo = zg - gnd
            if i == 8 and abs(uc - PCU) < PW / 2 + 1.0:
                continue                                          # the portal
            if i == 7 and abs(uc - 14.5) < 2.2:
                continue                                          # the service door
            if s < 2.2:
                continue
            ops.append(Opening(uc - GW / 2, zg + GV - z0, GW, GH, depth=.30))
            ops.append(Opening(uc - UW / 2, zg + FL + UV - z0, UW, UH, depth=.30))
            ops.append(Opening(uc - UW / 2, zg + 2 * FL + UV - z0, UW, UH, depth=.30))
            if expo > 3.2 and k % 2 == 0 and uc - BW / 2 > .4 and uc + BW / 2 < w.L - .4:
                ops.append(Opening(uc - BW / 2, (zg - 2.9) - z0, BW, BH, depth=.25))
        if i == 8:
            ops.append(Opening(PCU - PW / 2, zg - z0, PW, PH, depth=.35))
        if i == 7:
            ops.append(Opening(13.6, zg - z0, 1.8, 2.5, depth=.30))
        ops_all[i] = ops
        m.wall("plaster", w, ops, color=_tint(plaster, 1.0))

    # ---------------------------------------------------------------- stone podium below zg
    for i, w in enumerate(ws):
        if w.L < 1.2:
            continue
        v1 = (zg - z0)
        bws = [o for o in ops_all.get(i, []) if o.w < 1.2 and o.v < v1 - .1]   # basement windows
        xs = sorted({0.0, w.L} | {max(0., min(o.u, w.L)) for o in bws}
                    | {max(0., min(o.u + o.w, w.L)) for o in bws})
        for a, bb in zip(xs, xs[1:]):
            if bb - a < .08:
                continue
            # rectangles of stone: full strip, or split around a basement window
            bw = next((o for o in bws if o.u - 1e-6 < (a + bb) / 2 < o.u + o.w + 1e-6), None)
            rects = ([(a, 0.0, bw.u - a, v1), (bw.u + bw.w, 0.0, bb - bw.u - bw.w, v1),
                      (bw.u, 0.0, bw.w, bw.v), (bw.u, bw.v + bw.h, bw.w, v1 - bw.v - bw.h)]
                     if bw else [(a, 0.0, bb - a, v1)])
            for ru, rv, rw, rh in rects:
                if rw < .08 or rh < .08:
                    continue
                m.panel("stone", w, ru, rv, rw, rh, .05, BASE)
                if lod == 0:                                      # rustication: scored horizontal joints
                    for vv in np.arange(.70, rh - .15, .75):
                        m.panel("stone", w, ru, float(rv + vv), rw, .03, .062, BASE_D)
        # water table at the entrance-floor level
        m.block("concrete", w, 0, v1 - .16, w.L, .26, 0, .09, _tint(TRIM, .96))

    # ---------------------------------------------------------------- string course + cornice
    for i, w in enumerate(ws):
        if w.L < 1.2:
            continue
        m.panel("plaster", w, 0, (zg + FL - .16) - z0, w.L, .20, .06, TRIM)
        m.panel("plaster", w, 0, (zg + 2 * FL - .16) - z0, w.L, .20, .06, TRIM)
        m.block("plaster", w, 0, (z1 - .50) - z0, w.L, .30, 0, .10, TRIM)

    # ---------------------------------------------------------------- windows
    for i, w in enumerate(ws):
        for o in ops_all.get(i, []):
            if o.h > 2.0 and o.v > (zg - z0) + .3:
                win(m, w, o.u, o.v, o.w, o.h, lod, r)             # ground floor
            elif o.h > 2.0:
                pass                                              # portal / service door
            elif o.w < 1.2:
                if lod == 0:                                      # basement window
                    f = .05
                    m.block("pvc", w, o.u, o.v + o.h - f, o.w, f, -.02, .02, FRAME)
                    m.block("pvc", w, o.u, o.v, o.w, f, -.02, .02, FRAME)
                    m.block("pvc", w, o.u + f, o.v + f, f, o.h - 2 * f, -.02, .02, FRAME)
                    m.block("pvc", w, o.u + o.w - f, o.v + f, f, o.h - 2 * f, -.02, .02, FRAME)
                    m.panel("glass", w, o.u + f, o.v + f, o.w - 2 * f, o.h - 2 * f, -.12, GLASS_D[2])
                    m.block("metal_dark", w, o.u - .05, o.v + o.h + .02, o.w + .10, .05, 0, .06, DARK)
            else:
                win(m, w, o.u, o.v, o.w, o.h, lod, r)

    # ---------------------------------------------------------------- AC units, downpipes, patches
    if lod == 0:
        for i in (8, 7, 1, 3):
            w = ws[i]
            for u in (r.uniform(2, max(2.1, w.L - 3)), r.uniform(2, max(2.1, w.L - 3))):
                if w.L > 6:
                    ac_unit(m, w, u, (zg + 2 * FL + .15) - z0, r)
        for i in (0, 4, 9):
            w = ws[i]
            downpipe(m, w, .35, 0, (z1 - .5) - z0, lod)
        for i in (1, 3, 9):
            w = ws[i]
            u = r.uniform(1.5, max(1.6, w.L - 2.6))
            m.panel("plaster", w, u, (zg + 3.18) - z0, 1.1, .7, .015, _tint(plaster, r.choice([1.04, 0.94, 1.02])))

    # ---------------------------------------------------------------- main entrance, east face (e8)
    w8 = ws[8]
    nrm = np.array([w8.n[0], w8.n[1]])
    p8 = np.array(w8.p, float) - nrm * RECESS
    q8 = np.array(w8.q, float) - nrm * RECESS
    fw = Wall(tuple(p8), tuple(q8), z0, z1)                       # recessed storefront plane
    u0, u1 = PCU - PW / 2 + .10, PCU + PW / 2 - .10
    vg0, vg1 = (zg + .05) - z0, (zg + 2.80) - z0
    m.panel("glass", fw, u0, vg0, u1 - u0, vg1 - vg0, 0, GLASS_D[0])
    f = .08
    m.block("metal_dark", fw, u0 - f, vg1, u1 - u0 + 2 * f, f, -.02, .06, DARK)
    m.block("metal_dark", fw, u0 - f, vg0 - f, u1 - u0 + 2 * f, f, -.02, .06, DARK)
    m.block("metal_dark", fw, u0 - f, vg0, f, vg1 - vg0, -.02, .06, DARK)
    m.block("metal_dark", fw, u1, vg0, f, vg1 - vg0, -.02, .06, DARK)
    dm = (u0 + u1) / 2
    for du in (-.55, .55):
        m.block("metal", fw, dm + du - .035, vg0, .07, vg1 - vg0, .01, .07, "#8f959a")
    vt = (zg + 2.30) - z0
    m.block("metal", fw, dm - 1.2, vt - .035, 2.4, .07, .01, .07, "#8f959a")
    m.panel("door", fw, dm - 1.05, vg0 + .05, 2.1, vt - vg0 - .12, .03, DOOR)
    m.block("metal_dark", fw, dm - .03, vg0 + .05, .06, vt - vg0 - .12, .03, .08, DARK)
    for du in (-.12, .12):
        m.block("metal", fw, dm + du - .02, (zg + 1.0) - z0, .04, .6, .03, .10, "#c9cdd0")
    if lod == 0:
        # monumental canopy: wide slab on two heavy square posts (MFA-photo proportions)
        m.block("concrete", w8, PCU - 3.1, (zg + 2.95) - z0, 6.2, .28, -.05, 1.9, CONC)
        for sd in (-1, 1):
            m.block("concrete", w8, PCU + sd * 2.6 - .16, (zg - .2) - z0, .32, 3.15, 1.52, 1.84, "#a9a59b")
        # broad steps down to the pavement (the ground at the door is a little below zg)
        g_at = ground(*w8.at(PCU, 0)[:2])
        drop = max(0.0, zg - g_at)
        ns = max(1, int(math.ceil(drop / .16)))
        for k in range(ns):
            top = zg - k * .16
            m.block("concrete", w8, PCU - 2.9 + .15 * k, (g_at - .25) - z0, 5.8 - .3 * k,
                    top - (g_at - .25), 0, .34 * (k + 1) + .0, CONC)
        # house name above the canopy, in the band under the second-floor string course
        txt = "МВР"
        h = .72
        sign_text(m, w8, PCU - _text_width(txt, h) / 2, (zg + 3.90) - z0, h, txt, accent, .07)
        # two flag poles flanking the entrance
        for sd in (-1, 1):
            pu = PCU + sd * 3.6
            pp = w8.at(pu, 0)
            flagpole(m, pp[0] + nrm[0] * 1.2, pp[1] + nrm[1] * 1.2, ground(pp[0], pp[1]),
                     nrm[0], nrm[1], r)

    # ---------------------------------------------------------------- service door, south face (e7)
    w7 = ws[7]
    m.panel("door", w7, 13.65, (zg + .05) - z0, 1.7, 2.4, .03, DOOR)
    m.block("concrete", w7, 13.35, (zg + 2.62) - z0, 2.3, .12, 0, .8, CONC)
    if lod == 0:
        g_at = ground(*w7.at(14.5, 0)[:2])
        ns = max(1, int(math.ceil(max(0, zg - g_at) / .16)))
        for k in range(ns):
            top = zg - k * .16
            m.block("concrete", w7, 13.4, (g_at - .25) - z0, 2.2, top - (g_at - .25), 0, .32 * (k + 1), CONC)

    # ---------------------------------------------------------------- roof
    flat_roof(m, b, z1, lod, r, parapet=.7, color=roof_c, details=True)

    # extra roof plant so the deck reads inhabited from above (lod 0 only)
    if lod == 0:
        from shapely.geometry import Point, Polygon as _Poly
        poly = _Poly(ring).buffer(-2.0)
        xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
        placed = []

        def spot(margin_pt=1.4, clear=2.6):
            for _ in range(40):
                p = (r.uniform(min(xs), max(xs)), r.uniform(min(ys), max(ys)))
                if poly.contains(Point(p)) and poly.boundary.distance(Point(p)) > margin_pt \
                   and all(math.hypot(p[0] - q[0], p[1] - q[1]) > clear for q in placed):
                    placed.append(p)
                    return p
            return None

        for _ in range(4):                                         # air-handling units in a row-ish cluster
            p = spot(clear=3.2)
            if p is None:
                continue
            m.box("concrete", (p[0], p[1], z1 + .09), (2.9, 1.9, .14), 0., "#8f8b82")
            m.box("metal", (p[0], p[1], z1 + .74), (2.6, 1.6, 1.15), 0., "#b4b7ba")
            for dx in (-.62, .62):                                 # fan drums on the lid
                m.tube("metal_dark", [(p[0] + dx, p[1], z1 + 1.31), (p[0] + dx, p[1], z1 + 1.50)], .32, 8, "#66696d")
        for _ in range(3):                                         # taller vent stacks
            p = spot(clear=1.8)
            if p is None:
                continue
            h = r.uniform(1.3, 2.0)
            m.tube("metal", [(p[0], p[1], z1 + .02), (p[0], p[1], z1 + h)], .13, 7, "#9a9da1")
            m.box("metal", (p[0], p[1], z1 + h + .06), (.46, .46, .12), 0., "#6d7073")