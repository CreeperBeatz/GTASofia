"""c01_06 - Ovcha kupel SE: the west stand of Stadion Slavia (r14311128).

The OSM ring of the stadium is a plain 6.5 m shell; the real place is a
football stadium with a covered grandstand on the river (west) side.  Here we
add, inside the cell: the concrete tier deck with seating rows, the white
front wall under it, the cantilevered canopy (dark ribbed underside, white
fascia) and two floodlight masts.  All heights are relative to the terrain at
each vertex, so the stand follows the slope of the hill (ground 8..12 m).
Every vertex stays either < 0.2 m or > 3.2 m above the ground: the stand is a
raised deck on a white front wall, like the real one.
"""
import math
import numpy as np
from ks import D, Mesh, ground, rng

# West arc of the stadium ring (OSM), clipped to this cell: starts where the
# wall crosses the cell edge y=-200.6, ends where it crosses x=-1401.5.
WALL = [(-1417.41, -343.12), (-1432.52, -324.89), (-1440.40, -298.52),
        (-1440.24, -275.40), (-1434.11, -257.12), (-1451.48, -250.81),
        (-1433.4, -200.6)]                        # last point: clip at the cell edge y=-200.6

STEP = 5.0                                      # station spacing along the stand, m
ROWS = 10                                       # seating rows
RISER, TREAD = .45, .85
SLAB_B, SLAB_T = 3.25, 3.60                     # deck slab bottom / top, m above ground at the wall
FRONT = 9.2                                     # stand depth from wall to pitch side, m
ZTOP = SLAB_T + RISER * ROWS                    # top row, 8.10
CANOPY = [(10.2, 10.60), (8.0, 11.15), (5.5, 11.75), (3.0, 12.25), (1.0, 12.55), (0.0, 12.65)]
CAN_T = .32                                     # canopy thickness, m
CONC, CONC2, WHITE, DARK = "#b9bdc1", "#a7abae", "#e2e3e1", "#33363a"
SEAT_A, SEAT_B, RIS_C = "#dfe2e4", "#8b9299", "#b4b8bb"


def stations():
    """Polyline along the wall, walked south -> north so 'right of travel' = towards the pitch."""
    P = np.asarray(WALL, float)
    out = [P[0]]
    for a, b in zip(P[:-1], P[1:]):
        n = max(1, int(round(math.hypot(*(b - a)) / STEP)))
        out += [a + (b - a) * i / n for i in range(1, n + 1)]
    P = np.asarray(out)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.column_stack([T[:, 1], -T[:, 0]])            # right of travel = east = pitch side
    # reference height = the HIGHEST ground under the station's width, so that every
    # deck vertex stays > 3.2 m above its own ground (the stand is a raised deck)
    Z = ground(P[:, 0], P[:, 1])
    for o in (2.0, 4.0, 6.0, 8.0, FRONT):
        Z = np.maximum(Z, ground(P[:, 0] + N[:, 0] * o, P[:, 1] + N[:, 1] * o))
    return P, N, T, Z


def stair():
    """(offset, height) profile of the seating staircase, front bottom to back top."""
    p, z, o = [(FRONT, SLAB_T)], SLAB_T, FRONT
    for _ in range(ROWS):
        p.append((o, z + RISER)); o -= TREAD; p.append((o, z + RISER)); z += RISER
    p.append((0.0, z))
    return p


