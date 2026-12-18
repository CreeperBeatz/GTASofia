"""Elieff Center (университетски парк 1) — a modern six-storey office building on the
real 24-corner footprint (~47 x 38 m, 18 m to the eaves). Read as a dark curtain-wall
office block: expressed metal mullion grid over blue-grey glazing, a darker spandrel
band at every floor slab, ground floor in dark stone with lobby glazing, the entrance
with its glass doors and thin canopy on the mapped north edge, silver "ELIEFF CENTER"
letters on the band above the first floor of the long north-east facade, flat roof
with parapet, coping and plant. Slightly uneven glazing tints and a few blind panels
keep the grid from looking stamped-out.

Params: wall_color, wall_color2 (spandrel), roof_color, accent (letters)."""
import math
import numpy as np
from shapely.geometry import Polygon
from ks import Wall, ground

# ------------------------------------------------------------------ palette
BASE = "#2b3036"          # curtain-wall frame, dark blue-grey
SPAN = "#23282d"          # spandrel panels at the slabs, near-black
STONE = "#3a3e42"         # ground-floor dark stone cladding
GLASS = "#5d707c"         # sky-reflected blue-grey glazing
LOBBY = "#46565f"         # ground-floor glass, a touch darker
FRAME = "#1d2126"         # mullions and door frames
LETTER = "#dfe3e4"        # silver lettering
ROOF = "#4e5357"          # grey roof membrane, darker than the walls
PLANT = "#4a4f54"         # roof plant casings, stair bulkhead
CONC = "#a9a59b"          # entrance steps

# ------------------------------------------------------------------ dimensions (m above the ground floor)
FH = 3.0                  # storey height: 6 x 3.0 = 18 m, the data height
NF = 6                    # floors
SPH = 0.9                 # spandrel band height at each slab
BAY = 1.55                # target curtain-wall bay width
CAN_W, CAN_D = 3.0, 1.9   # entrance canopy width, projection

