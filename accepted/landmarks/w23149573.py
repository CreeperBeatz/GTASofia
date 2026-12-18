"""Hilton Sofia (w23149573), бул. България 1.

The real building is a butterfly: an 86 m front line along бул. България with
two full-height wings (west and east, ~36.4 m to the eaves) that swing back to
the south-east, a recessed 37 m entrance bay between them with a two-storey
glass lobby, and a central block behind that is capped at ~30 m by the big
glass atrium skylight (seen from above).  Modelled parts, from the photos:
  - light stone-clad slabs, panel joints, punched square windows on the west
    front and on all side/rear faces, sparse windows + a full-height glazed
    strip on the east front;
  - the recessed bay: glass lobby curtain wall, flat glass entrance canopy on
    slim steel columns with diagonal tie rods, six flag poles;
  - the central slab above the bay carries the Hilton emblem + letters and a
    glazed strip, with a dark curtain band at its west end;
  - roof kits: cooling-unit yard on the west wing, solar-thermal rows and AC
    cubes on the east wing, skylight grid over the atrium, low rear block.

Params: wall_color, accent (sign/letter colour), roof_color.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
from ks import Wall, Opening, ground, rng
from parts.windows import window, facade

# ---- colours (muted, sun-faded; photos 1-3)
STONE = "#e0dcd1"          # light warm stone cladding
STONE_T = ["#e0dcd1", "#d9d5c9", "#e4e0d5", "#d5d1c4"]
JOINT = "#c9c4b6"
CAP = "#d0ccc0"
GLASS_DARK = "#2b3136"     # ground floor / lobby glass
STRIP = "#a6bac9"          # the full-height glazed strips (sky reflection)
STRIP_F = "#5d6a76"
NAVY = "#1c3557"           # Hilton letters / emblem
CANOPY = "#93a89f"         # greenish glass canopy
STEEL = "#c9ccc9"
ROOF = "#57544e"
YARD = "#b3afa4"
UNIT = "#cfccc4"
FAN = "#3a3d40"
SOLAR = "#232e33"
RED = "#7e352c"
TANK = "#d8d5cc"

VG = 2.09                  # b.zg - b.z0 for this building (filled per build)
E_W, E_E, E_C, E_A, E_R = 36.4, 36.4, 35.0, 30.0, 14.0     # zone eaves above zg
GF_TOP, FL, SILL, WW, WH = 3.95, 3.58, 0.95, 1.5, 1.75

# ---- Latin block letters for the "Hilton" sign (5 x 7 grid, condensed)
GLYPHS = {
    "H": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "i": [(2.1, 0, 3.1, 4.6), (2.1, 5.5, 3.1, 6.6)],
    "l": [(2.1, 0, 3.1, 7)],
    "t": [(1.2, 4.4, 4.2, 5.4), (2.1, 0, 3.1, 6.7)],
    "o": [(0, 0, 5, 1), (0, 6, 5, 7), (0, 1, 1, 6), (4, 1, 5, 6)],
    "n": [(0, 0, 1, 7), (4, 0, 5, 5), (1, 4.6, 4, 5.6)],
}
ADV = {"H": 6.0, "i": 3.0, "l": 3.0, "t": 4.2, "o": 5.6, "n": 5.8}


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


def block_text(m, w, u, v, text, h, color, n=0.0, depth=.10):
    s = h / 7.0
    for ch in text:
        g = GLYPHS.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple) and len(st) == 4:
                    u0, v0, u1, v1 = st
                    q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                else:
                    q = st
                q = _quad_ccw([(u + a * s, v + b * s) for a, b in q])
                _prism(m, "flat", w, q, n, n + depth, color)
        u += ADV.get(ch, 6.0) * s
    return u


def text_width(text, h):
    s = h / 7.0
    return sum(ADV.get(c, 6.0) for c in text) * s


# ---------------------------------------------------------------- build
def build(b, m, lod, r, P):
    z0 = b.z0
    zg = b.zg
    vg = zg - z0
    ring = [tuple(p[:2]) for p in b.ring]
    color = P.get("wall_color") or STONE
    accent = P.get("accent") or NAVY
    roof_col = P.get("roof_color") or ROOF

    # local frame: origin at the SW corner, u along the front line (ENE), v outwards (NNW)
    O = np.asarray(ring[13], float)
    U = np.asarray(ring[0], float) - O
    U = U / np.linalg.norm(U)
    Vv = np.array([-U[1], U[0]])

    def L(u, v):
        p = O + U * u + Vv * v
        return (float(p[0]), float(p[1]))

    def Vl(p):                       # world -> local (u, v)
        d = np.asarray(p, float) - O
        return (float(d @ U), float(d @ Vv))

    def V(z):                        # absolute z -> wall-local v (from z0)
        return z - z0

    zones = []
    clips = [("W", shapely.box(-6, -60, 22.5, 6), E_W),
             ("E", shapely.box(62.5, -60, 96, 6), E_E),
             ("CN", shapely.box(22.5, -20, 62.5, 6), E_C),
             ("CA", shapely.box(22.5, -44, 62.5, -20), E_A),
             ("CS", shapely.box(22.5, -60, 62.5, -44), E_R)]
    R = Polygon([Vl(p) for p in ring])                    # clip in LOCAL uv, not world
    for name, bx, eh in clips:
        g = R.intersection(bx)
        if g.is_empty or g.area < 1:
            continue
        g = shapely.geometry.polygon.orient(g, 1.0)       # CCW: nrm=(dy,-dx) points outwards
        zones.append((name, g, eh))
    union = unary_union([g for _, g, _ in zones])
    zmap = {n: g for n, g, _ in zones}

    def cap(name, rect, zz, hh, mat="concrete", colr=None):
        """Roof slab clipped to its zone polygon, so it never leaves the footprint."""
        g = zmap[name].intersection(shapely.box(*rect))
        if g.is_empty or g.area < .5:
            return
        parts = list(g.geoms) if g.geom_type == "MultiPolygon" else [g]
        for p in parts:
            m.prism(mat, [L(*q) for q in list(p.exterior.coords)[:-1]], zz, zz + hh, top=True, color=colr or color)

    if lod == 2:
        m.prism("flat", ring, z0, zg + E_A, top=True, color=color)
        cap("E", (64, -16, 81, -2), zg + E_E, 3.0, mat="flat")
        return

    def wall_treat(w, mid, nrm, name, eh):
        """Facade treatment of one exterior wall (mid/nrm in local coords)."""
        north = nrm[1] > 0.7
        col = r.choice(STONE_T) if name != "CN" else color
        if name == "CN" and north and mid[1] < -6.0:      # the recessed bay front
            logo_wall(w, mid, col)
            return
        if north:                                         # front line v ~= 0
            strip = None
            if name == "E" and mid[1] > -2.2:             # the east-wing notch: full-height glazing
                u0 = Vl(w.p)[0]
                sg = 1.0 if Vl(w.q)[0] > u0 else -1.0
                a = min((67.25 - u0) * sg, (78.17 - u0) * sg)
                b2 = max((67.25 - u0) * sg, (78.17 - u0) * sg)
                if min(b2, w.L) - max(a, 0.0) >= 1.0:
                    strip = (67.25, 78.17)
            dense(w, mid, col, name, strip=strip)
        elif name in ("W", "E") or mid[1] < -20:
            dense(w, mid, col, name)
        else:
            m.wall("concrete", w, color=col)
            if lod == 0 and w.L > 2:
                for k in range(int(w.L // 2.4)):
                    m.block("concrete", w, .3 + k * 2.4, V(zg + 1.2), .06, V(zg + 34), 0, .04, JOINT)

    def gf_ops(w):
        """Ground-floor shopfront openings (recessed dark glass between stone piers)."""
        n = max(1, round(w.L / 3.4))
        ops = []
        for k in range(n):
            gw = min(2.3, w.L / n - 1.2)
            if gw >= .5:
                ops.append(Opening((k + .5) * w.L / n - gw / 2, V(zg + .45), gw, 3.4, .22))
        return ops

    def gf_fill(w, ops):
        for o in ops:
            m.panel("flat", w, o.u, o.v, o.w, o.h, -.18, GLASS_DARK)
            m.block("metal_dark", w, o.u + o.w / 2 - .04, o.v, .08, o.h, -.2, -.02)
            m.block("metal_dark", w, o.u, o.v + o.h - .07, o.w, .07, -.2, -.02)

    def dense(w, mid, col, name, strip=None):
        """Regular punched-window grid + glass shopfront band. ONE wall per facade.
        strip = (front-u a, b): a full-height glazed band replacing the windows there."""
        if w.L < 1.2:
            m.wall("concrete", w, color=col)
            return
        u0 = Vl(w.p)[0]
        sg = 1.0 if Vl(w.q)[0] > u0 else -1.0

        def wu(c):
            return (c - u0) * sg
        if lod == 1:
            m.wall("concrete", w, color=col)
            n = max(1, round(w.L / 3.4))
            for k in range(n):
                m.panel("glass", w, (k + .5) * w.L / n - 1.0, V(zg + .5), 2.0, 3.3, .02, GLASS_DARK)
            return
        nb = max(1, round(w.L / 3.3))
        s = w.L / nb
        if strip:                                   # clip the front-u span to this wall
            a, b2 = sorted((wu(strip[0]), wu(strip[1])))
            a, b2 = max(a, 0.0), min(b2, w.L)
            strip = (a, b2) if b2 - a >= 1.0 else None
        kb = [k for k in range(nb) if not (strip and strip[0] < k * s + s / 2 < strip[1])]
        ops = gf_ops(w)
        for f in range(9):
            for k in kb:
                ops.append(Opening(k * s + (s - WW) / 2, V(zg + GF_TOP + f * FL + SILL), WW, WH, .16))
        m.wall("concrete", w, ops, color=col)
        gf_fill(w, gf_ops(w))
        rr = rng(b.id, "ws", name, round(mid[0], 1))
        for f in range(9):
            for k in kb:
                window(m, w, k * s + (s - WW) / 2, V(zg + GF_TOP + f * FL + SILL), WW, WH, 0, "dark",
                       rng(b.id, "wf", name, round(mid[0], 1), f, k),
                       sill=rr.random() < .82, blind=False)
        # cladding joints: horizontal floor bands + vertical pier joints
        for f in range(1, 9):
            m.panel("concrete", w, 0, V(zg + GF_TOP + f * FL - .2), w.L, .17, .05, JOINT)
        for f in range(9):
            v0 = V(zg + GF_TOP + f * FL)
            for k in range(nb):
                for pu in (k * s + (s - WW) / 4, (k + 1) * s - (s - WW) / 4):
                    if strip and strip[0] < pu < strip[1]:
                        continue
                    m.panel("concrete", w, pu - .03, v0, .06, FL, .02, JOINT)
        if strip:
            a, b2 = strip
            m.panel("flat", w, a, V(zg + GF_TOP), b2 - a, V(zg + 34.4) - V(zg + GF_TOP), .12, STRIP)
            m.block("metal", w, (a + b2) / 2 - .05, V(zg + GF_TOP), .1, V(zg + 34.4) - V(zg + GF_TOP), .03, .18, STRIP_F)
            for f in range(9):
                m.block("metal", w, a, V(zg + GF_TOP + f * FL + .1), b2 - a, .12, .03, .18, STRIP_F)

    def logo_wall(w, mid, col):
        """Recessed central bay: glass lobby, Hilton sign, glazed strip."""
        u0 = Vl(w.p)[0]
        s = 1.0 if Vl(w.q)[0] > u0 else -1.0
        def gu(u):                            # wall u -> front-line u
            return u0 + s * u
        def wu(f):                            # front-line u -> wall u
            return (f - u0) * s
        uc = wu(42.46)                        # logo centre: centred over the bay (photo 1)
        if lod == 0:
            ops = [Opening(1.6, V(zg + .3), w.L - 3.2, 7.2, .35)]
            m.wall("concrete", w, ops, color=col)
            m.panel("flat", w, 1.6, V(zg + .3), w.L - 3.2, 7.2, -.3, GLASS_DARK)
            for k in range(int((w.L - 3.2) / 1.55) + 1):
                m.block("metal", w, 1.6 + k * 1.55 - .045, V(zg + .3), .09, 7.2, -.32, -.06)
            m.block("metal", w, 1.6, V(zg + 3.9), w.L - 3.2, .08, -.32, -.06)
            # entrance portal
            m.block("metal_dark", w, uc - 2.3, V(zg + .3), 4.6, 3.5, -.1, .12, "#242729")
            m.panel("flat", w, uc - 2.1, V(zg + .4), 4.2, 3.2, .02, "#20262b")
            m.block("metal", w, uc - .05, V(zg + .4), .1, 3.2, .02, .1)
        elif lod == 1:
            m.wall("concrete", w, color=col)
            m.panel("flat", w, 1.6, V(zg + .3), w.L - 3.2, 7.2, .02, GLASS_DARK)
        else:
            m.wall("concrete", w, color=col)
            return
        # stone above the lobby
        if lod == 0:
            for k in range(int((w.L - 4) / 2.4)):
                uu = 2.0 + k * 2.4
                if abs(uu - uc) < 3.5 or (40.8 < gu(uu) < 44.1):
                    continue
                m.block("concrete", w, uu, V(zg + 8.0), .06, V(zg + 34.2) - V(zg + 8.0), 0, .04, JOINT)
        # glazed strip below the logo: continuous glass, ground to top of the bay
        a, bb = sorted((wu(43.7), wu(41.2)))          # front-line u 41.2..43.7
        if lod == 0:
            for k in range(9):
                zz = zg + .3 + k * (34.4 - .3) / 9
                m.panel("flat", w, a, V(zz), bb - a, (34.4 - .3) / 9 - .18, .03, r.choice([STRIP, "#9db2c2"]))
                m.block("metal", w, a, V(zz + (34.4 - .3) / 9 - .18), bb - a, .12, .03, .08, STRIP_F)
        else:
            m.panel("flat", w, a, V(zg + .3), bb - a, 34.1, .02, STRIP)
        # emblem + letters
        if lod < 2:
            h = 1.55
            tw = text_width("Hilton", h)
            block_text(m, w, uc - tw / 2, V(zg + 29.6), "Hilton", h, accent, .10, .12)
            pts = []
            for t in np.linspace(0, 2 * math.pi, 18, endpoint=False):
                p = w.at(uc + .82 * math.cos(t), V(zg + 33.55) + 1.0 * math.sin(t), .14)
                pts.append(p)
            m.tube("metal_dark", pts + [pts[0]], .07, sides=6, color=accent)
            m.block("metal_dark", w, uc - .34, V(zg + 32.85), .13, 1.4, .1, .2, accent)
            m.block("metal_dark", w, uc + .21, V(zg + 32.85), .13, 1.4, .1, .2, accent)
            m.block("metal_dark", w, uc - .34, V(zg + 33.45), .68, .13, .1, .2, accent)

    # ---- zones: walls, tops, parapets
    for name, g, eh in zones:
        poly = list(g.exterior.coords)[:-1]
        wp = [L(*p) for p in poly]
        m.prism("roof_bitumen", wp, zg + eh - .05, zg + eh, walls=False, top=True, color=roof_col)
        for i in range(len(wp)):
            p, q = wp[i], wp[(i + 1) % len(wp)]
            a, bq = poly[i], poly[(i + 1) % len(poly)]
            d = np.asarray(bq) - np.asarray(a)
            Ln = math.hypot(*d)
            if Ln < .05:
                continue
            d = d / Ln
            nrm = np.array([d[1], -d[0]])
            mid = (np.asarray(a) + np.asarray(bq)) / 2
            pt = mid + nrm * .25
            outside = not union.contains(Point(pt))
            nh = None
            if not outside:
                for n2, g2, h2 in zones:
                    if n2 != name and g2.contains(Point(pt)):
                        nh = h2
            if outside or (nh is not None and nh < eh):
                w = Wall(p, q, z0, zg + eh)
                wall_treat(w, mid, nrm, name, eh)
                m.block("concrete", w, 0, V(zg + eh), Ln, .7, -.06, .16, CAP)   # parapet
    # ---- penthouse caps (clipped to their zone polygons)
    cap("E", (64, -16, 81, -2), zg + E_E, 3.0)
    cap("W", (5.5, -13, 20, -1.5), zg + E_W, 2.5)
    cap("CN", (33, -19.5, 52, -9), zg + E_C, .9)

    if lod == 1:
        canopy(m, L, zg, accent)
        return

    # ---- entrance canopy, columns, tie rods, flags
    canopy(m, L, zg, accent)

    # ---- roof kits
    roof_kit(m, L, zg, zmap)


# ---------------------------------------------------------------- pieces
def canopy(m, L, zg, accent):
    z_f, z_b = zg + 4.55, zg + 4.95
    c = [L(24, 3.2), L(61, 3.2), L(61, -7.2), L(24, -7.2)]
    m.quad("flat", (*c[0], z_b), (*c[3], z_b), (*c[2], z_f), (*c[1], z_f), CANOPY)   # underside to the street
    m.quad("metal", (*c[3], z_b - .12), (*c[2], z_b - .12), (*c[1], z_f - .12), (*c[0], z_f - .12), "#8f948f")
    # fascia beam + columns + rods
    a, bq = L(24, 3.2), L(61, 3.2)
    m.quad("metal", (*a, z_f), (*bq, z_f), (*bq, z_f - .4), (*a, z_f - .4), STEEL)
    for u in np.arange(26, 60, 6.6):
        p = L(u, 2.9)
        m.tube("metal", [(*p, zg - .1), (*p, z_f - .45)], .11, sides=8, color=STEEL)
        p2 = L(u, -7.0)                               # tie rod: facade high point -> fascia tip
        m.tube("metal_dark", [(*p2, zg + 8.8), (*L(u, 3.05), z_f + .05)], .035, sides=6, color=STEEL)
    for u in (30, 42, 54):
        p0, p1 = L(u, 3.0), L(u, -7.0)
        m.tube("metal", [(*p0, z_f - .3), (*p1, z_b - .25)], .06, sides=6, color=STEEL)
    # flags: thin double-sided blocks hanging from each pole
    flags = [["#14284b"], ["#007a3d", "#f0f0f0", "#ef7d00"], ["#24408e"],
             ["#f0f0f0", "#007a3d", "#d62612"], ["#b22234", "#f0f0f0"], ["#1c3557", "#f0f0f0", "#1c3557"]]
    for i, u in enumerate(np.arange(28.5, 57, 5.5)):
        p = L(u, 4.8)
        m.tube("metal", [(*p, zg - .1), (*p, zg + 8.6)], .05, sides=6, color="#b9bcbe")
        q = L(u + 1.75, 4.8)
        fw = Wall(p, q, zg + 6.2, zg + 8.6)
        y0 = 1.9                                       # top of the cloth, wall-local
        if i == 4:                                     # USA: red/white stripes + blue canton
            for k, ccol in enumerate(["#b22234", "#f0f0f0", "#b22234", "#f0f0f0", "#b22234", "#f0f0f0", "#b22234"]):
                m.block("fabric", fw, 0, y0 - .17 - (k + 1) * .155, 1.75, .155, -.015, .015, ccol)
            m.block("fabric", fw, 0, y0 - .17 - 4 * .155, .72, 4 * .155, -.02, .02, "#3c3b6e")
        elif i in (1, 5):                              # vertical tricolours
            for k, ccol in enumerate(flags[i]):
                m.block("fabric", fw, k * .583, y0 - 1.25, .583, 1.25, -.015, .015, ccol)
        else:                                          # horizontal tricolours
            for k, ccol in enumerate(flags[i]):
                m.block("fabric", fw, 0, y0 - (k + 1) * .416, 1.75, .416, -.015, .015, ccol)


def roof_kit(m, L, zg, zmap):
    def ok(name, u, v, margin=1.7):
        """True if a unit of ~1.5 m size at (u, v) stays inside its wing polygon."""
        g = zmap.get(name)
        return g is not None and g.buffer(-margin).contains(Point(u, v))
    # west wing: cooling-unit yard, clipped to the wing polygon
    Wp = zmap["W"].intersection(shapely.box(3, -44, 21, -15))
    if not Wp.is_empty:
        for p in (list(Wp.geoms) if Wp.geom_type == "MultiPolygon" else [Wp]):
            m.polygon("concrete", [L(*q) for q in list(p.exterior.coords)[:-1]], zg + 36.45, color=YARD)
    for row in range(3):
        for k in range(5):
            u, v = 6.2 + row * 4.6, -19 - k * 4.6
            if not ok("W", u, v):
                continue
            m.box("metal", (L(u, v)[0], L(u, v)[1], zg + 36.45 + .4), (1.2, 1.2, .8), 23, UNIT)
            c = L(u, v)
            m.revolve("metal_dark", [(0.44, 0), (0.44, .07)], (c[0], c[1], zg + 37.3), sides=10, color=FAN)
    for v in (-24, -34):
        if not ok("W", 5.6, v, 1.6):
            continue
        c = L(5.6, v)
        m.revolve("metal", [(0.85, 0), (0.85, 2.0), (0.6, 2.25), (0.0, 2.35)], (c[0], c[1], zg + 36.45), sides=12, color=TANK)
    for v in (-18.5, -21.5):
        if not ok("W", 17.5, v, 1.6):
            continue
        c = L(17.5, v)
        m.box("metal_dark", (c[0], c[1], zg + 37.0), (1.7, 1.1, 1.1), 23, RED)
    # east wing: solar-thermal rows + AC cubes (only where the wing is wide enough)
    for row in range(5):
        for k in range(7):
            u, v = 66.5 + k * 2.0, -19 - row * 4.4
            if not ok("E", u + .85, v - .55, 1.4):
                continue
            a, bq, c, d = L(u, v), L(u + 1.7, v), L(u + 1.7, v - 1.1), L(u, v - 1.1)
            m.quad("roof_metal", (*a, zg + 36.45), (*d, zg + 37.05), (*c, zg + 37.05), (*bq, zg + 36.45), SOLAR)
    for u, v in ((79.5, -20), (79.5, -26), (66, -40), (72, -40)):
        if not ok("E", u, v, 1.6):
            continue
        c = L(u, v)
        m.box("metal", (c[0], c[1], zg + 37.1), (1.5, 1.5, 1.3), 23, UNIT)
        m.revolve("metal_dark", [(0.5, 0), (0.5, .06)], (c[0], c[1], zg + 37.76), sides=10, color=FAN)
    # atrium skylight grid over CA (its deck is at 30.0)
    m.polygon("flat", [L(24.5, -21), L(59.5, -21), L(59.5, -43), L(24.5, -43)], zg + 30.08, color="#a9bcc6")
    for u in np.arange(24.5, 59.6, 3.0):
        m.quad("metal", (*L(u, -21), zg + 30.2), (*L(u, -43), zg + 30.2),
               (*L(u + .14, -43), zg + 30.2), (*L(u + .14, -21), zg + 30.2), "#d8d5cc")
    for v in np.arange(-21, -42.9, 3.0):
        m.quad("metal", (*L(24.5, v), zg + 30.2), (*L(59.5, v), zg + 30.2),
               (*L(59.5, v + .14), zg + 30.2), (*L(24.5, v + .14), zg + 30.2), "#d8d5cc")
    # low rear block: glass strip + units
    m.polygon("flat", [L(30, -46), L(52, -46), L(52, -52), L(30, -52)], zg + 14.25, color="#9fb2ba")
    for u in (34, 44):
        c = L(u, -49)
        m.box("metal", (c[0], c[1], zg + 14.7), (1.4, 1.4, 1.2), 23, UNIT)