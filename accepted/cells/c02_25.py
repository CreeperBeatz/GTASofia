"""Hand-made details of cell c02_25: the 110 kV line over the mall parking.

The two "tower" points of this cell are pylons of the power line w135427045
(its vertices sit exactly on them, and the line's z values match the ground).
No shared module draws power lines, so the lattice pylons and the sagging
conductors are modelled here. Each span is clipped at the cell box, so a
neighbouring cell can draw the rest of the line without double geometry.
One bin by the picnic table, the only thing the map leaves out here."""
import math
import numpy as np
from ks import D, ground, rng

PYL = 26.5            # peak of the pylon, m above ground
ARM_Z = 20.0          # conductor crossarm level
ARM_HW = 2.4          # crossarm half length, m
COND_Z = 18.8         # side conductors hang 1.2 m under the arms
MID_Z = 21.6          # centre conductor on the short mast
EARTH_Z = 25.4        # earth wires hang under the peak arms
EARTH_HW = 1.0
BASE_HW = 1.5         # leg spread at the footing
BODY_HW = 0.7
SAG = 0.02            # sag / span of a 110 kV conductor
STEEL = "#82878a"
IRON = "#43474a"
WIRE = "#55585a"

TA = (-1367.31, 3573.02)     # pylon vertex 19, this cell
TB = (-1342.56, 3598.23)     # pylon vertex 20, this cell
N1 = (-1605.46, 3582.85)     # vertex 18, cell c00_25
N2 = (-1243.91, 3695.52)     # vertex 21, cell c02_26

# (offset across the line, height) of every conductor at both pylons
WIRE_AT = [(-ARM_HW, COND_Z), (ARM_HW, COND_Z), (0.0, MID_Z),
           (-EARTH_HW, EARTH_Z), (EARTH_HW, EARTH_Z)]


def _frame(p, q):
    """(angle of the line, cos, sin): v along the line, u across it."""
    a = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    return a, math.cos(math.radians(a)), math.sin(math.radians(a))


