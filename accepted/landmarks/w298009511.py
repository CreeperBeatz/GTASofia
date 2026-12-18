"""St. Petka the Old (Света Петка Стара, Цар Калоян 7, founded 1241): the small dark-stone
medieval church squeezed between taller neighbours. One storey of weathered grey ashlar with a
low hipped roof, a blind arcade along the long street wall and an iron cross on the corner;
the baroque portal on the Цар Калоян side is a white plaster panel with a curved crown, a bronze
icon of the saint, gold arc lettering ("СТАРИНЕН ХРАМ / СВЕТА ПЕТКА"), two white marble columns
with eagle capitals, a dark hood and recessed carved wood doors; above it on the roof stands the
two-tier white wooden bell tower with red bargeboards, three bronze bells and a cross.

Params: wall_color, roof_color, accent."""
import math
from types import SimpleNamespace
import numpy as np
from shapely.geometry import Point, Polygon as _SPoly
from ks import Wall, Opening, rng
from arch.utility import _ccw, walls, _tint
from parts.roofs import pitched_roof

STONE = "#736e64"          # weathered grey-brown ashlar (texture adds the darkness)
STONE_D = "#57544e"        # shaded joints / recesses
TRIM = "#e9e5da"           # white lime plaster of the portal
MARBLE = "#d6d2c6"         # portal columns
WOOD = "#5d4026"           # carved door wood
WOOD_D = "#46301c"
BRONZE = "#8a6f45"         # icon plaque
BELL = "#5f7263"           # verdigris bronze bells
GOLD = "#b3913f"           # arc lettering
IRON = "#33352f"
HOOD = "#403e3a"           # dark stone canopy over the door
RED = "#7e3b2e"            # bargeboards
TOWER_W = "#e8e4d8"        # white tower frames


def draw_text_low(m, w, mat, color, s, cap, n, cu, cv, k, side):
    """Upright gold letters along a gentle parabola v = cv - k*(x-cu)^2, like the real portal.
    side=-1 for the left of the icon, +1 for the right."""
    ws = [GW * cap if c != " " else 0.45 * cap for c in s]
    tot = sum(ws) + 0.18 * cap * (len(s) - 1)
    x0 = cu + side * .42
    cur = 0.0
    out = np.array([w.n[0], w.n[1], 0.0])
    for c, wd in zip(s, ws):
        cx = x0 + side * (cur + wd / 2)
        if c != " ":
            v = cv - k * (cx - cu) ** 2
            for poly in GLYPHS[c]:
                pts = [w.at(cx + (x - GW / 2) * cap, v + y * cap, n) for x, y in poly]
                _qo(m, mat, pts[0], pts[1], pts[2], pts[3] if len(pts) > 3 else pts[2], color, out)
        cur += wd + 0.18 * cap
    return tot


# ---------------------------------------------------------------- glyph strokes (unit box, h=1)
def _rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _arcq(cx, cy, r0, r1, a0, a1, seg):
    out = []
    for k in range(seg):
        t0, t1 = a0 + (a1 - a0) * k / seg, a0 + (a1 - a0) * (k + 1) / seg
        out.append([(cx + r0 * math.cos(t0), cy + r0 * math.sin(t0)),
                    (cx + r0 * math.cos(t1), cy + r0 * math.sin(t1)),
                    (cx + r1 * math.cos(t1), cy + r1 * math.sin(t1)),
                    (cx + r1 * math.cos(t0), cy + r1 * math.sin(t0))])
    return out