def build(cell, m, lod):
    P, N, T, Z = stations()
    n = len(P)
    at = lambda i, o, dz: (P[i][0] + N[i][0] * o, P[i][1] + N[i][1] * o, Z[i] + dz)
    stair_p = stair()
    top, bot = CANOPY, [(o, h - CAN_T) for o, h in CANOPY]

    for i in range(n - 1):
        # white front wall under the deck, local ground -> slab bottom
        xf, yf = P[i] + N[i] * FRONT; xb, yb = P[i + 1] + N[i + 1] * FRONT
        m.quad("concrete", (xf, yf, ground(xf, yf) - .15), (xb, yb, ground(xb, yb) - .15),
               (xb, yb, Z[i + 1] + SLAB_B), (xf, yf, Z[i] + SLAB_B), color=WHITE)
        # slab edge, then the sloped soffit closing the void under the tiers
        m.quad("concrete", at(i, FRONT, SLAB_B), at(i + 1, FRONT, SLAB_B), at(i + 1, FRONT, SLAB_T), at(i, FRONT, SLAB_T), color=CONC)
        m.quad("concrete", at(i, FRONT, SLAB_B), at(i, 0, SLAB_B), at(i + 1, 0, SLAB_B), at(i + 1, FRONT, SLAB_B), color=CONC2)
        m.quad("concrete", at(i, FRONT, SLAB_T), at(i, 0, ZTOP), at(i + 1, 0, ZTOP), at(i + 1, FRONT, SLAB_T), color=CONC2)
        if lod == 1:
            continue
        # seating rows: riser faces the pitch, tread takes the seat colour
        for k in range(ROWS):
            o0, o1 = FRONT - k * TREAD, FRONT - (k + 1) * TREAD
            z0, z1 = SLAB_T + k * RISER, SLAB_T + (k + 1) * RISER
            m.quad("concrete", at(i, o0, z0), at(i + 1, o0, z0), at(i + 1, o0, z1), at(i, o0, z1), color=RIS_C)
            m.quad("concrete", at(i, o0, z1), at(i + 1, o0, z1), at(i + 1, o1, z1), at(i, o1, z1),
                   color=SEAT_B if k in (1, 2, 6, 7) else SEAT_A)
        m.quad("concrete", at(i, FRONT - ROWS * TREAD, ZTOP), at(i + 1, FRONT - ROWS * TREAD, ZTOP), at(i + 1, 0, ZTOP), at(i, 0, ZTOP), color=CONC)
        # handrail in front of the lowest row
        m.quad("metal_dark", at(i, FRONT - .2, SLAB_T + 1.0), at(i + 1, FRONT - .2, SLAB_T + 1.0),
               at(i + 1, FRONT - .2, SLAB_T + 1.06), at(i, FRONT - .2, SLAB_T + 1.06), color=DARK)
        if i % 2 == 0:
            for s in (-.03, .03):
                m.quad("metal_dark", at(i, FRONT - .2 + s, SLAB_T), at(i, FRONT - .2 - s, SLAB_T),
                       at(i, FRONT - .2 - s, SLAB_T + 1.06), at(i, FRONT - .2 + s, SLAB_T + 1.06), color=DARK)
        # columns under the deck, every 3rd station
        if i % 3 == 0:
            x0, y0, _ = at(i, 8.6, 0)
            zb0 = ground(x0, y0) - .1
            zt = Z[i] + SLAB_B
            w, e = .45, .22
            dx, dy = N[i]
            p = [(x0 - dy * e, y0 + dx * e), (x0 + dy * e, y0 - dx * e),
                 (x0 + dy * e + T[i][0] * w, y0 - dx * e + T[i][1] * w), (x0 - dy * e + T[i][0] * w, y0 + dx * e + T[i][1] * w)]
            m.quad("concrete", (p[0][0], p[0][1], zb0), (p[0][0], p[0][1], zt), (p[1][0], p[1][1], zt), (p[1][0], p[1][1], zb0), color=CONC2)
            m.quad("concrete", (p[1][0], p[1][1], zb0), (p[1][0], p[1][1], zt), (p[2][0], p[2][1], zt), (p[2][0], p[2][1], zb0), color=CONC2)
            m.quad("concrete", (p[2][0], p[2][1], zb0), (p[2][0], p[2][1], zt), (p[3][0], p[3][1], zt), (p[3][0], p[3][1], zb0), color=CONC2)
            m.quad("concrete", (p[3][0], p[3][1], zb0), (p[3][0], p[3][1], zt), (p[0][0], p[0][1], zt), (p[0][0], p[0][1], zb0), color=CONC2)
        # canopy: top surface, dark underside, white fascia at the front edge
        for k in range(len(top) - 1):
            (oa, ha), (ob, hb) = top[k], top[k + 1]
            m.quad("metal", at(i, oa, ha), at(i + 1, oa, ha), at(i + 1, ob, hb), at(i, ob, hb), color="#c9ccd0")
            (ua, ua_h), (ub, ub_h) = bot[k], bot[k + 1]
            m.quad("metal_dark", at(i, ua, ua_h), at(i, ub, ub_h), at(i + 1, ub, ub_h), at(i + 1, ua, ua_h), color=DARK)
        m.quad("flat", at(i, top[0][0], bot[0][1]), at(i + 1, top[0][0], bot[0][1]), at(i + 1, top[0][0], top[0][1]), at(i, top[0][0], top[0][1]), color="#eceeed")
        if lod == 0:
            # radial ribs under the canopy, every 2nd station
            if i % 2 == 0:
                for k in range(len(bot) - 1):
                    (oa, ha), (ob, hb) = bot[k], bot[k + 1]
                    m.quad("metal_dark", at(i, oa, ha), at(i, ob, hb), at(i, ob, hb - .45), at(i, oa, ha - .45), color="#1c1e20")
            # struts from the top row to the canopy back edge
            if i % 4 == 0:
                x, y = P[i][0] + N[i][0] * .3, P[i][1] + N[i][1] * .3
                m.tube("metal_dark", [(x, y, Z[i] + ZTOP), (x, y, Z[i] + bot[-1][1] + .1)], .12, sides=5, color=DARK)

    # end caps of the canopy at both ends of the stand
    for i, sgn in ((0, -1), (n - 1, 1)):
        ring = [at(i, o, h) for o, h in top] + [at(i, o, h) for o, h in bot][::-1]
        for j in range(1, len(ring) - 1):
            m.tri("flat", [ring[0], ring[j], ring[j + 1]] if sgn > 0 else [ring[0], ring[j + 1], ring[j]], color="#eceeed")

    # floodlight masts: one at the data point inside the bowl, one at the south corner
    for (x, y), h in (((-1415.0, -300.0), 21.0), ((-1406.0, -338.0), 19.0)):
        z0 = ground(x, y) - .1
        m.tube("metal_dark", [(x, y, z0), (x, y, z0 + h)], .22, sides=6, color="#3a3d40")
        m.box("metal_dark", (x, y, z0 + h + .5), (2.6, .7, 1.6), rot=20, color="#33363a")


