"""Стадион Българска армия (CSKA / Bulgarian Army Stadium), c30_11.

The OSM building is the whole stadium bowl (ring with the pitch as a hole).
From the photos (cityphotos/r18254616_1..2.jpg):
  - an oval bowl 169 x 132 m: red seats in tiers with white seat sections and
    grey aisles, a low grey parapet and rail on top;
  - a running track (terracotta) ring inside the bowl edge; the pitch itself is
    drawn by the ground module;
  - a 4 m concrete outer wall all around with the spectator entrances (dark
    recesses); the NW long side is the covered main stand (a neighbour building)
    so the tiers there stop lower;
  - four lattice floodlight masts ~30 m at the corners of the bowl;
  - the NW gate: red fascia "СТАДИОН БЪЛГАРСКА АРМИЯ" over the drive, four tall
    red/grey entrance pylons, and a concrete pier with the red-star roundel and
    a red "ЦСКА" banner.
Params: wall_color, accent (seat red), roof_color (parapet)."""
import math
import numpy as np
import shapely
from ks import Wall, ground, rng

RED = "#a2382e"        # seat red (accent)
SEAT_W = "#cfccc2"     # white seat sections
GREY = "#a7a399"       # aisles
CONC = "#b4afa3"       # outer wall, sun-faded concrete
CONC_D = "#9a958a"
PARAP = "#d3d0c6"      # parapet band
TRACK = "#9c4a38"      # running track, brick red like the photos
FLOOR = -24.0          # track/pitch level. ground() inside the ring returns the
                       # carved pit depth (~-30), so the field must not follow it.
MARK_W = "#e3e1da"     # pitch lines
DARK = "#3c3a36"
SIGN_RED = "#a72c25"
WHITE = "#e9e7df"
PYL_GREY = "#c6c1b5"

TIER_N = 13            # seating tiers
RAY_M = 128            # angular samples of the bowl
TOP_OPEN = 9.8         # tier top above local ground, open sides
TOP_MAIN = 5.8         # ... lower under the covered main stand (NW neighbour)
MAST_H = 27.0

# ---- Cyrillic block letters (glyph set in the same style as the other
# landmarks: 5x7 grid, 6 advance). Only the letters the signs need.
GL = {
    "А": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "Б": [(0, 0, 1, 7), (1, 6, 4.6, 7), (1, 3.2, 4.2, 4.2), (1, 0, 5, 1), (4, .6, 5, 2.6)],
    "Г": [(0, 0, 1, 7), (1, 6, 5, 7)],
    "Д": [(0, 1.2, 1, 7), (4, 1.2, 5, 7), (0, 6, 5, 7), (0, 0, 1.2, 1.4), (3.8, 0, 5, 1.4)],
    "И": [(0, 0, 1, 7), (4, 0, 5, 7), [(1, 0), (4, 5.2), (4, 7), (1, 1.8)]],
    "К": [(0, 0, 1, 7), [(1, 4.4), (5, 7), (4, 7), (1, 3.5)], [(1, 3.5), (1, 2.6), (4, 0), (5, 0)]],
    "Л": [(0, 6, 5, 7), (4, 0, 5, 7), [(0, 0), (1.3, 0), (2.3, 6.2), (1, 6.2)]],
    "М": [(0, 0, 1, 7), (4, 0, 5, 7), [(0.7, 7), (1.7, 7), (3.3, 2.4), (2.5, 1.8)],
          [(4.3, 7), (3.3, 7), (1.7, 2.4), (2.5, 1.8)]],
    "Н": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 3, 4, 4)],
    "О": [(0, 0, 1, 7), (4, 0, 5, 7), (1, 6, 4, 7), (1, 0, 4, 1)],
    "Р": [(0, 0, 1, 7), (1, 6, 5, 7), (4, 3, 5, 6), (1, 3, 4, 4)],
    "С": [(0, 0, 1, 7), (1, 6, 5, 7), (1, 0, 5, 1)],
    "Т": [(0, 6, 5, 7), (2, 0, 3, 7)],
    "Ъ": [(0, 6, 2.6, 7), (0, 0, 1, 7), (2.6, 0, 3.6, 7), (3.6, 6, 5, 7), (3.6, 3.2, 4.8, 4.2), (3.6, 0, 5, 1)],
    "Я": [(4, 0, 5, 7), (1.2, 6, 5, 7), (.2, 4.4, 1.2, 7), (.2, 4.4, 4.6, 5.4),
          [(1.4, 4.6), (2.6, 4.6), (1.1, 0), (0, 0)]],
    "Ц": [(0, 1.2, 1, 7), (4, 1.2, 5, 7), (0, 6, 5, 7), [(4, 1.8), (5, 1.8), (5.8, -.4), (4.8, -.4)]],
}
ADV = 6.0


