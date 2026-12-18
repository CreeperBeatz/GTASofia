"""Централен военен клуб (Central Military Club), бул. Цар Освободител 7 / góc Rakovski.

Eclectic neo-Renaissance palace (~1900), modelled from the 14-point footprint
(55.2 x 42.3 m lot, stepped front) and the cityphotos:
  - pale sun-faded yellow plaster, white trim, rusticated ground storey;
  - WEST front (photo 1, toward the Rakovski corner): 3 storeys + attic,
    arched ground-floor windows, tall piano-nobile windows with alternating
    triangular / segmental pediments, smaller 2nd-floor windows, dentil cornice;
    corner pavilions at both ends rising ~2 m above the eaves, crowned with a
    white balustrade; the south (corner) pavilion carries the grand giant-order
    window composition with an oculus;
  - SOUTH-WEST front (photos 2/4/5, toward the boulevard): projecting corner
    pavilion, a long open LOGGIA on the 1st floor (10 slender white columns,
    balustrade at the slab edge, entablature with dentils), arched ground-floor
    openings with railings, small pedimented attic windows, and the main
    portal (white pilasters + swag pediment + name lettering) at the end of
    the loggia, on the return of the second projecting pavilion;
  - east wing (restaurant "Виктория") set back along the boulevard, plain
    shopfront + regular windows; back facades plain.
Params: wall_color, accent (trim), roof_color."""
import math
import numpy as np
from ks import Wall

# ---- local frame: origin at the SW corner r6, u toward ESE along the front,
# ---- v toward NNE into the plot. All heights below are metres above b.zg.
_O = np.array([3359.99, 1965.97])
_U = np.array([0.898, -0.440])
_V = np.array([0.438, 0.899])


def P2(u, v):
    p = _O + _U * u + _V * v
    return (float(p[0]), float(p[1]))


def F(u, v, z):
    return (*P2(u, v), z)


# ---- colours (muted, sun-faded)
WALL = "#e8d8a6"      # pale butter-yellow plaster
WALL_D = "#d9c48d"    # rustication groove shadow
TRIM = "#f3efe1"      # white decor
TRIM_D = "#e2ddca"
STONE = "#d6d0be"     # sills
GLASS_D = "#262c32"   # dark reflective glass
FRAME = "#414c44"     # dark green-grey window bars
WOOD = "#54432e"      # loggia doors
ROOF = "#67645b"      # warm dusty grey flat roof (lighter: reads as concrete, not a void)
METALD = "#34383c"
PLATE = "#3a3f45"

# ---- heights above ground
EAVE = 11.4
GF_T = 4.15           # top of ground storey (string course above)
F1_B, F1_T = 4.55, 7.25
F2_B, F2_T = 8.05, 10.15
COR0, COR1 = 10.75, 11.4        # main cornice
PAV_COR0, PAV_COR1 = 12.85, 13.35   # pavilion cornice
PAV_T = 13.35
BAL_H = 0.78                    # balustrade height

# footprint corners in the local frame (data ring, rounded)
R = [(55.21, 37.04), (31.53, 37.03), (31.54, 42.27), (10.26, 42.26),
     (10.25, 35.62), (0.01, 35.62), (0.0, 0.0), (4.76, 0.0), (4.76, 3.67),
     (29.02, 3.67), (29.01, 0.18), (35.57, 0.20), (35.56, 10.54), (55.21, 10.56)]