GLYPHS = {
    "А": [_rect(0.02, 0, 0.18, 1), _rect(0.54, 0, 0.70, 1), _rect(0.18, 0.30, 0.54, 0.44)],
    "Е": [_rect(0, 0, 0.15, 1), _rect(0.15, 0.85, 0.66, 1), _rect(0.15, 0.42, 0.56, 0.57), _rect(0.15, 0, 0.66, 0.15)],
    "В": [_rect(0, 0, 0.15, 1), _rect(0.15, 0.85, 0.60, 1), _rect(0.15, 0.45, 0.60, 0.60),
          _rect(0.15, 0, 0.60, 0.15), _rect(0.60, 0.60, 0.74, 0.85), _rect(0.60, 0, 0.74, 0.25)],
    "И": [_rect(0, 0, 0.15, 1), _rect(0.57, 0, 0.72, 1), [(0.15, 0), (0.31, 0), (0.57, 1), (0.41, 1)]],
    "К": [_rect(0, 0, 0.15, 1), [(0.15, 0.50), (0.30, 0.50), (0.72, 1), (0.57, 1)], [(0.15, 0.50), (0.30, 0.50), (0.57, 0), (0.42, 0)]],
    "М": [_rect(0, 0, 0.15, 1), _rect(0.57, 0, 0.72, 1), [(0.15, 1), (0.30, 1), (0.43, 0.2), (0.31, 0.2)], [(0.42, 1), (0.57, 1), (0.41, 0.2), (0.29, 0.2)]],
    "Н": [_rect(0, 0, 0.15, 1), _rect(0.57, 0, 0.72, 1), _rect(0.15, 0.42, 0.57, 0.57)],
    "П": [_rect(0, 0.85, 0.72, 1), _rect(0, 0, 0.15, 1), _rect(0.57, 0, 0.72, 1)],
    "Р": [_rect(0, 0, 0.15, 1), _rect(0.15, 0.85, 0.55, 1), _rect(0.55, 0.50, 0.70, 1), _rect(0.15, 0.50, 0.55, 0.65)],
    "С": _arcq(0.40, 0.50, 0.24, 0.40, math.radians(35), math.radians(325), 8),
    "Т": [_rect(0, 0.85, 0.72, 1), _rect(0.285, 0, 0.435, 1)],
    "Х": [[(0, 1), (0.16, 1), (0.72, 0), (0.56, 0)], [(0.56, 1), (0.72, 1), (0.16, 0), (0, 0)]],
}
GW = 0.72


def _qo(m, mat, a, b, c, d, color, out):
    """Quad, winding flipped so the normal points along `out`."""
    a, b, c, d = map(np.asarray, (a, b, c, d))
    n = np.cross(b - a, d - a)
    m.quad(mat, *(((a, d, c, b)) if float(np.dot(n, out)) < 0 else (a, b, c, d)), color)


def draw_text(m, w, mat, color, s, cap, n, arc):
    """Letters as flat quads on a circle: arc=(cu, cv, R, a_start, a_end).
    Letters stay UPRIGHT (like the real portal lettering); positions follow the arc."""
    cu, cv, R, a0, a1 = arc
    ws = [GW * cap if c != " " else 0.45 * cap for c in s]
    tot = sum(ws) + 0.18 * cap * (len(s) - 1)
    ang = tot / R
    th = (a0 + a1) / 2
    run = []
    cur = 0.0
    for c, wd in zip(s, ws):
        run.append((c, cur + wd / 2))
        cur += wd + 0.18 * cap
    for c, cc in run:
        if c == " ":
            continue
        t = th + (cc - tot / 2) / R * -1.0
        bx, by = cu + math.cos(t) * R, cv + math.sin(t) * R
        for poly in GLYPHS[c]:
            pts = []
            for x, y in poly:
                pts.append(w.at(bx + (x - GW / 2) * cap, by + y * cap, n))
            out = np.array([w.n[0], w.n[1], 0.0])
            _qo(m, mat, pts[0], pts[1], pts[2], pts[3] if len(pts) > 3 else pts[2], color, out)