# stroke letters: char -> (advance width, polylines in a 1.0-high box)
GL = {
    "E": (.56, [[(.55, 1), (0, 1), (0, 0), (.55, 0)], [(0, .52), (.44, .52)]]),
    "L": (.55, [[(0, 1), (0, 0), (.52, 0)]]),
    "I": (.24, [[(.12, 1), (.12, 0)]]),
    "F": (.55, [[(0, 0), (0, 1), (.55, 1)], [(0, .52), (.44, .52)]]),
    "C": (.60, [[(.58, .86), (.40, 1), (.16, .97), (.02, .78), (0, .5), (.02, .22), (.16, .03), (.40, 0), (.58, .14)]]),
    "N": (.62, [[(0, 0), (0, 1), (.62, 0), (.62, 1)]]),
    "T": (.62, [[(0, 1), (.62, 1)], [(.31, 1), (.31, 0)]]),
    "R": (.62, [[(0, 0), (0, 1), (.40, 1), (.60, .86), (.60, .66), (.40, .52), (0, .52)],
                [(.32, .52), (.62, 0)]]),
}


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _tint(c, f):
    c = c.lstrip("#"); v = [int(c[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{max(0, min(255, int(x * f))):02x}" for x in v)


def _seg(m, mat, w, x0, y0, x1, y1, t, n0, n1, color):
    """One stroke segment: a thin box on the wall from n0 to n1 out."""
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


def _text(m, w, u, v, h, s, color, n0, n1, mat="plastic"):
    """Stroke-letter text on a wall, baseline v, cap height h, starting at u."""
    t = .20 * h
    x = 0.0
    for ch in s:
        if ch == " ":
            x += .34 * h
            continue
        gw, polys = GL[ch]
        for poly in polys:
            for (a, b) in zip(poly, poly[1:]):
                _seg(m, mat, w, u + x + a[0] * h, v + a[1] * h, u + x + b[0] * h, v + b[1] * h, t, n0, n1, color)
        x += (gw + .12) * h
    return x


def _text_w(h, s):
    return sum(.34 * h if ch == " " else (GL[ch][0] + .12) * h for ch in s)


# ------------------------------------------------------------------ facade pieces
def _ground_floor(m, w, vg, r, lod):
    """Dark stone base: wide piers, a visible sill band, lobby glazing between."""
    L = w.L
    m.block("stone", w, 0, 0, L, vg + FH, 0, .06, STONE)
    m.block("concrete_panel", w, 0, vg, L, .45, .06, .1, _tint(STONE, .85))       # sill band in front
    if lod:
        m.panel("glass_shop", w, .3, vg + .45, L - .6, 2.3, .08, _tint(LOBBY, 1.0))
        return
    n = max(1, round(L / BAY)); bw = L / n
    m.block("metal_dark", w, 0, vg + 2.75, L, .25, .06, .1, FRAME)          # head / sign band
    for k in range(n + 1):
        m.block("stone", w, min(max(k * bw - .15, 0), L - .3), vg, .3, 2.75, .06, .1, _tint(STONE, 1.05))
    for k in range(n):
        u = k * bw
        j = 1.0 + .07 * math.sin(k * 2.3) + .04 * r.random()
        m.panel("glass", w, u + .3, vg + .45, bw - .6, 2.3, .08, _tint(LOBBY, j))


def _upper(m, w, vg, i, r, lod, sp):
    """Curtain-wall grid: spandrel at each slab, glazed vision bands between mullions."""
    L = w.L
    zt = w.z1 - w.z0
    for f in range(1, NF):
        v0 = vg + FH * f
        if v0 + SPH + .5 > zt:
            break
        m.block("concrete_panel", w, 0, v0, L, SPH, 0, .05, sp)                       # spandrel
        m.block("concrete_panel", w, 0, v0 + FH - .12, L, .12, 0, .05, _tint(SPAN, .8)) # slab shadow
        if lod:
            m.panel("glass_curtain", w, .1, v0 + SPH, L - .2, FH - .12 - SPH, .03, GLASS)
            continue
        n = max(1, round(L / BAY)); bw = L / n
        gv0, gv1 = v0 + SPH, v0 + FH - .12
        for k in range(n + 1):
            m.block("metal_dark", w, min(max(k * bw - .03, 0), L - .06), gv0, .06, gv1 - gv0, .02, .06, FRAME)
        for k in range(n):
            u = k * bw
            if r.random() < .08:                               # a blind panel now and then
                m.panel("metal", w, u + .06, gv0, bw - .12, gv1 - gv0, .03, _tint(SPAN, 1.15 + .1 * ((k + i) % 3)))
            else:
                j = 1.0 + .05 * math.sin((i * 7 + k) * 1.7) + .03 * r.random()
                m.panel("glass_curtain", w, u + .06, gv0, bw - .12, gv1 - gv0, .03, _tint(GLASS, j))


def _entrance(m, w, vg, r, lod):
    """Glass doors, thin canopy, steps down to the terrain (edge 18)."""
    L = w.L
    uc = L / 2
    if lod:
        m.panel("glass", w, uc - .95, vg + .05, 1.9, 2.5, .08, _tint(LOBBY, .8))
    else:
        for du in (uc - .92, uc + .07):                       # two leaves, centre gap = mullion
            m.panel("glass", w, du, vg + .08, .85, 2.42, .1, _tint(GLASS, .72))
            m.block("metal", w, du + .06, vg + 1.05, .73, .06, .1, .14, "#9aa0a4")   # push rail
        for uu in (uc - 1.0, uc - .05, uc + .92):
            m.block("metal_dark", w, uu, vg, .08, 2.75, .06, .12, FRAME)
        m.block("metal_dark", w, uc - 1.0, vg + 2.5, 2.0, .25, .06, .12, FRAME)
        m.block("concrete_panel", w, uc - CAN_W / 2, vg + 2.9, CAN_W, .12, 0, CAN_D, _tint(BASE, .8))
        m.block("metal_dark", w, uc - CAN_W / 2, vg + 2.9, CAN_W, .05, CAN_D - .06, CAN_D, FRAME)
        # steps down to the terrain
        p = w.at(uc, vg, CAN_D - .4)[:2]
        g = float(ground(p[0], p[1]))
        drop = (w.z0 + vg) - g
        if drop > .12:
            k = int(math.ceil(drop / .17))
            riser = drop / k
            for s in range(k):
                v = vg - (s + 1) * riser
                m.block("concrete", w, uc - 1.3 + .08 * s, v, 2.6 - .16 * s, riser + .02,
                        .06 + s * .32, .06 + (s + 1) * .32, CONC)
        elif drop > -.3:
            m.block("concrete", w, uc - 1.3, vg - .06, 2.6, .1, .06, 1.3, _tint(CONC, .97))


# ------------------------------------------------------------------ building
def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    z0, zg, z1 = b.z0, b.zg, b.z1
    vg = zg - z0
    wc = P.get("wall_color") or BASE
    sc = P.get("wall_color2") or SPAN
    rc = P.get("roof_color") or ROOF
    lc = P.get("accent") or LETTER

    if lod == 2:
        ring2 = list(Polygon(ring).simplify(.6).exterior.coords)[:-1]
        m.prism("flat", ring2, z0, z1, [], top_mat="flat", color=_tint(wc, 1.55), top_color=rc)
        w15 = Wall(ring[15], ring[16], z0, z1)
        tw = _text_w(.62, "ELIEFF CENTER")
        if w15.L > tw + 1:
            m.panel("flat", w15, w15.L / 2 - tw / 2, vg + 3.1, tw, .62, .08, _tint(lc, .9))
        w18 = Wall(ring[18], ring[19], z0, z1)
        m.panel("flat", w18, w18.L / 2 - .9, vg, 1.8, 2.5, .08, _tint(GLASS, 1.15))
        return

    ws = [Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1) for i in range(len(ring))]
    for i, w in enumerate(ws):
        L = w.L
        if L < 1.2:
            m.wall("concrete_panel", w, color=wc)
            continue
        m.wall("concrete_panel", w, color=wc)
        col = _tint(sc, 1.0 if i % 3 else 1.12)               # spandrel tone varies a little per facade
        _ground_floor(m, w, vg, r, lod)
        _upper(m, w, vg, i, r, lod, col)
        if i == 15 and L > 8:                                  # name above the first floor, long NE facade
            s = "ELIEFF CENTER"
            tw = _text_w(.62, s)
            _text(m, w, L / 2 - tw / 2, vg + 3.1, .62, s, lc if lod else _tint(lc, .92), .08, .12)
        if i == 18:
            _entrance(m, w, vg, r, lod)

    # ---- flat roof, parapet and plant (blocks, not a sweep: the outer face must read)
    m.polygon("roof_bitumen", ring, z1, color=rc)
    zt = z1 - z0
    for i, w in enumerate(ws):
        if w.L < 1.2:
            continue
        m.block("concrete_panel", w, 0, zt, w.L, .78, -.02, .14, _tint(wc, 1.1))
        m.block("metal", w, -.02, zt + .74, w.L + .04, .1, -.18, .2, "#7e8488")
    if lod == 1:
        return
    R = np.array(ring, float)
    c = R.mean(0)
    d = np.roll(R, -1, 0) - R
    Ln = np.hypot(d[:, 0], d[:, 1])
    k = int(np.argmax(Ln))
    ax = d[k] / Ln[k]
    pe = np.array([-ax[1], ax[0]])
    ang = math.degrees(math.atan2(ax[1], ax[0]))
    q = c + pe * 4.5 + ax * -7.0                               # stair bulkhead, well inside the footprint
    m.box("concrete_panel", (q[0], q[1], z1 + 1.3), (5.2, 3.6, 2.6), ang, _tint(wc, 1.25))
    m.box("metal_dark", (q[0], q[1], z1 + 2.64), (5.3, 3.7, .08), ang, FRAME)
    m.box("concrete", (c[0] + ax[0] * 3 + pe[0] * -7.5, c[1] + ax[1] * 3 + pe[1] * -7.5, z1 + .05), (18.0, 1.4, .1), ang, "#8f8b81")
    m.box("concrete", (c[0] + ax[0] * -7 + pe[0] * -1.5, c[1] + ax[1] * -7 + pe[1] * -1.5, z1 + .05), (13.0, 1.4, .1), ang + 90, "#8f8b81")
    for f in (-3.0, 3.0, 9.0):                                 # HVAC units along the long axis
        q = c + ax * f + pe * -7.5
        m.box("metal", (q[0], q[1], z1 + .55), (2.6, 1.8, 1.1), ang, _tint(PLANT, .95 + .08 * (int(abs(f)) % 3)))
        m.box("metal_dark", (q[0], q[1], z1 + 1.14), (2.7, 1.9, .08), ang, FRAME)
    for f in (2.0, 12.0):                                      # extract vents
        q = c + ax * f + pe * 6.0
        m.box("metal", (q[0], q[1], z1 + .4), (.8, .8, .8), 0, PLANT)