# St. Alexander Nevsky Cathedral (Храм-паметник Св. Александър Невски).
# Bulgarian orthodox cathedral on its mapped ring: a low arcaded gallery wing
# (one tall row of arched windows over a stone podium, green copper roof and
# parapet) wrapping a taller cream nave; the crossing carries the gold dome on
# a windowed drum with four small green corner tents; the west face
# is the entrance porch with a great arch, bronze icon and steps; big green
# domes cap the west and east apses; the mapped bell tower rises north-west:
# plain shaft, tall white belfry with paired arches and a gold dome to the
# mapped 50.5 m. Small green tent turrets mark the annex corners.
# Photos: cityphotos/w155447771_1..5.
#
#   build(b, m, lod, r, P) -> None
# Self-contained: no imports from other gen/cells or gen/landmarks files.

import math

from ks import Opening
from ks.mesh import Wall
from arch.utility import _ccw, _tint

WALL = "#e8e2d2"            # sun-bleached cream plaster
TRIM = "#f2ede0"            # white trim: cornices, arch bands, pilasters
GLASS = "#161c21"           # near-black window openings (the photos show voids)
COPPER = "#649a89"          # weathered green copper: roofs, tents, cupolas
GOLD = "#c9a13b"            # gilded domes
DOOR = "#4a3826"            # bronze-brown portal doors
STONE = "#a39c8e"           # podium, steps
BRONZE = "#5c4a26"          # icon relief

H_GAL = 9.6                 # gallery eaves above b.zg
H_PAR = 0.7                 # parapet above the eaves
H_NAVE = 16.0               # nave roof above b.zg
H_CROSS = 17.5              # crossing block top
DOME_R = 6.6                # central drum radius
DOME = (5.4, 1.1)           # central dome centre in the local frame
TOWER = (-27.8, 1.7)        # bell tower centre in the local frame
PORCH_E = -40.9             # entrance face in the local frame

# small turret sites: (e, n, top of tent)
TURRETS = [(14.9, -15.5, 20.1), (14.9, 16.3, 20.1), (20.3, 0.4, 20.1),
           (-30.0, -18.0, 14.2), (-29.9, 20.0, 14.2)]


def _circle(x, y, r, n, a0=0.0):
    return [(x + r * math.cos(a0 + 2 * math.pi * k / n),
             y + r * math.sin(a0 + 2 * math.pi * k / n)) for k in range(n)]


def _arch(m, w, u, v, ww, wh, lod, band=True):
    """Arched window on wall w: recessed glass (rect + half-disc), band, sill."""
    m.panel("flat", w, u, v, ww, wh - ww / 2, -.14, _tint(GLASS, .96))
    r = ww / 2
    cx, cz = u + r, v + wh - ww / 2
    m.panel("flat", w, u, cz, ww, r + .02, -.16, _tint(WALL, 1.0))  # spandrels read as wall
    if lod or not band:
        if lod:
            m.panel("flat", w, cx - .1, cz - .2, .2, .2, -.14, GLASS)
        return
    pts = [w.at(cx, cz, -.14)]
    for k in range(9):
        a = math.pi * k / 8
        pts.append(w.at(cx + r * math.cos(a), cz + r * math.sin(a), -.14))
    for k in range(1, 9):
        m.tri("flat", [pts[0], pts[k], pts[k + 1]], None, _tint(GLASS, .96))
    for k in range(10):                           # arch band, .05 proud
        a0, a1 = math.pi * k / 10, math.pi * (k + 1) / 10
        m.quad("plastic",
               w.at(cx + r * math.cos(a0), cz + r * math.sin(a0), .05),
               w.at(cx + r * math.cos(a1), cz + r * math.sin(a1), .05),
               w.at(cx + (r + .16) * math.cos(a1), cz + (r + .16) * math.sin(a1), .05),
               w.at(cx + (r + .16) * math.cos(a0), cz + (r + .16) * math.sin(a0), .05),
               _tint(TRIM, .95))
    m.block("plastic", w, u - .12, v - .08, ww + .24, .10, -.02, .10,
            _tint(TRIM, .94))                     # sill


def _cross(m, x, y, z, h, bar, ang, col=GOLD):
    """Orthodox cross: upright tube + crossbar box."""
    m.tube("metal", [(x, y, z), (x, y, z + h)], .08, 6, col)
    m.box("metal", (x, y, z + h * .62), (bar, .13, .13), ang, col)


