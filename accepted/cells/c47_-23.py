"""c47_-23: the east end of the ring-road strip - village houses, the Frisomat depot,
the wire yards. The cell adds the 220 kV pylon and its conductors, the flag pole at the
village entrance and the ATM on the end wall of the Postbank block (its cell's building,
but the wall and the point live in this cell)."""
import math
import numpy as np
from ks import D, ground, Wall

ATT = 30.5        # conductor height above ground at a pylon, m
SAG = .022        # sag / horizontal span


def _clip(p, q, bx):
    """Clip segment p->q (2D) to the box; returns (t0, t1) or None."""
    x0, y0, x1, y1 = bx
    t0, t1 = 0.0, 1.0
    d = (q[0] - p[0], q[1] - p[1])
    for lo, hi, a, b in ((x0, x1, d[0], p[0]), (y0, y1, d[1], p[1])):
        if abs(a) < 1e-12:
            if b < lo or b > hi: return None
            continue
        u0, u1 = (lo - b) / a, (hi - b) / a
        t0, t1 = max(t0, min(u0, u1)), min(t1, max(u0, u1))
        if t0 > t1: return None
    return (t0, t1) if t1 - t0 > 1e-6 else None


def _pylon(m, x, y, lod, hb=3.0, arm_deg=90.0):
    """One cat-head 220 kV pylon: four tapered legs, one crossarm, a earth-wire peak."""
    g = ground(x, y)
    ht, H = .9, 30.0
    ca, sa = math.cos(math.radians(arm_deg)), math.sin(math.radians(arm_deg))
    A = lambda s, o: (x + ca * s - sa * o, y + sa * s + ca * o)
    legs = [((x - hb, y - hb, g - .3), (x - ht, y - ht, g + H)),
            ((x + hb, y - hb, g - .3), (x + ht, y - ht, g + H)),
            ((x + hb, y + hb, g - .3), (x + ht, y + ht, g + H)),
            ((x - hb, y + hb, g - .3), (x - ht, y + ht, g + H))]
    for a, b in legs: m.tube("metal_dark", [a, b], .11, 5)
    m.tube("metal_dark", [(*A(-4.6, 0), g + 26.0), (*A(4.6, 0), g + 26.0)], .09, 5)
    m.tube("metal_dark", [(*A(-3.4, 0), g + 29.5), (*A(3.4, 0), g + 29.5)], .07, 4)
    m.tube("metal_dark", [(x, y, g + H), (x, y, g + 36.0)], .08, 4)
    if lod == 0:
        for z0, z1 in ((2, 12), (12, 22), (22, 30)):
            f0 = lambda z: hb + (ht - hb) * z / H
            for (sx, sy) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                m.tube("metal_dark", [(x + sx * f0(z0), y + sy * f0(z0), g + z0),
                                      (x - sx * f0(z1), y - sy * f0(z1), g + z1)], .045, 4)
                m.tube("metal_dark", [(x - sx * f0(z0), y - sy * f0(z0), g + z0),
                                      (x + sx * f0(z1), y + sy * f0(z1), g + z1)], .045, 4)
        for s in (-1, 1):   # insulator strings under the crossarm tips
            ax, ay = A(s * 4.2, 0)
            m.tube("metal", [(ax, ay, g + 26.0), (ax, ay, g + 25.0)], .05, 5)


def _wires(m, cell, lod):
    """The 220 kV line Pancharovo: every span that crosses the cell, drawn as two
    conductors and a shield wire on one catenary. All cells use the same formula,
    so the wires meet exactly at the cell borders."""
    bx = D.cells[cell]["bounds"]
    for l in D.lines:
        if l.get("kind") != "power=line": continue
        pts = [tuple(p[:2]) for p in l["pts"]]
        for i in range(len(pts) - 1):
            c = _clip(pts[i], pts[i + 1], bx)
            if not c: continue
            t0, t1 = c
            p, q = np.array(pts[i]), np.array(pts[i + 1])
            span = float(np.hypot(*(q - p)))
            if span < 40: continue
            z0, z1 = ground(*p) + ATT, ground(*q) + ATT
            f = SAG * span
            n = 9 if lod == 0 else 5
            line = []
            for k in range(n):
                s = t0 + (t1 - t0) * k / (n - 1)
                c2 = p + (q - p) * s
                line.append((c2[0], c2[1], z0 + (z1 - z0) * s - 4 * f * s * (1 - s)))
            d = q - p; d = d / np.hypot(*d); nrm = np.array([-d[1], d[0]])
            for off, dz, rr in ((-4.2, -1.0, .05), (4.2, -1.0, .05), (0.0, 5.5, .04)):
                m.tube("metal_dark", [(cx + nrm[0] * off, cy + nrm[1] * off, cz + dz) for cx, cy, cz in line], rr, 4)


def _flagpole(m, lod):
    """The village flag pole at the entrance: 12 m mast, Bulgarian trColour hanging
    half furled towards the east."""
    x, y = 7632.4, -6000.2
    g = ground(x, y)
    m.tube("metal", [(x, y, g - .3), (x, y, g + 12.0)], .07, 8)
    m.tri("metal", [(x - .12, y - .12, g + 12.0), (x + .12, y - .12, g + 12.0), (x, y, g + 12.25)])
    m.tri("metal", [(x + .12, y - .12, g + 12.0), (x + .12, y + .12, g + 12.0), (x, y, g + 12.25)])
    m.tri("metal", [(x + .12, y + .12, g + 12.0), (x - .12, y + .12, g + 12.0), (x, y, g + 12.25)])
    m.tri("metal", [(x - .12, y + .12, g + 12.0), (x - .12, y - .12, g + 12.0), (x, y, g + 12.25)])
    L = 3.3   # flag length, hanging east with a slight droop and two folds
    cols = ("#e9e7df", "#2f7d54", "#c0392b")
    for k, col in enumerate(cols):
        z0 = g + 11.85 - k * .72
        for j in range(3):
            u0, u1 = L * j / 3, L * (j + 1) / 3
            dro0, dro1 = .10 * (j / 3) ** 2, .10 * ((j + 1) / 3) ** 2
            wav = .07 * math.sin(j * 2.1)
            m.quad("fabric", (x + .08, y - .02 + wav, z0 - dro0), (x + .08, y - .02 + wav, z0 - .72 - dro0),
                   (x + u1, y - .02 + wav * .6, z0 - .72 - dro1), (x + u0, y - .02 + wav * .6, z0 - dro1), col)


def _atm(m, lod):
    """Amenity=atm 4 m along the north face of the Postbank east wing: a wall cabinet
    with a screen and a little canopy, standing 0.35 m out of the plaster."""
    if "w272136022" not in D.by_id: return
    p, q = np.array([7610.56, -6112.41]), np.array([7528.63, -6109.5])
    d = q - p; d = d / np.hypot(*d)
    n = np.array([d[1], -d[0]])          # outward = north for this edge
    g = ground(*(p + d * 4.08))
    w = Wall(p + d * 3.5, p + d * 4.7, g + .85, g + 2.15)
    m.block("metal", w, 0, 0, 1.2, 1.2, .03, .34, "#8d9294")
    if lod == 0:
        m.panel("metal_dark", w, .15, .5, .9, .55, .35)           # screen
        m.panel("metal_dark", w, .15, .18, .9, .2, .35)           # keypad shelf
        m.block("metal", w, 0, 1.2, 1.2, .08, .03, .5, "#7d8285")  # rain canopy


def build(cell, m, lod):
    _pylon(m, 7687.5, -6169.8, lod)
    _wires(m, cell, lod)
    _flagpole(m, lod)
    _atm(m, lod)