def _arc_band(m, mat, w, uc, vc, r0, r1, a0, a1, n0, n1, color, seg=8):
    """Annular band (archivolt / hood) standing n0..n1 out of the wall."""
    out = np.array([w.n[0], w.n[1], 0.0])
    for k in range(seg):
        t0, t1 = a0 + (a1 - a0) * k / seg, a0 + (a1 - a0) * (k + 1) / seg
        for (ra, rb) in ((r0, r1),):
            _qo(m, mat, w.at(uc + ra * math.cos(t0), vc + ra * math.sin(t0), n1),
                w.at(uc + rb * math.cos(t0), vc + rb * math.sin(t0), n1),
                w.at(uc + rb * math.cos(t1), vc + rb * math.sin(t1), n1),
                w.at(uc + ra * math.cos(t1), vc + ra * math.sin(t1), n1), color, out)
        if n1 > n0:
            _qo(m, mat, w.at(uc + r0 * math.cos(t0), vc + r0 * math.sin(t0), n0),
                w.at(uc + r1 * math.cos(t0), vc + r1 * math.sin(t0), n0),
                w.at(uc + r1 * math.cos(t1), vc + r1 * math.sin(t1), n0),
                w.at(uc + r0 * math.cos(t1), vc + r0 * math.sin(t1), n0),
                _tint(color, .88), out * -1)


# ---------------------------------------------------------------- pieces
def _arch_win(m, w, uc, v0, wd, hgt, r):
    """Round-arch window: cut opening is already in the wall; add recessed glass, a subtle
    stone surround, archivolt, keystone and iron bars."""
    hw = wd / 2
    sp = v0 + hgt - hw                                   # spring line of the arch
    m.panel("glass", w, uc - hw + .04, v0 + .04, wd - .08, hgt - .08, -.09, _tint("#2c3a44", r.uniform(.5, .7)))
    # frame: quiet stone, not white
    fr = _tint(STONE, 1.28)
    m.block("stone", w, uc - hw - .09, v0 - .02, .09, hgt + .12, .0, .06, fr)
    m.block("stone", w, uc + hw, v0 - .02, .09, hgt + .12, .0, .06, fr)
    m.block("concrete", w, uc - hw - .16, v0 - .12, wd + .32, .12, .0, .10, _tint(STONE, 1.15))   # sill
    _arc_band(m, "stone", w, uc, sp, hw, hw + .18, 0, math.pi, .0, .06, _tint(STONE, 1.3), 7)
    m.block("stone", w, uc - .11, sp + hw - .04, .22, .24, .0, .08, _tint(STONE, 1.34))           # keystone
    # iron bars
    for k in range(1, 4):
        m.panel("metal_dark", w, uc - hw + k * wd / 4 - .022, v0 + .08, .045, hgt - .12, -.05, IRON)
    for k in range(1, 3):
        m.panel("metal_dark", w, uc - hw + .06, v0 + k * hgt / 3 - .02, wd - .12, .04, -.05, IRON)


def _blind_arch(m, w, uc, v0, wd, hgt, r):
    """Blind niche with a round head: flat dark panels right on the wall face (the wall is not
    cut - the church has no interior), edged with a quiet stone surround."""
    hw = wd / 2
    sp = v0 + hgt - hw
    dk = _tint(STONE_D, .58)
    m.panel("stone", w, uc - hw + .02, v0 + .02, wd - .04, sp - v0 - .02, .035, dk)
    _arc_band(m, "stone", w, uc, sp, .02, hw - .02, 0, math.pi, .025, .045, dk, 7)
    fr = _tint(STONE, 1.28)
    _arc_band(m, "stone", w, uc, sp, hw, hw + .18, 0, math.pi, .0, .07, fr, 7)
    m.block("stone", w, uc - hw - .08, v0 - .02, .08, sp - v0 + .04, .0, .07, fr)
    m.block("stone", w, uc + hw, v0 - .02, .08, sp - v0 + .04, .0, .07, fr)