def _tent4(m, pt, ang, hw, z0, z1, col):
    """Square pyramid tent aligned with the local frame (4 triangles)."""
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)

    def loc(se, sn, z):
        return (pt[0] + se * ca - sn * sa, pt[1] + se * sa + sn * ca, z)

    c = [loc(-hw, -hw, z0), loc(hw, -hw, z0), loc(hw, hw, z0), loc(-hw, hw, z0)]
    ap = loc(0, 0, z1)
    for k in range(4):
        m.tri("metal", [c[k], c[(k + 1) % 4], ap], None, col)


def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    holes = b.holes or []
    z0, zg = b.z0, b.zg
    zv = zg - z0                    # wall v offset: v = z (above zg) + zv
    ze = zg + H_GAL
    wc = P.get("wall_color") or WALL

    # --- local frame: e east along the long axis, n across; 0,0 at ring avg
    cx = sum(p[0] for p in ring) / len(ring)
    cy = sum(p[1] for p in ring) / len(ring)
    ex = (0.985, -0.174)
    ny = (0.174, 0.985)
    ang = math.degrees(math.atan2(ex[1], ex[0]))

    def pt(e, n, z):
        return (cx + e * ex[0] + n * ny[0], cy + e * ex[1] + n * ny[1], z)

    if lod == 2:
        m.prism("flat", ring, z0, ze, holes, color=wc, top_mat="flat",
                top_color=COPPER)
        tx, ty, _ = pt(*TOWER, 0)
        m.prism("flat", _circle(tx, ty, 6.2, 6), zg + H_GAL, zg + 40.0, (),
                color=wc, top_mat="flat", top_color=COPPER)
        dx, dy, _ = pt(*DOME, 0)
        m.revolve("flat", [(.02, 0), (4.6, .9), (6.4, 3.4), (6.55, 6.0),
                           (5.0, 10.0), (2.6, 12.8), (.02, 14.9)],
                  (dx, dy, zg + 24.5), 8, GOLD)
        return

    # ---- ring walls: gallery arcade of tall arched windows
    walls = [Wall(ring[i], ring[(i + 1) % len(ring)], z0, ze)
             for i in range(len(ring))]
    # the entrance face (a long wall far west) is drawn later, with its portals
    porch_i = next((i for i, w in enumerate(walls)
                    if ((w.p[0] + w.q[0]) / 2 - cx) * ex[0]
                    + ((w.p[1] + w.q[1]) / 2 - cy) * ex[1] < PORCH_E + 3.0
                    and w.L > 10), None)
    for i, w in enumerate(walls):
        if i == porch_i:
            continue                              # the entrance face, drawn below
        me = (w.p[0] + w.q[0]) / 2 - cx
        mn = (w.p[1] + w.q[1]) / 2 - cy
        le = me * ex[0] + mn * ex[1]
        ln = me * ny[0] + mn * ny[1]
        col = wc if i % 4 else _tint(wc, .97)
        ops = []
        if w.L > 1.2 and le > PORCH_E + 3.0:      # not the entrance face
            ww = min(1.9, w.L - .7)               # narrow curve walls get narrow bays
            if ww >= 1.15:
                n = max(1, round(w.L / 3.4))
                s = w.L / n
                for k in range(n):
                    uu = k * s + (s - ww) / 2
                    if uu < .35 or uu + ww > w.L - .35:
                        continue
                    d = 0.0 if lod else .16
                    ops.append(Opening(uu, zv + 1.7, ww, 5.4, d))
                    _arch(m, w, uu, zv + 1.7, ww, 5.4, lod)
        m.wall("plaster", w, ops, col)

    # ---- podium, cornice, parapet around the whole ring
    for w in walls:
        if w.L < (2.2 if lod else 1.2):
            continue
        m.block("stone", w, 0, 0, w.L, 1.7, -.02, .12, STONE)
        m.block("plastic", w, 0, zv + H_GAL - 1.25, w.L, .45, -.02, .26,
                _tint(TRIM, .95))
        if lod < 1:
            m.block("plastic", w, 0, zv + H_GAL - .8, w.L, H_PAR + .8, -.02,
                    .14, _tint(wc, .97))
            m.block("plastic", w, 0, zv + H_GAL + H_PAR - .12, w.L, .12, -.02,
                    .26, TRIM)
    m.polygon("roof_bitumen", ring, ze, holes, COPPER)

    # ---- nave body inside the ring: clerestory above the gallery roof
    nave = [(-34.5, -5.5), (1.5, -5.5), (1.5, 9.0), (-34.5, 9.0)]
    nw = [Wall(pt(*nave[k], 0)[:2], pt(*nave[(k + 1) % 4], 0)[:2], z0,
               zg + H_NAVE) for k in range(4)]
    for k in (0, 2):                              # south and north faces
        w = nw[k]
        ops = []
        n = max(1, int(w.L / 3.2))
        s = w.L / n
        for j in range(n):
            uu = j * s + (s - 1.4) / 2
            if uu < .4 or uu + 1.4 > w.L - .4:
                continue
            ops.append(Opening(uu, zv + 11.0, 1.4, 3.0, 0.0 if lod else .16))
            _arch(m, w, uu, zv + 11.0, 1.4, 3.0, lod)
        m.wall("plaster", w, ops, _tint(wc, 1.0))
    m.polygon("roof_bitumen", [pt(*p, 0)[:2] for p in nave], zg + H_NAVE, (),
              COPPER)
    if lod < 1:
        for k in range(4):                        # nave cornice
            w = nw[k].sub(0, nw[k].L)
            m.block("plastic", w, 0, zv + H_NAVE - .9, w.L, .45, -.02, .22,
                    _tint(TRIM, .95))

    # ---- crossing block, drum and gold dome
    dx, dy, _z = pt(*DOME, 0)
    hc = 7.8
    cc = [(-hc, -hc), (hc, -hc), (hc, hc), (-hc, hc)]           # ccw corners
    cw = [Wall(pt(DOME[0] + cc[k][0], DOME[1] + cc[k][1], 0)[:2],
               pt(DOME[0] + cc[(k + 1) % 4][0], DOME[1] + cc[(k + 1) % 4][1], 0)[:2],
               z0, zg + H_CROSS) for k in range(4)]
    for w in cw:
        ops = []
        if w.L > 1.2 and not lod:
            for su in (-3.4, 3.4):                   # paired arched windows
                uu = w.L / 2 + su - .65
                ops.append(Opening(uu, zv + 11.2, 1.3, 2.8, .16))
                _arch(m, w, uu, zv + 11.2, 1.3, 2.8, lod)
        m.wall("plaster", w, ops, wc)
    m.polygon("roof_bitumen", [pt(DOME[0] + p[0], DOME[1] + p[1], 0)[:2]
                               for p in cc], zg + H_CROSS, (), COPPER)
    if lod < 1:
        m.box("plastic", (dx, dy, zg + H_CROSS - .3), (16.6, 16.6, .7), ang,
              _tint(TRIM, .95))
    n12 = 16 if lod < 1 else 12
    m.prism("plaster", _circle(dx, dy, DOME_R, n12), zg + H_CROSS, zg + 19.6,
            (), color=wc)
    m.prism("flat", _circle(dx, dy, DOME_R - .1, n12), zg + 19.6, zg + 22.9,
            (), color=_tint(GLASS, .92))
    if lod < 1:                                   # drum pilasters and rings
        for k in range(n12):
            a = 2 * math.pi * k / n12
            px, py = dx + (DOME_R - .05) * math.cos(a), dy + (DOME_R - .05) * math.sin(a)
            m.box("plastic", (px, py, zg + 21.25), (.8, .8, 3.3),
                  math.degrees(a), TRIM)
        m.prism("plastic", _circle(dx, dy, DOME_R + .35, n12), zg + 19.3,
                zg + 19.6, (), color=TRIM)
        m.prism("plastic", _circle(dx, dy, DOME_R + .35, n12), zg + 22.9,
                zg + 23.3, (), color=TRIM)
    m.prism("plaster", _circle(dx, dy, DOME_R, n12), zg + 22.9, zg + 23.9,
            (), color=wc)
    m.prism("plastic", _circle(dx, dy, DOME_R + .55, n12), zg + 23.9,
            zg + 24.5, (), color=TRIM)
    m.revolve("metal", [(.02, 0), (4.6, .9), (6.3, 2.6), (6.55, 5.2),
                        (6.3, 7.6), (5.2, 10.2), (3.4, 12.4), (1.6, 13.9),
                        (.5, 14.6), (.02, 14.9)], (dx, dy, zg + 24.5), 16, GOLD)
    _cross(m, dx, dy, zg + 39.4, 1.9, 1.3, ang)

    # ---- four small green tents at the crossing corners (photo 2)
    for se in (-5.5, 5.5):
        for sn in (-5.5, 5.5):
            px, py, _z = pt(DOME[0] + se, DOME[1] + sn, 0)
            m.prism("plastic", _circle(px, py, 1.35, 4, math.radians(45 + ang)),
                    zg + H_CROSS, zg + 19.0, (), color=_tint(TRIM, .96))
            _tent4(m, (px, py), ang + 45, 1.5, zg + 19.0, zg + 21.4, COPPER)

    # ---- big green dome over the west apse (behind the porch)
    ax, ay, _z = pt(-30.5, 1.75, 0)
    ns = 12 if lod < 1 else 8
    m.prism("plaster", _circle(ax, ay, 3.4, ns), zg + H_NAVE, zg + 20.6, (),
            color=wc)
    m.prism("flat", _circle(ax, ay, 3.32, ns), zg + 17.2, zg + 19.9, (),
            color=_tint(GLASS, 1.15))
    if lod < 1:
        for k in range(ns):
            a = 2 * math.pi * k / ns
            m.box("plastic", (ax + 3.38 * math.cos(a), ay + 3.38 * math.sin(a),
                              zg + 18.55), (.5, .5, 2.7), math.degrees(a), TRIM)
    m.prism("plastic", _circle(ax, ay, 3.8, ns), zg + 20.6, zg + 21.0, (),
            color=TRIM)
    m.revolve("metal", [(.02, 0), (3.5, .3), (3.6, .8), (2.6, 2.2),
                        (1.2, 3.6), (.3, 4.4), (.02, 4.6)],
              (ax, ay, zg + 21.0), ns, COPPER)
    _cross(m, ax, ay, zg + 25.6, 1.2, .8, ang)

    # ---- east apse: round volume with green dome filling the east arm
    ex0, ey0, _z = pt(21.5, .4, 0)
    ns = 16 if lod < 1 else 10
    m.prism("plaster", _circle(ex0, ey0, 7.0, ns), zg + 8.0, zg + 15.5, (),
            color=wc)
    if lod < 1:
        for k in range(10):                        # apse windows
            a = math.radians(ang + 18 + 36 * k)
            m.box("flat", (ex0 + 6.95 * math.cos(a), ey0 + 6.95 * math.sin(a),
                           zg + 12.3), (1.0, .34, 2.6), math.degrees(a) + 90,
                  _tint(GLASS, 1.1 + .12 * (k % 3)))
        for k in range(ns):
            a = 2 * math.pi * k / ns
            m.box("plastic", (ex0 + 6.98 * math.cos(a), ey0 + 6.98 * math.sin(a),
                              zg + 12.7), (.55, .55, 5.0), math.degrees(a),
                  _tint(TRIM, .97))
    m.prism("plastic", _circle(ex0, ey0, 7.4, ns), zg + 15.5, zg + 16.0, (),
            color=TRIM)
    m.revolve("metal", [(.02, 0), (6.9, .4), (7.1, 1.0), (5.6, 3.0),
                        (3.6, 5.2), (1.8, 6.8), (.5, 7.6), (.02, 7.8)],
              (ex0, ey0, zg + 16.0), ns, COPPER)
    _cross(m, ex0, ey0, zg + 23.8, 1.3, .9, ang)

    # ---- small green tent turrets on the annex corners
    for te, tn, ttop in TURRETS:
        px, py, _z = pt(te, tn, 0)
        ns = 10 if lod < 1 else 8
        big = ttop > 16
        rr = 2.5 if big else 2.2
        m.prism("plaster", _circle(px, py, rr, ns), ze, zg + ttop - 4.0, (),
                color=wc)
        if lod < 1 and big:
            for k in range(4):
                a = math.radians(ang + 90 * k)
                m.panel("flat", Wall((px - rr * math.cos(a) + .45 * math.sin(a),
                                       py - rr * math.sin(a) - .45 * math.cos(a)),
                                      (px - rr * math.cos(a) - .45 * math.sin(a),
                                       py - rr * math.sin(a) + .45 * math.cos(a)),
                                      zg + ttop - 7.0, zg + ttop - 4.6),
                        0, 0, .9, 2.4, -.02, _tint(GLASS, 1.1))
        m.prism("plastic", _circle(px, py, rr + .4, ns), zg + ttop - 4.0,
                zg + ttop - 3.5, (), color=TRIM)
        m.revolve("metal", [(.02, 0), (rr + .45, .2), (rr + .5, .5),
                            (1.6, 2.0), (.6, 3.3), (.08, 3.9), (.02, 4.0)],
                  (px, py, zg + ttop - 3.5), ns, COPPER)
        if big:
            _cross(m, px, py, zg + ttop, .9, .6, ang, COPPER)

    # ---- bell tower: plain shaft, cornice, tall belfry, gold dome (50.5 m)
    tx, ty, _z = pt(*TOWER, 0)
    m.box("plaster", (tx, ty, (z0 + zg + 38.2) / 2), (12.4, 12.4, zg + 38.2 - z0),
          ang, wc)
    if lod < 1:
        for se in (-5.9, 5.9):
            for sn in (-5.9, 5.9):
                px, py, _ = pt(TOWER[0] + se, TOWER[1] + sn, 0)
                m.box("plastic", (px, py, zg + 23.9), (1.4, 1.4, 28.6), ang,
                      _tint(TRIM, .96))
        for zz in (20.0, 32.5):                   # string courses
            m.box("plastic", (tx, ty, zg + zz), (13.0, 13.0, .5), ang,
                  _tint(TRIM, .95))
        for k in range(4):                        # shaft slit windows
            a = math.radians(ang + 90 * k)
            sx, sy = tx + 6.25 * math.cos(a), ty + 6.25 * math.sin(a)
            m.panel("flat", Wall((sx - 1.1 * math.cos(a + math.pi / 2),
                                   sy - 1.1 * math.sin(a + math.pi / 2)),
                                  (sx + 1.1 * math.cos(a + math.pi / 2),
                                   sy + 1.1 * math.sin(a + math.pi / 2)),
                                  zg + 34.4, zg + 37.2), 0, 0, 2.2, 2.8, -.02,
                    _tint(GLASS, 1.1))
    m.box("plastic", (tx, ty, zg + 38.55), (13.4, 13.4, .7), ang,
          _tint(TRIM, .96))                       # shaft-top cornice
    # belfry stage: four tall paired-arch openings, corner posts, cornice
    b0, bh = 38.9, 5.7
    cs = [(5.6, -5.6), (5.6, 5.6), (-5.6, 5.6), (-5.6, -5.6)]   # ccw corners
    for k in range(4):
        p1 = pt(TOWER[0] + cs[k][0], TOWER[1] + cs[k][1], 0)
        p2 = pt(TOWER[0] + cs[(k + 1) % 4][0], TOWER[1] + cs[(k + 1) % 4][1], 0)
        w = Wall(p1[:2], p2[:2], zg + b0, zg + b0 + bh)
        u0 = (w.L - 4.6) / 2
        ops = [Opening(u0, .8, 1.9, 4.0, 0.0 if lod else .16),
               Opening(u0 + 2.7, .8, 1.9, 4.0, 0.0 if lod else .16)]
        m.wall("plastic", w, ops, _tint(TRIM, .97))
        _arch(m, w, u0, .8, 1.9, 4.0, lod)
        _arch(m, w, u0 + 2.7, .8, 1.9, 4.0, lod)
    for se in (-5.6, 5.6):
        for sn in (-5.6, 5.6):
            px, py, _ = pt(TOWER[0] + se, TOWER[1] + sn, 0)
            m.box("plastic", (px, py, zg + b0 + bh / 2), (1.1, 1.1, bh), ang,
                  TRIM)
    m.box("plastic", (tx, ty, zg + b0 + bh + .35), (12.8, 12.8, .7), ang, TRIM)
    m.prism("plaster", _circle(tx, ty, 4.1, 12), zg + b0 + bh + .7,
            zg + 47.5, (), color=wc)
    m.prism("flat", _circle(tx, ty, 4.0, 12), zg + 45.9, zg + 47.2, (),
            color=_tint(GLASS, .92))
    m.prism("plastic", _circle(tx, ty, 4.5, 12), zg + 47.5, zg + 47.9, (),
            color=TRIM)
    m.revolve("metal", [(.02, 0), (3.6, .3), (4.1, 1.0), (3.6, 1.8),
                        (1.9, 2.35), (.5, 2.55), (.02, 2.6)],
              (tx, ty, zg + 47.9), 12, GOLD)
    _cross(m, tx, ty, zg + 50.5, 1.5, 1.0, ang)
    # square stair annex on the tower's south side, green pyramid roof
    sx, sy, _z = pt(TOWER[0] + 1.5, TOWER[1] - 8.2, 0)
    m.box("plaster", (sx, sy, (ze + zg + 13.6) / 2), (4.6, 4.6, zg + 13.6 - ze),
          ang, wc)
    m.box("plastic", (sx, sy, zg + 13.8), (5.2, 5.2, .4), ang, TRIM)
    _tent4(m, (sx, sy), ang, 2.8, zg + 14.0, zg + 17.4, COPPER)

    # ---- west entrance porch on the ring's own west face
    fw = walls[porch_i] if porch_i is not None else None
    if fw is not None:
        uc = fw.L / 2 + .1                        # portal centre (entrance at 8.9)
        ops = [Opening(uc - 2.6, zv + .4, 5.2, 6.2, 0.0 if lod else .16),
               Opening(uc - 7.2, zv + 1.8, 1.7, 4.6, 0.0 if lod else .16),
               Opening(uc + 5.5, zv + 1.8, 1.7, 4.6, 0.0 if lod else .16)]
        m.wall("plastic", fw, ops, _tint(wc, 1.02))
        _arch(m, fw, uc - 7.2, zv + 1.8, 1.7, 4.6, lod)
        _arch(m, fw, uc + 5.5, zv + 1.8, 1.7, 4.6, lod)
        m.panel("door", fw, uc - 1.8, zv + .62, 3.6, 3.4, -.16, DOOR)
        for sgn in (-1, 1):
            m.panel("flat", fw, uc + sgn * .9 - .75, zv + 1.4, 1.5, 2.2, -.12,
                    _tint(GLASS, 1.2))
        cz = zv + 4.3                             # fan over the door
        m.panel("flat", fw, uc - 2.6, zv + 4.02, 5.2, 2.6, -.16,
                _tint(wc, 1.0))                   # spandrels read as wall
        pts = [fw.at(uc, cz, -.13)]
        for k in range(9):
            a = math.pi * k / 8
            pts.append(fw.at(uc + 2.3 * math.cos(a), cz + 2.3 * math.sin(a), -.13))
        if lod:
            m.panel("flat", fw, uc - 2.3, cz - .1, 4.6, .4, -.13,
                    _tint(GLASS, 1.25))
        else:
            for k in range(1, 9):
                m.tri("flat", [pts[0], pts[k], pts[k + 1]], None,
                      _tint(GLASS, 1.25))
            for k in range(12):                   # arch band over the portal
                a0, a1 = math.pi * k / 12, math.pi * (k + 1) / 12
                m.quad("plastic", fw.at(uc + 2.35 * math.cos(a0), cz + 2.35 * math.sin(a0), .05),
                       fw.at(uc + 2.35 * math.cos(a1), cz + 2.35 * math.sin(a1), .05),
                       fw.at(uc + 2.68 * math.cos(a1), cz + 2.68 * math.sin(a1), .05),
                       fw.at(uc + 2.68 * math.cos(a0), cz + 2.68 * math.sin(a0), .05),
                       _tint(TRIM, .95))
            for su in (uc - 2.6, uc + 1.85):      # spandrel fills
                m.block("plastic", fw, su, zv + 4.0, .75, 2.6, -.02, .10,
                        _tint(wc, 1.02))
        m.box("plastic", fw.at(uc, zv + 7.9, .10),
              (3.6, .3, 1.9), ang + 90, _tint(TRIM, .9))   # icon frame
        m.box("metal", fw.at(uc, zv + 7.9, .18), (3.1, .3, 1.5), ang + 90,
              BRONZE)
        if lod < 1:
            for su in (-8.3, -3.4, 3.4, 8.3):     # pilasters
                m.block("plastic", fw, uc + su - .4, 0.0, .8, H_GAL - 1.4,
                        -.02, .22, TRIM)
        m.block("plastic", fw, -.3, zv + H_GAL - 1.25, fw.L + .6, .55, -.02,
                .32, TRIM)                        # entablature
        m.block("plastic", fw, -.3, zv + H_GAL + H_PAR - .12, fw.L + .6, .12,
                -.02, .20, _tint(wc, .97))
        n_st = 7                                  # steps down to the square
        for k in range(n_st):
            top = zg - (zg - z0 - .12) * (k + 1) / n_st
            cxx, cyy, _ = pt(PORCH_E - .35 - k * .6, .65, (top + z0 + .02) / 2)
            m.box("stone", (cxx, cyy, (top + z0 + .02) / 2),
                  (1.25, 16.0, top - z0 - .02), ang, _tint(STONE, .97))