# ---------------------------------------------------------------- block letters
GLYPHS = {
    "Ц": [(0, 0, 1, 6.1), (3.9, 0, 4.9, 6.1), (1, 0, 4.9, 1),
          [(4.0, 0.6), (5.0, 0.6), (5.8, -0.8), (4.8, -0.8)]],
    "Е": [(0, 0, 1, 7), (1, 6, 4.6, 7), (1, 3.1, 4, 4), (1, 0, 4.6, 1)],
    "У": [(2.4, 0, 3.5, 7), [(0.2, 7), (1.4, 7), (3.0, 2.8), (1.9, 2.8)]],
    "Б": [(0, 0, 1, 7), (1, 6.1, 4.2, 7), (1, 0, 4.6, 1), (3.6, 0.5, 4.6, 3.3), (1, 3.1, 4.6, 4.1)],
    "С": [(0, 6, 5, 7), (0, 1, 1, 6), (0, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 3, 4, 4)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 3, 4, 4)],
    "Л": [(0, 6, 5, 7), (0, 0, 1, 6), (4, 0, 5, 6)],
    "В": [(0, 0, 1, 7), (1, 6, 4, 7), (1, 3, 4, 4), (1, 0, 4, 1), (4, 4, 5, 6), (4, 1, 5, 3)],
    "О": [(0, 6, 5, 7), (0, 0, 5, 1), (0, 1, 1, 6), (4, 1, 5, 6)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3.1, 4, 4.1)],
    "К": [(0, 0, 1, 7), [(1, 3.0), (1, 4.2), (5, 7), (4, 7)], [(1, 2.8), (1, 4.0), (5, 0), (4, 0)]],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 5.6), (2, 6.9), (4, 1.4), (3, 0.1)]],
    "Я": [(4, 0, 5, 7), (1, 6, 4, 7), (0, 4, 1, 6), (1, 3, 4, 4),
          [(0, 0), (1.1, 0), (2.1, 3), (1, 3)]],
}
ADV = 6.0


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


def block_text(m, w, u, v, text, h, color, n=0.0, mat="plaster", depth=.05):
    s = h / 7.0
    for ch in text:
        g = GLYPHS.get(ch) or GLYPHS.get(ch.upper())
        if g:
            for st in g:
                if isinstance(st, tuple) and len(st) == 4:
                    u0, v0, u1, v1 = st
                    q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                else:
                    q = st
                q = _quad_ccw([(u + a * s, v + b * s) for a, b in q])
                _prism(m, mat, w, q, n, n + depth, color)
        u += ADV * s


def text_width(text, h):
    return len(text) * ADV * (h / 7.0)


# ---------------------------------------------------------------- facade pieces
def balustrade(m, w, u0, u1, v0, h=BAL_H, step=.46, n0=.01, n1=.11, color=TRIM):
    """Balustrade run: base + cap rails, baluster blocks. v0 = floor level."""
    if u1 - u0 < .3: return
    m.block("plaster", w, u0, v0, u1 - u0, .11, n0, n1, color)
    m.block("plaster", w, u0, v0 + h - .09, u1 - u0, .09, n0, n1 + .02, color)
    n = max(2, int((u1 - u0) / step))
    for k in range(n + 1):
        u = u0 + (u1 - u0) * k / n
        m.block("plaster", w, u - .034, v0 + .11, .068, h - .30, n0 + .01, n1 - .01, color)


def cornice(m, w, v0, v1, proj=.3, color=TRIM, dentils=False, step=.62):
    m.block("plaster", w, -.05, v0, w.L + .1, v1 - v0, .02, proj, color)
    if dentils:
        n = int(w.L / step)
        for k in range(n + 1):
            u = min(max(k * step - .09, .02), w.L - .2)
            m.block("plaster", w, u, v0 - .17, .18, .17, .02, proj - .12, color)


def string_course(m, w, v0, h=.26, proj=.12, color=TRIM):
    m.block("plaster", w, 0, v0, w.L, h, .01, proj, color)


def rusticate(m, w, v0, v1, step=.46, color=WALL_D):
    """Horizontal grooves of the rusticated ground storey."""
    v = v0
    while v < v1:
        m.panel("plaster", w, 0, v, w.L, .045, .012, color)
        v += step


def quoins(m, w, u_edge, v0, v1, right=True, step=.46, bw=.95, color=TRIM_D):
    """Alternating quoin blocks along one edge of a wall."""
    v = v0
    k = 0
    while v < v1 - .1:
        b = bw if k % 2 == 0 else bw * .58
        u = u_edge if right else u_edge - b
        m.block("plaster", w, u, v, b, min(step - .04, v1 - v), .012, .09, color)
        v += step
        k += 1


