"""Томб на княз Александър I Батенберг (Градинката на СУ, бул. Цар Освободител).

A small neo-baroque crypt chapel: an almost square rusticated ashlar block with
a giant semicircular archivolt lunette on every face, a two-column pediment
portal with dark-green star-panelled doors and a bronze wreath relief on the
front (NW) face, a leaded semicircular window on the SW face, blind panelled
frames on the other two, corner acroteria pinnacles, a grey stylobate with a
grand staircase and sloped parapets, and a ribbed chartreuse dome crowned by
a dark-bronze crown lantern with a cross.

Visible parts (metres, from the five cityphotos):
  - plan ~8.7 x 8.5 m rotated square; stylobate 1.15, body to cornice 7.2;
  - lunette arches spring at 3.8, three stepped bands out to r 3.4;
  - dome r ~2.9 rising 3.1 above the cornice, crown + cross to ~12.3;
  - stone #d9cfb6, plinth/stairs grey, dome #b8c73a, bronze #3d4438.

Params: none.
"""
import math
import numpy as np
from ks import Wall, Opening

# ---- colours (muted; the dome is the only saturated note, as in the photos)
STONE = "#d9cfb6"        # warm beige ashlar
STONE2 = "#cfc5ab"       # alternating archivolt band tone
JOINT = "#ab9f83"        # rustication shadow line
PLINTH = "#a9a49a"       # grey stylobate
STAIR = "#b5b0a5"        # steps and parapets
CHART = "#b8c73a"        # chartreuse dome
RIB = "#4a5230"          # dome ribs, dark olive bronze
BRONZE = "#3d4438"       # crown lantern, wreath relief
DOOR = "#2c3e33"         # dark green doors
DOOR2 = "#42543f"        # door panel frames
GLASS_D = "#39424a"      # leaded glass
DARK = "#2b3036"

V_PLINTH = 1.15          # stylobate top above ground
V_SPRING = 3.8           # lunette springing above ground
V_COR = 7.2              # cornice line above ground
STEPS = 8
RISE = V_PLINTH / STEPS


# ---------------------------------------------------------------- helpers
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


def arch_band(m, w, uc, vs, rw, r_out=0.42, n0=0.06, n1=0.22, nb=12, color=STONE):
    """Proud stepped voussoir band following a semicircle (springing at vs)."""
    for k in range(nb):
        t0, t1 = math.pi * k / nb, math.pi * (k + 1) / nb
        q = _quad_ccw([(uc + rw * math.cos(t0), vs + rw * math.sin(t0)),
                       (uc + (rw + r_out) * math.cos(t0), vs + (rw + r_out) * math.sin(t0)),
                       (uc + (rw + r_out) * math.cos(t1), vs + (rw + r_out) * math.sin(t1)),
                       (uc + rw * math.cos(t1), vs + rw * math.sin(t1))])
        _prism(m, "concrete", w, q, n0, n1, color)


def arch_openings(uc, v0, vs, rw):
    """Openings cutting a rectangle plus a semicircular top (stepped bands)."""
    op = [Opening(uc - rw, v0, 2 * rw, vs - v0, depth=0.0)]
    nb = 4
    for k in range(nb):
        a0, a1 = math.pi * k / nb, math.pi * (k + 1) / nb
        hw = rw * math.cos(a0)
        vv = vs + rw * math.sin(a0)
        hh = rw * (math.sin(a1) - math.sin(a0))
        op.append(Opening(uc - hw, vv, 2 * hw, hh + .02, depth=0.0))
    return op


def arch_fill(m, w, uc, v0, vs, rw, n=-0.16, color=GLASS_D, nb=10):
    """Recessed arched glazing for an opening cut by arch_openings."""
    m.panel("glass", w, uc - rw, v0, 2 * rw, vs - v0, n, color)
    c = w.at(uc, vs, n)
    for k in range(nb):
        a0, a1 = math.pi * k / nb, math.pi * (k + 1) / nb
        p0 = w.at(uc + rw * math.cos(a0), vs + rw * math.sin(a0), n)
        p1 = w.at(uc + rw * math.cos(a1), vs + rw * math.sin(a1), n)
        m.tri("glass", np.array([c, p0, p1]), None, color)


