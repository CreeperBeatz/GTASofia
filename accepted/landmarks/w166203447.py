"""w166203447: Посолство на Ирак / Embassy of Iraq, Антон П. Чехов 21, Sofia (Изток).

A socialist-era (1970s-80s) modernist villa turned embassy, in the same family as the
nearby embassies on this street: zig-zag two-storey plan, 7.5 m to the eaves, flat roof
with a thin fascia band, rough ashlar stone on the ground storey, smooth sun-faded
plaster panels above, a string course between, tall rectangular windows with wrought-iron
guards on the ground floor, a recessed arched entrance portal with steps, a plotted
metal-bar fence with stone gate posts, the Iraqi tricolour on a flag pole and the
"ПОСОЛСТВО НА ИРАК / EMBASSY OF IRAQ" sign on a gate post.

Params: wall_color (upper plaster), wall_color2 (stone base), roof_color (fascia),
accent (sign plate)."""
import math
from ks import Wall, Opening, ground, rng
from parts.windows import window, GLASS
from parts.roofs import flat_roof
from parts.clutter import ac_unit, downpipe

STONE = "#b4a88f"          # rough ashlar base, sun-bleached beige-grey
STONE2 = "#9c9078"         # plinth, slightly darker
UPPER = "#d9d2c1"          # smooth plaster panels, faded warm white
UPPER_T = ("#cbc4b2", "#e1dac9", "#c6bfae", "#d6cfbe")   # per-panel tone variation
JOINT = "#b9b2a2"          # panel joint lines
BELT = "#a89f8c"           # string course between storeys
FASC = "#c6bfae"           # roof fascia band
TRIM = "#e4ddcc"           # portal surround
DOOR = "#3c4a42"           # dark grey-green leaves
IRON = "#2f3235"           # window guards, fence
FENCE = "#3a3d40"
POST = "#4a4d50"
DECKC = "#6b6862"
STEP = "#aca89e"
WHITE = "#eceade"
PLATE = "#5c6660"
RED = "#c0111f"
BLACK = "#191919"
GREEN = "#007a3d"

GWL = .9                   # ground-storey sill above floor
GGH = 2.1                  # ground window height
USL = .8                   # upper sill above floor
UGH = 1.9                  # upper window height
BAND = 3.75                # string-course level (storey height)
FASC_H = .34
PORT_W = 2.6               # entrance opening width
PORT_H = 3.5
GATE_W = 3.4               # fence gate opening
FENCE_D = 4.6              # fence offset from the building
FENCE_ML = 5.5             # max miter length at sharp corners: the check measures every
                           # vertex against the ring bounding box (max 6 m beyond), and the
                           # sawtooth tips sit right on the bbox extremes
FENCE_H = 1.95
POLE_H = 7.0
BG_LINES = ("ПОСОЛСТВО НА ИРАК",)
EN_LINES = ("EMBASSY OF IRAQ",)
H_BG, H_EN = .40, .22