def _gable_box(m, mat, cx, cy, z_eave, z_ridge, hx, hy, ang, color):
    """Gable cap on a square plan: ridge along local +x. hx/hy half extents, ang degrees."""
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    def W(x, y, z):
        return (cx + x * ca - y * sa, cy + x * sa + y * ca, z)
    m.quad(mat, W(-hx, -hy, z_eave), W(hx, -hy, z_eave), W(hx, 0, z_ridge), W(-hx, 0, z_ridge), color)
    m.quad(mat, W(hx, hy, z_eave), W(-hx, hy, z_eave), W(-hx, 0, z_ridge), W(hx, 0, z_ridge), _tint(color, .95))
    for s in (-1, 1):
        m.tri(mat, [W(s * hx, -hy, z_eave), W(s * hx, hy, z_eave), W(s * hx, 0, z_ridge)], None, _tint(color, .9))
        m.quad(mat, W(s * hx, -hy, z_eave - .05), W(s * hx, 0, z_ridge + .04),
               W(s * hx, 0, z_ridge + .18), W(s * hx, -hy, z_eave + .03), RED)
        m.quad(mat, W(s * hx, hy, z_eave - .05), W(s * hx, 0, z_ridge + .04),
               W(s * hx, 0, z_ridge + .18), W(s * hx, hy, z_eave + .03), RED)


def _bell(m, centre, rr, hh, color):
    """Bronze bell as a turned solid; `centre` is the rim (bottom) point, body rises hh above."""
    prof = [(rr * .92, .02 * hh), (rr, .06 * hh), (rr * .86, hh * .12), (rr * .52, hh * .40),
            (rr * .30, hh * .72), (rr * .16, hh * .95), (rr * .09, hh)]
    m.revolve("metal_dark", prof, centre, sides=10, color=color, smooth=True)
    m.tube("metal_dark", [(centre[0], centre[1], centre[2] + hh * .9),
                          (centre[0], centre[1], centre[2] + hh + .16)], .028, 5, color=IRON)


# ---------------------------------------------------------------- roof on a crooked plan
PITCH = 22
_T = math.tan(math.radians(PITCH))


def _convex_split(R):
    """Split a CCW ring at its two reflex vertices into two convex loops closed by the chord.
    Returns None when the ring is (nearly) convex."""
    n = len(R)

    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    ref = [i for i in range(n) if cr(R[(i - 1) % n], R[i], R[(i + 1) % n]) < -1e-9]
    if len(ref) != 2:
        return None
    i, j = sorted(ref)
    l1 = [R[k % n] for k in range(i, j + 1)]
    l2 = [R[k % n] for k in range(j, i + 1 + n)]
    return l1, l2


def _roof(m, b, z_eave, lod, r, rc):
    """Hipped roof. On this crooked (non-convex) plan the plain lower envelope of eave planes
    sinks through the notches, so the plan is split into its two convex blocks and each gets
    its own hip roof; where they meet along the chord a clean valley forms."""
    R = _ccw(b.ring)
    parts = _convex_split(R)
    if parts is None:
        return pitched_roof(m, b, z_eave, lod, r, "hipped", PITCH, .38, rc, 0, 0), None
    ridge = 0.0
    for loop in parts:
        xs = [p[0] for p in loop]
        ys = [p[1] for p in loop]
        fb = SimpleNamespace(ring=loop, holes=[], area=8.0, id=b.id,
                             box=(max(xs) - min(xs), max(ys) - min(ys)))
        ridge = max(ridge, pitched_roof(m, fb, z_eave, lod, r, "hipped", PITCH, .38, rc, 0, 0))
    return ridge, parts


def _roof_z(parts, R, x, y, z_eave):
    """Roof-surface height at (x, y): eave plane + pitch * distance to the nearest eave line."""
    d = None
    for loop in (parts or [R]):
        g = _SPoly(loop)
        if g.contains(Point(x, y)):
            dd = g.exterior.distance(Point(x, y))
            d = dd if d is None else min(d, dd)
    return None if d is None else z_eave + _T * d


