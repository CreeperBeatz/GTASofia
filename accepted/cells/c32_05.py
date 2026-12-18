"""c32_05 - the flat ground south of bul. Dragana Tsankova: the grey zig-zag public
building, a brick block and the long boundary wall. The buildings and the wall come
from gen/arch and gen/ground; this file adds the worn ground around the mapped bench:
a soil pad where the seat stands and a short spur from the pavement to it."""
import math
from shapely.geometry import LineString, Point, Polygon
from ks import rng


def _wobble(pts, r, amp=.3, n=5):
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
    m.drape("soil", LineString(_wobble(pts, r)).buffer(w / 2, cap_style=2, join_style=2), dz, step)


def _pad(m, cx, cy, rad, dz, r, step):
    pts = []
    for i in range(12):
        a = 2 * math.pi * i / 12
        rr = rad * (1 + r.uniform(-.2, .2))
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr * .8))
    m.drape("soil", Polygon(pts), dz, step)


def build(cell, m, lod):
    r = rng(cell, "worn")
    step = 2.0 if lod == 0 else 6.0
    # the bench at 4792.6,-492.8 stands on grass; give it a worn pad and a spur
    _pad(m, 4792.6, -492.8, 1.7, .08, r, step)
    _trail(m, [(4791.6, -489.6), (4792.2, -491.4)], 1.0, .08, r, step)
    # and a worn strip where the wall keeps the grass off the pavement corner
    _trail(m, [(4795.5, -490.5), (4798.5, -492.0)], 1.2, .08, r, step)
    # the yard in front of the public building is one flat tone: wear it a little,
    # soil where feet go, dry grass where they wander
    for cx, cy, rad in ((4772, -566, 4.5), (4782, -572, 3.5), (4760, -560, 3.0), (4790, -556, 2.5)):
        _pad(m, cx, cy, rad, .08, r, step)
        _pad(m, cx + r.uniform(-3, 3), cy + r.uniform(-3, 3), rad * .7, .105, r, step)


def place(cell):
    return iter(())