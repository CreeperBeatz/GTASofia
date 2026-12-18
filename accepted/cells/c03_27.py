"""c03_27 (Zapaden park, east edge of Lyulin 10): the park is already covered by the
ground and props modules (lawns, canal, playgrounds, fitness, dog park, 29 benches), so
this file only adds what is mapped but nowhere drawn: the two table-tennis pitches
w1323205550 / w1323205549 get their tables, aligned with the long side of each pitch."""
import math
from ks import ground

# pitch id -> (centre x, centre y, table rotation along the long side, top colour)
TABLES = [
    ("w1323205549", -1134.63, 3853.50, 66.4, "#5b8791"),
    ("w1323205550", -1138.13, 3845.91, 66.5, "#5f8a68"),
]
TOP_L, TOP_W, TOP_H = 2.74, 1.525, 0.05     # real table-tennis table
TOP_Z = 0.76                                # playing height above ground


def _ring(aid):
    from ks import D
    return next(a for a in D.areas if a["id"] == aid)["ring"]


def _long_angle(ring):
    """Angle of the longest side of the pitch, so the table lies along it."""
    best, ang = -1.0, 0.0
    n = len(ring)
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        L = math.dist(p, q)
        if L > best:
            best, ang = L, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])) % 180.0
    return ang


def build(cell, m, lod):
    for aid, cx, cy, rot, col in TABLES:
        rot = _long_angle(_ring(aid))
        gz = ground(cx, cy)
        a = math.radians(rot)
        ux, uy = math.cos(a), math.sin(a)             # along the table
        vx, vy = -uy, ux                              # across it
        m.box("plastic", (cx, cy, gz + TOP_Z), (TOP_L, TOP_W, TOP_H), rot=rot, color=col)
        for s in (-1, 1):                             # end legs, under the top
            lx, ly = cx + ux * s * 0.95, cy + uy * s * 0.95
            m.box("metal_dark", (lx, ly, gz + TOP_Z / 2 - 0.02), (0.12, 1.30, TOP_Z - 0.06), rot=rot, color="#5a5e60")
        m.box("fabric", (cx, cy, gz + TOP_Z + TOP_H / 2 + 0.075), (0.02, TOP_W + 0.10, 0.13), rot=rot, color="#3f4345")
        m.box("marking", (cx, cy, gz + TOP_Z + TOP_H / 2 + 0.171), (0.025, TOP_W + 0.10, 0.012), rot=rot, color="#e8e6e0")  # white net cord