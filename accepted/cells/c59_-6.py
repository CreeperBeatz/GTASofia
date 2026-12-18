"""Cell c59_-6 (Druzhba southeast, trade-base yards): the two mapped 110 kV lattice
towers with their conductor catenaries (the lines "Горубляне;Абдовица" and
"Герман;Слатина" run exactly through them), a concrete loading apron along the
Тържище warehouse wall, and a lived-in service yard behind the gate: container,
blocks, trash bags, a van.  Nothing tall in the traffic lanes."""
import math
import shapely
from ks import ground, rng, roads, cell_box

APRON_Z = 0.13      # concrete apron above terrain
STAIN_Z = 0.15

TWR_H = 25.0        # eave height of the lattice towers, m
ARM_W = 4.0         # cross-arm half width, m

# line А "Горубляне;Абдовица" through tower (10010.8,-2713.9)
A_T = (10010.8, -2713.9)
A_W = (9999.7, -2708.8)      # ends pulled in so both parallel conductors stay inside
A_E = (10200.2, -2797.2)
# line Б "Герман;Слатина" through tower (10023.2,-2739.0)
B_T = (10023.2, -2739.0)
B_W = (9999.8, -2727.9)
B_S = (10146.2, -2798.2)

# south-west wall of the Тържище София АД warehouse (edge 3), the part inside this cell
WH_P, WH_Q = (9967.50, -2634.20), (10042.50, -2669.20)
WH_N = (-0.42, -0.91)
WH_W = 2.4

STAIN = ("#8f8b83", "#9b968c", "#b3aea4")


def _unit(p, q):
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    return (dx / L, dy / L)


def _sag(p, q):
    return min(3.5, max(0.5, 0.018 * math.hypot(q[0] - p[0], q[1] - p[1])))


def _wire(m, p, q, z, sag, lod):
    """One conductor between two 2-D points at height z, sagged parabola."""
    n = 6 if lod == 0 else 2
    prev = None
    for i in range(n + 1):
        t = i / n
        pt = (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t,
              z - 4.0 * sag * t * (1.0 - t) if lod == 0 else z)
        if prev is not None:
            m.tube("metal_dark", [prev, pt], 0.035, 4, "#5d6360")
        prev = pt


def _tower(m, c, u, gz, lod):
    """Lattice tower: 4 tapering legs, rings, one diagonal per face per segment,
    cross-arm perpendicular to the line at the top.  Returns the two arm tips (x, y, z)."""
    v = (-u[1], u[0])                                   # perpendicular = arm direction
    z0, z1, z2 = gz - 0.1, gz + 0.45 * TWR_H, gz + TWR_H
    b0, b1, b2 = 2.6, 1.7, 1.1

    def corner(z, b, su, sv):
        return (c[0] + u[0] * b * su + v[0] * b * sv,
                c[1] + u[1] * b * su + v[1] * b * sv, z)

    seg = ((z0, b0), (z1, b1), (z2, b2))
    faces = (((1, 1), (1, -1)), ((1, -1), (-1, -1)), ((-1, -1), (-1, 1)), ((-1, 1), (1, 1)))
    for k in range(2):
        za, ba = seg[k]
        zb, bb = seg[k + 1]
        for su in (1, -1):
            for sv in (1, -1):
                m.tube("metal_dark", [corner(za, ba, su, sv), corner(zb, bb, su, sv)],
                       0.09 if lod == 0 else 0.12, 4, "#6e7a72")
        if lod == 0:
            for fa, fb in faces:
                m.tube("metal_dark", [corner(za, ba, *fa), corner(zb, bb, *fb)],
                       0.05, 4, "#77857b")
    if lod == 0:
        for z, b in ((z1, b1), (z2, b2)):
            for fa, fb in faces:
                m.tube("metal_dark", [corner(z, b, *fa), corner(z, b, *fb)],
                       0.05, 4, "#77857b")
    za = gz + TWR_H - 1.0
    for s in (1, -1):
        m.tube("metal_dark", [(c[0] + v[0] * b1 * 0.5 * s, c[1] + v[1] * b1 * 0.5 * s, za),
                              (c[0] + v[0] * ARM_W * s, c[1] + v[1] * ARM_W * s, za)],
               0.07, 4, "#6e7a72")
    m.tube("metal_dark", [corner(z2, b2, 1, 1), (c[0], c[1], gz + TWR_H + 2.5)],
           0.05, 4, "#6e7a72")
    m.box("concrete", (c[0], c[1], gz + 0.05), (3.2, 3.2, 0.5), 0, "#a9a59d", bottom=False)
    return [(c[0] + v[0] * s * ARM_W, c[1] + v[1] * s * ARM_W, za) for s in (1, -1)], c


