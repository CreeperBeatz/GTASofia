"""c-14_09, Gorna banya north-east: a villa quarter of 1-3 floor houses on gravel
streets (ul."Don", "Gladiola"), big tree-filled plots, two weedy scrub lots.

The generic modules already place houses, trees, lamps and parked cars. What is
left empty here is the yard life of a villa street, so this cell adds:
  * worn dirt desire-lines across the two scrub lots, where people cut the corner;
  * clothes lines in side yards (posts, wires, a couple of hung sheets);
  * gravel parking pads in four side yards, with the cars that live on them;
  * volunteer shrubs, thujas and one fruit tree in the scrub lots + two trash bags;
  * a few planted shrubs / fruit trees in the front gardens.
lod 0 only: all of it is small; lod 1 gets nothing.
"""
import math
import numpy as np
from ks import ground, rng

# worn desire-lines across the scrub lots: (points, width m)
PATHS = [
    ([(-4462.1, 230.7), (-4466.5, 226.0), (-4472.0, 222.5), (-4478.0, 222.0)], 1.2),
    ([(-4449.5, 262.8), (-4444.0, 255.0), (-4436.0, 250.0), (-4430.0, 244.0)], 1.0),
]

# clothes lines in side yards: (x, y, angle deg of the wire run, length m)
LINES = [
    (-4504.2, 210.7, -119, 5.0),
    (-4495.7, 278.6, -132, 4.6),
    (-4522.5, 291.2, -99, 5.0),
    (-4497.3, 327.3, -142, 4.4),
    (-4460.6, 371.3, 126, 4.8),
    (-4485.2, 263.3, -123, 4.6),
]
SHEET = ["#7c4438", "#5d6874", "#8d8778", "#66707c"]

# low wire fences closing three front gardens: (x, y, angle deg, length m)
FENCES = [
    (-4520.5, 207.6, -28, 12.0),
    (-4474.9, 371.1, 36, 10.0),
    (-4473.2, 265.4, 147, 10.0),
    (-4552.3, 291.4, -10, 10.0),
]

# gravel parking pads: (x, y, angle deg, car model or None)
PADS = [
    (-4558.6, 304.5, -100, "logan"),
    (-4505.1, 234.9, -31, "punto"),
    (-4564.6, 318.2, 51, "wagon"),
    (-4518.9, 219.8, -118, "hatch"),
]

# volunteer growth in the two scrub lots: (x, y, tree model)
VOL = [
    (-4466.2, 210.5, "shrub"), (-4440.4, 253.5, "shrub"), (-4442.8, 238.0, "shrub"),
    (-4487.2, 237.8, "shrub_b"), (-4473.0, 231.3, "shrub"), (-4463.6, 217.3, "shrub"),
    (-4459.0, 266.6, "fruit"), (-4472.0, 247.0, "shrub_b"), (-4468.0, 228.0, "shrub"),
    (-4459.5, 245.0, "thuja"), (-4460.6, 252.8, "shrub"), (-4456.7, 275.2, "shrub_b"),
    (-4485.6, 229.7, "shrub"), (-4493.2, 234.5, "shrub_b"), (-4428.6, 279.4, "fruit"),
    (-4461.9, 258.5, "shrub"), (-4470.1, 214.2, "shrub"), (-4442.1, 288.2, "shrub_b"),
    (-4478.3, 234.6, "shrub"), (-4453.4, 211.1, "shrub"), (-4473.5, 250.5, "thuja"),
    (-4432.4, 264.0, "shrub"),
]
BAGS = [(-4464.5, 260.5), (-4435.0, 248.5)]

# planted in front gardens: (x, y, tree model, scale)
GARDEN = [
    (-4515.2, 209.1, "fruit", 1.0), (-4495.4, 239.1, "shrub", 1.1),
    (-4474.9, 371.1, "fruit", 0.9), (-4575.1, 316.7, "shrub_b", 1.0),
]


