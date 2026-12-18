"""c46_-23: the Postbank block and the ring-road side of it. The cell adds what the
shared modules know nothing about: the three roadside billboards, the 220 kV pylon
and the conductors that cross the cell at wire height."""
import math
import numpy as np
from ks import D, ground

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
    """One cat-head 220 kV pylon: four tapered legs, one crossarm, a earth-wire peak.
    hb: half width of the base square (kept small where a service road runs close).
    arm_deg: direction the crossarm points (perpendicular to the line)."""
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
                a = (x + sx * f0(z0), y + sy * f0(z0), g + z0)
                b = (x - sx * f0(z1), y - sy * f0(z1), g + z1)
                c = (x - sx * f0(z0), y - sy * f0(z0), g + z0)
                d = (x + sx * f0(z1), y + sy * f0(z1), g + z1)
                m.tube("metal_dark", [a, b], .045, 4)
                m.tube("metal_dark", [c, d], .045, 4)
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
            dirs = []
            for k in range(n):
                s = t0 + (t1 - t0) * k / (n - 1)
                c2 = p + (q - p) * s
                z = z0 + (z1 - z0) * s - 4 * f * s * (1 - s)
                dirs.append((c2, z))
            d = q - p; d = d / np.hypot(*d); nrm = np.array([-d[1], d[0]])
            for off, dz, rr in ((-4.2, -1.0, .05), (4.2, -1.0, .05), (0.0, 5.5, .04)):
                m.tube("metal_dark", [(c[0] + nrm[0] * off, c[1] + nrm[1] * off, z + dz) for c, z in dirs], rr, 4)


BILL = [(7438.3, -6054.1, "#c9c7bd"), (7524.3, -6059.1, "#bcbfb4"), (7597.4, -6062.1, "#d0ccc2")]


def _billboards(m, lod):
    """Blank roadside advertisement panels on two posts, face towards the road."""
    for x, y, col in BILL:
        g = ground(x, y)
        L = math.hypot(1.0, -.045)
        d = (1.0 / L, -.045 / L)          # along the road (it runs ESE here)
        n = (.045 / L, 1.0 / L)           # towards the road = panel face
        P = lambda u, v, o=0.0: (x + d[0] * u + n[0] * o, y + d[1] * u + n[1] * o, g + v)
        lean = -.22 if lod == 0 else -.12
        u0, u1, v0, v1 = -2.8, 2.8, 2.75, 5.0
        if lod == 0:
            for s in (-2.6, 2.6):
                m.tube("metal_dark", [P(s, -.25), P(s, 2.9)], .1, 6, "#43474a")
                m.tube("metal_dark", [P(s, 2.6, -.04), P(s, 4.6, lean * .8 - .04)], .06, 4, "#43474a")
        m.quad("metal_dark", P(u0, v0, -.08), P(u0, v1, lean - .08), P(u1, v1, lean - .08), P(u1, v0, -.08), "#3f4245")
        m.quad("plaster", P(u0, v0, 0), P(u0, v1, lean), P(u1, v1, lean), P(u1, v0, 0), col)
        m.quad("metal_dark", P(u0, v0, .012), P(u0, v0 + .1, .012), P(u1, v0 + .1, .012), P(u1, v0, .012), "#54585b")


def build(cell, m, lod):
    _pylon(m, 7450.3, -6149.1, lod, hb=1.25)
    _wires(m, cell, lod)
    _billboards(m, lod)