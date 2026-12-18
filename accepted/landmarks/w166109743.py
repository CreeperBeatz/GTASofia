"""Храм "Свети Великомъченик Георги Победоносец", Дървеница (Софийско поле 18).

A small Bulgarian Orthodox church (photo cityphotos/w166109743_1.jpg, 2015):
a one-storey white-plastered nave 21.1 x 9.7 m with a round-ended (apsed) east
end, a steep terracotta-tiled gable roof with wide eaves, tall round-arched
windows with dark glass, a gabled entrance porch at the west end of the south
(side) wall and a square white bell tower rising through the roof just behind
the porch: cornice, tall arched louvered belfry openings, a low pale cap and a
dark metal Orthodox cross on top.

Visible parts (metres, from the OSM ring and the photo):
  - nave eaves zg+4.0, ridge ~zg+6.6, roof overhang 0.35;
  - walls sun-faded white plaster #e9e3d3, roof terracotta #b95a37;
  - arched windows 1.15 x ~2.1, sill zg+1.05, dark glass, stone sills/bands;
  - bell tower 3.4 sq, cornice at zg+8.6, cap apex zg+10.4, cross to zg+11.9;
  - porch 3.4 wide, 1.9 proud, walls to zg+2.7, ridge zg+3.85.

Params: wall_color, roof_color.
"""
import math
import numpy as np
import shapely
from ks import Wall, Opening, ground

PLASTER = "#e9e3d3"      # sun-faded white plaster
PLASTER2 = "#ded7c4"     # shadowed tone (gables, porch)
ROOF = "#ab6547"         # weathered terracotta tiles, dusty not saturated
STONE = "#d8d1bf"        # sills, arch bands, cornice
GLASS = "#2c3238"        # dark window glass
LOUVER = "#3a3f45"       # belfry slats
DOOR = "#3b332a"         # dark timber door
CAP = "#c6c2b6"          # pale tower cap
METAL = "#3b3e43"        # cross

EAVES = 4.0              # nave eaves above zg (OSM height)
HW = 4.87                # half nave width
RISE = 2.55              # gable rise above eaves
OVER = 0.35              # roof overhang
TOW = 3.4                # bell tower square side
TCORN = 8.6              # tower cornice level above zg
TBELF0, TBELF1 = 5.7, 7.6    # belfry opening bottom / arch springing above zg
CAP_H = 1.8              # cap pyramid height
CW = 0.8                 # nave window width (narrow lancet, as in the photo)
WR = 1.25                # nave window rect part height (arch adds CW/2)
POR_W, POR_D, POR_H, POR_R = 3.4, 1.9, 2.7, 3.85   # porch width, depth, wall top, ridge


# ---- helpers (self-contained copies)
def _quad_ccw(pts):
    (ax, ay), (bx, by), (cx, cy) = pts[0], pts[1], pts[2]
    return pts if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else pts[::-1]


def _prism(m, mat, w, q, n0, n1, color):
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


def arch_openings(uc, v0, vs, rw, nb=6):
    """Rectangular Opening list cutting a rectangle plus a semicircular top,
    stepped in nb disjoint strips (each the top chord of its band, so the thin
    slivers left over are hidden behind the applied arch band)."""
    op = [Opening(uc - rw, v0, 2 * rw, vs - v0, depth=0.0)]
    for k in range(nb):
        a0, a1 = math.pi * k / (2 * nb), math.pi * (k + 1) / (2 * nb)
        hw = rw * math.cos(a1)
        vv = vs + rw * math.sin(a0)
        hh = rw * (math.sin(a1) - math.sin(a0))
        op.append(Opening(uc - hw, vv, 2 * hw, hh, depth=0.0))
    return op


def arch_fill(m, w, uc, v0, vs, rw, n=-.12, color=GLASS):
    """Glazing for an opening already cut by arch_openings: ONE rectangular pane
    recessed behind the wall, tall enough to reach the arch top. Where the pane
    is wider than the round head the wall itself hides it, so the visible glass
    follows the arch exactly. (A stepped fan was coplanar with this pane and
    z-fought into pale ghosts.)"""
    m.panel("glass", w, uc - rw, v0, 2 * rw, vs - v0 + rw, n, color)


