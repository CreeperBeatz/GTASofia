# Embassy of Armenia in Bulgaria (Посолство на Армения), заг. Загоричане 3.
# A 1930s-style two-storey villa: white plastered ground and upper floor under a
# big steep red-tile hipped roof with dormers; the entrance bay is clad in rough
# granite with a small railed balcony and a segmental-arched window above; the
# plot is fenced with dark-maroon metal railing on stone posts, a grey guard
# booth at the gate and an Armenian flag on a pole.
# Photo: /srv/krasno/city/photos/w306179892_1.jpg (from the street, looking N).
#
#   build(b, m, lod, r, P) -> None
# Self-contained: no imports from other gen/cells or gen/landmarks files.

import math

from ks import Wall, Opening, ground
from parts.roofs import pitched_roof
from parts.clutter import ac_unit
from arch.utility import _ccw, _tint

PLASTER = "#ded6c2"          # warm cream villa plaster (photo: not white)
TRIM = "#f1ede1"             # painted cornices and window surrounds
STONE = "#b9a894"            # pink-beige granite cladding
STONE_D = "#a2917d"
BASE = "#8f887a"             # plinth
GLASS = "#2d3840"            # dark window glass
FRAME = "#4b443e"            # dark brown-grey aluminium frames
FRAME_W = "#e9e5d8"          # the white frames of the upper floor
DOOR = "#414b52"             # entrance door
ROOF = "#9c4531"             # red clay tiles
FENCE = "#6f2f27"            # dark maroon railing
METAL = "#3c4043"
BOOTH = "#a9aeaf"            # guard booth grey (photo: dull aluminium grey)
INK = "#5a4732"              # plaque letters

H_GF = 3.35                  # top of the ground floor above b.zg
H_EAVE = 6.0                 # wall top / eaves above b.zg
PITCH = 38                   # roof pitch, degrees
OV = .55                     # eave overhang
FENCE_D = 2.6                # fence line offset from the street wall
ENT_U = 7.6                  # entrance centre along the street edge (photo: left of centre)
GATE = (9.0, 10.8)           # gate opening along the fence (right of the bay)
DORM_U = (2.0, 4.4, 10.2)    # dormers on the front roof slope (photo)

# --------------------------------------------- stroke letters (0.62 x 1.0 box)
GLYPHS = {
    " ": [],
    "А": [(0, .02, .31, .98), (.31, .98, .62, .02), (.12, .36, .50, .36)],
    "В": [(0, .02, 0, .98), (0, .98, .50, .98), (.50, .98, .50, .50),
          (0, .50, .50, .50), (.50, .50, .50, .02), (0, .02, .50, .02)],
    "Е": [(0, .02, 0, .98), (0, .98, .56, .98), (0, .5, .44, .5),
          (0, .02, .56, .02)],
    "К": [(0, .02, 0, .98), (0, .52, .52, .98), (0, .48, .52, .02)],
    "Л": [(0, .98, 0, .30), (.31, .98, .31, .02), (0, .98, .62, .98),
          (.62, .98, .62, .02), (0, .30, .31, .02)],
    "М": [(0, .02, 0, .98), (0, .98, .31, .48), (.31, .48, .62, .98),
          (.62, .98, .62, .02)],
    "Н": [(0, .02, 0, .98), (.62, .02, .62, .98), (0, .5, .62, .5)],
    "О": [(.14, .02, .48, .02), (.48, .02, .62, .18), (.62, .18, .62, .80),
          (.62, .80, .48, .98), (.48, .98, .14, .98), (.14, .98, .00, .80),
          (.00, .80, .00, .18), (.00, .18, .14, .02)],
    "П": [(0, .02, 0, .98), (0, .98, .56, .98), (.56, .98, .56, .02)],
    "Р": [(0, .02, 0, .98), (0, .98, .52, .98), (.52, .98, .52, .50),
          (0, .50, .52, .50)],
    "С": [(0, .98, .56, .98), (0, .02, 0, .98), (0, .02, .56, .02)],
    "Т": [(0, .98, .62, .98), (.31, .98, .31, .02)],
    "У": [(0, .98, .31, .42), (.62, .98, .31, .42), (.31, .42, .19, .02)],
}
ADV = .78


