"""c46_-24: the green belt south of the pitch - the Кална река stream gets its water,
the car wash gets a fascia sign. Everything else (pitch, parkings, paths, trees, lamps)
is built by the shared ground and props modules."""
import math
import numpy as np
from ks import D, ground

HW = 1.9          # half width of the water surface, m
WZ = .22          # water surface above the stream bed line, m
STEP = 3.0        # sampling along the stream, m


def _clip(p, q, bx):
    """Clip segment p->q (2D) to the cell box; returns (t0, t1) or None."""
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


def _stream(cell):
    """[(x, y, z), ...] polylines of the open stream inside the cell (the culvert
    segment tagged tunnel is skipped - the water runs under there)."""
    bx = D.cells[cell]["bounds"]
    out = []
    for l in D.lines:
        if l.get("kind") != "waterway=stream": continue
        tags = l.get("tags") or {}
        if tags.get("tunnel") or tags.get("layer") == "-1": continue
        pts = [tuple(p[:2]) for p in l["pts"]]
        zs = list(l["z"])
        for i in range(len(pts) - 1):
            c = _clip(pts[i], pts[i + 1], bx)
            if not c: continue
            (t0, t1) = c
            p, q = np.array(pts[i]), np.array(pts[i + 1])
            z0, z1 = zs[i], zs[i + 1]
            n = max(2, int(np.hypot(*(q - p)) * (t1 - t0) / STEP) + 1)
            line = [(float(p[0] + (q[0] - p[0]) * (t0 + (t1 - t0) * k / (n - 1))),
                     float(p[1] + (q[1] - p[1]) * (t0 + (t1 - t0) * k / (n - 1))),
                     float(z0 + (z1 - z0) * (t0 + (t1 - t0) * k / (n - 1)))) for k in range(n)]
            out.append(line)
    return out


def _water(m, cell):
    for line in _stream(cell):
        for i in range(len(line) - 1):
            a, b = np.array(line[i]), np.array(line[i + 1])
            d = b[:2] - a[:2]; L = np.hypot(*d)
            if L < 1e-6: continue
            d /= L; n = np.array([-d[1], d[0]])
            l0, r0 = a[:2] + n * HW, a[:2] - n * HW
            l1, r1 = b[:2] + n * HW, b[:2] - n * HW
            # "water" mirrors the sky white at grazing angles; a rough mottled
            # surface reads as shallow silt water instead
            m.quad("concrete", (l0[0], l0[1], a[2] + WZ), (r0[0], r0[1], a[2] + WZ),
                   (r1[0], r1[1], b[2] + WZ), (l1[0], l1[1], b[2] + WZ), color="#576659")


def _carwash_sign(m):
    """МИВКА fascia on the long road-facing wall of the car wash ( Куадра Младост ).
    The sign atlas has no car-wash fascia, so the lettering is drawn by hand:
    white box strokes on a deep blue face, the way Bulgarian мивки actually look."""
    b = D.by_id.get("w1248133663")
    if not b: return
    R = b["ring"]
    if sum(R[i][0] * R[(i + 1) % len(R)][1] - R[(i + 1) % len(R)][0] * R[i][1] for i in range(len(R))) < 0: R = R[::-1]
    # longest wall facing the road (Витошки камбани lies south-east of it)
    best, bi = -1, 0
    for i in range(len(R)):
        p, q = np.array(R[i]), np.array(R[(i + 1) % len(R)])
        L = np.hypot(*(q - p)); n = np.array([q[1] - p[1], p[0] - q[0]]) / L   # outward for ccw
        if n[1] < -0.3 and L > best: best, bi = L, i
    p, q = np.array(R[bi]), np.array(R[(bi + 1) % len(R)])
    L = float(np.hypot(*(q - p))); d = (q - p) / L; n = np.array([d[1], -d[0]])
    z0, zg = b.z0, b.zg
    u0, u1 = L / 2 - 2.4, L / 2 + 2.4
    v0 = zg + 2.45 - z0
    off = .14
    P = lambda u, v, o=off: (p[0] + d[0] * u + n[0] * o, p[1] + d[1] * u + n[1] * o, z0 + v)
    # dark back plate, then the blue face
    m.quad("metal_dark", P(u0, v0, off - .02), P(u1, v0, off - .02), P(u1, v0 + 1.2, off - .02), P(u0, v0 + 1.2, off - .02))
    m.quad("plastic", P(u0 + .05, v0 + .05), P(u1 - .05, v0 + .05), P(u1 - .05, v0 + 1.15), P(u0 + .05, v0 + 1.15), color="#27567b")
    # white lettering МИВКА, hand-drawn from box strokes
    LW, LH, GAP, T = .62, .80, .18, .085      # letter box w/h, gap, stroke width (m)
    vb = v0 + .20
    ub = (u0 + u1) / 2 - (5 * LW + 4 * GAP) / 2
    fo = off + .035
    def stroke(a, c):
        ex, ey = c[0] - a[0], c[1] - a[1]
        e = math.hypot(ex, ey); ex, ey = ex / e, ey / e
        nx, ny = ey * T / 2, -ex * T / 2                       # right perp -> ccw from outside
        ax, ay = a[0] - ex * T / 2, a[1] - ey * T / 2
        bx, by = c[0] + ex * T / 2, c[1] + ey * T / 2
        m.quad("plastic", P(ax + nx, ay + ny, fo), P(bx + nx, by + ny, fo),
               P(bx - nx, by - ny, fo), P(ax - nx, ay - ny, fo), color="#eef0ea")
    LETTERS = {
        "М": [((0, 0), (0, 1)), ((1, 0), (1, 1)), ((0, 1), (.5, .42)), ((.5, .42), (1, 1))],
        "И": [((0, 0), (0, 1)), ((1, 0), (1, 1)), ((0, 0), (1, 1))],
        "В": [((0, 0), (0, 1)), ((0, 1), (.9, 1)), ((0, .5), (.9, .5)), ((0, 0), (.9, 0)),
              ((.9, 1), (.9, .5)), ((.9, .5), (.9, 0))],
        "К": [((0, 0), (0, 1)), ((0, .52), (1, 1)), ((0, .52), (1, 0))],
        "А": [((0, 0), (.5, 1)), ((.5, 1), (1, 0)), ((.2, .36), (.8, .36))],
    }
    for i, ch in enumerate("МИВКА"):
        for a, c in LETTERS[ch]:
            stroke((ub + i * (LW + GAP) + a[0] * LW, vb + a[1] * LH),
                   (ub + i * (LW + GAP) + c[0] * LW, vb + c[1] * LH))
    m.cover("w1248133663")


def build(cell, m, lod):
    if lod <= 1:
        _water(m, cell)
    if lod == 0:
        _carwash_sign(m)


def place(cell):
    g = lambda x, y: ground(x, y)
    yield "furniture/bench", 7492.5, -6268.0, g(7492.5, -6268.0), 90, 1.0
    yield "furniture/bench", 7529.5, -6261.0, g(7529.5, -6261.0), -90, 1.0
    yield "furniture/bin_steel", 7494.5, -6266.0, g(7494.5, -6266.0), 0, 1.0