def _tint(c, k):
    c = c.lstrip("#")
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


def aim_quad(m, mat, a, b, c, d, aim, color):
    """Quad whose normal is turned towards `aim` (a point the face must look at)."""
    a = np.asarray(a, float); b = np.asarray(b, float); c = np.asarray(c, float)
    n = np.cross(b - a, c - a)
    if float(np.dot(n, np.asarray(aim, float) - a)) < 0:
        m.quad(mat, a, d, c, b, color=color)
    else:
        m.quad(mat, a, b, c, d, color=color)


def sign_width(s, h):
    return sum(3.0 if ch == " " else ADV for ch in s) * h / 7.0


def sign_text(m, w, u, v, h, s, color, n=.04):
    sc = h / 7.0
    x = u
    for ch in s:
        g = GL.get(ch)
        if g:
            for st in g:
                if isinstance(st, tuple):
                    x0, y0, x1, y1 = x + st[0] * sc, v + st[1] * sc, x + st[2] * sc, v + st[3] * sc
                    m.tri("flat", [w.at(x0, y0, n), w.at(x1, y0, n), w.at(x1, y1, n), w.at(x0, y0, n),
                                   w.at(x1, y1, n), w.at(x0, y1, n)], color=color)
                else:
                    P = [tuple(p) for p in st]
                    ar = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1]
                             for i in range(len(P)))
                    if ar < 0:
                        P = P[::-1]                     # counter-clockwise in (u,v): faces out of the wall
                    Q = [w.at(x + px * sc, v + py * sc, n) for px, py in P]
                    for k in range(1, len(Q) - 1):
                        m.tri("flat", [Q[0], Q[k], Q[k + 1]], color=color)
        x += (3.0 if ch == " " else ADV) * sc
    return x - u


def disc_fan(m, w, cu, cv, rad, n, off, color):
    """Flat disc (fan of triangles) on a wall plane."""
    pts = [w.at(cu + rad * math.cos(2 * math.pi * k / n), cv + rad * math.sin(2 * math.pi * k / n), off)
           for k in range(n)]
    c = w.at(cu, cv, off)
    for k in range(n):
        m.tri("flat", [c, pts[k], pts[(k + 1) % n]], color=color)


def star(m, w, cu, cv, ro, ri, off, color):
    pts = []
    for k in range(10):
        rr = ro if k % 2 == 0 else ri
        a = math.pi / 2 + k * math.pi / 5
        pts.append(w.at(cu + rr * math.cos(a), cv + rr * math.sin(a), off))
    c = w.at(cu, cv, off)
    for k in range(10):
        m.tri("flat", [c, pts[k], pts[(k + 1) % 10]], color=color)