def column(m, w, u, v0, h, r=.135, color=TRIM):
    x, y, z = w.at(u, v0)
    m.revolve("plaster", [(r * 1.4, 0), (r * 1.4, .1), (r * 1.02, .17), (r * .9, .45),
                          (r * .92, h - .4), (r * 1.06, h - .3), (r * 1.32, h - .24),
                          (r * 1.32, h - .1), (r * 1.5, h - .06)],
              (x, y, z), sides=8, color=color)


def archwin(m, w, uc, v0, wd, h, lod, door=False, rail=False, nb=.015):
    """Arched ground-floor window drawn on the wall surface. uc = centre."""
    r = wd / 2
    vs = v0 + h - r
    # glass: rect part + semicircular fan
    m.panel("glass", w, uc - r, v0, wd, vs - v0, nb, GLASS_D)
    for k in range(7):
        a0, a1 = math.pi * k / 7, math.pi * (k + 1) / 7
        m.tri("glass", [w.at(uc, vs, nb),
                        w.at(uc + r * math.cos(a0), vs + r * math.sin(a0), nb),
                        w.at(uc + r * math.cos(a1), vs + r * math.sin(a1), nb)], None, GLASS_D)
    # white surround: side strips + arch band + keystone
    m.panel("plaster", w, uc - r - .24, v0 - .06, .24, vs - v0 + .06, nb + .03, TRIM)
    m.panel("plaster", w, uc + r, v0 - .06, .24, vs - v0 + .06, nb + .03, TRIM)
    for k in range(7):
        a0, a1 = math.pi * k / 7, math.pi * (k + 1) / 7
        m.quad("plaster",
               w.at(uc + r * math.cos(a0), vs + r * math.sin(a0), nb + .03),
               w.at(uc + (r + .24) * math.cos(a0), vs + (r + .24) * math.sin(a0), nb + .03),
               w.at(uc + (r + .24) * math.cos(a1), vs + (r + .24) * math.sin(a1), nb + .03),
               w.at(uc + r * math.cos(a1), vs + r * math.sin(a1), nb + .03), TRIM)
    m.block("plaster", w, uc - .13, vs + r - .06, .26, .4, nb + .02, nb + .13, TRIM)
    # sill
    m.block("stone", w, uc - r - .3, v0 - .1, wd + .6, .1, .01, .15, STONE)
    # bars
    if door:
        m.panel("door", w, uc - r + .06, v0 + .05, wd - .12, h - r - .05, nb + .005, WOOD)
    else:
        m.panel("plaster", w, uc - .03, v0, .06, vs - v0, nb + .008, FRAME)
    for hv in (v0 + (vs - v0) * .42, vs - .03):
        m.panel("plaster", w, uc - r, hv, wd, .05, nb + .008, FRAME)
    if rail:                                            # low railing in front
        balustrade(m, w, uc - r - .35, uc + r + .35, v0 + .02, h=.92, step=.3,
                   n0=nb + .05, n1=nb + .13, color=TRIM)


