"""Резиденция "Лозенец" (state residence), Милин камък 61, Lozenets.

A two-storey (7.5 m to the eaves) villa-like residence, 54.2 x 20.0 m, set on the
hillside: the terrain climbs from +4.7 m at the north-west to +8.5 m at the south-east
and the entrance floor sits at +8.52, so the west/north end stands on an exposed
rusticated stone base. The house reads as a stately interwar villa: sun-faded cream
plaster with white trim, a regular 3.6 m bay rhythm (tall ground-floor windows,
smaller first-floor windows with stone lintels and sills), corner pilasters, a string
course between the floors and a deep cornice under a hipped red-tile roof with two
chimneys. The main entrance is on the north face (mapped): a four-column portico with
entablature and low pediment, a double door with fanlight, a broad stair down to the
garden and the house name "РЕЗИДЕНЦИЯ ЛОЗЕНЕЦ" in dark stroke letters on the
entablature. A smaller side door with a canopy sits on the south face.

No reference photo exists for this building; colours follow docs/SOFIA.md (muted,
sun-faded). Geometry comes from the cadastre ring and the terrain heights.

Params: wall_color, roof_color, accent.
"""
import math
import numpy as np
from ks import Wall, Opening, ground
from arch.utility import walls, _tint
from parts.roofs import pitched_roof

# ------------------------------------------------------------------ palette (muted)
PLASTER = "#ddd2b4"       # sun-faded cream villa plaster
TRIM = "#ece7d8"          # white trim: cornices, portico, surrounds
BASE = "#9b9488"          # grey stone base, rusticated
BASE_D = "#87816f"        # base joint lines
TILE = "#6e3b2d"          # dusty terracotta tile roof (the muted end of the palette)
FRAME = "#efece1"         # white window frames
GLASS_D = ("#3b464e", "#46525a", "#333d45")
DOOR = "#3f4a42"          # dark green doors
CONC = "#b9b5a9"          # steps
DARK = "#3a3f42"
SIGN_TX = "#4a4335"       # dark bronze stroke lettering

FL = 3.75                 # storey height ((z1 - zg) / 2)
GW, GH, GV = 1.6, 2.35, 0.85      # ground-floor window w, h, sill above zg (taller than first floor)
UW, UH, UV = 1.4, 1.9, 0.95       # first-floor window
PCU0 = 27.26              # main entrance centre along the north face (from data)
PCU2 = 27.51              # side entrance centre along the south face
PW, PH = 4.6, 2.7         # portico width, door height
RECESS = 0.25

# ------------------------------------------------------------------ stroke lettering
GLYPHS = {
    "Д": [((.08, .93), (.52, .93)), ((.08, .93), (.02, 0)), ((.52, .93), (.58, 0)),
          ((-.06, 0), (.14, 0)), ((.46, 0), (.66, 0))],
    "Е": [((0, 0), (0, .93)), ((0, .93), (.55, .93)), ((0, .45), (.50, .45)), ((0, 0), (.55, 0))],
    "З": [((.05, .93), (.55, .93)), ((.55, .93), (.55, 0)), ((.05, .49), (.55, .49)), ((.05, 0), (.55, 0))],
    "И": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .93), (.59, 0))],
    "Л": [((0, 0), (0, .93)), ((0, .93), (.52, .93)), ((.52, .93), (.62, 0))],
    "Н": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .45), (.59, .45))],
    "О": [((0, 0), (.59, 0)), ((0, .93), (.59, .93)), ((0, 0), (0, .93)), ((.59, 0), (.59, .93))],
    "Р": [((0, 0), (0, .93)), ((0, .93), (.59, .93)), ((.59, .46), (.59, .93)), ((0, .46), (.59, .46))],
    "Ц": [((0, 0), (0, .93)), ((0, .93), (.50, .93)), ((.50, .93), (.50, .08)), ((.50, .08), (.63, -.08))],
    "Я": [((.02, .93), (.57, .93)), ((.57, .93), (.57, 0)), ((.02, .93), (.02, .55)),
          ((.02, .55), (.45, .55)), ((.28, .55), (.57, 0))],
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


def _tri2(m, mat, a, b, c, out, color):
    """Triangle wound so its normal points along `out` (single-sided renderer)."""
    n = np.cross(np.subtract(b, a), np.subtract(c, a))
    if float(np.dot(n, out)) < 0:
        b, c = c, b
    m.tri(mat, np.array([a, b, c]), None, color)