# ---------------------------------------------------------------- stroke lettering
GLYPHS = {
    "А": [[(0, 0), (.31, .93), (.62, 0)], [(.14, .34), (.48, .34)]],
    "В": [[(0, 0), (0, .93)], [(0, .93), (.4, .93), (.5, .72), (.4, .52), (0, .52)],
          [(0, .52), (.44, .52), (.54, .26), (.44, 0), (0, 0)]],
    "Д": [[(.1, .8), (.1, 0)], [(.52, .8), (.52, 0)], [(.02, .8), (.6, .8)],
          [(.02, 0), (.2, 0)], [(.42, 0), (.6, 0)]],
    "Е": [[(.5, .93), (0, .93), (0, 0), (.5, 0)], [(0, .5), (.42, .5)]],
    "И": [[(0, 0), (0, .93)], [(0, .93), (.55, 0)], [(.55, 0), (.55, .93)]],
    "К": [[(0, 0), (0, .93)], [(.58, .93), (.06, .42)], [(.14, .5), (.6, 0)]],
    "Л": [[(.02, 0), (.08, .6), (.08, .93), (.55, .93), (.55, 0)]],
    "Н": [[(0, 0), (0, .93)], [(.55, 0), (.55, .93)], [(0, .5), (.55, .5)]],
    "О": [[(.28, 0), (.5, .12), (.56, .46), (.5, .8), (.28, .93), (.06, .8), (0, .46), (.06, .12), (.28, 0)]],
    "П": [[(0, 0), (0, .93), (.55, .93), (.55, 0)]],
    "Р": [[(0, 0), (0, .93)], [(0, .93), (.4, .93), (.52, .72), (.4, .5), (0, .5)]],
    "С": [[(.52, .78), (.28, .93), (.06, .78), (0, .46), (.06, .14), (.28, 0), (.52, .12)]],
    "Т": [[(0, .93), (.6, .93)], [(.3, .93), (.3, 0)]],
    "Я": [[(.55, 0), (.55, .93)], [(.55, .93), (.2, .93), (.06, .78), (.06, .6), (.2, .5), (.4, .48)],
          [(.2, .48), (.02, 0)]],
    "E": [[(.5, .93), (0, .93), (0, 0), (.5, 0)], [(0, .5), (.42, .5)]],
    "M": [[(0, 0), (0, .93)], [(0, .93), (.32, .3), (.64, .93)], [(.64, .93), (.64, 0)]],
    "B": [[(0, 0), (0, .93)], [(0, .93), (.38, .93), (.5, .74), (.38, .52), (0, .52)],
          [(0, .52), (.42, .52), (.54, .27), (.42, 0), (0, 0)]],
    "A": [[(0, 0), (.31, .93), (.62, 0)], [(.13, .34), (.49, .34)]],
    "S": [[(.5, .8), (.3, .93), (.1, .84), (.06, .64), (.46, .38), (.5, .18), (.3, 0), (.05, .1)]],
    "Y": [[(0, .93), (.3, .45), (.6, .93)], [(.3, .45), (.3, 0)]],
    "F": [[(.5, .93), (0, .93), (0, 0)], [(0, .5), (.4, .5)]],
    "I": [[(0, 0), (0, .93)], [(-.09, .93), (.09, .93)], [(-.09, 0), (.09, 0)]],
    "R": [[(0, 0), (0, .93)], [(0, .93), (.4, .93), (.52, .72), (.4, .5), (0, .5)], [(.28, .5), (.58, 0)]],
    "Q": [[(.28, 0), (.5, .12), (.56, .46), (.5, .8), (.28, .93), (.06, .8), (0, .46), (.06, .12), (.28, 0)],
          [(.32, .22), (.56, -.06)]],
}
ADV = .74


def _adv(c):
    return .36 if c == " " else ADV


def sign_width(s, h):
    return sum(_adv(c) * h for c in s)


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
            x += _adv(ch) * h
            continue
        for pl in GLYPHS.get(ch, GLYPHS["О"]):
            for a, b in zip(pl, pl[1:]):
                _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h),
                        .13 * h, n, color)
        x += _adv(ch) * h


# ---------------------------------------------------------------- guards, steps
def guards(m, w, u, v, wd, h, n=.10):
    """Wrought-iron window guard: two rails, vertical bars."""
    m.panel("metal_dark", w, u - .02, v + h - .05, wd + .04, .05, n, IRON)
    m.panel("metal_dark", w, u - .02, v + .02, wd + .04, .05, n, IRON)
    k = max(3, int(wd / .17))
    for i in range(1, k):
        x = u + wd * i / k
        m.panel("metal_dark", w, x - .016, v, .032, h, n, IRON)


def _steps(m, w, u, ww, gw, lod):
    p = w.at(u, 0, 1.2)
    d = gw - (ground(p[0], p[1]) - w.z0)
    if d < .06:
        m.block("concrete", w, u - ww / 2 - .2, gw - .10, ww + .4, .14, 0, 1.45, STEP)
        return
    if lod:
        m.block("concrete", w, u - ww / 2 - .2, gw - d - .1, ww + .4, d + .12, 0, 1.4, STEP)
        return
    nst = max(2, math.ceil(d / .17))
    h = d / nst
    t = .34
    for k in range(nst):
        vt = gw - (k + 1) * h
        wd = ww + .5 - .22 * k
        m.block("concrete", w, u - wd / 2, gw - d - .12, wd, vt - (gw - d - .12),
                k * t, (k + 1) * t, STEP)


# ---------------------------------------------------------------- entrance portal
def _arc_pts(cu, v, r, k=7):
    return [(cu + r * math.cos(math.pi - math.pi * i / k), v + r * math.sin(math.pi - math.pi * i / k))
            for i in range(k + 1)]