def _pylon(m, x, y, z, rot, lod, r):
    """One lattice pylon of the 110 kV line: four legs, two conductor crossarms,
    a peak with earth-wire arms. rot = angle of the line (crossarms across)."""
    if lod >= 2:
        m.box("flat", (x, y, z + PYL * .45), (1.8, 1.8, PYL * .9), rot)
        return
    ca, sa = math.cos(math.radians(rot + 90)), math.sin(math.radians(rot + 90))

    def W(u, v, zz):
        return (x + u * ca - v * sa, y + u * sa + v * ca, z + zz)

    sides = 4
    if lod == 1:
        for su in (-1, 1):
            for sv in (-1, 1):
                m.tube("metal", [W(su * BASE_HW, sv * BASE_HW, 0), W(su * BODY_HW, sv * BODY_HW, ARM_Z)], .09, sides, STEEL)
        for s in (-1, 1):
            m.tube("metal", [W(-ARM_HW * s, 0, ARM_Z), W(0, 0, ARM_Z)], .07, sides, STEEL)
            m.tube("metal", [W(0, 0, ARM_Z), W(0, 0, PYL)], .06, sides, STEEL)
        m.box("concrete", (x, y, z + .25), (3.4, 3.4, .5), rot)
        return
    # lod 0: legs in two segments, rings, X bracing, arms, struts, peak
    for su in (-1, 1):
        for sv in (-1, 1):
            m.tube("metal", [W(su * BASE_HW, sv * BASE_HW, 0), W(su * .95, sv * .95, 10.),
                             W(su * BODY_HW, sv * BODY_HW, ARM_Z)], .09, sides, STEEL)
    for zl, hw in ((1.2, 1.42), (5.5, 1.18), (10., BODY_HW), (14.5, BODY_HW), (19., BODY_HW)):
        c = [(-hw, -hw), (hw, -hw), (hw, hw), (-hw, hw)]
        for i in range(4):
            m.tube("metal", [W(*c[i], zl), W(*c[(i + 1) % 4], zl)], .05, sides, STEEL)
    for (z0, h0), (z1, h1) in (((0., BASE_HW), (10., .95)), ((10., .95), (ARM_Z, BODY_HW))):
        for sv in (-1, 1):                                   # X bracing on the two v faces
            m.tube("metal", [W(-h0, sv * h0, z0), W(h1, sv * h1, z1)], .04, sides, STEEL)
            m.tube("metal", [W(h0, sv * h0, z0), W(-h1, sv * h1, z1)], .04, sides, STEEL)
        for su in (-1, 1):                                   # and on the two u faces
            m.tube("metal", [W(su * h0, -h0, z0), W(su * h1, h1, z1)], .04, sides, STEEL)
            m.tube("metal", [W(su * h0, h0, z0), W(su * h1, -h1, z1)], .04, sides, STEEL)
    for s in (-1, 1):
        m.tube("metal", [W(-ARM_HW * s, 0, ARM_Z), W(0, 0, ARM_Z)], .07, sides, STEEL)
        m.tube("metal", [W(s * BODY_HW, 0, ARM_Z - 3.), W(s * ARM_HW, 0, ARM_Z)], .05, sides, STEEL)
        m.tube("metal", [W(s * EARTH_HW, 0, EARTH_Z + .6), W(0, 0, PYL)], .05, sides, STEEL)
        m.tube("metal_dark", [W(s * ARM_HW, 0, COND_Z), W(s * ARM_HW, 0, ARM_Z)], .05, sides, IRON)
        m.tube("metal_dark", [W(s * EARTH_HW, 0, EARTH_Z), W(s * EARTH_HW, 0, EARTH_Z + .6)], .04, sides, IRON)
    m.tube("metal", [W(0, 0, ARM_Z), W(0, 0, MID_Z + .5)], .06, sides, STEEL)
    m.tube("metal_dark", [W(0, 0, MID_Z), W(0, 0, MID_Z + .5)], .05, sides, IRON)
    for su in (-1, 1):
        for sv in (-1, 1):
            m.tube("metal", [W(su * BODY_HW, sv * BODY_HW, ARM_Z), W(0, 0, PYL)], .06, sides, STEEL)
    m.box("concrete", (x, y, z + .25), (3.4, 3.4, .5), rot)


def _wire(m, p, q, za, u, t0, t1, n):
    """One conductor: a sagging tube over the sub-span t0..t1 of the catenary p->q."""
    ca, sa = math.cos(math.radians(_frame(p, q)[0])), math.sin(math.radians(_frame(p, q)[0]))
    pu, pv = -sa, ca                                            # across the line
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    z0, z1 = ground(p[0], p[1]) + za, ground(q[0], q[1]) + za
    pts = []
    for i in range(n + 1):
        t = t0 + (t1 - t0) * i / n
        x = p[0] + (q[0] - p[0]) * t + pu * u
        y = p[1] + (q[1] - p[1]) * t + pv * u
        zz = z0 + (z1 - z0) * t - 4 * SAG * L * t * (1 - t)
        pts.append((x, y, zz))
    m.tube("metal", pts, .025, 3, WIRE)


def build(cell, m, lod):
    r = rng(cell, "pylon")
    za = math.radians(_frame(TA, TB)[0])
    for (x, y) in (TA, TB):
        _pylon(m, x, y, float(ground(x, y)), math.degrees(za), lod, r)
    if lod >= 2: return
    # spans: N1->TA clipped at x=-1400, TA->TB whole, TB->N2 clipped at y=3600
    tA = (-1400 - N1[0]) / (TA[0] - N1[0])
    tC = (3600 - TB[1]) / (N2[1] - TB[1])
    for u, h in WIRE_AT:
        _wire(m, N1, TA, h, u, tA, 1., 4)
        _wire(m, TA, TB, h, u, 0., 1., 5)
        _wire(m, TB, N2, h, u, 0., tC, 2)


def place(cell):
    x, y = -1301.6, 3556.2                                      # beside the picnic table
    yield "furniture/bin_steel", x, y, float(ground(x, y)) + .06, 20., 1.0