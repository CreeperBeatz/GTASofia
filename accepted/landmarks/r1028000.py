"""Национален стадион „Васил Левски" (Vasil Levski National Stadium),
bul. Evlogi i Hristo Georgievi - photos cityphotos/r1028000_1/3/4/5.jpg.

The 1924-26 stadium: an oval ring building (the data ring, 257 x 185 m) with
a cream stone facade all round and the open bowl inside (pitch + athletics
track are drawn by the ground modules). Visible parts:
  - stone facade ring, eaves ~zg+11.4: rusticated plinth, small ground-floor
    windows, tall 2nd-floor windows with hoods, attic squares, pilaster bays,
    cornice; inner wall so the bowl does not show through;
  - the monumental entrance portico on the NORTH-WEST (boulevard) arc, edge 2:
    four stone piers, an entablature with the dark letters
    "НАЦИОНАЛЕН СТАДИОН „ВАСИЛ ЛЕВСКИ"", bronze doors behind, broad steps;
  - the glass entrance hall on the WEST-SOUTH-WEST arc (edges 8..11, towards
    the parking of photo 4): concrete columns, two storeys of glass between
    spandrel bands, three big white A-frame props leaning against it, and the
    wide entrance stair with the name board;
  - the seating bowl: ten terraces draped around the hole, muted pale-blue /
    teal / blue seat bands, concrete risers, ad boards at the track;
  - a scoreboard on the west stand; four lattice floodlight masts at the
    corners (photo 1).

Params: wall_color, roof_color, accent.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString
from ks import Wall, Opening, ground

# ---- colours (sun-faded ivory stone, dark steel, muted seat blues)
STONE = "#d7d1c3"          # facade plaster-stone
STONE2 = "#c6c0b0"         # pilasters / inner face
PLINTH = "#a9a396"         # rusticated ground floor
CAP = "#b3ad9f"            # wall top
TREAD_A = "#b6c2cb"        # seats: pale blue-grey
TREAD_B = "#79a29a"        # seats: teal
TREAD_C = "#587aa6"        # seats: mid blue
RISER = "#8d897f"          # concrete step shadow
CONCOURSE = "#b9b5aa"
ADWALL = "#41546b"         # ad boards at track level
ADTOP = "#c9c6bd"
GLASS = "#49525b"
DOOR = "#46392b"           # bronze doors
LETTER = "#3c4147"         # dark letters on the entablature
HALLC = "#c9c9c3"          # glass hall concrete
MULL = "#767b81"           # mullions
MAST = "#8f8b82"
LAMP = "#d8d5c8"
DARK = "#23262b"
BOARD = "#e8e6de"          # name board by the stair
SEAT_ROWS = (TREAD_B, TREAD_B, TREAD_A, TREAD_A, TREAD_A, TREAD_A,
             TREAD_B, TREAD_B, TREAD_A, TREAD_A)
N_BAND = 10
BAND_W = 2.6               # terrace band width
BAND_RISE = 0.82
AISLE = "#c9c5ba"          # concrete aisle stairs crossing the seats
EAVES_UP = 11.4            # facade eaves above zg
HALL_UP = 13.4             # glass hall parapet above local ground
GATE_EDGES = (7, 13, 19, 24)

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
    "К": [(0, 0, 1, 7), [(1, 3.0), (1, 4.2), (5, 7), (4, 7)], [(1, 2.8), (1, 4.0), (5, 0), (4, 0)]],
    "Е": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 3, 4.6, 4), (1, 0, 5, 1)],
    "Ц": [(0, 0, 1, 7), (3.2, 0, 4.2, 7), (0, 0, 4.2, 1), (3.7, -1.5, 4.7, 0.3)],
    "„": [(0, 0, 0.55, 1.4), (0.95, 0, 1.5, 1.4)],
    "“": [(0, 5.5, 0.55, 6.9), (0.95, 5.5, 1.5, 6.9)],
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
def lattice_mast(m, x, y, gz, h, face, lod):
    """Corner floodlight mast: tapered lattice of four legs with X bracing
    (photo 1) and a tilted bank of lamps facing the pitch."""
    w0, w1 = 1.15, 0.5
    ca, sa = math.cos(face), math.sin(face)

    def pt(cx, cy, t):
        w = w0 + (w1 - w0) * t
        lx, ly = cx * w, cy * w
        return (x + lx * ca - ly * sa, y + lx * sa + ly * ca, gz + h * t)

    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    if lod == 0:
        for cx, cy in corners:
            m.tube("metal_dark", [pt(cx, cy, 0), pt(cx, cy, .5), pt(cx, cy, 1)],
                   [.17, .13, .10], sides=5, color=MAST)
        nl = 8
        for k in range(nl):
            t0, t1 = k / nl, (k + 1) / nl
            for i in range(4):
                a, b = corners[i], corners[(i + 1) % 4]
                m.tube("metal_dark", [pt(*a, t1), pt(*b, t1)], .07, sides=4, color=MAST)
                m.tube("metal_dark", [pt(*a, t0), pt(*b, t1)], .06, sides=4, color=MAST)
                m.tube("metal_dark", [pt(*b, t0), pt(*a, t1)], .06, sides=4, color=MAST)
    else:
        m.tube("metal_dark", [(x, y, gz), (x, y, gz + h)], [.7, .35], sides=6, color=MAST)
    # lamp bank at the top, facing the bowl
    hz = gz + h + 1.6
    m.box("metal_dark", (x, y, hz), (0.9, 6.4, 3.4), math.degrees(face), "#555249")
    for c in (-2.3, -.77, .77, 2.3):
        for zr in (-.8, .8):
            px, py = x + 0.55 * ca - c * sa, y + 0.55 * sa + c * ca
            m.box("metal", (px, py, hz + zr), (0.55, 1.25, 1.25), math.degrees(face), LAMP)
    m.box("metal_dark", (x, y, hz - 2.1), (2.0, 6.6, 0.2), math.degrees(face), "#6d6a63")


# ---------------------------------------------------------------- build
def build(b, m, lod, r, P):
    z0 = b.z0
    ring = [tuple(p[:2]) for p in b.ring]
    hole = [tuple(p[:2]) for p in (b.holes or [[]])[0]]
    edges = b.edges
    color = P.get("wall_color") or STONE
    zg = b.zg
    z1 = zg + EAVES_UP
    R, H = Polygon(ring), Polygon(hole)
    hc = np.asarray(H.centroid.coords[0])

    if lod == 2:
        m.prism("flat", ring, z0, z1, [hole], top=True, color=color)
        for a in (50, 130, 230, 310):
            q = hc + np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]) * 112
            m.box("flat", (q[0], q[1], ground(*q) + 23), (1.2, 1.2, 46), a, MAST)
        return

    # ---- facade ring, one wall per outline edge
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        w = Wall(p, q, z0, z1)
        L = w.L
        gmid = ground((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        gv = gmid - z0
        hall = 8 <= i <= 11
        openings = []
        if i in GATE_EDGES:                       # dark service gates
            openings.append(Opening(L / 2 - 1.8, gv + .05, 3.6, 3.4, depth=.3))
        m.wall("stone", w, openings, color=color)
        if i in GATE_EDGES:
            m.panel("flat", w, L / 2 - 1.7, gv + .1, 3.4, 3.2, -.28, DARK)
        if lod == 1:
            if hall:
                m.panel("glass_shop", w, .4, gv + 1.4, L - .8, HALL_UP - 2.2, .04, GLASS)
            continue
        # inner face, pushed 0.7 m into the building so it cannot z-fight,
        # + a top cap closing the 0.7 m wall thickness
        nrm = np.asarray(edges[i]["normal"], float)
        pi, qi = p - nrm * .7, q - nrm * .7
        wi = Wall(qi, pi, z0, z1 - .05)
        m.wall("concrete", wi, [], color=STONE2)
        a, bq = w.at(0, w.H, 0), w.at(L, w.H, 0)
        a2, b2 = w.at(0, w.H, -.72), w.at(L, w.H, -.72)
        m.quad("concrete", (a2[0], a2[1], z1 + .02), (b2[0], b2[1], z1 + .02),
               (bq[0], bq[1], z1 + .02), (a[0], a[1], z1 + .02), CAP)
        # plinth
        m.block("stone", w, 0, 0, L, min(gv + 1.25, w.H - .1), 0, .12, PLINTH)
        # cornice
        m.block("stone", w, 0, w.H - .75, L, .75, 0, .3, STONE2)

        if hall:
            # ---- glass entrance hall: columns, glass, spandrels
            top = gv + HALL_UP
            m.block("concrete", w, 0, top - z0 - .55, L, .55, 0, .5, HALLC)   # parapet
            n_b = max(2, round(L / 4.6))
            for k in range(n_b + 1):
                u = min(max(k * L / n_b, .22), L - .22)
                m.block("concrete", w, u - .24, gv + .1, .48, top - gmid - .7, 0, .55, HALLC)
            for v0 in (gv + 1.15, gv + 4.35, gv + 7.55):
                m.block("concrete", w, 0, v0 - z0, L, .85, 0, .38, HALLC)     # spandrels
            for k in range(n_b):
                u0, u1 = k * L / n_b + .3, (k + 1) * L / n_b - .3
                for v0 in (gv + 2.0, gv + 5.2, gv + 8.4):
                    m.panel("glass", w, u0, v0 - z0, u1 - u0, 2.3, -.06, GLASS)
                    m.block("metal_dark", w, u0 - .06, v0 - z0 - .06, .1, 2.42, -.02, .06, MULL)
                    m.block("metal_dark", w, u1 - .04, v0 - z0 - .06, .1, 2.42, -.02, .06, MULL)
            m.panel("flat", w, .3, gv + .1, L - .6, HALL_UP - 1.2, -1.6, DARK)  # interior dark
        else:
            # ---- stone facade: pilaster bays, windows, hoods
            n_p = max(1, round(L / 6.2))
            for k in range(n_p):
                u = (k + .5) * L / n_p
                if i in GATE_EDGES and abs(u - L / 2) < 3.2:
                    continue
                # pilaster between bays
                up = k * L / n_p
                m.block("stone", w, up - .42, gv + 1.25, .84, w.H - 2.15, 0, .16, STONE2)
                # ground-floor small window
                m.panel("glass", w, u - .6, gv + 2.3 - z0, 1.2, 1.5, .03, GLASS)
                m.block("stone", w, u - .72, gv + 2.18 - z0, 1.44, .14, 0, .1, STONE2)
                m.block("stone", w, u - .72, gv + 3.8 - z0, 1.44, .14, 0, .1, STONE2)
                # tall 2nd-floor window with hood
                m.panel("glass", w, u - .9, gv + 5.3 - z0, 1.8, 3.0, .03, GLASS)
                m.block("stone", w, u - 1.04, gv + 5.16 - z0, 2.08, .16, 0, .12, STONE2)
                m.block("stone", w, u - 1.16, gv + 8.42 - z0, 2.32, .2, 0, .3, STONE2)
                # attic square
                if w.H - (gv + 9.3) > 1.4:
                    m.panel("glass", w, u - .45, gv + 9.4 - z0, .9, 1.1, .03, GLASS)

    # ---- monumental portico on the boulevard facade (edge 2, L = 24 m)
    if lod < 2:
        w = Wall(ring[2], ring[3], z0, z1)
        L = w.L
        gmid = ground((ring[2][0] + ring[3][0]) / 2, (ring[2][1] + ring[3][1]) / 2)
        gv = gmid - z0
        u0 = L / 2 - 10.0
        # platform + two steps down to the pavement
        m.block("concrete", w, u0 - 1.0, gv - .02, 22.0, .40, 0, 3.6, CONCOURSE)
        m.block("concrete", w, u0 - 1.6, gv - .16, 23.2, .16, 0, 4.4, CONCOURSE)
        # bronze doors set on the facade between the piers
        for du in (-3.6, 0, 3.6):
            m.block("stone", w, L / 2 + du - 1.7, gv + .35, 3.4, 4.1, 0, .14, STONE2)
            m.panel("door", w, L / 2 + du - 1.45, gv + .40, 2.9, 3.7, .16, DOOR)
        # four stone piers carrying the entablature
        for du in (-8.6, -3.6, 3.6, 8.6):
            m.block("stone", w, L / 2 + du - .85, gv + .35, 1.7, 5.75, 0, 2.6, color)
            m.block("stone", w, L / 2 + du - 1.05, gv + .35, 2.1, .55, 0, 2.8, PLINTH)
            m.block("stone", w, L / 2 + du - 1.05, gv + 5.7, 2.1, .4, 0, 2.8, STONE2)
        # entablature with the dark block letters, then the attic up to the eaves
        m.block("stone", w, u0, gv + 6.1, 22.0, 1.9, 0, 2.7, color)
        m.block("stone", w, u0 - .3, gv + 8.0, 22.6, .35, 0, 2.85, STONE2)
        m.block("stone", w, u0 + .8, gv + 8.35, 20.4, w.H - gv - 8.35, 0, 2.2, color)
        txt = "НАЦИОНАЛЕН СТАДИОН „ВАСИЛ ЛЕВСКИ“"
        h = .72
        tw = text_width(txt, h)
        block_text(m, w, L / 2 - tw / 2, gv + 6.55, txt, h, LETTER, 2.72, depth=.09)

    # ---- glass-hall A-frame props + entrance stair (west-south-west arc)
    if lod < 2:
        for i in (9, 10, 11):
            p, q = ring[i], ring[(i + 1) % len(ring)]
            mid = np.asarray([(p[0] + q[0]) / 2, (p[1] + q[1]) / 2])
            nrm = np.asarray(edges[i]["normal"], float)
            tang = np.array([-nrm[1], nrm[0]])
            gz = ground(*mid)
            apex = mid + nrm * .8
            for s in (-4.6, 4.6):
                foot = mid + tang * s + nrm * 4.2
                m.tube("concrete", [(foot[0], foot[1], gz - .2), (apex[0], apex[1], gz + 15.2)],
                       [.55, .42], sides=8, color=HALLC)
            # horizontal tie across the legs at mid height
            tz = 7.5 / 15.2
            toff = 4.2 + (.8 - 4.2) * tz
            tsp = 4.6 * (1 - tz)
            ta = mid + tang * tsp + nrm * toff
            tb = mid - tang * tsp + nrm * toff
            m.tube("concrete", [(ta[0], ta[1], gz + 7.5), (tb[0], tb[1], gz + 7.5)],
                   .28, sides=6, color=HALLC)
        # entrance stair on edge 10, in front of the hall glass
        i = 10
        w = Wall(ring[i], ring[(i + 1) % len(ring)], z0, z1)
        L = w.L
        gmid = ground((ring[i][0] + ring[i + 1][0]) / 2, (ring[i][1] + ring[i + 1][1]) / 2)
        gv = gmid - z0
        m.block("concrete", w, L / 2 - 6.5, gv - .02, 13, .42, 0, 3.8, CONCOURSE)
        m.block("concrete", w, L / 2 - 7.1, gv - .16, 14.2, .16, 0, 4.6, CONCOURSE)
        m.panel("door", w, L / 2 - 2.2, gv + .42, 4.4, 3.3, .10, GLASS)
        m.block("metal_dark", w, L / 2 - 2.35, gv + .42, .15, 3.45, .06, .18, MULL)
        m.block("metal_dark", w, L / 2 + 2.2, gv + .42, .15, 3.45, .06, .18, MULL)
        m.block("metal_dark", w, L / 2 - 2.35, gv + 3.72, 4.7, .15, .06, .18, MULL)
        txt = "НАЦИОНАЛЕН СТАДИОН „ВАСИЛ ЛЕВСКИ“"
        h = .42
        tw = text_width(txt, h)
        m.block("flat", w, L / 2 - tw / 2 - .5, gv + 4.3, tw + 1.0, h + .5, .1, .24, BOARD)
        block_text(m, w, L / 2 - tw / 2, gv + 4.5, txt, h, "#2c4f7c", .26, depth=.06)

    # ---- seating bowl: terraces around the hole
    res = 3 if lod == 0 else 1
    step = 4 if lod == 0 else 8
    for k in range(1, N_BAND + 1):
        gk = H.buffer(k * BAND_W, resolution=res).intersection(R)
        inner = H.buffer((k - 1) * BAND_W, resolution=res) if k > 1 else H
        tread = gk.difference(inner)
        if tread.is_empty:
            continue
        dz = .55 + (k - 1) * BAND_RISE
        m.drape("flat", tread, dz, step, SEAT_ROWS[k - 1])
        if lod == 1:
            continue
        # riser at the inner edge of this band
        gi = inner.intersection(R)
        if gi.is_empty or gi.geom_type != "Polygon":
            continue
        h_prev = .55 + (k - 2) * BAND_RISE if k > 1 else .05
        ring_line = R.boundary
        cs = list(gi.exterior.coords)
        for a, bq in zip(cs, cs[1:]):
            pa, pb = np.asarray(a), np.asarray(bq)
            if shapely.Point(pa).distance(ring_line) < .3 and shapely.Point(pb).distance(ring_line) < .3:
                continue
            za, zb = ground(*pa) + h_prev, ground(*pb) + h_prev
            zc, zd = ground(*pb) + dz, ground(*pa) + dz
            inward = hc - (pa + pb) / 2
            nrm = np.cross(np.array([pb[0] - pa[0], pb[1] - pa[1], 0.0]),
                           np.array([0.0, 0.0, zd - za]))
            if nrm[0] * inward[0] + nrm[1] * inward[1] < 0:
                m.quad("concrete", (*pa, za), (*pb, zb), (*pb, zc), (*pa, zd), RISER)
            else:
                m.quad("concrete", (*pb, zb), (*pa, za), (*pa, zd), (*pb, zc), RISER)
    # ---- concrete aisle stairs crossing the terraces (light strips, photo 1)
    if lod == 0:
        for adeg in range(0, 360, 12):
            d = np.array([math.cos(math.radians(adeg)), math.sin(math.radians(adeg))])
            hit = H.boundary.intersection(LineString([hc, hc + d * 200]))
            if hit.is_empty:
                continue
            geoms = hit.geoms if hit.geom_type.startswith("Multi") else [hit]
            rh = min(math.hypot(g.coords[0][0] - hc[0], g.coords[0][1] - hc[1]) for g in geoms)
            perp = np.array([-d[1], d[0]])
            row = []
            for t in np.arange(rh + 1.2, rh + 25.0, 1.0):
                c = hc + d * t
                z = ground(*c) + .55 + min(t - rh, 26.0) / BAND_W * BAND_RISE
                row.append((c[0] + perp[0] * .65, c[1] + perp[1] * .65, z,
                            c[0] - perp[0] * .65, c[1] - perp[1] * .65, z))
            for (ax, ay, az, bx, by, bz), (cx2, cy2, cz2, dx2, dy2, dz2) in zip(row, row[1:]):
                m.quad("concrete", (ax, ay, az), (bx, by, bz), (dx2, dy2, dz2), (cx2, cy2, cz2), AISLE)
    # concourse behind the top terrace, up to the facade
    top_band = R.difference(H.buffer(N_BAND * BAND_W + .1, resolution=res))
    if not top_band.is_empty:
        m.drape("concrete", top_band, .55 + (N_BAND - 1) * BAND_RISE + .1, step, CONCOURSE)
    # ad boards at track level around the hole
    cs = list(H.exterior.coords)
    for a, bq in zip(cs, cs[1:]):
        pa, pb = np.asarray(a), np.asarray(bq)
        za, zb = ground(*pa), ground(*pb)
        zc, zd = za + 1.05, zb + 1.05
        nrm = np.cross(np.array([pb[0] - pa[0], pb[1] - pa[1], 0.0]), np.array([0.0, 0.0, 1.0]))
        inward = hc - (pa + pb) / 2
        if nrm[0] * inward[0] + nrm[1] * inward[1] < 0:
            m.quad("flat", (*pa, za + .02), (*pb, zb + .02), (*pb, zc), (*pa, zd), ADWALL)
            m.quad("flat", (*pa, zd), (*pb, zc), (*pb, zc + .1), (*pa, zd + .1), ADTOP)
        else:
            m.quad("flat", (*pb, zb + .02), (*pa, za + .02), (*pa, zd), (*pb, zc), ADWALL)
            m.quad("flat", (*pb, zc), (*pa, zd), (*pa, zd + .1), (*pb, zc + .1), ADTOP)

    # ---- scoreboard on the west stand, against the inner facade
    az = math.radians(196)
    d = np.array([math.cos(az), math.sin(az)])
    hit = R.boundary.intersection(LineString([hc, hc + d * 200]))
    pt = np.asarray(hit.coords[0])
    sb = pt - d * 1.6
    nf = -d                                   # the screen faces the bowl
    yaw = math.degrees(math.atan2(nf[1], nf[0]))
    tang = np.array([-d[1], d[0]])
    gzb = ground(*sb)
    for s in (-4.5, 4.5):
        c = sb + tang * s + d * .5
        m.tube("metal_dark", [(c[0], c[1], gzb + 5), (c[0], c[1], gzb + 15.5)],
               .35, sides=6, color="#555249")
    m.box("metal_dark", (sb[0], sb[1], gzb + 13.2), (0.8, 13.5, 6.0), yaw, "#2e3238")
    c = sb + nf * .5
    m.box("flat", (c[0], c[1], gzb + 13.2), (0.1, 12.6, 5.2), yaw, "#1c2733")

    # ---- four lattice floodlight masts at the corners, above the stands
    for a in (50, 130, 230, 310):
        q = hc + np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]) * 112
        gz = ground(*q)
        face = math.atan2(hc[1] - q[1], hc[0] - q[0])
        lattice_mast(m, q[0], q[1], gz, 44.0, face, lod)