def _portal(m, w, u, v0, lod):
    """Recessed arched entrance: stone surround, semicircular fanlight over the leaves."""
    r = PORT_W / 2
    cu, vs = u, v0 + PORT_H - r                      # arch springs here
    if lod == 1:
        m.panel("door", w, u - 1.05, v0 + .02, 2.1, 2.4, .03, DOOR)
        _steps(m, w, u, 3.0, v0, lod)
        return
    # spandrel: wall-coloured stone above the arc, up to the corners of the cut rectangle
    pts = _arc_pts(cu, vs, r + .01)
    for side in (0, 1):
        Q = []
        for i in range(7):
            x0, y0 = pts[i] if side == 0 else pts[7 - i]
            x1, y1 = pts[i + 1] if side == 0 else pts[6 - i]
            ya = max(y0, y1)
            Q.append(((x0, ya), (x1, ya), (x1, y1), (x0, y0)))
        for q in Q:
            m.quad("plaster", w.at(*q[0], .012), w.at(*q[1], .012), w.at(*q[2], .012), w.at(*q[3], .012), STONE)
    # fanlight glass, recessed
    for i in range(7):
        m.tri("glass", [w.at(cu, vs, -.12), w.at(*pts[7 - i], -.12), w.at(*pts[6 - i], -.12)], None, GLASS)
    # arch ring + keystone + surround pilasters + canopy
    for i in range(7):
        t0, t1 = math.pi - math.pi * i / 7, math.pi - math.pi * (i + 1) / 7
        p = lambda t, rr: (cu + rr * math.cos(t), vs + rr * math.sin(t))
        m.quad("plaster", w.at(*p(t0, r - .02), .06), w.at(*p(t1, r - .02), .06),
               w.at(*p(t1, r + .16), .06), w.at(*p(t0, r + .16), .06), TRIM)
    m.block("plaster", w, cu - .10, vs + r - .05, .20, .26, .06, .12, TRIM)          # keystone
    for s in (-1, 1):
        x = u + (r - .34 if s > 0 else -r - .02)
        m.block("plaster", w, x, v0, .36, PORT_H - r, 0, .10, TRIM)                  # pilasters
    m.block("plaster", w, u - r - .42, v0 + PORT_H, PORT_W + .84, .30, 0, .14, TRIM)  # lintel band
    m.block("concrete", w, u - r - .30, v0 + PORT_H + .30, PORT_W + .60, .10, 0, .75, FASC)  # canopy
    # door leaves + transom
    m.panel("door", w, u - 1.05, v0 + .02, 1.02, 2.35, -.16, DOOR)
    m.panel("door", w, u + .03, v0 + .02, 1.02, 2.35, -.16, DOOR)
    m.panel("glass", w, u - .95, v0 + 1.55, .82, .75, -.15, GLASS)
    m.panel("glass", w, u + .13, v0 + 1.55, .82, .75, -.15, GLASS)
    m.block("plaster", w, u - 1.05, v0 + 2.37, 2.10, .12, -.20, .0, TRIM)
    _steps(m, w, u, 3.0, v0, lod)


# ---------------------------------------------------------------- flag
def _flag(m, x, y, topz, tx, ty, nx, ny, lod):
    """Tricolour hung limp from a pole fixed to the facade: the embassies on this street hang
    the flag vertically against the wall, not out over the yard on a tall pole."""
    w = 1.35 if lod == 0 else 1.15
    d = 2.1 if lod == 0 else 1.7
    m.tube("metal", [(x, y, topz + .15), (x, y, topz - d - .10)], .032, 6, "#8d9094")
    for v in (-.02, -d * .55):                          # brackets back to the wall
        m.quad("metal_dark", (x, y, topz + v), (x - nx * .32, y - ny * .32, topz + v),
               (x - nx * .32 + tx * .05, y - ny * .32 + ty * .05, topz + v),
               (x + tx * .05, y + ty * .05, topz + v), "#4e5155")
    bh = d / 3
    for col, zt in ((RED, topz), (WHITE, topz - bh), (BLACK, topz - 2 * bh)):
        zb = zt - bh
        m.quad("fabric", (x, y, zt), (x + tx * w, y + ty * w, zt),
               (x + tx * w, y + ty * w, zb), (x, y, zb), col)
    if lod == 0:                                        # green script bar in the white band
        zt = topz - bh - .06
        zb = zt - .10
        a = .32
        m.quad("plastic", (x + tx * w * a, y + ty * w * a, zt), (x + tx * w * (1 - a), y + ty * w * (1 - a), zt),
               (x + tx * w * (1 - a), y + ty * w * (1 - a), zb), (x + tx * w * a, y + ty * w * a, zb), GREEN)


# ---------------------------------------------------------------- shrubs
def _bush(m, x, y, rad, hgt, col):
    """Low-poly evergreen bush: revolved teardrop."""
    prof = [(0.0, 0.0), (rad * .8, hgt * .18), (rad, hgt * .5), (rad * .72, hgt * .82), (rad * .3, hgt), (0.0, hgt * 1.02)]
    m.revolve("fabric", [(px, py) for px, py in prof], (x, y, ground(x, y) - .05), sides=8, smooth=True, color=col)


