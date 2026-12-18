"""c32_06 - the forest slope under bul. Dragan Tsankov: shelter hut, footpath stairs,
a bench and the service-road head. The hut, the steps, the bench and the trees come
from the building / ground / props modules; this file only adds the worn ground the
footsteps make: two dirt trails linking the paved path, the stairs and the hut."""
import math
from shapely.geometry import LineString, Point
from ks import rng


def _wobble(pts, r, amp=.55, n=7):
    """resample a polyline and push it sideways a little, like a trail worn by feet"""
    line = LineString(pts)
    L = line.length
    out = []
    for i in range(n + 1):
        d = L * i / n
        p = line.interpolate(d)
        if 0 < i < n:
            d0 = line.interpolate(max(0.0, d - .6))
            d1 = line.interpolate(min(L, d + .6))
            dx, dy = d1.x - d0.x, d1.y - d0.y
            nl = math.hypot(dx, dy) or 1.0
            off = r.uniform(-amp, amp) * math.sin(math.pi * i / n)
            p = Point(p.x - dy / nl * off, p.y + dx / nl * off)
        out.append((p.x, p.y))
    return out


def _trail(m, pts, w, dz, r, step):
    """a worn dirt trail: a wobbly ribbon of soil laid just above the grass"""
    poly = LineString(_wobble(pts, r)).buffer(w / 2, cap_style=2, join_style=2)
    m.drape("soil", poly, dz, step)


def build(cell, m, lod):
    r = rng(cell, "trails")
    step = 2.0 if lod == 0 else 6.0
    # from the footpath by the big steps, along the stair landing, to the hut door
    _trail(m, [(4765.5, -223.0), (4772.0, -225.2), (4779.0, -225.6), (4786.5, -224.3)],
           1.3, .08, r, step)
    # hut door round to the north steps and the little paved path at the cell edge
    _trail(m, [(4789.0, -222.0), (4786.5, -214.0), (4783.5, -206.5), (4782.2, -203.0)],
           1.1, .08, r, step)


def place(cell):
    return iter(())