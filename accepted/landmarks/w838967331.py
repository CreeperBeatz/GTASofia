"""Стадион "Юнак" (Yunak Stadium), Lozenets, бул. Евлоги и Христо Георгиеви 38.

A small old-town football stadium between the Vasil Levski stadium and the
Sofia forest park: an oval concrete-kerb + chain-link fence around the whole
mapped footprint, a red clay running track ring, a mown grass pitch, one
covered concrete terrace stand on the NE arc with a shallow curved canopy,
four corner floodlight masts, a gated main entrance with the name sign and
the low entrance pavilion of the underground "Парк център Юнак" (ice rink,
cinema) on the north-west notch.

Params: wall_color, roof_color, accent.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon
from ks import ground

# ---- colours (muted, sun-faded)
KERB = "#b6b2a7"          # concrete kerb / terrace concrete
TREAD = "#c4bfb2"         # terrace steps, weathered
TREAD2 = "#bab5a8"
RISER = "#918d83"
POST = "#7c6a56"          # rusty steel fence posts
MESH = "#a2a6a6"          # chain-link
RAIL = "#9a958b"
TRACK = "#b5765a"         # clay running track (muted terracotta)
GRASS = "#457a3e"         # mown pitch: sport-turf material, muted Sofia green
GRASS2 = "#3b6b35"        # mown stripe (darker lane)
LINE = "#e9e8e0"
ROOFW = "#bcb9af"         # canopy top, weathered light grey
SOFFIT = "#a5a29a"         # canopy underside: light weathered grey, not black
FASCIA = "#3c4046"
MAST = "#98948b"
LAMP = "#d8d5c8"
DARK = "#24262a"
BOARD = "#2c4a68"         # sign board: muted blue
LETTER = "#eceae2"
PAV_W = "#c9c5ba"         # pavilion concrete
GLASS = "#5d6a70"
AD_COLS = ["#b3574a", "#4c6a8f", "#d9d6cd", "#5f8a58"]

Z0 = None                 # set from b.z0 in build
FENCE_H = 1.85            # mesh height above kerb
KERB_H = 0.35
TRACK_W = 6.8             # clay track width (photos 096/100: a dominant ring)
WALK = 2.0                # kerb-to-track margin (concrete apron)
BAND0 = 5.8               # first terrace row starts this far inside the kerb
BAND_D = 2.5              # terrace band depth
BAND_RISE = 0.8
N_BAND = 4
STAND_A0, STAND_A1 = -12.0, 62.0     # stand wedge, degrees around centre
GATE_E = 13               # edge index of the main gate (faces the service road)
GATE_W = 6.0
PAV_E = 14                # edge of the Park Centar pavilion
MAST_V = (3, 8, 10, 0)    # ring vertices the floodlight masts stand by
MAST_H = 16.0

# ---------------------------------------------------------------- block letters
GLYPHS = {
    "С": [(0, 6, 5, 7), (0, 1, 1, 6), (0, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 3, 4, 4)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 5.6), (2, 6.9), (4, 1.4), (3, 0.1)]],
    "О": [(0, 6, 5, 7), (0, 0, 5, 1), (0, 1, 1, 6), (4, 1, 5, 6)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "К": [(0, 0, 1, 7), [(1, 3.0), (1, 4.2), (5, 7), (4, 7)], [(1, 2.8), (1, 4.0), (5, 0), (4, 0)]],
    "Ю": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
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


def block_text(m, w, u, v, text, h, color, n=0.0, mat="flat", depth=.10):
    """Block Cyrillic letters as SOLID prisms standing out of a wall."""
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
                _prism(m, mat, w, q, n, n + depth, color)
        u += ADV * s


def text_width(text, h):
    return len(text) * ADV * h / 7.0


# ---------------------------------------------------------------- helpers
def _arc_path(ring, edges, i0, i1, inset, subdiv=2):
    """Polyline along the ring from vertex i0..i1, pushed `inset` metres
    inwards. Travels i1 -> i0 so that 'left of travel' is towards the fence."""
    def vert(i):
        p = np.asarray(ring[i % len(ring)], float)
        n1 = np.asarray(edges[(i - 1) % len(edges)]["normal"], float)
        n2 = np.asarray(edges[i % len(edges)]["normal"], float)
        n = n1 + n2
        n = n / (np.linalg.norm(n) or 1)
        return p - n * inset
    idx = list(range(i0, i1 + 1))[::-1]
    pts = [vert(i) for i in idx]
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        for k in range(1, subdiv + 1):
            out.append(a + (b - a) * k / (subdiv + 1))
        out.append(b)
    return [list(p) for p in out]


def _path_frames(path):
    n = len(path)
    P = [np.asarray(p, float) for p in path]
    T, L = [], []
    for i in range(n):
        t = P[min(n - 1, i + 1)] - P[max(0, i - 1)]
        t = t / (np.linalg.norm(t) or 1)
        T.append(t)
        L.append(np.array([-t[1], t[0]]))
    return T, L


def canopy(m, path, dz, prof, top_col, lod):
    """Shallow curved canopy swept along path, dz above the terrain: light top,
    dark soffit, dark fascia down the front edge."""
    z = lambda xs, ys: ground(xs, ys) + dz
    m.sweep("roof_metal", prof[::-1], path, z, color=top_col)
    m.sweep("metal_dark", [(a, b - .35) for a, b in prof][::-1], path, z, color=SOFFIT)
    if lod == 0:
        f0 = prof[0]
        m.sweep("metal_dark", [(f0[0], f0[1] + .06), (f0[0], f0[1] - 1.2)], path, z, color=FASCIA)


def mast(m, x, y, gz, h, face, lod):
    """Corner floodlight mast: tapered pole + tilted 4x2 lamp bank facing the
    pitch."""
    m.tube("metal_dark", [(x, y, gz - .2), (x, y, gz + h)], [.34, .16], sides=6, color=MAST)
    ca, sa = math.cos(face), math.sin(face)

    def W(fwd, side):
        return (x + fwd * ca - side * sa, y + fwd * sa + side * ca)
    hz = gz + h + .8
    m.box("metal_dark", (x, y, hz), (.55, 3.6, 2.0), math.degrees(face), "#555249")
    for c in (-1.3, -.44, .44, 1.3):
        for zr in (-.45, .45):
            px, py = W(.32, c)
            m.box("metal", (px, py, hz + zr), (.42, .8, .8), math.degrees(face), LAMP)
    m.box("metal_dark", (x, y, hz - 1.2), (1.2, 3.8, .16), math.degrees(face), "#6d6a63")


def wedge_poly(c, a0, a1, r=90.0):
    pts = [np.asarray(c, float)]
    for a in np.linspace(a0, a1, 24):
        t = math.radians(a)
        pts.append(np.asarray(c) + r * np.array([math.cos(t), math.sin(t)]))
    return Polygon(pts)


def fence(m, ring, edges, lod, gate_seg):
    """Open chain-link fence around the footprint: concrete kerb, steel posts,
    top + mid rails and thin vertical wires (no opaque panels). gate_seg is
    the ring edge left open for the main gate."""
    n = len(ring)
    for i in range(n):
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % n], float)
        L = float(np.hypot(*(q - p)))
        if L < 1e-6:
            continue
        t = (q - p) / L
        step = 2.5
        ns = max(1, int(round(L / step)))
        pts = [p + t * L * k / ns for k in range(ns + 1)]
        gz = [ground(*pt) for pt in pts]
        an = np.array([-t[1], t[0]]) * .11
        # kerb: 3-sided strip following the terrain
        for k in range(ns):
            a, b = pts[k], pts[k + 1]
            za, zb = gz[k], gz[k + 1]
            m.quad("concrete", (*(a - an), za), (*(b - an), zb), (*(b + an), zb), (*(a + an), za), KERB)
            m.quad("concrete", (*(a - an), za + KERB_H), (*(b - an), zb + KERB_H),
                   (*(b - an), zb), (*(a - an), za), KERB)
            m.quad("concrete", (*(a + an), za + KERB_H), (*(b + an), zb + KERB_H),
                   (*(b + an), zb), (*(a + an), za), KERB)
            m.quad("concrete", (*(a - an), za + KERB_H), (*(a + an), za + KERB_H),
                   (*(b + an), zb + KERB_H), (*(b - an), zb + KERB_H), KERB)
        if i == gate_seg:
            continue
        # vertical wires every 0.7 m (thin quads, see-through)
        nw = max(2, int(round(L / .7)))
        for k in range(nw + 1):
            pt = p + t * L * k / nw
            g = ground(*pt)
            m.quad("metal", (*(pt - an * .03), g + KERB_H), (*(pt + an * .03), g + KERB_H),
                   (*(pt + an * .03), g + KERB_H + FENCE_H), (*(pt - an * .03), g + KERB_H + FENCE_H),
                   MESH)
        # horizontal rails as thin bands (top + two mid)
        for hz2 in (KERB_H + FENCE_H - .04, KERB_H + FENCE_H * .55, KERB_H + FENCE_H * .25):
            for k in range(ns):
                a, b = pts[k], pts[k + 1]
                za, zb = gz[k] + hz2, gz[k + 1] + hz2
                m.quad("metal_dark", (*(a - an * .3), za), (*(b - an * .3), zb),
                       (*(b - an * .3), zb + .05), (*(a - an * .3), za + .05), RAIL)
                m.quad("metal_dark", (*(a + an * .3), za), (*(b + an * .3), zb),
                       (*(b + an * .3), zb + .05), (*(a + an * .3), za + .05), RAIL)
        # posts
        every = 1 if lod == 0 else 2
        for k in range(0, ns + 1, every):
            pt = pts[k]
            g = gz[k]
            m.box("metal_dark", (pt[0], pt[1], g + KERB_H + (FENCE_H + .12) / 2), (.09, .09, FENCE_H + .12),
                  math.degrees(math.atan2(t[1], t[0])), POST)


# ---------------------------------------------------------------- build
def build(b, m, lod, r, P):
    z0 = b.z0
    ring = [tuple(p[:2]) for p in b.ring]
    edges = b.edges
    R = Polygon(ring)
    c = np.asarray(R.centroid.coords[0])
    color = P.get("wall_color") or KERB
    roof_col = P.get("roof_color") or ROOFW
    accent = P.get("accent") or BOARD

    if lod == 2:
        m.prism("flat", ring, z0, z0 + 3.0, top=True, color=color, top_color="#7fa065")
        return

    wedge = wedge_poly(c, STAND_A0, STAND_A1)
    track_o = R.buffer(-(WALK))
    # the stand only occupies the OUTER band on the NE arc; the pitch is the
    # inner field cut back to the terrace front where the stand stands
    stand_cut = wedge.intersection(R.difference(R.buffer(-(BAND0 + N_BAND * BAND_D))))
    pitch = R.buffer(-(WALK + TRACK_W)).difference(stand_cut)
    hole_c = np.asarray(pitch.centroid.coords[0])

    # ---- ground cover: track + pitch + stripes
    st = 4 if lod == 0 else 8
    track_g = track_o.difference(pitch)
    m.drape("soil", track_g, .10, st, TRACK)
    m.drape("sport", pitch, .12, st, GRASS)
    # concrete apron ring between fence kerb and the track
    m.drape("concrete", R.difference(track_o), .06, st, "#b2ab9e")
    if lod == 0:
        # mown stripes across the pitch (perpendicular to its long axis)
        mrr = pitch.minimum_rotated_rectangle
        xy = np.asarray(mrr.exterior.coords)
        ax = xy[1] - xy[0]
        ay = xy[3] - xy[0]
        la, lb = np.hypot(*ax), np.hypot(*ay)
        if lb > la:
            ax, ay, la, lb = ay, ax, lb, la
        u = ax / la                             # long axis, unit vector
        v = ay / lb                             # stripe direction, unit vector
        for k in range(-8, 9):
            s0 = k * 4.6
            q = Polygon([hole_c + v * s0 + u * -60,
                         hole_c + v * s0 + u * 60,
                         hole_c + v * (s0 + 2.3) + u * 60,
                         hole_c + v * (s0 + 2.3) + u * -60])
            g = q.intersection(pitch)
            if not g.is_empty and g.area > 2:
                m.drape("sport", g, .14, st, GRASS2)
        # white pitch lines: boundary rect + halfway + centre circle + boxes
        bw, bh = min(la - 5, 42.0), min(lb - 4, 27.0)
        cor = [hole_c + u * sx * bw / 2 + v * sy * bh / 2
               for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]
        zl = lambda xs, ys: ground(xs, ys) + .15
        for a2, b2 in zip(cor, cor[1:]):
            m.ribbon("flat", [tuple(a2), tuple(b2)], .24, zl, color=LINE)
        m.ribbon("flat", [tuple(hole_c - v * bh / 2), tuple(hole_c + v * bh / 2)], .24, zl, color=LINE)
        t = np.linspace(0, 2 * math.pi, 20)
        circ = [tuple(hole_c + 4.2 * np.array([math.cos(a2), math.sin(a2)])) for a2 in t]
        m.ribbon("flat", circ, .24, zl, color=LINE)
        for s in (-1, 1):                                  # penalty boxes (U opening inward)
            ex = hole_c + u * s * bw / 2
            for sy in (-1, 1):
                a2 = ex + v * sy * 9.0
                b2 = a2 - u * s * 7.0
                m.ribbon("flat", [tuple(a2), tuple(b2)], .24, zl, color=LINE)
            m.ribbon("flat", [tuple(ex - u * s * 7.0 - v * 9.0), tuple(ex - u * s * 7.0 + v * 9.0)],
                     .24, zl, color=LINE)

        # goals at both ends of the long axis
        for s in (-1, 1):
            gc = hole_c + u * s * (bw / 2 - .5)
            gz = ground(*gc)
            for s2 in (-1, 1):
                pp = gc + v * s2 * 3.0
                m.tube("metal", [(*pp, ground(*pp) + .1), (*pp, ground(*pp) + 2.1)], .07, sides=6, color=LINE)
            a3 = gc + v * -3.0
            b3 = gc + v * 3.0
            m.tube("metal", [(*a3, ground(*a3) + 2.1), (*b3, ground(*b3) + 2.1)], .07, sides=6, color=LINE)
            nb = gc + u * s * 1.6
            m.quad("flat", (*(gc + v * -3.0), gz + .1), (*(gc + v * 3.0), gz + .1),
                   (*(nb + v * 3.0), ground(*(nb + v * 3.0)) + 2.0), (*(nb + v * -3.0), ground(*(nb + v * -3.0)) + 2.0), "#c9ccce")
            m.quad("flat", (*(gc + u * s * .2), gz + .1), (*(nb), ground(*nb) + 2.0),
                   (*(nb + v * 3.0), ground(*(nb + v * 3.0)) + 2.0), (*(gc + v * 3.0), gz + .1), "#d4d6d7")
            m.quad("flat", (*(gc + u * s * .2), gz + .1), (*(gc + v * -3.0), gz + .1),
                   (*(nb + v * -3.0), ground(*(nb + v * -3.0)) + 2.0), (*(nb), ground(*nb) + 2.0), "#d4d6d7")

        # two dugouts on the touchline away from the stand
        sd = np.array([math.cos(math.radians((STAND_A0 + STAND_A1) / 2)),
                       math.sin(math.radians((STAND_A0 + STAND_A1) / 2))])
        dv = v if np.dot(v, sd) < 0 else -v
        for s in (-1, 1):
            dc = hole_c + dv * (bh / 2 + 2.2) + u * s * 5.0
            ang = math.degrees(math.atan2(u[1], u[0]))
            gz = ground(*dc)
            m.box("plastic", (dc[0], dc[1], gz + 1.15), (6.0, 2.0, .12), ang, "#5d7350")       # roof
            m.box("plastic", (dc[0] + dv[0] * .95, dc[1] + dv[1] * .95, gz + .55), (6.0, .1, 1.1), ang, "#68735f")
            for s2 in (-1, 1):
                ep = dc + u * s2 * 2.95
                m.box("plastic", (ep[0], ep[1], gz + .55), (.1, 2.0, 1.1), ang, "#68735f")
            for k in (-1.5, 0, 1.5):
                bp = dc + u * k
                m.box("concrete", (bp[0], bp[1], gz + .3), (1.4, .5, .4), ang, "#b0aca1")

    # ---- fence around everything (gate left open on GATE_E)
    fence(m, ring, edges, lod, GATE_E)

    # ---- terrace stand on the NE arc
    bands = []
    for k in range(N_BAND):
        o = R.buffer(-(BAND0 + k * BAND_D))
        i2 = R.buffer(-(BAND0 + (k + 1) * BAND_D))
        g = o.difference(i2).intersection(wedge)
        bands.append(g)
    wb = wedge.boundary
    for k, g in enumerate(bands):
        dz = .35 + k * BAND_RISE
        if g.is_empty:
            continue
        m.drape("concrete", g, dz, st, TREAD if k % 2 else TREAD2)
        if lod == 1:
            continue
        # one weathered bench row along the middle of this band (photos 096/100)
        bp = _arc_path(ring, edges, 10, 14, BAND0 + k * BAND_D + 1.3, subdiv=2)
        zb2 = .35 + k * BAND_RISE
        m.sweep("concrete", [(-.25, 0), (.25, 0), (.25, .40), (-.25, .40)], bp,
                lambda xs, ys, zb2=zb2: ground(xs, ys) + zb2, color="#93a2a4")
        # riser at the front (inner) edge of this band
        inner = R.buffer(-(BAND0 + (k + 1) * BAND_D)).intersection(wedge)
        if inner.is_empty:
            continue
        cs = list(inner.exterior.coords) if inner.geom_type == "Polygon" else \
            [c2 for pg in inner.geoms for c2 in pg.exterior.coords]
        ring_line = R.buffer(-(BAND0 + k * BAND_D)).boundary
        prev = .35 + (k - 1) * BAND_RISE if k else .12
        for a2, b2 in zip(cs, cs[1:]):
            pa, pb = np.asarray(a2), np.asarray(b2)
            if shapely.Point(pa).distance(ring_line) < .3 and shapely.Point(pb).distance(ring_line) < .3:
                continue
            # skip the wedge's radial cut edges (they face the pitch, not steps)
            ma = (pa + pb) / 2
            if shapely.Point(*ma).distance(wb) < .5:
                continue
            za, zb = ground(*pa) + prev, ground(*pb) + prev
            zc, zd = ground(*pb) + dz, ground(*pa) + dz
            inward = hole_c - (pa + pb) / 2
            nrm = np.cross(np.array([pb[0] - pa[0], pb[1] - pa[1], 0.0]),
                           np.array([0.0, 0.0, zd - za]))
            if nrm[0] * inward[0] + nrm[1] * inward[1] < 0:
                m.quad("concrete", (*pa, za), (*pb, zb), (*pb, zc), (*pa, zd), RISER)
            else:
                m.quad("concrete", (*pb, zb), (*pa, za), (*pa, zd), (*pb, zc), RISER)

    # ---- kick wall along the pitch-side front of the stand
    if lod == 0:
        kw = _arc_path(ring, edges, 10, 14, BAND0 + N_BAND * BAND_D - .3, subdiv=2)
        m.sweep("concrete", [(-.09, 0), (.09, 0), (.09, .95), (-.09, .95)], kw,
                lambda xs, ys: ground(xs, ys) + .12, color="#d6d3c9")

    # ---- ad boards along the kerb in front of the stand
    if lod == 0:
        path_b = _arc_path(ring, edges, 10, 14, WALK + .3, subdiv=2)
        for j, (p2, tt) in enumerate(zip(path_b, _path_frames(path_b)[0])):
            za = ground(*p2) + .1
            col = AD_COLS[j % len(AD_COLS)]
            a2 = (p2[0] - tt[0] * 2.3, p2[1] - tt[1] * 2.3, za)
            b2 = (p2[0] + tt[0] * 2.3, p2[1] + tt[1] * 2.3, za)
            m.quad("flat", a2, b2, (b2[0], b2[1], za + .85), (a2[0], a2[1], za + .85), col)
            m.quad("flat", b2, a2, (a2[0], a2[1], za + .85), (b2[0], b2[1], za + .85), col)

    # ---- canopy over the stand: path 7 m inside the kerb; positive side =
    # outwards (towards the pitch, low edge), negative = towards the back wall
    path = _arc_path(ring, edges, 10, 14, 6.2, subdiv=2 if lod == 0 else 1)
    prof = [(-3.6, 1.15), (-2.0, .85), (-.4, .55), (1.4, .25), (3.0, 0.0)]
    canopy(m, path, 5.0, prof, roof_col, lod)
    if lod == 0:
        # columns under the back edge
        T, L = _path_frames(path)
        for p2, tt, ll in zip(path[1:-1], T[1:-1], L[1:-1]):
            q = np.asarray(p2) - ll * 3.3
            g = ground(*q)
            m.box("concrete", (q[0], q[1], g + 3.05), (.32, .32, 6.1),
                  math.degrees(math.atan2(tt[1], tt[0])), "#b1ada2")

    # ---- main gate: posts, open leaves, name sign above
    e = edges[GATE_E]
    p2, q2 = np.asarray(ring[GATE_E], float), np.asarray(ring[(GATE_E + 1) % len(ring)], float)
    mid = (p2 + q2) / 2
    L = float(np.hypot(*(q2 - p2)))
    t = (q2 - p2) / L
    n_out = np.array([t[1], -t[0]])
    if np.dot(n_out, e["normal"]) < 0:
        n_out = -n_out
    gmid = ground(*mid)
    ang = math.degrees(math.atan2(t[1], t[0]))
    # two solid concrete piers + steel lintel so the sign never reads as floating
    for s in (-1, 1):
        pt = mid + t * s * (GATE_W / 2 + .35)
        m.box("concrete", (pt[0], pt[1], gmid + 1.7), (.55, .55, 3.4), ang, "#b3afa4")
        pt2 = mid + t * s * (GATE_W / 2 + .15)
        m.box("metal_dark", (pt2[0], pt2[1], gmid + 1.6), (.14, .14, 3.2), 0, POST)
    m.box("metal_dark", (mid[0], mid[1], gmid + 2.78), (GATE_W + 1.3, .18, .16), ang, "#6d6a63")
    # sign board across the gate
    txt = "СТАДИОН ЮНАК"
    h = .9
    tw = text_width(txt, h)
    bw2 = tw + 1.6
    zb = gmid + 3.15
    m.box("flat", (mid[0], mid[1], zb + h / 2 + .15), (bw2, .22, h + .8), ang, BOARD)
    if lod == 0:
        w = __import__("ks").Wall(ring[GATE_E], ring[(GATE_E + 1) % len(ring)], zb, zb + 1)
        # letters on the OUTSIDE face: wall from q->p would face inward, so use
        # a wall along t starting before the text
        w2 = __import__("ks").Wall(mid - t * bw2 / 2 + n_out * .12, mid + t * bw2 / 2 + n_out * .12, zb, zb + 1)
        block_text(m, w2, .8, .1, txt, h, LETTER, n=.02, depth=.10)

    # ---- Park Centar pavilion (underground ice rink / cinema entrance) on edge PAV_E
    p3, q3 = np.asarray(ring[PAV_E], float), np.asarray(ring[(PAV_E + 1) % len(ring)], float)
    mid3 = (p3 + q3) / 2
    L3 = float(np.hypot(*(q3 - p3)))
    t3 = (q3 - p3) / L3
    n3 = np.array([t3[1], -t3[0]])
    if np.dot(n3, edges[PAV_E]["normal"]) < 0:
        n3 = -n3
    g3 = ground(*mid3)
    ang3 = math.degrees(math.atan2(t3[1], t3[0]))
    ctr = mid3 - n3 * 2.6
    m.box("concrete", (ctr[0], ctr[1], g3 + 1.7), (7.0, 4.4, 3.4), ang3, PAV_W)
    # flat roof slab with a small parapet
    m.box("concrete", (ctr[0], ctr[1], g3 + 3.5), (7.5, 4.9, .22), ang3, "#a9a59a")
    # glass front facing out
    fp = ctr + n3 * 2.22
    m.quad("glass_shop", (fp[0] - t3[1] * 2.6, fp[1] + t3[0] * 2.6, g3 + .1),
           (fp[0] + t3[1] * 2.6, fp[1] - t3[0] * 2.6, g3 + .1),
           (fp[0] + t3[1] * 2.6, fp[1] - t3[0] * 2.6, g3 + 2.5),
           (fp[0] - t3[1] * 2.6, fp[1] + t3[0] * 2.6, g3 + 2.5), GLASS)
    # steps down in front + small sign
    sp = ctr + n3 * 3.1
    m.box("concrete", (sp[0], sp[1], g3 + .12), (5.0, 1.6, .24), ang3, "#b9b5aa")
    m.box("flat", (ctr[0] + n3[0] * 2.3, ctr[1] + n3[1] * 2.3, g3 + 2.95), (4.6, .18, .7), ang3, BOARD)
    if lod == 0:
        w3 = __import__("ks").Wall(ctr - t3 * 2.3 + n3 * 2.42, ctr + t3 * 2.3 + n3 * 2.42, g3 + 2.6, g3 + 3.6)
        block_text(m, w3, .28, .12, "ЮНАК", .55, LETTER, n=.02, depth=.08)

    # ---- floodlight masts
    for vi in MAST_V:
        pt = np.asarray(ring[vi], float)
        nrm = np.asarray(edges[vi]["normal"], float)
        q = pt - nrm * 2.6
        gz = ground(*q)
        face = math.atan2(hole_c[1] - q[1], hole_c[0] - q[0])
        if lod == 0:
            mast(m, q[0], q[1], gz, MAST_H, face, lod)
        else:
            m.tube("metal_dark", [(q[0], q[1], gz), (q[0], q[1], gz + MAST_H)], .18, sides=6, color=MAST)
            m.box("metal_dark", (q[0], q[1], gz + MAST_H + .6), (1.8, .8, 1.0),
                  math.degrees(face), "#6d6a63")