def bowl(m, b, M, tiers, lod, seat_red):
    """Terraced seating bowl between the pitch hole and the outer ring."""
    R = shapely.Polygon(b.ring)
    Hl = shapely.Polygon(b.holes[0])
    C = np.asarray(R.centroid.coords[0])
    outs, ins = [], []
    for k in range(M):
        a = 2 * math.pi * k / M
        d = np.array([math.cos(a), math.sin(a)])
        ray = shapely.LineString([C - d * 5, C + d * 400])
        po = shapely.get_parts(ray.intersection(R.boundary))
        pi = shapely.get_parts(ray.intersection(Hl.boundary))
        po = max(po, key=lambda g: g.distance(shapely.Point(C)))
        pi = max(pi, key=lambda g: g.distance(shapely.Point(C)))
        outs.append(np.asarray(po.coords[0]))
        ins.append(np.asarray(pi.coords[0]))
    # top height: lower under the covered main stand (the NW long side, party edge 0)
    tops = []
    for k in range(M):
        d = outs[k] - C
        d /= np.hypot(*d)
        sdir = np.array([-0.704, 0.710])      # NW
        main = float(d @ sdir)
        tops.append(TOP_MAIN + (TOP_OPEN - TOP_MAIN) * min(1.0, max(0.0, (main - .18) / .5)))
    ts = [0.04 + .96 * (k / tiers) for k in range(tiers + 1)]   # keep a 4% apron at the pitch edge
    gnd = [FLOOR] * M                      # flat bowl floor, see FLOOR comment
    Z = [[gnd[k] + .35 + (tops[k] - .35) * ((t - .04) / .96) ** 1.05 for t in ts] for k in range(M)]
    # narrow white seat blocks (like the seat patterns in the photos) + per-block
    # sun-bleach jitter, so the red never reads as one flat plastic sheet
    rr = rng(b.id, 'seat')
    wpat = rr.random()
    jit = [0.92 + .16 * rr.random() for _ in range(M)]
    quads = []
    for k in range(M):
        k2 = (k + 1) % M
        white = (k % 29) < 3 and wpat < .8 or (k % 41) < 2          # ~10% narrow blocks
        aisle = k % 16 == 0
        for i in range(tiers):
            p0 = ins[k] + (outs[k] - ins[k]) * ts[i]
            p1 = ins[k2] + (outs[k2] - ins[k2]) * ts[i]
            p2 = ins[k2] + (outs[k2] - ins[k2]) * ts[i + 1]
            p3 = ins[k] + (outs[k] - ins[k]) * ts[i + 1]
            z0, z1 = Z[k][i], Z[k][i + 1]
            col = GREY if aisle else (_tint(SEAT_W, jit[k]) if white else _tint(seat_red, jit[k]))
            if abs(z1 - z0) > .02:                          # tread (the seating rows)
                aim_quad(m, "flat", (*p0, z0), (*p1, z0), (*p2, z1), (*p3, z1), (p0[0], p0[1], z0 + 6), col)
            m.quad("flat", (*p3, z1), (*p2, z1), (*p2, z1 - .02), (*p3, z1 - .02), color=_tint(col, .8))
    # dark fascia under the lowest tier, down to the track
    for k in range(M):
        k2 = (k + 1) % M
        p = ins[k] + (outs[k] - ins[k]) * ts[0]
        p2 = ins[k2] + (outs[k2] - ins[k2]) * ts[0]
        aim_quad(m, "flat", (*p, gnd[k] + .06), (*p2, gnd[k2] + .06), (*p2, Z[k][0]), (*p, Z[k][0]),
                 (C[0], C[1], Z[k][0]), "#55524c")
    # parapet band + rail on top: outer face, inner face, cap
    top_pts = [(*outs[k], Z[k][-1]) for k in range(M)]
    for k in range(M):
        k2 = (k + 1) % M
        a, bb = top_pts[k], top_pts[k2]
        ra = outs[k] - C; ra /= np.hypot(*ra); rb = outs[k2] - C; rb /= np.hypot(*rb)
        ai = (*(outs[k] - ra * .18), a[2]); bi = (*(outs[k2] - rb * .18), bb[2])
        aim_quad(m, "flat", a, bb, (bb[0], bb[1], bb[2] + .95), (a[0], a[1], a[2] + .95),
                 (outs[k][0] + ra[0], outs[k][1] + ra[1], a[2]), PARAP)
        aim_quad(m, "flat", ai, bi, (bi[0], bi[1], bi[2] + .95), (ai[0], ai[1], ai[2] + .95),
                 (C[0], C[1], a[2]), PARAP)
        aim_quad(m, "flat", (a[0], a[1], a[2] + .95), (bb[0], bb[1], bb[2] + .95),
                 (bi[0], bi[1], bi[2] + .95), (ai[0], ai[1], ai[2] + .95),
                 (a[0], a[1], a[2] + 6), PARAP)
    if lod == 0:
        m.tube("metal_dark", [(p[0], p[1], p[2] + 1.02) for p in top_pts] + [(top_pts[0][0], top_pts[0][1], top_pts[0][2] + 1.02)],
               .03, 4, DARK)
    return C, outs, ins, Z