def _text(m, w, u, v, h, s, color, n0, n1):
    """Stroke-letter text on wall w, baseline at v; returns width used."""
    t = .17 * h
    x = 0.0
    for ch in s:
        if ch == " ":
            x += .40 * h
            continue
        for x0, y0, x1, y1 in GLYPHS[ch]:
            _seg(m, w, u + x + x0 * h, v + y0 * h, u + x + x1 * h, v + y1 * h,
                 t, n0, n1, color)
        x += ADV * h
    return x


def _seg(m, w, x0, y0, x1, y1, t, n0, n1, color):
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    px, py = -dy / L * t / 2, dx / L * t / 2
    A, B, C, D = (x0 + px, y0 + py), (x1 + px, y1 + py), (x1 - px, y1 - py), (x0 - px, y0 - py)
    lo = [w.at(A[0], A[1], n0), w.at(B[0], B[1], n0), w.at(C[0], C[1], n0), w.at(D[0], D[1], n0)]
    hi = [w.at(A[0], A[1], n1), w.at(B[0], B[1], n1), w.at(C[0], C[1], n1), w.at(D[0], D[1], n1)]
    ctr = _mid(lo + hi)
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        q = [lo[i] if i < 4 else hi[i - 4] for i in f]
        n = _cross(_sub(q[1], q[0]), _sub(q[2], q[0]))
        if _dot(n, _sub(_mid(q), ctr)) < 0:
            q = q[::-1]
        m.quad("plastic", q[0], q[1], q[2], q[3], color)


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _mid(q):
    n = len(q)
    return (sum(p[0] for p in q) / n, sum(p[1] for p in q) / n, sum(p[2] for p in q) / n)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


# ------------------------------------------------------------------ small parts
def _win(m, w, u, v, ww, wh, lod, frame, arch=0):
    """Window: recessed dark glass, frame, sill; arch 1 = segmental head."""
    m.panel("flat", w, u, v, ww, wh, -.15, _tint(GLASS, .9 + .2 * ((u * 7 + v * 3) % 1)))
    if lod:
        if lod < 1:                                    # cheap: frame only at lod 0
            return
    m.block("plastic", w, u - .09, v - .04, .09, wh + .08, -.02, .05, frame)
    m.block("plastic", w, u + ww, v - .04, .09, wh + .08, -.02, .05, frame)
    m.block("plastic", w, u - .09, v + wh, ww + .18, .09, -.02, .05, frame)
    m.block("plastic", w, u - .11, v - .09, ww + .22, .09, -.02, .09, _tint(frame, .92))
    if arch:                                           # segmental head over the frame
        cu = u + ww / 2
        for k in range(7):
            a0, a1 = math.pi * k / 7, math.pi * (k + 1) / 7
            r0, r1 = ww / 2 + .22, ww / 2 + .06
            m.quad("plastic",
                   w.at(cu + r0 * math.cos(a0), v + wh + .09 + .34 * math.sin(a0), .05),
                   w.at(cu + r0 * math.cos(a1), v + wh + .09 + .34 * math.sin(a1), .05),
                   w.at(cu + r1 * math.cos(a1), v + wh + .09 + .34 * math.sin(a1) * .8, .05),
                   w.at(cu + r1 * math.cos(a0), v + wh + .09 + .34 * math.sin(a0) * .8, .05),
                   _tint(frame, .96))
    if lod < 1:                                        # one mullion + cross bar
        m.block("plastic", w, u + ww / 2 - .03, v, .06, wh, -.02, .03, frame)
        m.block("plastic", w, u, v + wh * .55 - .03, ww, .06, -.02, .03, frame)


def _flag(m, x, y, z, w=1.5, h=.42, dir=(1.0, 0.0)):
    """Armenian flag: red / blue / orange, hanging from (x, y, z) along dir."""
    for k, fc in enumerate(("#d20f1c", "#1747b8", "#eda32a")):
        a = (x + dir[0] * w * .1, y + dir[1] * w * .1, z - k * h - .02)
        bq = (x + dir[0] * w, y + dir[1] * w, z - k * h - .10)
        m.quad("fabric", a, bq, (bq[0], bq[1], bq[2] - h), (a[0], a[1], a[2] - h), fc)