def _strip(m, pts, w, mat="soil", dz=.075):
    """Worn path: a flat strip of quads following pts, lying just over the yard surface."""
    P = [(x, y, ground(x, y) + dz) for x, y in pts]
    for i in range(len(P) - 1):
        a, b = np.asarray(P[i][:2]), np.asarray(P[i + 1][:2])
        d = b - a; L = np.hypot(*d)
        if L < 1e-6: continue
        n = np.array([-d[1], d[0]]) / L * w / 2
        m.quad(mat, (a[0] + n[0], a[1] + n[1], P[i][2]), (a[0] - n[0], a[1] - n[1], P[i][2]),
               (b[0] - n[0], b[1] - n[1], P[i + 1][2]), (b[0] + n[0], b[1] + n[1], P[i + 1][2]))


def build(cell, m, lod):
    if lod: return                                     # lod 1: nothing, the props carry it
    r = rng(cell, "yard")
    for pts, w in PATHS:
        _strip(m, pts, w)
    for x, y, ang, car in PADS:                        # gravel pad for the yard car
        a = math.radians(ang); ux, uy = math.cos(a), math.sin(a)
        vx, vy = -uy, ux
        z = ground(x, y) + .07
        p = lambda u, v: (x + ux * u + vx * v, y + uy * u + vy * v, z)
        m.quad("gravel", p(-2.6, -1.4), p(2.6, -1.4), p(2.6, 1.4), p(-2.6, 1.4))
    for x, y, ang, ln in FENCES:                       # low pipe-post wire fence, gate gap in the middle
        a = math.radians(ang); ux, uy = math.cos(a), math.sin(a)
        for t0, t1 in ((0.0, .42), (.58, 1.0)):
            p0 = (x + ux * ln * t0, y + uy * ln * t0); p1 = (x + ux * ln * t1, y + uy * ln * t1)
            n = max(2, round(ln * (t1 - t0) / 2.4))
            for k in range(n + 1):
                t = t0 + (t1 - t0) * k / n
                px, py = x + ux * ln * t, y + uy * ln * t
                m.box("metal", (px, py, ground(px, py) + .62), (.05, .05, 1.24), math.degrees(a), "#7d8288")
            for h in (.4, .75, 1.1):
                m.tube("metal_dark", [(p0[0], p0[1], ground(*p0) + h), (p1[0], p1[1], ground(*p1) + h)], .012, 3)
    for x, y, ang, ln in LINES:                        # clothes line: posts, wires, hung sheets
        a = math.radians(ang); ux, uy = math.cos(a), math.sin(a)
        z0 = ground(x, y) + .06
        for t in (0.0, ln):
            px, py = x + ux * t, y + uy * t
            m.box("wood", (px, py, z0 + .95), (.08, .08, 1.9), math.degrees(a), "#8a7a68")
        for h in (1.72, 1.45):
            m.tube("metal_dark", [(x, y, z0 + h), (x + ux * ln, y + uy * ln, z0 + h)], .012, 4)
        for k in range(2 if r.random() < .8 else 1):   # a sheet or two still on the line
            u0 = ln * r.uniform(.15, .45); u1 = u0 + ln * r.uniform(.25, .4)
            col = r.choice(SHEET); zw = z0 + 1.45
            m.quad("fabric", (x + ux * u0, y + uy * u0, zw), (x + ux * u1, y + uy * u1, zw),
                   (x + ux * u1, y + uy * u1, zw - r.uniform(.6, .85)), (x + ux * u0, y + uy * u0, zw - .7), col)


def place(cell):
    z = lambda x, y: ground(x, y) + .06
    for x, y, ang, car in PADS:
        if car: yield "vehicles/" + car, x, y, z(x, y), ang, 1.0
    for x, y, sp in VOL:
        r = rng(cell, "vol", x, y)
        yield "trees/" + sp, x, y, z(x, y), r.uniform(0, 360), r.uniform(.8, 1.25)
    for x, y in BAGS:
        yield "furniture/trashbag", x, y, z(x, y), rng(cell, "bag", x).uniform(0, 360), 1.0
    for x, y, sp, s in GARDEN:
        yield "trees/" + sp, x, y, z(x, y), rng(cell, "gard", x, y).uniform(0, 360), s