def _quad2(m, mat, a, b, c, d, out, color):
    n = np.cross(np.subtract(b, a), np.subtract(c, a))
    if float(np.dot(n, out)) < 0:
        b, c, d = d, c, b
    m.quad(mat, a, b, c, d, color)


def win(m, w, u, v, wd, h, lod, r, surround=False, hood=False):
    """One window: white frame, recessed dark glass, stone lintel and sill.
    surround: proud plaster architrave (ground floor). hood: little drip slab (some first floors)."""
    gc = r.choice(GLASS_D)
    if lod:
        m.panel("glass", w, u, v, wd, h, .02, gc)
        return
    f = .06
    if surround:
        m.block("plaster", w, u - .14, v - .04, .14, h + .16, 0, .05, TRIM)
        m.block("plaster", w, u + wd, v - .04, .14, h + .16, 0, .05, TRIM)
        m.block("plaster", w, u - .14, v + h + .02, wd + .28, .10, 0, .05, TRIM)
    m.block("pvc", w, u, v + h - f, wd, f, 0, .04, FRAME)
    m.block("pvc", w, u, v, wd, f, 0, .04, FRAME)
    m.block("pvc", w, u + f, v + f, f, h - 2 * f, 0, .04, FRAME)
    m.block("pvc", w, u + wd - f, v + f, f, h - 2 * f, 0, .04, FRAME)
    m.panel("glass", w, u + f, v + f, wd - 2 * f, h - 2 * f, -.08, gc)
    m.block("pvc", w, u + wd / 2 - .025, v + f, .05, h - 2 * f, 0, .03, FRAME)
    m.block("plaster", w, u - .10, v + h + .02, wd + .20, .12, 0, .05, TRIM)      # lintel
    if hood:
        m.block("plaster", w, u - .20, v + h + .18, wd + .40, .07, 0, .15, _tint(TRIM, .98))
    m.block("concrete", w, u - .08, v - .06, wd + .16, .06, 0, .09, "#b6b1a6")    # sill