def _conifer(m, x, y, h, rad, col):
    """Tall cone evergreen (thuja/cypress): the photos show these lining the fence inside."""
    prof = [(0.0, 0.0), (rad * .55, h * .10), (rad * .8, h * .32), (rad * .62, h * .55),
            (rad * .40, h * .76), (rad * .16, h * .93), (0.0, h)]
    m.revolve("fabric", [(px, py) for px, py in prof], (x, y, ground(x, y) - .05), sides=7, smooth=True, color=col)


# ---------------------------------------------------------------- fence around the plot
def _offset_corners(ring, d):
    """Outward offset ring: per-vertex miter of the offset edge lines, clamped so the
    notched garden side cannot spike. corners[i] sits at ring vertex i, so segment i
    follows ring edge i."""
    n = len(ring)
    lines = []
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy) or 1.0
        tx, ty = dx / L, dy / L
        nx, ny = ty, -tx                                  # ring is CCW: outward normal
        lines.append(((p[0] + nx * d, p[1] + ny * d), (tx, ty)))
    corners = []
    for i in range(n):
        (o0, t0), (o1, t1) = lines[i - 1], lines[i]       # miter at vertex i
        den = t0[0] * -t1[1] - t0[1] * -t1[0]
        vx, vy = ring[i]
        if abs(den) > 1e-6:
            rx, ry = o1[0] - o0[0], o1[1] - o0[1]
            s = (rx * -t1[1] - ry * -t1[0]) / den
            px, py = o0[0] + t0[0] * s, o0[1] + t0[1] * s
            mx, my = px - vx, py - vy
            ml = math.hypot(mx, my)
            if ml > FENCE_ML:                              # clamp sharp corners
                px, py = vx + mx * FENCE_ML / ml, vy + my * FENCE_ML / ml
            corners.append((px, py))
        else:
            corners.append(((o0[0] + o1[0]) / 2, (o0[1] + o1[1]) / 2))
    return corners


def _gate_seg(corners, ring, i, d):
    """Fence segment in front of ring edge i, with the gate opening centred under the
    edge midpoint: returns (seg index, s0, s1)."""
    p, q = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    mx, my = p[0] + ux * L / 2 + uy * d, p[1] + uy * L / 2 - ux * d
    best, bd, bt = 0, 1e9, 0.0
    for k in range(len(corners)):
        a, b = corners[k], corners[(k + 1) % len(corners)]
        sx, sy = b[0] - a[0], b[1] - a[1]
        SL = math.hypot(sx, sy) or 1.0
        t = ((mx - a[0]) * sx + (my - a[1]) * sy) / SL
        t = min(max(t, 0.0), SL)
        dd = math.hypot(a[0] + sx / SL * t - mx, a[1] + sy / SL * t - my)
        if dd < bd:
            bd, best, bt = dd, k, t
    a, b = corners[best], corners[(best + 1) % len(corners)]
    sx, sy = b[0] - a[0], b[1] - a[1]
    SL = math.hypot(sx, sy) or 1.0
    bt = min(max(bt, GATE_W / 2 + .3), SL - GATE_W / 2 - .3)
    return best, bt - GATE_W / 2, bt + GATE_W / 2


