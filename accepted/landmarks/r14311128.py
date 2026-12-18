"""Стадион Славия (Slavia Stadium), Красно село / Ovcha kupel.

A football stadium: an outer concrete facade ring around the whole footprint
(the data ring) with an open bowl inside (the pitch itself is drawn by the
ground modules). Visible parts:
  - facade ring, eaves ~19.5 m, sun-faded concrete, pilasters, concourse
    window strip, parapet, gates with canopies;
  - the main stand on the NORTH arc: a big curved cantilever canopy (white
    top, dark curved fascia, dark soffit) rising above the facade - the
    recognisable silhouette of Slavia's tribune;
  - a lower covered stand on the south arc;
  - stepped concrete terraces draped on the terrain around the pitch,
    ad boards at pitch level;
  - four corner floodlight masts.

Params: wall_color, roof_color, accent.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon
from ks import Wall, Opening, ground

# ---- colours (muted, sun-faded concrete; dark steel roof edge)
CONC = "#c6c2b8"          # facade
CONC2 = "#b4b0a6"         # pilasters / inner face
PARAPET = "#a6a29a"
CAP = "#8f8c86"           # wall top cap
TREAD = "#d8d5cc"         # seat banks: weathered white (Slavia's seats are white)
TREAD2 = "#cbc7bc"        # a hair darker, for subtle row texture (NOT navy -
                          # bold navy/white alternation read as track lanes)
RISER = "#87837a"         # concrete step shadow: darker so the bowl reads stepped
RISER2 = "#9b978d"
ADWALL = "#33465c"        # ad boards at pitch level
ADTOP = "#d9d6cd"
ROOFW = "#e6e4dc"         # canopy top (white, weathered)
SOFFIT = "#54585d"        # dark soffit under the canopy
FASCIA = "#3a3e44"        # dark curved fascia edge
MAST = "#9a968d"
LAMP = "#d8d5c8"
DARK = "#212429"
BOARD = "#e9e7df"         # name board
LETTER = "#274a72"        # dark blue letters
GATE_W = 5.0              # gate width
GATE_H = 3.6
MAIN_EDGE = 18            # edge index of the main gate (north)

Z1F = 21.0                # facade eaves (sides / back of house)
Z1_MAIN = 26.0            # main-stand (north arc) rear wall - the roof caps it
MAIN_EDGES = set(range(15, 21))   # edges 15..20 = vertices 15..21, under the canopy
N_BAND = 8                # terrace bands
BAND_W = 2.5              # band width (m)
BAND_RISE = 0.8

# ---------------------------------------------------------------- block letters
GLYPHS = {
    "С": [(0, 6, 5, 7), (0, 1, 1, 6), (0, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 6)],
    "А": [(0, 0, 1, 6), (4, 0, 5, 6), (1, 6, 4, 7), (1, 3, 4, 4)],
    "Д": [(0, 6, 5, 7), (0, 2, 1, 6), (4, 2, 5, 6), (0, 1, 5, 2), (0, 0, 1, 1), (4, 0, 5, 1)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 5.6), (2, 6.9), (4, 1.4), (3, 0.1)]],
    "О": [(0, 6, 5, 7), (0, 0, 5, 1), (0, 1, 1, 6), (4, 1, 5, 6)],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Л": [(0, 6, 5, 7), (0, 0, 1, 6), (4, 0, 5, 6)],
    "В": [(0, 0, 1, 7), (1, 6, 4, 7), (1, 3, 4, 4), (1, 0, 4, 1), (4, 4, 5, 6), (4, 1, 5, 3)],
    "Я": [(4, 0, 5, 7), (1, 6, 4, 7), (0, 4, 1, 6), (1, 3, 4, 4),
          [(0, 0), (1.1, 0), (2.1, 3), (1, 3)]],
    "З": [(0, 6, 5, 7), (4, 4, 5, 6), (0, 3, 5, 4), (4, 1, 5, 3), (0, 0, 5, 1)],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 7), (2, 7), (3, 2.5), (2, 2.5)],
          [(3, 7), (4, 7), (3, 2.5), (2, 2.5)]],
    "П": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7)],
    "Ъ": [(0, 5.0, 0.6, 6.4), (0, 4.4, 1.4, 5.0), (1.9, 0, 2.7, 7), (4.1, 0, 4.9, 7), (2.7, 6.3, 4.1, 7)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 4, 5, 6), (1, 3, 4, 4)],
    "К": [(0, 0, 1, 7), [(1, 3.0), (1, 4.2), (5, 7), (4, 7)], [(1, 2.8), (1, 4.0), (5, 0), (4, 0)]],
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
    for i in range(1, n - 1):                       # front (faces out)
        m.tri(mat, np.array([out[0], out[i], out[i + 1]]), None, color)
    for i in range(1, n - 1):                       # back (faces in)
        m.tri(mat, np.array([inn[0], inn[i + 1], inn[i]]), None, color)
    for i in range(n):                              # sides, oriented outward
        j = (i + 1) % n
        ao, bo, ai, bi = np.array(out[i]), np.array(out[j]), np.array(inn[i]), np.array(inn[j])
        du, dv = q[j][0] - q[i][0], q[j][1] - q[i][1]
        L = math.hypot(du, dv) or 1.0
        du, dv = dv / L, -du / L                    # right of travel = outward for a CCW polygon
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
    s = h / 7.0
    return len(text) * ADV * s


# ---------------------------------------------------------------- helpers
def _arc_path(ring, edges, i0, i1, inset, subdiv=2):
    """Polyline along the ring from vertex i0..i1, pushed `inset` metres
    inwards, with midpoints added. Travels i1 -> i0 (west to east on the
    north arc) so that 'left of travel' is towards the facade."""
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
    """Tangent and left-of-travel lateral for each path point."""
    n = len(path)
    P = [np.asarray(p, float) for p in path]
    T, L = [], []
    for i in range(n):
        t = P[min(n - 1, i + 1)] - P[max(0, i - 1)]
        t = t / (np.linalg.norm(t) or 1)
        T.append(t)
        L.append(np.array([-t[1], t[0]]))
    return T, L


def canopy(m, path, zbase, prof, top_col, lod, ribs=False):
    """Curved cantilever canopy swept along path: white curved top, dark
    soffit 0.4 m below, dark fascia band down the front edge."""
    m.sweep("roof_metal", prof[::-1], path, zbase, color=top_col)
    m.sweep("metal_dark", [(a, b - .4) for a, b in prof][::-1], path, zbase, color=SOFFIT)
    if lod == 0:
        f0 = prof[0]
        m.sweep("metal_dark", [(f0[0], f0[1] + .06), (f0[0], f0[1] - 1.5)], path, zbase, color=FASCIA)
        b0 = prof[-1]   # dark trim along the BACK (wall-side) edge so the roof
        m.sweep("metal_dark", [(b0[0] + .06, b0[1] + .05), (b0[0] + .06, b0[1] - 1.3)],
                 path, zbase, color=FASCIA)   # reads as a trimmed shell from outside
        if ribs:
            # dark curved fins hanging below the roof, like the real tribune
            T, L = _path_frames(path)
            for p, t, lat in zip(path, T, L):
                for off in (.12, -.12):
                    base = np.asarray(p) + t * off
                    for (s0, u0), (s1, u1) in zip(prof, prof[1:]):
                        a = base + lat * s0
                        b = base + lat * s1
                        za, zb = zbase + u0 - .05, zbase + u1 - .05
                        q = [(a[0], a[1], za), (b[0], b[1], zb),
                             (b[0], b[1], zb - .8), (a[0], a[1], za - .8)]
                        m.tri("metal_dark",
                              np.array([q[0], q[1], q[2], q[0], q[2], q[3]]), None, "#43474d")


def mast(m, x, y, gz, h=32.0, face=0.0):
    """Corner floodlight mast: a substantial tapered pole carrying a tilted
    bank of lamps that faces `face` (radians) towards the pitch. The old thin
    single stick + 3-lamp row vanished against the sky."""
    m.tube("metal_dark", [(x, y, gz - .2), (x, y, gz + h)], [.62, .30], sides=8, color=MAST)
    ca, sa = math.cos(face), math.sin(face)

    def W(fwd, side):                              # local (fwd, side) -> world xy
        return (x + fwd * ca - side * sa, y + fwd * sa + side * ca)

    hz = gz + h + 1.5
    # dark frame the lamps sit on (thin fore-aft, wide across, tall)
    m.box("metal_dark", (x, y, hz), (.7, 5.4, 3.0), face, "#555249")
    # 4 x 2 bank of lamps pushed to the pitch-facing side
    for c in (-1.95, -.65, .65, 1.95):
        for zr in (-.7, .7):
            px, py = W(.45, c)
            m.box("metal", (px, py, hz + zr), (.5, 1.1, 1.1), face, LAMP)
    # maintenance platform under the bank
    m.box("metal_dark", (x, y, hz - 1.8), (1.7, 5.6, .2), face, "#6d6a63")


# ---------------------------------------------------------------- build
def build(b, m, lod, r, P):
    z0 = b.z0
    ring = [tuple(p[:2]) for p in b.ring]
    hole = [tuple(p[:2]) for p in (b.holes or [[]])[0]]
    edges = b.edges
    color = P.get("wall_color") or CONC
    z1 = Z1F

    if lod == 2:
        m.prism("flat", ring, z0, z1, [hole], top=True, color=color)
        return

    R = Polygon(ring)
    H = Polygon(hole)
    hole_c = np.asarray(H.centroid.coords[0])

    # ---- facade ring, one wall per outline edge
    gates = {MAIN_EDGE: 7.0, 4: GATE_W, 11: GATE_W, 15: GATE_W, 1: 4.0}
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        e = edges[i]
        z1e = Z1_MAIN if i in MAIN_EDGES else z1
        w = Wall(p, q, z0, z1e)
        L = w.L
        gm = np.asarray([(p[0] + q[0]) / 2, (p[1] + q[1]) / 2])
        gmid = ground(*gm)
        openings = []
        gw = gates.get(i)
        if gw:
            u0 = L / 2 - gw / 2
            openings.append(Opening(u0, gmid - z0, gw, GATE_H, depth=.3))
        m.wall("concrete", w, openings, color=color)
        if gw:  # dark interior behind the gate + frame + canopy
            u0 = L / 2 - gw / 2
            m.panel("flat", w, u0 - .1, gmid - z0 - .2, gw + .2, GATE_H + .3, -.35, DARK)
            if lod < 2:
                m.block("concrete", w, u0 - .45, gmid - z0, .45, GATE_H + .5, 0, .18, PARAPET)
                m.block("concrete", w, u0 + gw, gmid - z0, .45, GATE_H + .5, 0, .18, PARAPET)
                m.block("concrete", w, u0 - .8, gmid - z0 + GATE_H, gw + 1.6, .18, 0, 1.3, PARAPET)
                m.block("concrete", w, u0 - .8, gmid - z0 + GATE_H + .18, gw + 1.6, .5, 1.2, 1.34, color)
        if lod == 1:
            continue
        # inner face (so the bowl does not show through from above)
        wi = Wall(q, p, z0, z1e)
        m.wall("concrete", wi, [], color=CONC2)
        # wall-top cap
        nin = 1.0
        a = w.at(0, w.H, 0); bq = w.at(L, w.H, 0)
        a2 = w.at(0, w.H, -nin); b2 = w.at(L, w.H, -nin)
        m.quad("concrete", (a2[0], a2[1], z1e + .02), (b2[0], b2[1], z1e + .02),
               (bq[0], bq[1], z1e + .02), (a[0], a[1], z1e + .02), CAP)
        # parapet band
        m.block("concrete", w, 0, w.H - .9, L, .9, 0, .14, PARAPET)
        # pilasters
        n_p = max(1, round(L / 9.5))
        for k in range(n_p):
            u = (k + .5) * L / n_p
            if gw and abs(u - L / 2) < gw / 2 + 1.2:
                continue
            m.block("concrete", w, u - .35, gmid - z0 + .1, .7, (w.H - 1.0) - (gmid - z0 + .1), 0, .12, CONC2)
        # concourse window strip: one continuous band at a constant height
        if L > 8 and not (i == 0):
            n_w = max(1, round(L / 6.5))
            v0 = 16.0 - z0
            for k in range(n_w):
                u = (k + .5) * L / n_w
                if gw and abs(u - L / 2) < gw / 2 + 1.6:
                    continue
                m.panel("glass", w, u - 1.1, v0, 2.2, 1.2, .04, "#4c565e")

    # ---- main gate name sign
    if lod < 2:
        w = Wall(ring[MAIN_EDGE], ring[(MAIN_EDGE + 1) % len(ring)], z0, z1)
        L = w.L
        gmid = ground((ring[MAIN_EDGE][0] + ring[(MAIN_EDGE + 1) % len(ring)][0]) / 2,
                      (ring[MAIN_EDGE][1] + ring[(MAIN_EDGE + 1) % len(ring)][1]) / 2)
        txt = "СТАДИОН СЛАВИЯ"
        h = 1.35
        tw = text_width(txt, h)
        vb = gmid - z0 + GATE_H + .9
        m.block("flat", w, L / 2 - tw / 2 - .7, vb - .35, tw + 1.4, h + .7, 0, .28, LETTER)
        block_text(m, w, L / 2 - tw / 2, vb, txt, h, "#eceae2", .30, depth=.12)

    # ---- terraces around the pitch
    res = 3 if lod == 0 else 1
    bands = []
    for k in range(1, N_BAND + 1):
        gk = H.buffer(k * BAND_W, resolution=res).intersection(R)
        bands.append(gk)
    for k, gk in enumerate(bands):
        dz = .9 + k * BAND_RISE
        inner = H.buffer(k * BAND_W, resolution=res) if k else H
        tread = gk.difference(inner)
        if tread.is_empty:
            continue
        m.drape("concrete", tread, dz, 4 if lod == 0 else 8, TREAD if k % 2 else TREAD2)
        if lod == 1:
            continue
        # riser at the inner edge of this band
        gi = inner.intersection(R)
        h_prev = .9 + (k - 1) * BAND_RISE if k else .05
        if gi.is_empty or gi.geom_type != "Polygon":
            continue
        ring_line = R.boundary
        cs = list(gi.exterior.coords)
        for a, bq in zip(cs, cs[1:]):
            pa, pb = np.asarray(a), np.asarray(bq)
            if shapely.Point(pa).distance(ring_line) < .3 and shapely.Point(pb).distance(ring_line) < .3:
                continue
            za, zb = ground(*pa) + h_prev, ground(*pb) + h_prev
            zc, zd = ground(*pb) + dz, ground(*pa) + dz
            inward = hole_c - (pa + pb) / 2
            # orient quad so its normal points into the bowl
            nrm = np.cross(np.array([pb[0] - pa[0], pb[1] - pa[1], 0.0]),
                           np.array([0.0, 0.0, zd - za]))
            if nrm[0] * inward[0] + nrm[1] * inward[1] < 0:
                m.quad("concrete", (*pa, za), (*pb, zb), (*pb, zc), (*pa, zd), RISER)
            else:
                m.quad("concrete", (*pb, zb), (*pa, za), (*pa, zd), (*pb, zc), RISER)
    # ad boards at pitch level around the hole
    cs = list(H.exterior.coords)
    for a, bq in zip(cs, cs[1:]):
        pa, pb = np.asarray(a), np.asarray(bq)
        za, zb = ground(*pa), ground(*pb)
        zc, zd = za + 1.05, zb + 1.05
        nrm = np.cross(np.array([pb[0] - pa[0], pb[1] - pa[1], 0.0]), np.array([0.0, 0.0, 1.0]))
        inward = hole_c - (pa + pb) / 2
        if nrm[0] * inward[0] + nrm[1] * inward[1] < 0:
            m.quad("flat", (*pa, za + .02), (*pb, zb + .02), (*pb, zc), (*pa, zd), ADWALL)
            m.quad("flat", (*pa, zd), (*pb, zc), (*pb, zc + .1), (*pa, zd + .1), ADTOP)
        else:
            m.quad("flat", (*pb, zb + .02), (*pa, za + .02), (*pa, zd), (*pb, zc), ADWALL)
            m.quad("flat", (*pb, zc), (*pa, zd), (*pa, zd + .1), (*pb, zc + .1), ADTOP)

    # ---- main stand canopy (north arc, vertices 15..21): a tall curved shell
    # that rises ABOVE the 26 m rear wall (front edge 24.5, back 28.5) - the
    # recognisable Slavia tribune silhouette, visible from the street as a
    # white band towering over the facade. Path sits 4 m inside the ring so
    # side +4.2 caps the wall; side -9 reaches ~6 m past the pitch edge.
    path = _arc_path(ring, edges, 15, 21, 4.0, subdiv=2 if lod == 0 else 1)
    prof = [(-9, 0.0), (-6.5, .4), (-4, 1.0), (-1.5, 1.8), (1, 2.7), (4.2, 4.0)]
    canopy(m, path, 24.5, prof, ROOFW, lod, ribs=True)
    # ---- secondary covered stand (south arc, vertices 7..12): white, lower
    if lod < 2:
        path2 = _arc_path(ring, edges, 7, 12, 7.0, subdiv=2 if lod == 0 else 1)
        prof2 = [(-9, .5), (-6, .85), (-3, 1.3), (0, 1.6), (3, 2.0), (7, 2.4)]
        canopy(m, path2, 20.4, prof2, "#e2e0d8", lod)

    # ---- floodlight masts at the four corners (just inside the ring)
    for vi in (14, 2, 17, 9):
        p = np.asarray(ring[vi], float)
        nrm = np.asarray(edges[vi]["normal"], float)
        q = p - nrm * 7.0
        gz = ground(*q)
        face = math.atan2(hole_c[1] - q[1], hole_c[0] - q[0])
        if lod == 0:
            mast(m, q[0], q[1], gz, h=32.0, face=face)
        else:
            m.tube("metal_dark", [(q[0], q[1], gz), (q[0], q[1], gz + 26)], .5, sides=6, color=MAST)
            m.box("metal_dark", (q[0], q[1], gz + 26.8), (2.6, 1.0, 1.4), face, "#6d6a63")