def _line(m, tower_pt, ends, lod):
    """Conductors for one line through one tower: two per span, from each cell-border
    end to the two arm tips and on to the next end."""
    tips, c = tower_pt
    z = tips[0][2]
    (e1, mid), (mid2, e2) = ends
    for tip in tips:
        ox, oy = tip[0] - c[0], tip[1] - c[1]      # keep the conductors parallel
        p1 = (e1[0] + ox, e1[1] + oy)
        p2 = (e2[0] + ox, e2[1] + oy)
        _wire(m, p1, tip, z, _sag(p1, tip), lod)
        _wire(m, tip, p2, z, _sag(tip, p2), lod)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    ua = _unit(A_W, A_E)
    g1 = ground(*A_T)
    tower_a = _tower(m, A_T, ua, g1, lod)
    _line(m, tower_a, [(A_W, A_T), (A_T, A_E)], lod)
    ub = _unit(B_W, B_S)
    g2 = ground(*B_T)
    tower_b = _tower(m, B_T, ub, g2, lod)
    _line(m, tower_b, [(B_W, B_T), (B_T, B_S)], lod)
    # concrete apron along the warehouse SW wall (part inside this cell)
    lim = cell_box(cell).buffer(1.9)
    step = 4 if lod == 0 else 16
    n = WH_N
    g = shapely.Polygon([WH_P, WH_Q, (WH_Q[0] + n[0] * WH_W, WH_Q[1] + n[1] * WH_W),
                         (WH_P[0] + n[0] * WH_W, WH_P[1] + n[1] * WH_W)]).intersection(lim)
    if not g.is_empty:
        m.drape("concrete", g, APRON_Z, step, "#a9a59d")
        if lod == 0:
            a = math.atan2(WH_Q[1] - WH_P[1], WH_Q[0] - WH_P[0])
            ux, uy = math.cos(a), math.sin(a)
            for _ in range(3):
                t = r.uniform(0.45, 0.95)
                off = r.uniform(0.4, WH_W - 0.4)
                cx, cy = WH_P[0] + ux * 75.0 * t + WH_N[0] * off, WH_P[1] + uy * 75.0 * t + WH_N[1] * off
                s = r.uniform(0.35, 0.8)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        STAIN_Z, 2, r.choice(STAIN))


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    out = []
    # service yard behind the gate: container, blocks, trash bags, a van
    out.append(("furniture/container_green", 10180.0, -2620.0, 15, 0.06))
    out.append(("furniture/block", 10175.0, -2625.0, 0, 0.06))
    out.append(("furniture/block", 10185.0, -2625.0, 30, 0.06))
    out.append(("furniture/trashbag", 10182.0, -2618.0, 40, 0.06))
    out.append(("furniture/bin_steel", 10178.0, -2624.0, 0, 0.06))
    out.append(("vehicles/ducato", 10180.0, -2606.0, -35, 0.0))
    # bins + rack by the confectionery shop front (Амстердам 24, edge 2 of w846845845)
    out.append(("furniture/bin_steel", 10168.2, -2723.3, 55, 0.06))
    out.append(("furniture/bike_rack", 10169.3, -2719.8, 145, 0.06))
    for n, x, y, rot, dz in out:
        if not n.startswith("vehicles/") and roads.in_lane(x, y, margin=0.3):
            continue
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-5, 5), 1.0