def arch_band(m, w, uc, vs, rw, r_out=0.22, n0=0.02, n1=0.12, nb=10, color=STONE):
    for k in range(nb):
        t0, t1 = math.pi * k / nb, math.pi * (k + 1) / nb
        q = _quad_ccw([(uc + rw * math.cos(t0), vs + rw * math.sin(t0)),
                       (uc + (rw + r_out) * math.cos(t0), vs + (rw + r_out) * math.sin(t0)),
                       (uc + (rw + r_out) * math.cos(t1), vs + (rw + r_out) * math.sin(t1)),
                       (uc + rw * math.cos(t1), vs + rw * math.sin(t1))])
        _prism(m, "concrete", w, q, n0, n1, color)


def tent(m, mat, ring, zb, height, hw, color, sides_smooth=True):
    """Tent/pyramid roof over a ring: z rises linearly from the boundary.
    The ring must have enough vertices along its edges for the slope to show."""
    g = shapely.Polygon(ring)
    shapely.prepare(g.boundary)
    z = lambda xs, ys: zb + height * np.minimum(1.0, shapely.distance(g.boundary, shapely.points(xs, ys)) / hw)
    m.polygon(mat, list(g.exterior.coords)[:-1], z, color=color)


def pyramid(m, mat, ring, zb, height, color):
    """Sharp pyramid: corners at zb, one apex above the centroid."""
    import numpy as _np
    c = _np.mean(_np.array(ring), axis=0)
    apex = (c[0], c[1], zb + height)
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        m.tri(mat, _np.array([(*p, zb), (*q, zb), apex]), None, color)


# ---- the pieces
def win_cut(u, v0, rect, rw):
    """Opening list for one round-arched window; returns (openings, springing)."""
    vs = v0 + rect
    return arch_openings(u, v0, vs, rw), vs


def win_dress(m, w, u, v0, vs, rw, r_out):
    """Recessed dark glazing, stone arch band and sill for an already-cut window."""
    arch_fill(m, w, u, v0, vs, rw)
    arch_band(m, w, u, vs, rw, r_out=r_out, n0=.02, n1=.10)
    m.block("concrete", w, u - rw - .16, v0 - .18, 2 * rw + .32, .18, 0, .12, STONE)


def belfry(m, w, zg, z0, lod):
    """One arched louvered opening of the bell tower."""
    uc, rw = w.L / 2, .45
    a0 = TBELF0 + (zg - z0)     # opening bottom, in wall coords (v from z0)
    sp = TBELF1 + (zg - z0)     # arch springing
    if lod == 0:
        m.wall("plaster", w, arch_openings(uc, a0, sp, rw), color=PLASTER)
        arch_fill(m, w, uc, a0, sp, rw, n=-.12, color=LOUVER)
        for k in range(4):         # louver slats
            m.block("concrete", w, uc - rw - .05, a0 + .22 + k * .4, 2 * rw + .1, .1, -.02, .07, LOUVER)
    else:
        m.wall("plaster", w, color=PLASTER)
        m.panel("glass", w, uc - rw, a0, 2 * rw, sp - a0 + rw, .02, LOUVER)


def cross_(m, x, y, zb, lod):
    """Dark metal Orthodox cross on the cap."""
    s = 6 if lod == 0 else 4
    m.tube("metal_dark", [(x, y, zb), (x, y, zb + 1.5)], [.045, .045], sides=s, color=METAL)
    for zz, half in ((zb + 1.12, .30), (zb + .82, .19)):
        m.box("metal_dark", (x, y, zz), (2 * half, .05, .05), 0, METAL)