def rusticate(m, w, v0, v1):
    """Horizontal ashlar joint lines as thin proud bands."""
    L = w.L
    v = v0
    while v < v1:
        m.block("concrete", w, .30, v, L - .60, .09, 0, .055, JOINT)
        v += .52


# ---------------------------------------------------------------- build
def build(b, m, lod, r, P):
    z0, zg = b.z0, b.zg
    ring = [tuple(p[:2]) for p in b.ring]
    vg = zg - z0                       # ground level in wall coords
    ZT = zg + V_COR                    # wall top (cornice line)

    # which edge is which: front = normal ~ (0.75,-0.66) NW, window = SW
    def nrm(i):
        n = b.edges[i]["normal"]
        return np.array([n[0], n[1]])

    front_i, win_i = 1, 0
    bf, bw_ = nrm(front_i), nrm(win_i)
    best = max(range(len(ring)), key=lambda i: nrm(i) @ np.array([.75, -.66]))
    if nrm(best) @ np.array([.75, -.66]) > .8:
        front_i = best
    best = max(range(len(ring)), key=lambda i: nrm(i) @ np.array([-.66, -.75]))
    if nrm(best) @ np.array([-.66, -.75]) > .8:
        win_i = best
    side_is = [i for i in range(len(ring)) if i not in (front_i, win_i)]

    if lod == 2:
        m.prism("flat", ring, z0, ZT, top=False, color=STONE)
        c = np.array(shapely_centroid(ring))
        prof = [(2.5, 0), (2.9, 1.0), (2.1, 2.4), (.5, 3.0), (0, 3.05)]
        m.revolve("flat", prof, (c[0], c[1], zg + V_COR - .2), 6, CHART)
        return

    walls = {}
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        if b.edges[i]["len"] < .4:
            continue
        walls[i] = Wall(p, q, z0, ZT)

    # ---- walls, plinth, cornice, impost, rustication
    for i, w in walls.items():
        op = []
        if i == win_i and lod <= 1:
            uc, rw = w.L / 2, 1.80
            op = arch_openings(uc, vg + 2.35, vg + V_SPRING, rw)
        m.wall("plaster", w, op, color=STONE)
        if i == win_i:
            uc = w.L / 2
            arch_fill(m, w, uc, vg + 2.35, vg + V_SPRING, 1.80)
            if lod == 0:
                # leaded muntins: cross bars + stepped diagonals, proud of the glass
                m.panel("metal_dark", w, uc - .05, vg + 2.35, .10, V_SPRING - 2.35 + 1.80, -.12, DARK)
                for hv in (2.7, 3.3):
                    m.panel("metal_dark", w, uc - 1.80, vg + hv, 3.6, .08, -.12, DARK)
                for a in (.55, .95, 2.19, 2.59):
                    for t in (.3, .5, .7, .9):
                        u = uc + 1.62 * t * math.cos(a)
                        v = vg + V_SPRING + 1.62 * t * math.sin(a)
                        m.panel("metal_dark", w, u - .10, v - .10, .20, .20, -.12, DARK)
                arch_band(m, w, uc, vg + V_SPRING, 1.80, r_out=.34, n0=.02, n1=.26, nb=10, color=STONE2)
        m.block("concrete", w, 0, 0, w.L, vg + V_PLINTH, 0, .18, PLINTH)          # stylobate
        m.block("concrete", w, .05, vg + V_COR - .64, w.L - .10, .08, 0, .07, DARK)   # shadow under cornice
        m.block("concrete", w, 0, vg + V_COR - .55, w.L, .55, 0, .34, STONE2)     # cornice
        m.block("concrete", w, .05, vg + V_SPRING - .26, w.L - .10, .06, 0, .06, JOINT)   # shadow under impost
        m.block("concrete", w, .15, vg + V_SPRING - .18, w.L - .30, .36, 0, .18, STONE)  # impost
        if lod == 0:
            rusticate(m, w, vg + V_PLINTH + .25, vg + V_SPRING - .55)

    # ---- giant lunette arches on every face (four stepped bands, deep relief)
    for i, w in walls.items():
        uc, nb = w.L / 2, 12 if lod == 0 else 7
        for k, (r0, r1, n1) in enumerate([(2.2, 2.6, .30), (2.6, 3.0, .42), (3.0, 3.4, .54), (3.4, 3.68, .62)]):
            if lod == 2:
                break
            arch_band(m, w, uc, vg + V_SPRING, r0, r_out=r1 - r0,
                      n0=.06, n1=n1 if lod == 0 else .24, nb=nb,
                      color=STONE if k % 2 == 0 else STONE2)

    # ---- corner pilasters + acroteria pinnacles
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        if b.edges[i]["len"] < .4:
            continue
        w = walls[i]
        m.block("concrete", w, .05, vg + V_PLINTH, .5, V_COR - V_PLINTH, 0, .10, STONE2)
        m.block("concrete", w, w.L - .55, vg + V_PLINTH, .5, V_COR - V_PLINTH, 0, .10, STONE2)
        if lod == 0:
            for uu in (.34, w.L - .34):
                x, y, _z = w.at(uu, 0, .18)
                m.box("concrete", (x, y, zg + V_COR + .38), (.72, .62, .72), w.angle, STONE)
                m.box("concrete", (x, y, zg + V_COR + .86), (.88, .40, .30), w.angle, STONE2)
                m.tube("concrete", [(x, y, zg + V_COR + 1.01), (x, y, zg + V_COR + 1.47)],
                       [.17, .11], sides=6, color=STONE)

    # ---- front portal: columns, pediment, star doors, wreath relief
    w = walls[front_i]
    uc, L = w.L / 2, w.L
    v0 = vg + V_PLINTH
    m.panel("door", w, uc - .85, v0, 1.7, 2.9, .05, DOOR)
    if lod == 0:
        for sx in (-1, 1):                       # two leaves, three panels each
            for k in range(3):
                pu = uc + sx * .42 - .30
                pv = v0 + .18 + k * .92
                m.panel("door", w, pu, pv, .60, .74, .09, DOOR2)
                m.panel("door", w, pu + .24, pv + .31, .12, .12, .11, DOOR)
    # surround: pilasters, entablature, pediment
    for sx in (-1, 1):
        m.block("concrete", w, uc + sx * 1.34 - .20, v0, .40, 3.15, 0, .26, STONE2)
    m.block("concrete", w, uc - 1.74, v0 + 3.15, 3.48, .38, 0, .30, STONE)
    ped = _quad_ccw([(uc - 1.74, v0 + 3.53), (uc + 1.74, v0 + 3.53), (uc, v0 + 4.17)])
    _prism(m, "concrete", w, ped, 0, .28, STONE)
    # engaged columns with capitals
    for sx in (-1, 1):
        x, y, _z = w.at(uc + sx * .98, 0, .34)
        m.tube("concrete", [(x, y, zg + v0 + .05), (x, y, zg + v0 + 3.05)], [.22, .20],
               sides=10 if lod == 0 else 6, color=STONE)
        m.box("concrete", (x, y, zg + v0 + .13), (.58, .58, .26), w.angle, STONE2)
        m.box("concrete", (x, y, zg + v0 + 3.14), (.60, .60, .28), w.angle, STONE2)
    # bronze wreath relief in the lunette: one clean medallion
    if lod == 0:
        x, y, _z = w.at(uc, vg + 5.55, 0)
        nx, ny = w.d[0], w.d[1]
        m.tube("metal_dark", [(x + nx * .04, y + ny * .04, _z), (x + nx * .22, y + ny * .22, _z)],
               [.48, .44], sides=12, color=BRONZE)
        m.box("concrete", (x + nx * .26, y + ny * .26, _z + .02), (.24, .24, .38), w.angle, BRONZE)

    # ---- blind panelled frames on the two side faces
    for i in side_is:
        w = walls[i]
        uc = w.L / 2
        m.block("concrete", w, uc - 1.7, vg + 1.45, 3.4, 1.95, 0, .14, STONE2)   # panel plate
        m.panel("plaster", w, uc - 1.35, vg + 1.75, 2.7, 1.45, .16, STONE)       # recessed field
        for sx in (-1, 1):
            m.block("concrete", w, uc + sx * 1.55 - .14, vg + 1.45, .28, 1.95, .14, .24, STONE)
        m.block("concrete", w, uc - 1.85, vg + 3.40, 3.7, .26, .14, .30, STONE)  # entablature
        if lod == 0:
            m.block("concrete", w, uc - 1.95, vg + 3.66, 3.9, .14, .14, .26, STONE2)

    # ---- staircase with sloped parapets on the front
    w = walls[front_i]
    uc = w.L / 2
    hw = 2.5
    for k in range(STEPS):
        vt = vg + (STEPS - k) * RISE
        nt = .38 + k * .30
        m.block("concrete", w, uc - hw, 0, 2 * hw, vt, 0, nt, STAIR)
        for sx in (-1, 1):
            m.block("concrete", w, uc + sx * (hw + .30) - (.30 if sx > 0 else 0), 0, .30,
                    vt + .80, 0, nt + .08, STAIR)
    if lod == 0:
        for sx in (-1, 1):                       # newel posts at the foot
            x, y, _z = w.at(uc + sx * (hw + .15), 0, 1.35)
            m.box("concrete", (x, y, zg + .55), (.55, .55, 1.1), w.angle, STAIR)

    # ---- flat roof cap, parapet, drum, ribbed chartreuse dome, crown, cross
    m.polygon("flat", ring, ZT - .05, color=STONE2)
    for i, w in walls.items():
        m.block("concrete", w, 0, vg + V_COR, w.L, .38, .02, .12, STONE)   # low attic parapet
    ring_c = np.array([sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)])
    sides = 14 if lod == 0 else 8
    m.revolve("plaster", [(2.40, -.4), (2.40, .7)], (ring_c[0], ring_c[1], zg + V_COR), sides, STONE2)
    prof = [(2.30, 0), (2.62, .45), (2.72, 1.0), (2.55, 1.7), (2.05, 2.5),
            (1.30, 3.1), (.62, 3.45), (.40, 3.55)]
    zb = zg + V_COR + .55
    m.revolve("roof_metal", prof, (ring_c[0], ring_c[1], zb), sides, CHART)
    if lod == 0:
        for k in range(12):                      # thin dark ribs down the dome
            a = 2 * math.pi * k / 12
            pts = [(ring_c[0] + rr * math.cos(a) * 1.004, ring_c[1] + rr * math.sin(a) * 1.004, zb + h + .01)
                   for rr, h in prof[:-1]]
            m.tube("metal_dark", pts, .032, sides=4, color=RIB)
    zc = zb + 3.53                               # crown lantern
    m.revolve("metal_dark", [(.55, 0), (.6, .1), (.46, .26), (.42, .4), (.58, .72), (.5, .86)],
              (ring_c[0], ring_c[1], zc), 10, BRONZE)
    if lod == 0:
        for k in range(8):                       # crown points
            a = 2 * math.pi * k / 8
            px, py = ring_c[0] + .55 * math.cos(a), ring_c[1] + .55 * math.sin(a)
            m.box("metal_dark", (px, py, zc + .95), (.1, .1, .3), math.degrees(a), BRONZE)
    m.tube("metal_dark", [(ring_c[0], ring_c[1], zc + .86), (ring_c[0], ring_c[1], zc + 1.12)], [.09, .06], sides=6, color=BRONZE)
    m.box("metal_dark", (ring_c[0], ring_c[1], zc + 1.34), (.06, .06, .5), 0, BRONZE)
    m.box("metal_dark", (ring_c[0], ring_c[1], zc + 1.42), (.34, .06, .06), 0, BRONZE)


def shapely_centroid(ring):
    a = np.array(ring)
    x, y = a[:, 0], a[:, 1]
    f = np.roll(x, -1) * y - x * np.roll(y, -1)
    A = f.sum() / 2
    cx = ((x + np.roll(x, -1)) * f).sum() / (6 * A)
    cy = ((y + np.roll(y, -1)) * f).sum() / (6 * A)
    return (cx, cy)