def _guard_booth(m, cx, cy, zb, ang, lod):
    """Grey guard booth at the gate: glass band, flat roof with overhang."""
    W, D, H = 2.5, 2.1, 2.65
    m.box("plastic", (cx, cy, zb + H / 2), (W, D, H), ang, BOOTH)
    m.box("metal_dark", (cx, cy, zb + H + .06), (W + .34, D + .34, .12), ang, "#565a5d")
    if lod:
        return
    r = math.radians(ang)
    ca, sa = math.cos(r), math.sin(r)
    # corner posts (photo: framed cabin, not a bare box)
    for sx in (-1, 1):
        for sy in (-1, 1):
            ox, oy = sx * (W / 2 - .04), sy * (D / 2 - .04)
            px = cx + ox * ca - oy * sa
            py = cy + ox * sa + oy * ca
            m.box("metal", (px, py, zb + H / 2), (.10, .10, H), ang, "#8f9496")
    # AC unit on the roof, as in the photo
    ax, ay = cx - ca * .55, cy - sa * .55
    m.box("metal", (ax, ay, zb + H + .34), (.62, .42, .44), ang, "#c9cccd")
    m.tube("metal_dark", [(ax + sa * .34, ay - ca * .34, zb + H + .34),
                          (ax + sa * .34, ay - ca * .34, zb + H + .58)], .16, 8, "#6e7375")
    for sx, sy, ww in ((0, 1, W - .5), (0, -1, W - .5), (1, 0, D - .5), (-1, 0, D - .5)):
        px, py = cx + (sx * W / 2 + sx * .012) * 1.0, cy + (sy * D / 2)
        # local offsets rotated
        ox, oy = sx * (W / 2 + .012), sy * (D / 2 + .012)
        px = cx + ox * ca - oy * sa
        py = cy + ox * sa + oy * ca
        ux, uy = (ca, sa) if sy == 0 else (-sa, ca)
        wl = Wall((px - ux * ww / 2, py - uy * ww / 2), (px + ux * ww / 2, py + uy * ww / 2), zb + 1.0, zb + 2.15)
        m.panel("glass", wl, 0, 0, ww, 1.15, .015, "#42525c")
        m.block("metal_dark", wl, -.04, -.04, ww + .08, .08, 0, .04, "#565a5d")


def _dormer_at(m, w, u, rc):
    """Dormer on the front roof slope: white box, dark glazed face, cap slab.

    The slope rises inward at PITCH from the eave line (overhang OV outward of
    the wall); the box front sits slightly outside the wall face so the roof
    surface hides its lower part, like in the photo.
    """
    ze0 = w.H                                   # eaves above the wall base
    n_f, n_b = .34, -1.3                        # front / back of the box (outward +)
    z_top = ze0 + .88                           # modest bump above the eaves, as in the photo
    ang = w.angle
    # solid box, front 2 cm behind the face plate to avoid coplanar flicker
    cz = w.z0 + (ze0 - .6 + z_top) / 2
    c = w.at(u, 0, (.05 + n_b) / 2)              # box centre BEHIND the face plate
    m.box("plaster", (c[0], c[1], cz), (1.9, .05 - n_b, z_top - (ze0 - .6)),
          ang, _tint(TRIM, .96))
    # glazed face: dark glass 2 cm proud of a solid white plate, framed
    pa, pb = w.at(u - .95, 0, n_f), w.at(u + .95, 0, n_f)
    sw = Wall((pa[0], pa[1]), (pb[0], pb[1]), w.z0 + ze0 - .6, w.z0 + z_top)
    m.wall("plaster", sw, (), TRIM)
    m.panel("flat", sw, .45, .80, 1.0, .62, .02, _tint(GLASS, 1.05))
    for (bu, bv, bw, bh) in ((.36, .74, 1.18, .08), (.36, 1.40, 1.18, .08),
                             (.36, .74, .08, .74), (1.46, .74, .08, .74)):
        m.block("plastic", sw, bu, bv, bw, bh, 0, .07, TRIM)
    m.block("plastic", sw, .93, .80, .05, .62, 0, .05, TRIM)     # mullion
    # cap slab in roof colour, a touch wider than the box
    c = w.at(u, 0, (n_f + n_b) / 2)
    m.box("metal", (c[0], c[1], w.z0 + z_top + .03), (2.1, n_f - n_b + .24, .09), ang,
          _tint(rc, .85))