def _fence(m, corners, gate, lod):
    """Bar fence hanging off the local ground: the site slopes ~1 m across the plot."""
    gi, g0, g1 = gate
    n = len(corners)
    gz = [ground(x, y) - .08 for (x, y) in corners]
    for i in range(n):
        a, b = corners[i], corners[(i + 1) % n]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        if L < .3:
            continue
        tx, ty = dx / L, dy / L
        za, zb = gz[i], gz[(i + 1) % n]
        zAt = lambda s: za + (zb - za) * (s / L)
        segs = [(0.0, L)] if i != gi else [(0.0, g0), (g1, L)]
        for (s0, s1) in segs:
            ln = s1 - s0
            if ln < .5:
                continue
            # rails as thin channels (two faces + top) so they read from every angle
            for zv in (.30, FENCE_H - .12):
                p0 = (a[0] + tx * s0, a[1] + ty * s0)
                p1 = (a[0] + tx * s1, a[1] + ty * s1)
                z0, z1 = zAt(s0) + zv, zAt(s1) + zv
                for sgn in (1, -1):
                    ox, oy = -ty * .025 * sgn, tx * .025 * sgn
                    m.quad("metal_dark", (p0[0] + ox, p0[1] + oy, z0), (p1[0] + ox, p1[1] + oy, z1),
                           (p1[0] + ox, p1[1] + oy, z1 + .05), (p0[0] + ox, p0[1] + oy, z0 + .05), FENCE)
                m.quad("metal_dark", (p0[0] - ty * .025, p0[1] + tx * .025, z0 + .05),
                       (p1[0] - ty * .025, p1[1] + tx * .025, z1 + .05),
                       (p1[0] + ty * .025, p1[1] - tx * .025, z1 + .05),
                       (p0[0] + ty * .025, p0[1] - tx * .025, z0 + .05), FENCE)
            if lod == 0:
                k = max(2, int(ln / .24))
                for j in range(1, k):
                    s = s0 + ln * j / k
                    zb2 = zAt(s)
                    bx, by = a[0] + tx * s, a[1] + ty * s
                    # cross of two quads: visible from along the fence and across it
                    m.quad("metal_dark", (bx - ty * .016, by + tx * .016, zb2 + .12),
                           (bx + ty * .016, by - tx * .016, zb2 + .12),
                           (bx + ty * .016, by - tx * .016, zb2 + FENCE_H - .05),
                           (bx - ty * .016, by + tx * .016, zb2 + FENCE_H - .05), FENCE)
                    m.quad("metal_dark", (bx - tx * .016, by - ty * .016, zb2 + .12),
                           (bx + tx * .016, by + ty * .016, zb2 + .12),
                           (bx + tx * .016, by + ty * .016, zb2 + FENCE_H - .05),
                           (bx - tx * .016, by - ty * .016, zb2 + FENCE_H - .05), FENCE)
            k = max(1, int(ln / 2.4))
            for j in range(k + 1):
                s = min(max(s0 + ln * j / k, s0), s1)
                wp = _WALL_AT(a, tx, ty, zAt(s))
                m.block("metal_dark", wp, s - .035, .08, .07, FENCE_H + .02, -.035, .035, POST)
    # framed gate leaves across the opening: the rails run straight through it and each
    # leaf gets a stile at the meeting edge; the stone posts are the jambs
    ga, gb = corners[gi], corners[(gi + 1) % n]
    gdx, gdy = gb[0] - ga[0], gb[1] - ga[1]
    gL = math.hypot(gdx, gdy)
    gtx, gty = gdx / gL, gdy / gL
    gza, gzb = gz[gi], gz[(gi + 1) % n]
    gzAt = lambda s: gza + (gzb - gza) * (s / gL)
    mid = (g0 + g1) / 2
    for zv in (.30, FENCE_H - .12):                       # rails through the opening
        p0 = (ga[0] + gtx * g0, ga[1] + gty * g0)
        p1 = (ga[0] + gtx * g1, ga[1] + gty * g1)
        z0, z1 = gzAt(g0) + zv, gzAt(g1) + zv
        for sgn in (1, -1):
            ox, oy = -gty * .025 * sgn, gtx * .025 * sgn
            m.quad("metal_dark", (p0[0] + ox, p0[1] + oy, z0), (p1[0] + ox, p1[1] + oy, z1),
                   (p1[0] + ox, p1[1] + oy, z1 + .05), (p0[0] + ox, p0[1] + oy, z0 + .05), FENCE)
        m.quad("metal_dark", (p0[0] - gty * .025, p0[1] + gtx * .025, z0 + .05),
               (p1[0] - gty * .025, p1[1] + gtx * .025, z1 + .05),
               (p1[0] + gty * .025, p1[1] - gtx * .025, z1 + .05),
               (p0[0] + gty * .025, p0[1] - gtx * .025, z0 + .05), FENCE)
    sx, sy = ga[0] + gtx * mid, ga[1] + gty * mid          # meeting stile
    zs = gzAt(mid)
    for ox, oy in ((-gty, gtx), (gtx, gty)):
        m.quad("metal_dark", (sx - ox * .04, sy - oy * .04, zs + .12),
               (sx + ox * .04, sy + oy * .04, zs + .12),
               (sx + ox * .04, sy + oy * .04, zs + FENCE_H - .05),
               (sx - ox * .04, sy - oy * .04, zs + FENCE_H - .05), POST)
    if lod == 0:
        for (u0, u1) in ((g0, mid), (mid, g1)):            # leaf bars
            k = max(2, int((u1 - u0) / .24))
            for j in range(1, k):
                s = u0 + (u1 - u0) * j / k
                zb2 = gzAt(s)
                bx, by = ga[0] + gtx * s, ga[1] + gty * s
                m.quad("metal_dark", (bx - gty * .016, by + gtx * .016, zb2 + .12),
                       (bx + gty * .016, by - gtx * .016, zb2 + .12),
                       (bx + gty * .016, by - gtx * .016, zb2 + FENCE_H - .05),
                       (bx - gty * .016, by + gtx * .016, zb2 + FENCE_H - .05), FENCE)
                m.quad("metal_dark", (bx - gtx * .016, by - gty * .016, zb2 + .12),
                       (bx + gtx * .016, by + gty * .016, zb2 + .12),
                       (bx + gtx * .016, by + gty * .016, zb2 + FENCE_H - .05),
                       (bx - gtx * .016, by - gty * .016, zb2 + FENCE_H - .05), FENCE)