def pedwin(m, w, u, v, wd, h, lod, ped="tri", orn=False, balc=False, ac=False,
           nb=.015, frame=TRIM, glass=GLASS_D, bars=FRAME):
    """Upper-storey window: surround, dark glass with bars, pediment, extras."""
    if lod >= 1:
        m.panel("glass", w, u, v, wd, h, .02, GLASS_D)
        return
    # glass + recess illusion
    m.panel("glass", w, u, v, wd, h, nb, glass)
    m.panel("plaster", w, u - .045, v - .045, wd + .09, .045, nb + .004, "#1b2026")
    m.panel("plaster", w, u - .045, v + h, wd + .09, .045, nb + .004, "#1b2026")
    m.panel("plaster", w, u - .045, v, .045, h, nb + .004, "#1b2026")
    m.panel("plaster", w, u + wd, v, .045, h, nb + .004, "#1b2026")
    # bars: one vertical, two horizontal
    m.panel("plaster", w, u + wd / 2 - .026, v, .052, h, nb + .008, bars)
    for t in (.38, .72):
        m.panel("plaster", w, u, v + h * t, wd, .05, nb + .008, bars)
    # white surround
    m.panel("plaster", w, u - .17, v - .13, wd + .34, .13, nb + .02, frame)
    m.panel("plaster", w, u - .17, v + h, wd + .34, .15, nb + .02, frame)
    m.panel("plaster", w, u - .17, v, .17, h, nb + .02, frame)
    m.panel("plaster", w, u + wd, v, .17, h, nb + .02, frame)
    uc = u + wd / 2
    vh = v + h + .15                                    # pediment base line
    if ped == "tri":
        m.tri("plaster", [w.at(u - .17, vh, nb + .02), w.at(u + wd + .17, vh, nb + .02),
                          w.at(uc, vh + wd * .30, nb + .02)], None, TRIM_D)
        for s in (-1, 1):                               # raking cornices
            m.quad("plaster", w.at(uc + s * (wd / 2 + .30), vh, nb + .03),
                   w.at(uc, vh + wd * .30 + .06, nb + .03),
                   w.at(uc, vh + wd * .30 + .20, nb + .03),
                   w.at(uc + s * (wd / 2 + .30), vh + .14, nb + .03), TRIM)
        m.block("plaster", w, uc - .09, vh + wd * .30 - .02, .18, .16, nb + .03, nb + .1, TRIM)
    elif ped == "seg":
        rr = wd * .62
        for k in range(6):
            a0, a1 = math.pi * (0.12 + 0.76 * k / 6), math.pi * (0.12 + 0.76 * (k + 1) / 6)
            m.quad("plaster",
                   w.at(uc + rr * math.cos(a0), vh - .1 + rr * math.sin(a0) * .55, nb + .03),
                   w.at(uc + (rr + .2) * math.cos(a0), vh - .1 + (rr * math.sin(a0)) * .55 + .1, nb + .03),
                   w.at(uc + (rr + .2) * math.cos(a1), vh - .1 + (rr * math.sin(a1)) * .55 + .1, nb + .03),
                   w.at(uc + rr * math.cos(a1), vh - .1 + rr * math.sin(a1) * .55, nb + .03), TRIM)
        m.block("plaster", w, uc - .08, vh + rr * .55 - .16, .16, .18, nb + .03, nb + .1, TRIM)
    elif ped == "broken":
        for s in (-1, 1):
            m.quad("plaster", w.at(uc + s * (wd / 2 + .3), vh, nb + .03),
                   w.at(uc + s * .18, vh + wd * .22, nb + .03),
                   w.at(uc + s * .18, vh + wd * .22 + .13, nb + .03),
                   w.at(uc + s * (wd / 2 + .3), vh + .13, nb + .03), TRIM)
            m.block("plaster", w, uc + s * (wd / 2 + .34) - .06, vh, .12, .3, nb + .03, nb + .12, TRIM)
    if orn:                                             # side pilasters + garland
        for s in (-1, 1):
            m.block("plaster", w, uc + s * (wd / 2 + .30) - .09, v - .13, .18, h + .3,
                    nb + .02, nb + .09, frame)
        m.block("plaster", w, uc - .16, v - .34, .32, .18, nb + .02, nb + .08, TRIM_D)
    if balc:
        balustrade(m, w, u - .55, u + wd + .55, v - .1, h=.82, step=.4)
    if ac:                                              # small AC unit under the sill
        m.block("plastic", w, uc + wd * .18, v - .78, .72, .5, .02, .34, "#cfcdc4")
        m.panel("metal_dark", w, uc + wd * .18, v - .78, .72, .5, .345, "#b9b7ae")