# ---------------------------------------------------------------- main
def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    zg, z0 = b.zg, b.z0
    z1 = zg + (P.get("height") or b.height)
    zw = z1 + 1.2                      # real wall runs higher than the data height (photo 2)
    gv = zg - z0
    ws = walls(ring, [], z0, zw)
    E = {e["i"]: e for e in b.get("edges") or []}
    wc = P.get("wall_color") or STONE
    rc = P.get("roof_color") or "#4c504d"

    if lod == 2:
        m.prism("flat", ring, z0, zw, [], color=wc, top_mat="flat", top_color=rc)
        z_eave = zw - .05
        _roof(m, b, z_eave, 2, r, rc)
        w0 = ws[0][1]
        m.panel("flat", w0, .4, 0, w0.L - .8, gv + 4.9, .06, TRIM)
        cx, cy = w0.at(w0.L / 2, 0, -3.6)[:2]
        m.box("flat", (cx, cy, zw + 3.4), (2.4, 2.4, 6.6), math.degrees(math.atan2(w0.d[1], w0.d[0])), TOWER_W)
        return

    # ------------------------------------------------------------ walls
    op = []
    w0 = ws[0][1]
    vt = zw - z0                                       # wall top, v from z0
    op0 = [Opening(w0.L / 2 - .975, 0, 1.95, gv + 2.55, .16)]
    for i, (e, w) in enumerate(ws):
        e = E.get(i) or {}
        if i == 0:
            op.extend(op0)
            m.wall("stone", w, op0, wc)
            m.block("stone", w, 0, vt - .42, w.L, .42, 0, .18, _tint(wc, 1.14))   # cornice
            continue
        oo = []
        oo_t = []                                      # rectangles to avoid with detail
        if e.get("party", 0) < .5:
            if i in (2, 7):
                n = 2
            elif i == 3:
                n = 1
            else:
                n = 0
            for k in range(n):
                uc = (k + .5) * w.L / n
                oo.append(Opening(uc - .5, gv + 1.5, 1.0, 2.5, .16))
                oo_t.append((uc - .5, gv + 1.5, 1.0, 2.5))
            if i == 5:                                 # blind niches count as avoided areas
                for k in range(5):
                    oo_t.append(((k + .5) * w.L / 5 - .62, gv + .55, 1.25, 2.0))
        m.wall("stone", w, oo, _tint(wc, r.uniform(.94, 1.07)))
        # ashlar course joints: thin dark strips, segmented around openings
        vc = .5
        while vc < vt - .80:
            segs = [(0.0, w.L)]
            for (ou, ov, ow, oh) in oo_t:
                if ov - .05 < vc < ov + oh + .05:
                    a, bq = ou - .05, ou + ow + .05
                    nx = []
                    for s0, s1 in segs:
                        if s1 <= a or s0 >= bq:
                            nx.append((s0, s1))
                        else:
                            if s0 < a:
                                nx.append((s0, a))
                            if s1 > bq:
                                nx.append((bq, s1))
                    segs = nx
            for s0, s1 in segs:
                if s1 - s0 > .3:
                    m.panel("stone", w, s0, vc, s1 - s0, .03, .012, _tint(wc, .84))
            vc += r.uniform(.7, 1.0)
        # weathered patches: sparse and subtle, never across openings
        for k in range(max(1, int(w.L / 5.2))):
            pu = r.uniform(.3, max(.4, w.L - 2.6))
            pv = r.uniform(.4, vt - 1.2)
            pw, ph = r.uniform(1.3, 2.6), r.uniform(.6, 1.2)
            if any(pu - .12 < ou + ow and pu + pw + .12 > ou and pv - .12 < ov + oh and pv + ph + .12 > ov
                   for (ou, ov, ow, oh) in oo_t):
                continue
            m.panel("stone", w, pu, pv, pw, ph, .02, _tint(wc, r.choice((.95, .98, 1.03, 1.07))))
        # stone cornice band at the top (not on party walls)
        if e.get("party", 0) < .5:
            m.block("stone", w, 0, vt - .42, w.L, .42, 0, .18, _tint(wc, 1.14))

    # windows on edges 2, 3, 7
    for i in (2, 3, 7):
        e, w = ws[i]
        n = 1 if i == 3 else 2
        for k in range(n):
            _arch_win(m, w, (k + .5) * w.L / n, gv + 1.5, 1.0, 2.5, r)

    # ------------------------------------------------------------ long street wall: blind arcade + cross
    e5, w5 = ws[5]
    for k in range(5):
        _blind_arch(m, w5, (k + .5) * w5.L / 5, gv + .55, 1.25, 2.0, r)
    xc = 1.9
    m.block("metal_dark", w5, xc - .08, gv + 4.6, .16, 2.9, .02, .16, IRON)
    m.block("metal_dark", w5, xc - .65, gv + 6.3, 1.3, .16, .02, .16, IRON)

    # ------------------------------------------------------------ roof
    z_eave = zw - .05
    ridge, parts = _roof(m, b, z_eave, lod, r, rc)

    # ------------------------------------------------------------ portal (edge 0)
    L = w0.L
    pw0, pw1 = .38, L - .38                       # white panel width
    pt = gv + 4.90                                # panel top; crown rises to about gv+6.05
    du0, du1 = L / 2 - .975, L / 2 + .975         # door opening, left open in the panel
    m.panel("plaster", w0, pw0, 0, du0 - pw0, pt, .07, TRIM)
    m.panel("plaster", w0, du1, 0, pw1 - du1, pt, .07, TRIM)
    m.panel("plaster", w0, du0, gv + 2.62, du1 - du0, pt - gv - 2.62, .07, TRIM)
    # curved crown over the panel, edged with the dark stone moulding of the photo
    nu = 10
    top = []
    for k in range(nu + 1):
        t = k / nu
        top.append((pw0 + t * (pw1 - pw0), pt + 1.15 * math.sin(math.pi * t) ** .85))
    for k in range(nu):
        u0, v0 = top[k]
        u1, v1 = top[k + 1]
        _qo(m, "plaster", w0.at(u0, pt - .05, .07), w0.at(u1, pt - .05, .07),
            w0.at(u1, v1, .07), w0.at(u0, v0, .07), TRIM, np.array([w0.n[0], w0.n[1], 0.0]))
        # continuous grey moulding: front band + top shelf following the curve (no stair steps)
        _qo(m, "concrete", w0.at(u0, v0, .19), w0.at(u1, v1, .19),
            w0.at(u1, v1 - .18, .19), w0.at(u0, v0 - .18, .19), "#948f85",
            np.array([w0.n[0], w0.n[1], 0.0]))
        _qo(m, "concrete", w0.at(u0, v0, .07), w0.at(u1, v1, .07),
            w0.at(u1, v1, .19), w0.at(u0, v0, .19), "#a29d92", np.array([0, 0, 1.0]))
    # recessed carved wood doors + transom
    m.panel("door", w0, L / 2 - .93, gv + .02, 1.86, 2.02, -.13, WOOD)
    for k in range(4):
        m.panel("wood", w0, L / 2 - .85 + (k % 2) * .86, gv + .16 + (k // 2) * .98, .74, .88, -.115, WOOD_D)
    m.panel("glass", w0, L / 2 - .93, gv + 2.12, 1.86, .40, -.13, _tint("#2c3a44", .62))
    for k in range(5):
        m.panel("metal_dark", w0, L / 2 - .85 + k * .36, gv + 2.14, .04, .36, -.10, IRON)
    # wide dark stone hood projecting over the door, as in the photo
    hv = gv + 2.60
    _arc_band(m, "concrete", w0, L / 2, hv, .98, 1.42, math.radians(4), math.radians(176),
              .0, .42, HOOD, 8)
    m.block("concrete", w0, L / 2 - 1.52, hv - 1.42 * math.sin(math.radians(4)) - .10, 3.05, .16, .0, .42, HOOD)
    # bronze icon relief high on the panel, just under the crown, with a small bracket lamp
    m.block("plastic", w0, L / 2 - .52, gv + 4.62, 1.04, 1.10, .07, .13, _tint(BRONZE, .75))
    m.panel("plastic", w0, L / 2 - .42, gv + 4.72, .84, .90, .13, _tint(BRONZE, 1.3))
    m.block("metal_dark", w0, L / 2 - .09, gv + 4.54, .18, .08, .07, .24, IRON)
    # stocky marble columns with big eagle capitals, standing right by the hood
    for s in (-1, 1):
        uc = L / 2 + s * 1.62
        n0 = .34
        m.block("concrete", w0, uc - .26, 0, .52, .12, n0 - .26, n0 + .26, _tint(MARBLE, .9))    # low plinth
        m.revolve("plaster", [(.185, .12), (.20, .20), (.165, .30), (.16, 2.62), (.20, 2.72), (.19, 2.76)],
                  w0.at(uc, 0, n0), sides=12, color=MARBLE)
        m.block("plaster", w0, uc - .30, 2.76, .60, .28, n0 - .30, n0 + .34, _tint(MARBLE, .97))  # capital
        m.block("plaster", w0, uc - .36, 3.04, .72, .10, n0 - .36, n0 + .36, MARBLE)              # abacus
        m.block("plaster", w0, uc - .11, 2.84, .22, .16, n0 + .34, n0 + .46, _tint(MARBLE, .82))  # eagle head
    # gold lettering on a gentle arc flanking the icon, upright, as in the photo
    draw_text_low(m, w0, "plastic", GOLD, "СТАРИНЕН ХРАМ", .20, .10, L / 2, gv + 4.38, .09, -1)
    draw_text_low(m, w0, "plastic", GOLD, "СВЕТА ПЕТКА", .20, .10, L / 2, gv + 4.38, .09, +1)

    # ------------------------------------------------------------ bell tower on the roof
    # Gables face the street (ridge across the plan), the tier sinks into the roof slope.
    tb = w0.at(L / 2, 0, -3.6)                                 # centre, inwards from the portal
    bx, by = tb[0], tb[1]
    ang = math.degrees(math.atan2(w0.d[1], w0.d[0]))
    at = ang + 90.0
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))

    def tw(dx, dy, z):
        return (bx + dx * ca - dy * sa, by + dx * sa + dy * ca, z)

    zr = _roof_z(parts, ring, bx, by, z_eave)
    zt = max(z_eave + .3, (zr if zr is not None else z_eave + 2.0) - .85)
    m.box("wood", tw(0, 0, zt + .07), (2.7, 2.7, .16), ang, _tint(WOOD, 1.15))
    # lower tier: four posts + top beams
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box("plaster", tw(sx * 1.05, sy * 1.05, zt + 1.30), (.18, .18, 2.30), ang, TOWER_W)
    for s in (-1, 1):
        m.box("plaster", tw(0, s * 1.05, zt + 2.52), (2.4, .16, .18), ang, TOWER_W)
        m.box("plaster", tw(s * 1.05, 0, zt + 2.52), (.16, 2.4, .18), ang, TOWER_W)
        m.box("plaster", tw(0, s * 1.05, zt + .62), (2.28, .12, .13), ang, TOWER_W)   # mid rails
        m.box("plaster", tw(s * 1.05, 0, zt + .62), (.12, 2.28, .13), ang, TOWER_W)
    # two bells hanging from the lower beams
    for s in (-1, 1):
        _bell(m, tw(s * .5, 0, zt + 1.68), .28, .56, BELL)
    _gable_box(m, "roof_bitumen", bx, by, zt + 2.60, zt + 3.40, 1.70, 1.70, at, "#67625a")
    # upper tier: beams over the ridge, four posts, one big bell
    for s in (-1, 1):
        m.box("plaster", tw(s * .55, 0, zt + 3.47), (.16, 1.9, .15), ang, TOWER_W)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box("plaster", tw(sx * .62, sy * .62, zt + 4.25), (.14, .14, 1.55), ang, TOWER_W)
    for s in (-1, 1):
        m.box("plaster", tw(0, s * .62, zt + 5.02), (1.5, .14, .16), ang, TOWER_W)
        m.box("plaster", tw(s * .62, 0, zt + 5.02), (.14, 1.5, .16), ang, TOWER_W)
    _bell(m, tw(0, 0, zt + 4.10), .32, .62, BELL)
    _gable_box(m, "roof_bitumen", bx, by, zt + 5.10, zt + 6.05, 1.45, 1.45, at, "#67625a")
    # cross finial
    m.box("metal", tw(0, 0, zt + 6.35), (.08, .08, .72), ang, IRON)
    m.box("metal", tw(0, 0, zt + 6.46), (.46, .08, .08), ang, IRON)