class _WALL_AT:
    """dummy wall for m.block along an arbitrary direction, at a given ground z"""

    def __init__(s, a, tx, ty, z0=0.0):
        s.p = (a[0], a[1], 0)
        s.q = (a[0] + tx, a[1] + ty, 0)
        s.z0 = z0
        s.d = (tx, ty, 0)
        s.L = 1.0

    def at(s, u, v, n=0.0):
        return (s.p[0] + s.d[0] * u - s.d[1] * n, s.p[1] + s.d[1] * u + s.d[0] * n, s.z0 + v)


# ---------------------------------------------------------------- building
def build(b, m, lod, r, P):
    ring = [tuple(p[:2]) for p in b.ring]
    z0, zg, z1 = b.z0, b.zg, b.z1
    wc = P.get("wall_color") or UPPER
    w2 = P.get("wall_color2") or STONE
    fc = P.get("roof_color") or FASC
    if lod == 2:
        m.prism("flat", ring, z0, z1, color=wc, top_mat="flat", top_color=DECKC)
        return

    # gate edge: the long street-facing edge toward the corner of the two roads
    gate_i = 8
    corners = _offset_corners(ring, FENCE_D)
    flag_u = None                                              # set on the portal edge

    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        wg = Wall(p, q, z0, zg + BAND)
        wu = Wall(p, q, zg + BAND, z1)
        if L < 1.2:
            m.wall("flat", wg, color=w2)
            m.wall("flat", wu, color=wc)
            continue
        n = max(1, round(L / 3.2)) if L >= 2.4 else 1
        pitch = L / n
        portal = (i == gate_i)
        pu = L / 2
        ops_g, ops_u = [], []
        wgL = zg - z0
        for k in range(n):
            cu = (k + .5) * pitch
            if portal and abs(cu - pu) < pitch * 1.05:
                continue
            ww = min(1.5, pitch - 1.7)
            if ww < .6:
                continue
            ops_g.append(Opening(cu - ww / 2, wgL + GWL, ww, GGH, .18))
            ww2 = min(1.4, pitch - 1.8)
            if ww2 > .6:
                ops_u.append(Opening(cu - ww2 / 2, .8, ww2, UGH, .18))
        if portal:
            ops_g.append(Opening(pu - PORT_W / 2, wgL, PORT_W, PORT_H, .18))
            # find a window-free bay for the flag: the banner runs flag_u .. flag_u + 1.55
            busy = [(pu - 1.95, pu + 1.95)]
            busy += [(op.u - .35, op.u + op.w + .35) for op in ops_g]
            for c in (pu + 2.3, pu - 3.85, pu + 3.3, pu - 4.95):
                lo, hi = c, c + 1.55
                if lo < .3 or hi > L - .3:
                    continue
                if all(hi < e0 or lo > e1 for e0, e1 in busy):
                    flag_u = c
                    break
        m.wall("stone" if lod == 0 else "flat", wg, ops_g if lod == 0 else ops_g, w2)
        m.wall("plaster" if lod == 0 else "flat", wu, ops_u, wc)

        if lod == 0:
            for k, op in enumerate(ops_g):
                if op.h == PORT_H:
                    continue
                window(m, wg, op.u, op.v, op.w, op.h, 0, "white", rng(b["id"], "win", i, k), sill=True, depth=.14)
                guards(m, wg, op.u, op.v, op.w, op.h)
            for k, op in enumerate(ops_u):
                window(m, wu, op.u, op.v, op.w, op.h, 0, "white", rng(b["id"], "winu", i, k), sill=True, depth=.14)
                guards(m, wu, op.u, op.v, op.w, op.h)
                if rng(b["id"], "ac", i, k).random() < .30:
                    ac_unit(m, wu, op.u + op.w / 2 - .35, op.v - .80, rng(b["id"], "acx", i, k))
            for j in range(1, n):                                          # panel joint lines
                x = j * pitch
                if all(abs(x - (op.u + op.w / 2)) > op.w / 2 + .25 for op in ops_u):
                    m.quad("plaster", wu.at(x - .03, .02, .015), wu.at(x + .03, .02, .015),
                           wu.at(x + .03, BAND - .02, .015), wu.at(x - .03, BAND - .02, .015), JOINT)
            for v in (.34, 3.02):                                          # horizontal joints
                m.quad("plaster", wu.at(.02, v - .03, .015), wu.at(L - .02, v - .03, .015),
                       wu.at(L - .02, v + .03, .015), wu.at(.02, v + .03, .015), JOINT)
            for j in range(n):                                             # tone patches per panel
                if rng(b["id"], "tint", i, j).random() < .38:
                    tc = rng(b["id"], "tintc", i, j).choice(UPPER_T)
                    spans = [(j * pitch + .06, (j + 1) * pitch - .06)]
                    cuts = sorted((op.u - .06, op.u + op.w + .06) for op in ops_u
                                  if j * pitch <= op.u + op.w / 2 < (j + 1) * pitch)
                    for (c0, c1) in cuts:                                  # keep clear of the windows
                        nxt = []
                        for (s0, s1) in spans:
                            if c1 <= s0 or c0 >= s1:
                                nxt.append((s0, s1))
                            else:
                                if c0 - s0 >= .3:
                                    nxt.append((s0, c0))
                                if s1 - c1 >= .3:
                                    nxt.append((c1, s1))
                        spans = nxt
                    for (s0, s1) in spans:
                        m.quad("plaster", wu.at(s0, .04, .012), wu.at(s1, .04, .012),
                               wu.at(s1, BAND - .04, .012), wu.at(s0, BAND - .04, .012), tc)
        else:
            for op in ops_g:
                if op.h != PORT_H:
                    m.panel("glass", wg, op.u, op.v, op.w, op.h, .02, GLASS)
            for op in ops_u:
                m.panel("glass", wu, op.u, op.v, op.w, op.h, .02, GLASS)

        # plinth, string course, fascia
        m.block("stone", wg, 0, wgL, L, .45, 0, .04, STONE2)
        m.block("concrete", wg, 0, BAND - .22, L, .22, 0, .07, BELT)
        m.block("concrete", wu, 0, BAND - FASC_H, L, FASC_H, 0, .09, fc)
        if L > 10:
            for u in (.35, L - .35):
                downpipe(m, wg, u, wgL - .2, BAND - .3, lod=lod)
        if portal:
            _portal(m, wg, pu, wgL, lod)

    flat_roof(m, b, z1, lod, r, parapet=0, color=DECKC, details=True)

    # ---- fence, gate posts, sign, flag
    if lod < 2:
        gate = _gate_seg(corners, ring, gate_i, FENCE_D)
        gi, g0, g1 = gate
        _fence(m, corners, gate, lod)
        a, bpt = corners[gi], corners[(gi + 1) % len(corners)]
        dx, dy = bpt[0] - a[0], bpt[1] - a[1]
        L = math.hypot(dx, dy)
        tx, ty = dx / L, dy / L
        nx, ny = ty, -tx
        for s in (g0, g1):
            px, py = a[0] + tx * s, a[1] + ty * s
            gp = ground(px, py)
            wpost = Wall((px - tx * .25, py - ty * .25), (px + tx * .25, py + ty * .25), gp - 1.0, gp + 2.3)
            m.block("stone", wpost, 0, 1.0, .5, 3.3, -.25, .25, STONE2)
            m.block("concrete", wpost, -.06, 3.3, .62, .12, -.31, .31, STEP)
        # free-standing sign board just inside the fence, left of the gate, facing the street
        s = g0 - 2.6
        px, py = a[0] + tx * s, a[1] + ty * s
        gs = ground(px, py)
        wsg = Wall((px - tx * 2.3, py - ty * 2.3), (px + tx * 2.3, py + ty * 2.3), gs - .5, gs + 2.6)
        for su in (-1.95, 1.95):
            m.block("metal_dark", wsg, su - .04, .5, .08, 1.6, -.04, .04, POST)
        m.block("plaster", wsg, -2.1, 1.15, 4.2, 1.05, -.05, .05, PLATE)
        if lod == 0:
            wb = sign_width(BG_LINES[0], H_BG)
            we = sign_width(EN_LINES[0], H_EN)
            sign_text(m, wsg, -wb / 2, 1.72, H_BG, BG_LINES[0], WHITE, .07)
            sign_text(m, wsg, -we / 2, 1.30, H_EN, EN_LINES[0], WHITE, .07)
        # flag hung limp against the facade beside the entrance, like the neighbouring embassies
        if flag_u is not None:
            p8, q8 = ring[gate_i], ring[(gate_i + 1) % len(ring)]
            dx8, dy8 = q8[0] - p8[0], q8[1] - p8[1]
            L8 = math.hypot(dx8, dy8)
            t8x, t8y = dx8 / L8, dy8 / L8
            n8x, n8y = t8y, -t8x
            fx = p8[0] + t8x * flag_u + n8x * .32
            fy = p8[1] + t8y * flag_u + n8y * .32
            _flag(m, fx, fy, zg + 3.45, t8x, t8y, n8x, n8y, lod)
        # evergreen shrubs inside the fence, along the street facades
        for ei, ts in ((6, (.25, .75)), (8, (.16, .84)), (10, (.3, .7)), (13, (.25, .75)), (11, (.3, .7))):
            p, q = ring[ei], ring[(ei + 1) % len(ring)]
            dx2, dy2 = q[0] - p[0], q[1] - p[1]
            L2 = math.hypot(dx2, dy2)
            ux, uy = dx2 / L2, dy2 / L2
            for tt in ts:
                # inward from the wall by 2.3 m: inward normal = (-uy, ux)
                bx = p[0] + ux * L2 * tt - uy * 2.3
                by = p[1] + uy * L2 * tt + ux * 2.3
                rr = rng(b["id"], "bush", ei, tt).uniform(.55, .8)
                hh = rng(b["id"], "bushh", ei, tt).uniform(1.2, 2.0)
                col = rng(b["id"], "bushc", ei, tt).choice(("#3d4a33", "#46523a", "#37452e"))
                _bush(m, bx, by, rr, hh, col)
        # paved entrance walk from the gate to the portal steps
        gcx, gcy = a[0] + tx * (g0 + g1) / 2, a[1] + ty * (g0 + g1) / 2
        idx, idy = -nx, ny                                     # inward, from fence to portal
        plen = FENCE_D - 2.05
        ns = max(2, int(plen / .85))
        for k in range(ns):
            u0 = .5 + plen * k / ns + .035
            u1 = .5 + plen * (k + 1) / ns - .035
            um = (u0 + u1) / 2
            px, py = gcx + idx * um, gcy + idy * um
            wp = _WALL_AT((px, py), idx, idy, ground(px, py) - .16)
            m.block("concrete", wp, 0, 0.0, u1 - u0, .19, -.85, .85, "#a5a19a")
        if lod == 0:
            # planting beds flanking the walk, each with two low bushes
            for side in (-1, 1):
                for uc in (1.1, 2.3):
                    bx = gcx + idx * uc + tx * side * 1.85
                    by = gcy + idy * uc + ty * side * 1.85
                    gb = ground(bx, by)
                    m.quad("flat",
                           (bx - idx * .8 + tx * .7, by - idy * .8 + ty * .7, gb + .02),
                           (bx + idx * .8 + tx * .7, by + idy * .8 + ty * .7, gb + .02),
                           (bx + idx * .8 - tx * .7, by + idy * .8 - ty * .7, gb + .02),
                           (bx - idx * .8 - tx * .7, by - idy * .8 - ty * .7, gb + .02), "#6d5c49")
                    for j in range(2):
                        rx = rng(b["id"], "bedx", side, uc, j).uniform(-.3, .3)
                        ry = rng(b["id"], "bedy", side, uc, j).uniform(-.45, .45)
                        px2 = bx + tx * rx + idx * ry
                        py2 = by + ty * rx + idy * ry
                        rr = rng(b["id"], "bedr", side, uc, j).uniform(.3, .6)
                        hh = rng(b["id"], "bedh", side, uc, j).uniform(.45, .95)
                        col = rng(b["id"], "bedc", side, uc, j).choice(("#3d4a33", "#46523a", "#37452e", "#4a5540"))
                        _bush(m, px2, py2, rr, hh, col)
        # tall conical evergreens just inside the fence, like the reference photos
        for seg, tt in ((6, .5), (7, .5), (8, .26), (8, .74), (8, .96), (9, .5), (10, .5), (11, .35), (13, .5)):
            ca, cb = corners[seg], corners[(seg + 1) % len(corners)]
            sdx, sdy = cb[0] - ca[0], cb[1] - ca[1]
            sL = math.hypot(sdx, sdy)
            if sL < 1.5:
                continue
            stx, sty = sdx / sL, sdy / sL
            snx, sny = sty, -stx
            px, py = ca[0] + stx * sL * tt - snx * 1.15, ca[1] + sty * sL * tt - sny * 1.15
            hh = rng(b["id"], "cfh", seg, tt).uniform(3.0, 4.0)
            rr = rng(b["id"], "cfr", seg, tt).uniform(.45, .62)
            col = rng(b["id"], "cfc", seg, tt).choice(("#33402c", "#3b4a31", "#2f3d28"))
            _conifer(m, px, py, hh, rr, col)