def oculus(m, w, uc, vc, rr, lod):
    if lod >= 1:
        m.panel("glass", w, uc - rr, vc - rr, 2 * rr, 2 * rr, .02, GLASS_D)
        return
    cx, cy, cz = w.at(uc, vc, .015)
    for k in range(9):
        a0, a1 = 2 * math.pi * k / 9, 2 * math.pi * (k + 1) / 9
        m.tri("glass", [w.at(uc, vc, .015),
                        w.at(uc + rr * math.cos(a0), vc + rr * math.sin(a0), .015),
                        w.at(uc + rr * math.cos(a1), vc + rr * math.sin(a1), .015)], None, GLASS_D)
        m.quad("plaster",
               w.at(uc + rr * math.cos(a0), vc + rr * math.sin(a0), .03),
               w.at(uc + (rr + .2) * math.cos(a0), vc + (rr + .2) * math.sin(a0), .03),
               w.at(uc + (rr + .2) * math.cos(a1), vc + (rr + .2) * math.sin(a1), .03),
               w.at(uc + rr * math.cos(a1), vc + rr * math.sin(a1), .03), TRIM)
    m.block("plaster", w, uc - .1, vc + rr + .16, .2, .3, .03, .12, TRIM)


def portal(m, w, uc, lod):
    """Main entrance on the return of pavilion B (photo 4)."""
    if lod >= 1:
        m.panel("door", w, uc - .95, .05, 1.9, 2.6, .03, WOOD)
        m.panel("plaster", w, uc - 1.5, 2.7, 3.0, 1.5, .04, TRIM)
        return
    dw, dh = 1.9, 2.65
    # steps down to the garden
    m.block("stone", w, uc - 1.5, -.02, 3.0, .16, .02, .55, STONE)
    m.block("stone", w, uc - 1.3, .14, 2.6, .16, .02, .38, STONE)
    # door leaf + fanlight
    m.panel("door", w, uc - dw / 2, .3, dw, dh - .3, .02, WOOD)
    m.panel("glass", w, uc - .04, .3, .08, dh - .3, .03, "#2c2318")
    r = dw / 2
    vs = dh - r
    for k in range(6):
        a0, a1 = math.pi * k / 6, math.pi * (k + 1) / 6
        m.tri("glass", [w.at(uc, vs, .025),
                        w.at(uc + r * math.cos(a0), vs + r * math.sin(a0), .025),
                        w.at(uc + (r - .12) * math.cos(a0), vs + (r - .12) * math.sin(a0), .025)],
              None, "#39424a")
    # pilasters + entablature + swag pediment
    for s in (-1, 1):
        m.block("plaster", w, uc + s * 1.42 - .17, .3, .34, 3.0, .02, .16, TRIM)
        m.block("plaster", w, uc + s * 1.42 - .24, 3.3, .48, .16, .02, .2, TRIM)
    m.block("plaster", w, uc - 1.85, 3.46, 3.7, .34, .02, .2, TRIM)
    rr = 1.55
    for k in range(8):
        a0, a1 = math.pi * (0.06 + 0.88 * k / 8), math.pi * (0.06 + 0.88 * (k + 1) / 8)
        m.quad("plaster",
               w.at(uc + rr * math.cos(a0), 3.8 + rr * math.sin(a0) * .42, .03),
               w.at(uc + (rr + .26) * math.cos(a0), 3.8 + rr * math.sin(a0) * .42 + .09, .03),
               w.at(uc + (rr + .26) * math.cos(a1), 3.8 + rr * math.sin(a1) * .42 + .09, .03),
               w.at(uc + rr * math.cos(a1), 3.8 + rr * math.sin(a1) * .42, .03), TRIM)
    m.block("plaster", w, uc - .3, 3.62, .6, .3, .03, .12, TRIM_D)   # garland boss
    # name lettering on the entablature fascia
    txt = "ЦЕНТРАЛЕН ВОЕНЕН КЛУБ"
    tw = text_width(txt, .19)
    block_text(m, w, uc - tw / 2, 3.51, txt, .19, PLATE, n=.21, depth=.03)


def ac_clutter(m, w, u, v, r):
    m.block("plastic", w, u, v, .72, .5, .02, .32, "#cfcdc4")