def build(b, m, lod, r, P):
    z0, zg = b.z0, b.zg
    ZE = zg + EAVES
    PLASTER_C = P.get("wall_color") or PLASTER
    ROOF_C = P.get("roof_color") or ROOF
    ring = [tuple(p[:2]) for p in b.ring]
    R = shapely.Polygon(ring)
    n = len(ring)

    # --- locate the parts of the outline
    north = south = west = None
    apse = []
    for i, e in enumerate(b.edges):
        p, q = ring[i], ring[(i + 1) % n]
        nx, ny = e["normal"]
        if e["len"] > 20:
            if ny > 0: north = i
            else: south = i
        elif e["len"] > 8 and nx < -.9:
            west = i
        elif e["len"] < 1.6:
            apse.append(i)

    # south wall frame: d along the wall (west->east), nout outward, org at its west corner
    d = np.array([ring[(south + 1) % n][0] - ring[south][0], ring[(south + 1) % n][1] - ring[south][1]])
    d = d / np.hypot(*d)
    nout = np.array([d[1], -d[0]])
    org = np.array(ring[south])
    rot = math.degrees(math.atan2(d[1], d[0]))
    # bell tower as a corner pavilion at the west end: flush with the south wall
    # line and the west end (4 cm proud so no surface is coplanar with the nave
    # walls), shaft continuous from the ground, roof butting into it as in the photo
    tc = org + d * 1.66 - nout * 1.66

    # --- nave walls (all to the eaves); ONE m.wall call per wall, all openings
    # together - calling it per window would stack copies of the wall and the
    # later solid copies would cover the holes.
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        w = Wall(p, q, z0, ZE)
        if w.L < 0.3 or lod == 2:
            continue
        win = []                                   # (u, v0, rect, rw, r_out)
        if i in (north, south):
            # four arched windows per long wall, EVEN bays (no blank ends).
            # South wall starts clear of the tower/porch (x < 3.9); the north
            # wall's u runs from the east end, bays are symmetric so it matches.
            u0 = 3.9 if i == south else 0.0
            span = w.L - (4.9 if i == south else 0.0)
            for k in range(4):
                u = u0 + span * (2 * k + 1) / 8.0
                win.append((u, (zg - z0) + 1.05, WR, CW / 2, .16))
        elif i == west:
            win.append((w.L / 2, (zg - z0) + 1.05, 1.3, .5, .16))
        elif i in apse and b.edges[i]["len"] > 1.25:
            # every chord of the rounded apse gets its arched window
            win.append((w.L / 2, (zg - z0) + 1.3, .85, .30, .12))
        ops = []
        for u, v0, rect, rw, ro in win:
            o, vs = win_cut(u, v0, rect, rw)
            ops += o
        if lod == 0:
            m.wall("plaster", w, ops, color=PLASTER_C)
            for u, v0, rect, rw, ro in win:
                win_dress(m, w, u, v0, v0 + rect, rw, ro)
        else:
            m.wall("plaster", w, color=PLASTER_C)
            for u, v0, rect, rw, ro in win:
                m.panel("glass", w, u - rw, v0, 2 * rw, rect + rw, .02, GLASS)
        if lod == 0:
            m.block("concrete", w, 0, ZE - z0 - .26, w.L, .26, 0, .07, STONE)  # eaves cornice
            if i == south and w.L > 6:                  # one AC unit on the wall, as in the photo
                m.block("concrete", w, 4.25, (zg - z0) + 2.35, .8, .55, 0, .30, "#c9c5ba")
                m.panel("metal_dark", w, 4.33, (zg - z0) + 2.43, .64, .39, .32, "#40464b")

    if lod == 2:
        m.prism("flat", ring, z0, ZE, color=PLASTER_C)
        Rp = R.buffer(OVER, join_style=1)
        tent(m, "flat", list(Rp.exterior.coords)[:-1], ZE, RISE, HW + OVER, ROOF_C)
        m.prism("flat", sq_around(tc, TOW, rot), z0, zg + TCORN, color=PLASTER_C)
        m.prism("flat", sq_around(tc, TOW + .3, rot), zg + TCORN, zg + TCORN + .38, color=STONE)
        pyramid(m, "flat", sq_around(tc, TOW + .36, rot), zg + TCORN + .38, CAP_H, CAP)
        return

    # --- nave roof: gable along the long axis, half-cone over the apse
    Rp = R.buffer(OVER, join_style=1, resolution=6)
    ring_r = list(Rp.exterior.coords)[:-1]
    shapely.prepare(Rp.boundary)
    zfun = lambda xs, ys: ZE + RISE * np.minimum(1.0, shapely.distance(Rp.boundary, shapely.points(xs, ys)) / (HW + OVER)) ** .96
    m.polygon("roof_tile", ring_r, zfun, color=ROOF_C)

    # --- entrance porch at the west end of the south wall
    Pt = lambda u, off: org + d * u + nout * off
    u0, u1 = 0.0, POR_W                           # porch centred on the tower face
    wf = Wall(tuple(Pt(u0, POR_D)), tuple(Pt(u1, POR_D)), z0, zg + POR_H)     # front, faces out
    ww = Wall(tuple(Pt(u0, 0)), tuple(Pt(u0, POR_D)), z0, zg + POR_H)          # west side
    we = Wall(tuple(Pt(u1, POR_D)), tuple(Pt(u1, 0)), z0, zg + POR_H)          # east side
    uc, dw, dh = wf.L / 2, 1.5, 2.1
    dops = arch_openings(uc, zg - z0 + .02, zg - z0 + dh, dw / 2) if lod == 0 else ()
    for w in (wf, ww, we):
        m.wall("plaster", w, dops if w is wf else (), color=PLASTER2 if lod == 0 else PLASTER_C)
    # door: dark arched opening with recessed pane, stone surround
    if lod == 0:
        arch_fill(m, wf, uc, zg - z0 + .02, zg - z0 + dh, dw / 2, n=-.10, color=DOOR)
        arch_band(m, wf, uc, zg - z0 + dh, dw / 2, r_out=.2, n0=.02, n1=.14)
        for s in (-1, 1):
            m.block("concrete", wf, uc + s * (dw / 2 + .1) - .09, zg - z0, .18, dh + .1, 0, .14, STONE)
        m.block("concrete", wf, uc - dw / 2 - .3, zg - z0 - .02, dw + .6, .18, 0, .3, STONE)  # threshold
    else:
        m.panel("door", wf, uc - dw / 2, zg - z0 + .02, dw, dh + dw / 2, .04, DOOR)
    # gable roof: ridge across the porch (perpendicular to the nave wall),
    # two planar slopes east/west plus planar gable triangles north/south
    ucw, ze_, zr = (u0 + u1) / 2, zg + POR_H, zg + POR_R
    A, Bv = Pt(u0, 0), Pt(u1, 0)
    Cc, Dd = Pt(u0, POR_D), Pt(u1, POR_D)
    E1, E2 = Pt(ucw, 0), Pt(ucw, POR_D)
    m.quad("roof_tile", (*A, ze_), (*E2, zr), (*E1, zr), (*Cc, ze_), ROOF_C)
    m.quad("roof_tile", (*E2, zr), (*Bv, ze_), (*Dd, ze_), (*E1, zr), ROOF_C)
    m.tri("plaster", np.array([(*A, ze_), (*Bv, ze_), (*E2, zr)]), None, PLASTER2)
    m.tri("plaster", np.array([(*Cc, ze_), (*E1, zr), (*Dd, ze_)]), None, PLASTER2)
    # steps down to the ground at the door
    gx, gy = Pt(ucw, POR_D + .45)
    gz = float(ground(gx, gy))
    if zg - gz > .1:
        k = max(1, int(round((zg - gz) / .16)))
        for s in range(k):
            top = zg - s * (zg - gz) / k
            m.box("concrete", (gx, gy, (top + gz) / 2), (2.0, .34 * (s + 1), max(.02, top - gz)), rot, STONE)

    # --- bell tower rising through the roof behind the porch
    shaft = sq_around(tc, TOW, rot)
    if lod == 0:
        for i in range(4):
            p, q = shaft[i], shaft[(i + 1) % 4]
            w = Wall(p, q, z0, zg + TCORN)
            belfry(m, w, zg, z0, lod)
            m.block("concrete", w, 0, zg + TCORN - z0 - .38, w.L, .38, 0, .16, STONE)  # cornice
    else:
        m.prism("plaster", shaft, z0, zg + TCORN - 1.7, color=PLASTER_C)
        for i in range(4):
            p, q = shaft[i], shaft[(i + 1) % 4]
            w = Wall(p, q, zg + TCORN - 1.7, zg + TCORN)
            m.wall("plaster", w, color=PLASTER_C)
            m.panel("glass", w, w.L / 2 - .45, .02, .9, 1.6, .02, LOUVER)
        m.prism("concrete", sq_around(tc, TOW + .34, rot), zg + TCORN - .01, zg + TCORN + .38, color=STONE)
    # cornice + cap + cross
    m.prism("concrete", sq_around(tc, TOW + .34, rot), zg + TCORN, zg + TCORN + .38, color=STONE)
    pyramid(m, "plaster", sq_around(tc, TOW + .4, rot), zg + TCORN + .38, CAP_H, CAP)
    cross_(m, tc[0], tc[1], zg + TCORN + .38 + CAP_H - .1, lod)


def sq_around(c, side, rot):
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    h = side / 2
    out = []
    for u, v in ((-h, -h), (h, -h), (h, h), (-h, h)):
        out.append((c[0] + u * ca - v * sa, c[1] + u * sa + v * ca))
    return out