# ------------------------------------------------------------------------ build
def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    holes = b.holes or []
    z0, zg = b.z0, b.zg
    ze = zg + H_EAVE                          # eaves
    wc = P.get("wall_color") or PLASTER
    rc = P.get("roof_color") or ROOF

    if lod == 2:
        m.prism("flat", ring, z0, ze, holes, color=wc, top_mat="flat", top_color=rc)
        pitched_roof(m, b, ze, 2, r, kind="hipped", pitch=PITCH, overhang=0., color=rc)
        return

    walls = [Wall(ring[i], ring[(i + 1) % len(ring)], z0, ze) for i in range(len(ring))]
    gv = zg - z0                              # ground level above the wall base
    v_gw, h_gw = gv + .55, 2.35               # ground-floor windows
    v_uw, h_uw = gv + H_GF + .5, 1.95         # upper-floor windows

    # ------------------------------------------------------------- the mass
    # window positions per edge: (u centre, width, floor)  floors: g = ground, u = upper
    spec = {
        0: [(1.9, 1.5, "g"), (4.3, 1.5, "g"), (11.9, 1.4, "g"),
            (2.0, 1.3, "u"), (4.4, 1.3, "u")],
        1: [(2.8, 1.4, "g"), (7.6, 1.4, "g"), (2.8, 1.2, "u"), (7.6, 1.2, "u")],
        2: [(2.2, 1.5, "g"), (6.5, 1.5, "g"), (10.8, 1.5, "g"),
            (2.2, 1.3, "u"), (6.5, 1.3, "u"), (10.8, 1.3, "u")],
        3: [(5.6, 1.4, "g"), (3.2, 1.2, "u"), (8.0, 1.2, "u")],
    }
    for i, w in enumerate(walls):
        ops, wins = [], []
        for (uc, ww, fl) in spec.get(i, []):
            if w.L < 1.2:
                continue
            if fl == "g":
                u, v, wh = uc - ww / 2, v_gw, h_gw
                ops.append(Opening(u, v, ww, wh, .18))
                wins.append((u, v, ww, wh, FRAME, 0))
            else:
                u, v, wh = uc - ww / 2, v_uw, h_uw
                ops.append(Opening(u, v, ww, wh, .18))
                wins.append((u, v, ww, wh, FRAME_W, 0))
        if i == 0:
            # entrance door opening + the arched window above it
            ops.append(Opening(ENT_U - .95, gv, 1.9, 2.6, .2))
            ops.append(Opening(ENT_U - .85, gv + 3.55, 1.7, 2.1, .18))
            wins.append((ENT_U - .85, gv + 3.55, 1.7, 2.1, FRAME_W, 0))
        if lod == 1:
            m.wall("plaster", w, (), _tint(wc, 1.0 if i % 2 else .985))
            for (u, v, ww, wh, fr, ar) in wins:
                m.panel("flat", w, u, v, ww, wh, .02, _tint(GLASS, 1.05))
            continue
        m.wall("plaster", w, ops, _tint(wc, 1.0 if i % 2 else .985))
        for (u, v, ww, wh, fr, ar) in wins:
            _win(m, w, u, v, ww, wh, lod, fr, ar)

    # ------------------------------------------------- cornice, plinth, portal
    for i, w in enumerate(walls):
        if w.L < 1.2:
            continue
        m.block("plastic", w, 0, gv + H_GF - .12, w.L, .34, -.02, .10, TRIM)
        m.block("stone", w, 0, 0, w.L, .55, -.02, .06, _tint(BASE, 1.0))
        m.block("plastic", w, 0, ze - z0 - .38, w.L, .38, -.02, .14, TRIM)
        if lod < 1:
            m.block("plastic", w, 0, ze - z0 - .06, w.L, .10, -.02, .22, _tint(TRIM, .97))

    w0 = walls[0]
    if lod < 1:
        # granite cladding of the entrance bay: two piers + lintel over the door
        m.block("stone", w0, ENT_U - 1.85, gv, .82, H_EAVE - H_GF + .38, -.02, .24, STONE)
        m.block("stone", w0, ENT_U + 1.03, gv, .82, H_EAVE - H_GF + .38, -.02, .24, STONE)
        m.block("stone", w0, ENT_U - 1.85, gv + 2.6, 3.7, .95, -.02, .24, STONE_D)
        m.block("stone", w0, ENT_U - 1.03, gv, 2.06, .02, -.02, .10, STONE_D)   # threshold
        # door: recessed leaves with a transom
        m.panel("flat", w0, ENT_U - .95, gv, 1.9, 2.6, -.18, _tint(GLASS, 1.3))
        for sgn in (-1, 1):
            m.panel("door", w0, ENT_U + sgn * .47 - .42, gv + .02, .84, 2.1, -.15, DOOR)
            m.panel("flat", w0, ENT_U + sgn * .47 - .32, gv + .9, .64, 1.0, -.14,
                    _tint(GLASS, 1.35))
        m.block("plastic", w0, ENT_U - .99, gv + 2.12, 1.98, .08, -.16, -.10, FRAME)
        m.block("plastic", w0, ENT_U - .04, gv + .02, .08, 2.1, -.16, -.10, FRAME)
        # balcony above the entrance: slab + metal railing
        m.block("concrete", w0, ENT_U - 1.15, gv + 3.42, 2.3, .14, -.02, .95, "#c9c4b8")
        m.block("metal_dark", w0, ENT_U - 1.15, gv + 4.32, 2.3, .06, .89, .95, METAL)
        for k in range(11):
            uu = ENT_U - 1.1 + k * .22
            m.block("metal_dark", w0, uu, gv + 3.56, .035, .76, .90, .935, METAL)
        # plaque with the name over the door
        m.block("plastic", w0, ENT_U - 1.55, gv + 2.78, 3.1, .42, .24, .28, "#57493a")
        if lod < 1:
            _text(m, w0, ENT_U - 1.38, gv + 2.87, .20, "АРМЕНСКО ПОСОЛСТВО",
                  "#cfa855", .30, .34)
        # steps down from the door
        gx = w0.at(ENT_U, 0, 1.6)
        g = float(ground(gx[0], gx[1]))
        n_st = max(2, int(round((zg - g) / .16)))
        for k in range(n_st):
            top = zg - (zg - g) * (k + .5) / n_st
            c = w0.at(ENT_U, 0, 1.15 + k * .32)
            m.box("concrete", (c[0], c[1], (top + g - .05) / 2), (2.4, .32, top - g + .05),
                  w0.angle, "#b6b1a6")
        # air conditioners (as in the photo)
        ac_unit(m, w0, 2.05, v_uw - .85, r, lod)
        ac_unit(m, w0, 5.45, gv + 2.55, r, lod)

    # ------------------------------------------------------------ the roof
    class _RoofB:                     # same geometry, area hidden so the roof
        ring = b.ring                 # kit adds no rng skylights the photo
        holes = b.holes               # does not show
        box = b.box
        area = 59.0
    pitched_roof(m, _RoofB(), ze, lod, r, kind="hipped", pitch=PITCH,
                 overhang=OV, color=rc, dormers=0, chimneys=0)
    if lod < 1:
        for u in DORM_U:
            _dormer_at(m, walls[0], u, rc)

    # paved forecourt between the street wall and the fence
    c = w0.at(w0.L / 2, 0, FENCE_D / 2)
    m.box("concrete", (c[0], c[1], zg - .05), (w0.L - .4, FENCE_D - .25, .14),
          w0.angle, "#b7b2a7")

    # ------------------------------------------------- fence, booth, flag
    p0, p1 = ring[0], ring[1]
    e0 = Wall(p0, p1, 0, 1)
    n0 = (float(e0.n[0]), float(e0.n[1]))
    f0 = (p0[0] + n0[0] * FENCE_D, p0[1] + n0[1] * FENCE_D)
    f1 = (p1[0] + n0[0] * FENCE_D, p1[1] + n0[1] * FENCE_D)
    zb = float(ground((f0[0] + f1[0]) / 2, (f0[1] + f1[1]) / 2))
    ang = e0.angle
    _fence_run(m, f0, f1, zb, gate=GATE, stone=(11.5, None), lod=lod)

    if lod < 1:
        # guard booth at the gate, a little towards the street
        gt = (GATE[0] + GATE[1]) / 2 / e0.L
        gb = (f0[0] + (f1[0] - f0[0]) * gt + n0[0] * 1.15,
              f0[1] + (f1[1] - f0[1]) * gt + n0[1] * 1.15)
        _guard_booth(m, gb[0], gb[1], zb, ang, lod)
        # flag pole beside the gate
        fx, fy = f0[0] + (f1[0] - f0[0]) * 11.9 / e0.L + n0[0] * .7, \
                 f0[1] + (f1[1] - f0[1]) * 11.9 / e0.L + n0[1] * .7
        m.tube("metal", [(fx, fy, zb), (fx, fy, zb + 7.2)], .05, 6, "#9aa0a3")
        _flag(m, fx, fy, zb + 7.05, 1.5, .42, dir=(-n0[0], -n0[1]))