def mast(m, base, top_z, toward, lod):
    """Lattice floodlight mast: base (x,y), head at top_z, lamps face `toward` (x,y)."""
    bx, by = base
    f = np.asarray(toward, float)[:2] - np.asarray([bx, by])
    yaw = math.atan2(f[1], f[0])
    legs0, legs1 = [], []
    S0, S1 = 1.5, .55
    cr, sr = math.cos(yaw), math.sin(yaw)
    for su, sv in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
        legs0.append((bx + su * S0 * cr - sv * S0 * sr, by + su * S0 * sr + sv * S0 * cr))
        legs1.append((bx + su * S1 * cr - sv * S1 * sr, by + su * S1 * sr + sv * S1 * cr))
    nlev = 7
    for i in range(4):
        j = (i + 1) % 4
        m.tube("metal", [(legs0[i][0], legs0[i][1], top_z - MAST_H), (legs1[i][0], legs1[i][1], top_z)], .10, 4, "#6d7276")
        for k in range(nlev):                            # horizontal rings
            t0, t1 = k / nlev, (k + 1) / nlev
            p = [(legs0[i][0] + (legs1[i][0] - legs0[i][0]) * t, legs0[i][1] + (legs1[i][1] - legs0[i][1]) * t,
                  top_z - MAST_H + MAST_H * t) for t in (t0, t1)]
            q = [(legs0[j][0] + (legs1[j][0] - legs0[j][0]) * t, legs0[j][1] + (legs1[j][1] - legs0[j][1]) * t,
                  top_z - MAST_H + MAST_H * t) for t in (t0, t1)]
            m.tube("metal_dark", [p[0], p[1], q[1]], .035, 3, "#565b60")
            if lod == 0:
                m.tube("metal_dark", [p[0], q[1]], .03, 3, "#565b60")   # diagonal brace
    # head: platform + tilted lamp bank facing the pitch
    hz = top_z
    m.box("metal_dark", (bx, by, hz + .15), (3.4, 3.4, .35), math.degrees(yaw), "#4c5155")
    fc = (math.cos(yaw), math.sin(yaw))
    ctr = (bx - fc[0] * .4, by - fc[1] * .4, hz + 1.7)
    m.box("metal_dark", ctr, (.6, 5.6, 1.9), math.degrees(yaw), "#3f4448")
    if lod < 2:
        nr, nc = 2, 5                                  # wide two-row lamp bank
        for i in range(nr):
            for j in range(nc):
                off_v = (i - .5) * .85
                off_h = (j - 2) * 1.05
                px = ctr[0] - fc[0] * .28 - fc[1] * 0 + (-fc[1]) * off_h
                py = ctr[1] - fc[1] * .28 + fc[0] * off_h
                pz = ctr[2] + off_v
                aim_quad(m, "lamp", (px - fc[1] * .38, py + fc[0] * .38, pz - .32),
                         (px + fc[1] * .38, py - fc[0] * .38, pz - .32),
                         (px + fc[1] * .38, py - fc[0] * .38, pz + .32),
                         (px - fc[1] * .38, py + fc[0] * .38, pz + .32),
                         (ctr[0] + fc[0] * 4, ctr[1] + fc[1] * 4, pz), "#e8e4d2")