def build(b, m, lod, r, P):
    ring = list(b.ring)
    holes = b.holes or []
    z0, zg, z1 = b.z0, b.zg, b.z1
    E = {e["i"]: e for e in (b.get("edges") or [])}
    ws = [w for _e, w in walls(ring, holes, z0, z1)]
    plaster = P.get("wall_color") or PLASTER
    roof_c = P.get("roof_color") or TILE
    accent = P.get("accent") or SIGN_TX

    # ---------------------------------------------------------------- lod 2: flat colours only
    if lod == 2:
        m.prism("flat", ring, z0, zg, [], color=BASE)
        m.prism("flat", ring, zg, z1, [], color=plaster)
        m.polygon("flat", ring, z1 + 2.6, holes, roof_c)
        return

    # ---------------------------------------------------------------- walls
    ops_all = {}
    for i, w in enumerate(ws):
        if w.L < 0.3:
            continue
        party = (E.get(i) or {}).get("party", 0.0) > 0.5
        ops = []
        n = max(1, round(w.L / 3.6)) if w.L >= 2.4 else 0
        s = w.L / n if n else 0.0
        for k in range(n):
            uc = (k + .5) * s
            if party or s < 2.4:
                continue
            if i == 0 and abs(uc - PCU0) < PW / 2 + .8:
                continue                                          # the portico
            if i == 2 and abs(uc - PCU2) < 2.0:
                continue                                          # the side door
            ops.append(Opening(uc - GW / 2, zg + GV - z0, GW, GH, depth=.30))
            ops.append(Opening(uc - UW / 2, zg + FL + UV - z0, UW, UH, depth=.30))
        if i == 0:
            ops.append(Opening(PCU0 - 1.3, zg - z0, 2.6, PH, depth=.35))
        if i == 2:
            ops.append(Opening(PCU2 - .9, zg - z0, 1.8, 2.5, depth=.30))
        ops_all[i] = ops
        m.wall("plaster", w, ops, color=_tint(plaster, 1.0))

    # ---------------------------------------------------------------- stone base below zg
    for i, w in enumerate(ws):
        if w.L < 1.2:
            continue
        v1 = (zg - z0)
        ops = ops_all.get(i, [])
        xs = sorted({0.0, w.L} | {max(0., min(o.u, w.L)) for o in ops} | {max(0., min(o.u + o.w, w.L)) for o in ops})
        for a, bb in zip(xs, xs[1:]):
            if bb - a < .08:
                continue
            mid = (a + bb) / 2
            if any(o.u - 1e-6 < mid < o.u + o.w + 1e-6 and o.v + .05 < v1 for o in ops):
                continue
            m.panel("stone", w, a, 0.0, bb - a, v1, .05, BASE)
            if lod == 0:
                for vv in np.arange(.70, v1 - .15, .75):
                    m.panel("stone", w, a, float(vv), bb - a, .03, .062, BASE_D)
        m.block("concrete", w, 0, v1 - .14, w.L, .24, 0, .09, _tint(TRIM, .95))

    # ---------------------------------------------------------------- string course, cornice, pilasters
    for i, w in enumerate(ws):
        if w.L < 1.2:
            continue
        m.panel("plaster", w, 0, (zg + FL - .18) - z0, w.L, .22, .07, TRIM)
        m.block("plaster", w, 0, (z1 - .48) - z0, w.L, .32, 0, .12, TRIM)
    if lod == 0:
        for i, w in enumerate(ws):
            for u in (.10, w.L - .55):
                m.block("plaster", w, u, (zg + .1) - z0, .45, (z1 - zg) - .7, 0, .06, TRIM)

    # ---------------------------------------------------------------- windows
    for i, w in enumerate(ws):
        for o in ops_all.get(i, []):
            if o.w >= 1.2 and o.h >= 1.6:
                gnd = o.h >= 2.2                                    # ground floor: taller, framed
                win(m, w, o.u, o.v, o.w, o.h, lod, r,
                    surround=gnd, hood=(not gnd and r.random() < .5))

    # ---------------------------------------------------------------- main entrance, north face (e0)
    w0 = ws[0]
    nrm = np.array([w0.n[0], w0.n[1]])
    pp = w0.at(PCU0, 0)
    g_at = ground(pp[0], pp[1])
    if lod >= 1:
        m.panel("door", w0, PCU0 - 1.1, (zg + .05) - z0, 2.2, PH - .1, .03, DOOR)
        if lod == 1:
            m.block("concrete", w0, PCU0 - 2.4, (zg + 3.0) - z0, 4.8, .3, 0, 1.6, CONC)
    else:
        POD = 1.5                       # portico platform depth out from the wall
        # podium the portico stands on
        m.block("stone", w0, PCU0 - PW / 2 - .3, (g_at - .4) - z0, PW + .6, zg - g_at + .4, 0, POD, _tint(BASE, 1.02))
        for vv in np.arange(.55, zg - g_at, .62):
            m.panel("stone", w0, PCU0 - PW / 2 - .3, vv - z0 + g_at, PW + .6, .035, POD + .01, BASE_D)
        # recessed doorway with fanlight
        pd = np.array(w0.p, float) - nrm * RECESS
        qd = np.array(w0.q, float) - nrm * RECESS
        fd = Wall(tuple(pd), tuple(qd), z0, z1)
        m.panel("glass", fd, PCU0 - 1.25, (zg + 2.0) - z0, 2.5, .75, 0, GLASS_D[0])
        m.panel("door", fd, PCU0 - 1.1, (zg + .05) - z0, 2.2, 1.95, .03, DOOR)
        f = .07
        m.block("plaster", fd, PCU0 - 1.45, (zg + .0) - z0, f, 2.85, -.02, .06, TRIM)
        m.block("plaster", fd, PCU0 + 1.38, (zg + .0) - z0, f, 2.85, -.02, .06, TRIM)
        m.block("plaster", fd, PCU0 - 1.45, (zg + 2.78) - z0, 2.9, f, -.02, .06, TRIM)
        m.block("metal_dark", fd, PCU0 - .03, (zg + .05) - z0, .06, 1.95, .03, .08, DARK)
        # four columns on the platform front edge
        for du in (-1.95, -.65, .65, 1.95):
            cp = w0.at(PCU0 + du, 0)
            cx, cy = cp[0] + nrm[0] * 1.05, cp[1] + nrm[1] * 1.05
            m.tube("plaster", [(cx, cy, zg + .15), (cx, cy, zg + 3.05)], .21, 10, TRIM)
            m.block("plaster", w0, PCU0 + du - .30, (zg + .0) - z0, .60, .18, POD - .75, POD - .15, TRIM)   # base
            m.block("plaster", w0, PCU0 + du - .28, (zg + 2.95) - z0, .56, .16, POD - .73, POD - .17, TRIM)  # capital
        # entablature + cornice + low pediment
        m.block("plaster", w0, PCU0 - PW / 2 - .2, (zg + 3.11) - z0, PW + .4, .62, 0, POD + .05, TRIM)
        m.block("plaster", w0, PCU0 - PW / 2 - .35, (zg + 3.73) - z0, PW + .7, .16, 0, POD + .20, TRIM)
        N3 = np.array([nrm[0], nrm[1], 0.0])
        a0f = np.array(w0.at(PCU0 - PW / 2 - .35, (zg + 3.89) - z0, POD + .20))
        a1f = np.array(w0.at(PCU0 + PW / 2 + .35, (zg + 3.89) - z0, POD + .20))
        apf = np.array(w0.at(PCU0, (zg + 4.75) - z0, POD + .20))
        a0b = np.array(w0.at(PCU0 - PW / 2 - .35, (zg + 3.89) - z0, 0))
        a1b = np.array(w0.at(PCU0 + PW / 2 + .35, (zg + 3.89) - z0, 0))
        apb = np.array(w0.at(PCU0, (zg + 4.75) - z0, 0))
        _tri2(m, "plaster", a0f, a1f, apf, N3, _tint(TRIM, 1.0))                       # pediment face, front
        _tri2(m, "plaster", a0b, apb, a1b, -N3, _tint(plaster, .96))                   # .. and back, against the wall
        up = np.array([0.0, 0.0, 1.0])
        _quad2(m, "plaster", a0f, apf, apb, a0b, up - N3 * .4, _tint(TRIM, .98))       # left rake
        _quad2(m, "plaster", apf, a1f, a1b, apb, up + N3 * .4, _tint(TRIM, .98))       # right rake
        # name on the entablature fascia, just proud of it
        txt = "РЕЗИДЕНЦИЯ ЛОЗЕНЕЦ"
        h = .34
        sign_text(m, w0, PCU0 - _text_width(txt, h) / 2, (zg + 3.24) - z0, h, txt, accent, POD + .07)
        # broad stair down to the garden, one tread block per step, with rails
        g_out = ground(pp[0] + nrm[0] * 5.0, pp[1] + nrm[1] * 5.0)
        drop = zg - min(g_at, g_out)
        ns = max(1, int(math.ceil(drop / .17)))
        run = ns * .30
        for k in range(ns):
            m.block("concrete", w0, PCU0 - 2.0, (min(g_at, g_out) - .3) - z0, 4.0,
                    (zg - k * .17) - (min(g_at, g_out) - .3), POD + k * .30, POD + (k + 1) * .30, CONC)
        for s in (-1, 1):
            u = PCU0 + s * 1.92
            p_top = w0.at(u, (zg + .9) - z0, POD + .05)
            p_bot = w0.at(u, (min(g_at, g_out) + .9) - z0, POD + run)
            m.tube("metal", [p_top, p_bot], .03, 5, "#7d8286")
            for t in (.15, .55, .95):
                q = np.array(p_top) * (1 - t) + np.array(p_bot) * t
                m.tube("metal", [(q[0], q[1], q[2] - .9), q], .025, 5, "#7d8286")

    # ---------------------------------------------------------------- side door, south face (e2)
    w2 = ws[2]
    m.panel("door", w2, PCU2 - .85, (zg + .05) - z0, 1.7, 2.4, .03, DOOR)
    m.block("concrete", w2, PCU2 - 1.2, (zg + 2.62) - z0, 2.4, .12, 0, .85, CONC)
    if lod == 0:
        pp2 = w2.at(PCU2, 0)
        g2 = ground(pp2[0], pp2[1])
        ns = max(1, int(math.ceil(max(0, zg - g2) / .17)))
        for k in range(ns):
            top = zg - k * .17
            m.block("concrete", w2, PCU2 - 1.1, (g2 - .3) - z0, 2.2, top - (g2 - .3), 0, .32 * (k + 1), CONC)

    # ---------------------------------------------------------------- hipped tile roof
    pitched_roof(m, b, z1, lod, r, kind="hipped", pitch=28, overhang=.55,
                 color=roof_c, dormers=2, chimneys=2)