def _fence_run(m, f0, f1, zb, gate=None, stone=None, lod=0):
    """Stone posts + dark-maroon railing (or a granite wall segment) along f0..f1."""
    d = (f1[0] - f0[0], f1[1] - f0[1])
    L = math.hypot(*d)
    u = (d[0] / L, d[1] / L)
    ang = math.degrees(math.atan2(d[1], d[0]))
    n_post = max(2, round(L / 2.6))
    posts = [L * k / n_post for k in range(n_post + 1)]
    if gate:                                        # stone piers frame the gate
        posts += [gate[0], gate[1]]
        posts.sort()
    for s in posts:
        px, py = f0[0] + u[0] * s, f0[1] + u[1] * s
        m.box("concrete", (px, py, zb + .76), (.38, .38, 1.52), ang, "#b3ac9d")
        m.box("concrete", (px, py, zb + 1.56), (.50, .50, .08), ang, "#c2bbac")
    def rail(s0, s1, z, h, t, mat, col):
        cx = f0[0] + u[0] * (s0 + s1) / 2
        cy = f0[1] + u[1] * (s0 + s1) / 2
        m.box(mat, (cx, cy, zb + z), (s1 - s0, t, h), ang, col)
    for k in range(n_post):
        s0, s1 = posts[k] + .19, posts[k + 1] - .19
        if gate and s0 >= gate[0] and s1 <= gate[1]:
            continue                                    # the gate opening stays open
        if stone and stone[0] <= (s0 + s1) / 2:
            rail(s0, s1, .52, 1.0, .34, "stone", STONE)          # granite wall
            rail(s0, s1, 1.06, .09, .46, "concrete", "#c2bbac")  # its cap
            continue
        rail(s0, s1, 1.44, .07, .05, "metal_dark", FENCE)        # top rail
        rail(s0, s1, .86, .05, .04, "metal_dark", FENCE)         # mid rail
        rail(s0, s1, .28, .07, .05, "metal_dark", FENCE)         # bottom rail
        if lod:
            continue
        n_pick = max(2, int((s1 - s0) / .115))                   # dense planks (photo)
        for j in range(n_pick + 1):
            s = s0 + (s1 - s0) * j / n_pick
            px, py = f0[0] + u[0] * s, f0[1] + u[1] * s
            m.box("metal_dark", (px, py, zb + .86), (.075, .028, 1.16), ang, FENCE)