def build(b, m, lod, r, P):
    zg, z0, z1 = b.zg, b.z0, b.z1
    seat_red = P.get("accent") or RED
    wall_c = P.get("wall_color") or CONC
    par_c = P.get("roof_color") or PARAP
    m.cover(b["id"])
    R = shapely.Polygon(b.ring)

    # ================================================================ lod 2: masses only
    if lod == 2:
        ring = [tuple(p) for p in b.ring]
        m.prism("flat", ring, z0, z1, holes=[list(map(tuple, b.holes[0]))], top=True, color=wall_c)
        Cc = np.asarray(R.centroid.coords[0])
        for a in (0.9, 2.5, 4.0, 5.6):                   # four floodlight masts as thin sticks
            d = np.array([math.cos(a), math.sin(a)])
            po = shapely.get_parts(shapely.LineString([Cc - d * 5, Cc + d * 400]).intersection(R.boundary))
            p = np.asarray(max(po, key=lambda g: g.distance(shapely.Point(Cc))).coords[0])
            m.tube("flat", [(p[0], p[1], z1), (p[0], p[1], z1 + 24)], 1.0, 4, "#7c8186")
        return

    # ================================================================ outer wall
    E = {e["i"]: e for e in b.edges}
    ents = {}
    for en in b.entrances:
        ents.setdefault(en["edge"], []).append(en["at"])
    C = np.asarray(R.centroid.coords[0])
    # the gate goes on the free SW side (edge 8): the NW long side is touched by the
    # covered-stand neighbour w1335003945, so a portal there would be invisible
    w0 = Wall(b.ring[8], b.ring[9], z0, z1)
    G = dict(pier=w0.L * .19, cska=w0.L * .23, drive=w0.L * .285, name=w0.L * .415)

    for i in range(len(b.ring)):
        e = E.get(i)
        w = Wall(b.ring[i], b.ring[(i + 1) % len(b.ring)], z0, z1)
        if w.L < .3:
            continue
        ops, marks = [], []
        for at in ents.get(i, []):
            if e and e["i"] == 8 and 18 < at < 57:      # the gate complex replaces them
                continue
            p = w.p + w.d * min(max(at, 1.6), w.L - 1.6)
            gz = ground(*p) - z0
            ops.append(Opening_rect(w, min(max(at, 1.6), w.L - 1.6) - 1.25, gz, 2.5, 2.6))
            marks.append("ent")
        if e and e["i"] == 8:                            # the vehicle gate on the NW side
            u = G["drive"]
            gz = ground(*(w.p + w.d * u)) - z0
            ops.append(Opening_rect(w, u - 4.0, gz, 8.0, 3.6))
            marks.append("drive")
        cut = m.wall("concrete", w, ops, color=wall_c)
        # inner face (seen from inside the bowl), a little inwards so nothing flickers
        wi = Wall(w.q, w.p, z0, z1)
        m.wall("plaster", wi, color=_tint(wall_c, .92))
        # pilaster ribs every 7.5 m: breaks the flat grey sheet of the outer wall
        for u in np.arange(3.75, max(w.L - 1.0, 4.0), 7.5):
            if any(abs(u - at) < 2.4 for at in ents.get(i, [])) or (i == 8 and abs(u - G["drive"]) < 6.0):
                continue
            m.block("concrete", w, float(u) - .18, 0, .36, z1 - z0, .02, .16, _tint(wall_c, 1.09))
        for op, kd in zip(cut, marks):
            if kd == "ent":
                m.panel("flat", w, op.u, op.v, op.w, op.h, -.30 if lod else -.28, DARK if lod else _tint(DARK, 1.4))
            elif kd == "drive":
                m.panel("flat", w, op.u, op.v, op.w, op.h, -.30, DARK)
        if lod == 0 and e and e["i"] == 8:
            for op, kd in zip(cut, marks):
                if kd == "ent":
                    m.block("concrete", w, op.u - .25, op.v + op.h, op.w + .5, .3, 0, .12, CONC_D)
            name_gate(m, w, G["name"], z0)
            cska_gate(m, w, G["pier"], G["cska"], z0)
        if lod == 1 and e and e["i"] == 8:
            gz = ground(*(w.p + w.d * G["name"])) - z0
            m.panel("flat", w, G["name"] - 9.0, gz + 3.55, 18.0, 1.25, .06, SIGN_RED)
            m.panel("flat", w, G["cska"] - 1.8, gz + 3.1, 3.6, .9, .06, SIGN_RED)
        # cornice line on top of the wall
        m.block("concrete", w, 0, z1 - z0 - .18, w.L, .18, 0, .10, CONC_D)

    # four tall entrance pylons behind the name portal (grey / red / grey / red)
    w = Wall(b.ring[8], b.ring[9], z0, z1)
    gz = ground(*(w.p + w.d * G["name"])) - z0
    for k, col in enumerate((PYL_GREY, SIGN_RED, PYL_GREY, SIGN_RED)):
        u = G["name"] + 1.0 + k * 1.15
        m.block("concrete", w, u - .22, gz, .44, 12.5, .55, 1.0, col)
        m.block("concrete", w, u - .26, gz + 12.5, .52, .2, .5, 1.05, _tint(col, 1.1))

    # ================================================================ the bowl
    M, T = (RAY_M, TIER_N) if lod == 0 else (48, 5)
    C, outs, ins, Z = bowl(m, b, M, T, lod, seat_red)

    if lod == 0:
        # Running track: a flat terracotta ring from the bowl edge to just outside the
        # real pitch. The ground module paints the whole hole as grass with oversized
        # markings, so the ring hides those and we draw correct-size lines + goals.
        Hl = shapely.Polygon(b.holes[0])
        av = np.array([.710, .704]); sv = np.array([-.704, .710])     # long / short axes
        PA, PB = 53.7, 35.2                                           # ring inner edge
        hpc = np.asarray(list(Hl.exterior.coords)[:-1])
        outer, inner = [], []
        for p in hpc:
            d = p - C; L = float(np.hypot(*d)); d /= L
            r = min(PA / max(abs(d @ av), 1e-6), PB / max(abs(d @ sv), 1e-6))
            outer.append(p); inner.append(p - d * (L - r))
        for k in range(len(hpc)):
            k2 = (k + 1) % len(hpc)
            zo, zo2 = FLOOR + .08, FLOOR + .08
            zi, zi2 = FLOOR + .08, FLOOR + .08
            aim_quad(m, "sport", (*outer[k], zo), (*outer[k2], zo2), (*inner[k2], zi2), (*inner[k], zi),
                     (C[0], C[1], 80), TRACK)

        def wpt(s, t):
            return C + av * s + sv * t

        def gz(p):
            return FLOOR + .12

        # the pitch itself: flat grass inside the track ring, at FLOOR
        m.polygon("grass", [tuple(wpt(-53.7, -35.2)), tuple(wpt(53.7, -35.2)),
                            tuple(wpt(53.7, 35.2)), tuple(wpt(-53.7, 35.2))], FLOOR, color="#647c40")

        def line(a, b2, wd=.12):
            a2, b3 = wpt(*a), wpt(*b2)
            d = b3 - a2; L = float(np.hypot(*d))
            if L < 1e-6: return
            n = np.array([-d[1], d[0]]) / L * wd / 2
            p0, p1, p2, p3 = a2 - n, b3 - n, b3 + n, a2 + n
            aim_quad(m, "marking", (*p0, gz(p0)), (*p1, gz(p1)), (*p2, gz(p2)), (*p3, gz(p3)),
                     (C[0], C[1], 90), MARK_W)

        SA, SB = 52.5, 34.0                                  # the real 105 x 68 pitch
        line((-SA, -SB), (SA, -SB)); line((-SA, SB), (SA, SB))
        line((-SA, -SB), (-SA, SB)); line((SA, -SB), (SA, SB))
        line((0, -SB), (0, SB))
        for sg in (-1, 1):                                   # penalty + goal areas
            line((sg * SA, -20.16), (sg * 36.0, -20.16)); line((sg * SA, 20.16), (sg * 36.0, 20.16))
            line((sg * 36.0, -20.16), (sg * 36.0, 20.16))
            line((sg * SA, -9.16), (sg * 47.0, -9.16)); line((sg * SA, 9.16), (sg * 47.0, 9.16))
            line((sg * 47.0, -9.16), (sg * 47.0, 9.16))
        for k in range(28):                                  # centre circle
            a0 = 2 * math.pi * k / 28; a1 = 2 * math.pi * (k + 1) / 28
            p, q = wpt(9.15 * math.cos(a0), 9.15 * math.sin(a0)), wpt(9.15 * math.cos(a1), 9.15 * math.sin(a1))
            n0 = (p - C) / 9.15 * .06; n1 = (q - C) / 9.15 * .06
            p0, p1, p2, p3 = p - n0, q - n1, q + n1, p + n0
            aim_quad(m, "marking", (*p0, gz(p0)), (*p1, gz(p1)), (*p2, gz(p2)), (*p3, gz(p3)),
                     (C[0], C[1], 90), MARK_W)
        for sg in (-1, 1):                                   # goals on the goal line
            for t in (-3.66, 3.66):
                p = wpt(sg * SA, t)
                m.tube("marking", [(*p, gz(p) - .04), (*p, gz(p) + 2.4)], .06, 6, "#e8e6de")
            p1, p2 = wpt(sg * SA, -3.66), wpt(sg * SA, 3.66)
            m.tube("marking", [(*p1, gz(p1) + 2.4), (*p2, gz(p2) + 2.4)], .06, 6, "#e8e6de")

        # advertising boards around the pitch edge (inner ring boundary)
        bx, by = 54.05, 35.55
        cols = ["#a8352b", "#dedbd2", "#41576f", "#dedbd2", "#586069", "#b7ab8f"]
        k = 0
        for (s0, t0, s1, t1) in ((-bx, -by, bx, -by), (bx, -by, bx, by), (bx, by, -bx, by), (-bx, by, -bx, -by)):
            a0, a1 = wpt(s0, t0), wpt(s1, t1)
            L = float(np.hypot(*(a1 - a0))); nb = max(1, round(L / 6.0))
            for i in range(nb):
                p, q = a0 + (a1 - a0) * (i / nb), a0 + (a1 - a0) * ((i + 1) / nb)
                mid = (p + q) / 2
                ang = math.degrees(math.atan2((q - p)[1], (q - p)[0]))
                m.box("flat", (mid[0], mid[1], gz(mid) + .5), (float(np.hypot(*(q - p))) * .96, .12, 1.0),
                      ang, cols[k % len(cols)])
                k += 1
        # dugouts on the near (SE) touchline: white arched shelters on the track
        for su in (-1, 1):
            cpos = C + av * (su * 6.5) - sv * 37.2
            dvec = av
            p0 = cpos - dvec * 3.8
            prof = [(1.3 * math.cos(t), 1.8 * math.sin(t)) for t in np.linspace(math.pi, 0, 9)]
            m.sweep("fabric", prof, [p0, p0 + dvec * 7.6],
                    z=lambda xs, ys: ground(*np.stack([xs, ys], 1)).ravel() + .1, color="#e6e3da")
            m.box("flat", (cpos[0], cpos[1], gz(cpos) + .4), (7.2, 2.0, .55),
                  math.degrees(math.atan2(dvec[1], dvec[0])), "#8a4a3a")
        # four corner floodlight masts
        for ang in (0.72, 2.42, 3.86, 5.56):
            d = np.array([math.cos(ang), math.sin(ang)])
            ray = shapely.LineString([C - d * 5, C + d * 400])
            po = shapely.get_parts(ray.intersection(R.boundary))
            p = np.asarray(max(po, key=lambda g: g.distance(shapely.Point(C))).coords[0])
            p = C + (p - C) * .93                       # stand a little inside the wall
            k = int(np.argmin(np.hypot(np.asarray(outs)[:, 0] - p[0], np.asarray(outs)[:, 1] - p[1])))
            zb = Z[k][-1] + .3
            mast(m, (p[0], p[1]), zb + MAST_H, C, 0)

    # lod 1: cheap masts
    if lod == 1:
        for ang in (0.72, 2.42, 3.86, 5.56):
            d = np.array([math.cos(ang), math.sin(ang)])
            ray = shapely.LineString([C - d * 5, C + d * 400])
            po = shapely.get_parts(ray.intersection(R.boundary))
            p = np.asarray(max(po, key=lambda g: g.distance(shapely.Point(C))).coords[0])
            p = C + (p - C) * .93
            m.tube("metal", [(p[0], p[1], zg), (p[0], p[1], zg + 26)], .5, 5, "#6d7276")
            m.box("metal_dark", (p[0], p[1], zg + 26.6), (1.2, 3.0, 2.0), math.degrees(ang), "#3f4448")