# ---------------------------------------------------------------- the building
def build(b, m, lod, r, P):
    global WALL, TRIM
    ring = [tuple(p) for p in b["ring"]]
    z0, zg = b.z0, b.zg
    col_w = P.get("wall_color") or WALL
    col_t = P.get("accent") or TRIM
    col_r = P.get("roof_color") or ROOF
    WALL, TRIM = col_w, col_t
    m.cover(b["id"])

    ring_e = [(ring[i], ring[(i + 1) % len(ring)]) for i in range(len(ring))]

    def W(p0, p1, top, snap=True):
        """Facade wall frame. snap=True pins the frame onto the real ring edge it
        belongs to: the hand-rounded local corners drift up to ~14 cm from the
        ring along the east wing, which would bury facade details inside the
        body prism. Pavilion-shell walls (offset outward on purpose) pass
        snap=False and stay where they are."""
        a, c = P2(*p0), P2(*p1)
        if snap:
            mid = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
            wdx, wdy = c[0] - a[0], c[1] - a[1]
            wl = math.hypot(wdx, wdy) or 1.0
            bd, best = 1e9, None
            for (r0, r1) in ring_e:
                dx, dy = r1[0] - r0[0], r1[1] - r0[1]
                rl = math.hypot(dx, dy)
                if rl < 1e-9:
                    continue
                t = ((mid[0] - r0[0]) * dx + (mid[1] - r0[1]) * dy) / (rl * rl)
                if not (-.15 <= t <= 1.15):
                    continue
                if (wdx * dx + wdy * dy) / (wl * rl) < .9:      # same direction
                    continue
                d = math.hypot(mid[0] - r0[0] - t * dx, mid[1] - r0[1] - t * dy)
                if d < bd:
                    bd, best = d, (r0, r1)
            if best and bd < 1.5:
                a, c = best
        return Wall(a, c, zg, zg + top)

    if lod == 2:
        m.prism("flat", ring, z0, zg + EAVE, color=col_w, top=False)
        m.polygon("flat", ring, zg + EAVE - .3, color=col_w)
        for (u0, v0, u1, v1) in ((-.2, -.2, 4.95, 3.85), (28.85, 0.0, 35.75, 10.7)):
            m.prism("flat", [P2(u0, v0), P2(u1, v0), P2(u1, v1), P2(u0, v1)],
                    zg + EAVE - .3, zg + PAV_T - .2, color=col_w, top=True)
        m.prism("flat", [P2(-.2, 30.2), P2(.15, 30.2), P2(.15, 35.7), P2(-.2, 35.7)],
                zg + EAVE - .3, zg + PAV_T - .2, color=col_w, top=True)
        return

    # ---- body + roofs
    m.prism("plaster", ring, z0, zg + EAVE, color=col_w, top=False)
    m.polygon("roof_bitumen", ring, zg + EAVE - .35, color=col_r)
    # low parapet / coping along every roof edge: from above the roof reads as
    # an enclosed flat deck, not a void; hidden where pavilion shells stand.
    for i in range(len(ring)):
        wb = Wall(ring[i], ring[(i + 1) % len(ring)], zg, zg + EAVE)
        m.block("plaster", wb, 0, EAVE - .3, wb.L, .72, -.03, .09, col_t)

    wW = W((0.0, 35.62), (0.0, 0.0), EAVE)          # west front (photo 1)
    wS = W((4.76, 3.67), (29.02, 3.67), EAVE)       # loggia front
    wSA = W((0.0, 0.0), (4.76, 0.0), EAVE)          # pavilion A front (south)
    wSB = W((29.01, 0.19), (35.57, 0.20), EAVE)     # pavilion B front
    wBW = W((29.02, 3.67), (29.01, 0.19), EAVE)     # pavilion B west return (portal)
    wAE = W((4.76, 0.0), (4.76, 3.67), EAVE)        # pavilion A east return
    wV = W((35.56, 10.54), (55.21, 10.56), EAVE)    # Viktoria wing
    wE = W((55.21, 10.56), (55.21, 37.04), EAVE)
    backs = [W((55.21, 37.04), (31.53, 37.03), EAVE), W((31.54, 42.27), (10.26, 42.26), EAVE),
             W((10.25, 35.62), (0.01, 35.62), EAVE)]

    # ---- pavilion shells above the eaves (panels + own cornice + balustrade)
    # A: corner pavilion at the SW corner (west + south faces)
    pAw = W((-.2, 3.85), (-.2, -.18), PAV_T, snap=False)
    pAs = W((-.18, -.2), (4.94, -.2), PAV_T, snap=False)
    pAe = W((4.94, -.18), (4.94, 3.85), PAV_T, snap=False)
    # N: north-end pavilion of the west front (panel strip)
    pNw = W((-.2, 35.7), (-.2, 30.2), PAV_T, snap=False)
    # B: second projecting pavilion at the loggia's east end
    pBf = W((28.9, 0.02), (35.7, 0.03), PAV_T, snap=False)
    pBw = W((28.85, 3.8), (28.85, 0.02), PAV_T, snap=False)
    pBe = W((35.72, 0.03), (35.72, 10.6), PAV_T, snap=False)

    if lod == 1:
        # cheap masses: pavilion boxes, cornice bands, solid parapets
        m.prism("plaster", [P2(-.2, -.2), P2(4.95, -.2), P2(4.95, 3.85), P2(-.2, 3.85)],
                zg + EAVE - .4, zg + PAV_COR1, color=col_w, top=True)
        m.prism("plaster", [P2(28.85, .0), P2(35.72, .0), P2(35.72, 10.6), P2(28.85, 10.6)],
                zg + EAVE - .4, zg + PAV_COR1, color=col_w, top=True)
        m.prism("plaster", [P2(-.2, 30.2), P2(.05, 30.2), P2(.05, 35.7), P2(-.2, 35.7)],
                zg + EAVE - .4, zg + PAV_COR1, color=col_w, top=True)
        for w, u0, u1 in ((pAw, 0, pAw.L), (pAs, 0, pAs.L), (pBf, 0, pBf.L),
                          (pNw, 0, pNw.L), (pBe, 0, 8.0)):
            m.block("plaster", w, u0, PAV_COR0, .3, PAV_T - PAV_COR0, .015, .28, col_t)
            m.block("plaster", w, u1 - .3, PAV_COR0, .3, PAV_T - PAV_COR0, .015, .28, col_t)
        # per-bay window panels + cornice/string bands
        for w in (wW, wS, wSB, wSA, wV, wE, *backs):
            nb = max(2, int(w.L / 4.5))
            s = w.L / nb
            for k in range(nb):
                uc = (k + .5) * s
                m.panel("glass", w, uc - .7, .95, 1.4, 2.4, .02, GLASS_D)
                m.panel("glass", w, uc - .7, F1_B + .2, 1.4, 2.4, .02, GLASS_D)
                m.panel("glass", w, uc - .6, F2_B + .2, 1.2, 1.9, .02, GLASS_D)
            m.block("plaster", w, 0, GF_T, w.L, .26, .01, .1, col_t)
            m.block("plaster", w, 0, COR0, w.L, COR1 - COR0, .01, .18, col_t)
        # loggia: dark recess + column boxes + slab/entablature
        m.panel("glass", wS, .3, GF_T + .15, wS.L - .6, 3.0, .02, "#20262c")
        m.block("plaster", wS, .2, GF_T, wS.L - .4, .25, .01, 1.25, col_t)
        m.block("plaster", wS, .2, 7.45, wS.L - .4, .6, .01, 1.4, col_t)
        n = 10
        for k in range(n):
            u = .9 + k * (wS.L - 1.8) / (n - 1)
            m.block("plaster", wS, u - .1, GF_T + .25, .2, 3.0, 1.05, 1.25, col_t)
        portal(m, wBW, wBW.L / 2, 1)
        return

    # roof clutter: two small chimneys on the wing
    for uu in (42.0, 50.0):
        m.box("plaster", F(uu, 20.0, zg + EAVE + .3), (1.1, 1.1, 1.6), color=col_w)
        m.box("plaster", F(uu, 20.0, zg + EAVE + 1.15), (1.3, 1.3, .18), color=STONE)