def Opening_rect(w, u, v, wd, h):
    from ks import Opening
    return Opening(u, v, wd, h, depth=.25)


def name_gate(m, w, u_c, z0):
    """Red portal over the drive: posts + fascia СТАДИОН БЪЛГАРСКА АРМИЯ."""
    gz = ground(*(w.p + w.d * u_c)) - z0
    bw, bh, v0 = 18.0, 1.25, 3.55
    post_c = _tint(SIGN_RED, .85)
    for s in (-1, 1):
        m.block("metal_dark", w, u_c + s * (bw / 2 - .35) - .14, gz, .28, v0 + bh, .30, .58, post_c)
    m.block("metal_dark", w, u_c - bw / 2 - .12, gz + v0 - .09, bw + .24, bh + .18, .28, .60, DARK)
    m.panel("flat", w, u_c - bw / 2, gz + v0, bw, bh, .62, SIGN_RED)
    m.panel("flat", w, u_c - bw / 2 + .3, gz + v0 + .17, .9, .9, .63, WHITE)      # crest panel
    star(m, w, u_c - bw / 2 + .75, gz + v0 + .62, .3, .13, .65, SIGN_RED)
    tw = sign_width("СТАДИОН БЪЛГАРСКА АРМИЯ", .85)
    sign_text(m, w, u_c - tw / 2 + .6, gz + v0 + (bh - .85) / 2, .85, "СТАДИОН БЪЛГАРСКА АРМИЯ", WHITE, .64)


def cska_gate(m, w, u_p, u_c, z0):
    """Concrete pier with the red-star roundel, and the red ЦСКА portal beside it."""
    gz = ground(*(w.p + w.d * u_p)) - z0
    m.block("concrete", w, u_p - 1.6, gz - .3, 3.2, 4.0, 0, .7, _tint(CONC, 1.05))
    m.block("concrete", w, u_p - 1.7, gz + 3.7, 3.4, .22, 0, .8, CONC_D)
    cu, cv = u_p, gz + 2.5
    disc_fan(m, w, cu, cv, .9, 18, .72, WHITE)
    star(m, w, cu, cv, .58, .24, .74, SIGN_RED)
    gz2 = ground(*(w.p + w.d * u_c)) - z0
    bw, bh, v0 = 3.6, .9, 3.1
    for s in (-1, 1):
        m.block("metal_dark", w, u_c + s * (bw / 2 - .12) - .1, gz2, .2, v0 + bh, .30, .52, _tint(SIGN_RED, .85))
    m.block("metal_dark", w, u_c - bw / 2 - .08, gz2 + v0 - .07, bw + .16, bh + .14, .28, .54, DARK)
    m.panel("flat", w, u_c - bw / 2, gz2 + v0, bw, bh, .56, SIGN_RED)
    tw = sign_width("ЦСКА", .62)
    sign_text(m, w, u_c - tw / 2, gz2 + v0 + (bh - .62) / 2, .62, "ЦСКА", WHITE, .58)
    for k in range(7):                                   # white railing under the portal
        m.block("metal", w, u_c - bw / 2 + .25 + k * .5, gz2, .06, v0 - .15, .34, .40, "#d9d6cc")
    m.block("metal", w, u_c - bw / 2 + .15, gz2 + v0 - .32, bw - .3, .07, .34, .40, "#d9d6cc")