"""Streets and courtyards of c37_-22: the ring-road junction side.

Mapped features no generic module places:
  * the billboard point on the grass by the service road (5617.2, -5969.7):
    two posts and a blank 6 x 2.3 m panel, turned to face the road - no
    invented advertisement on it;
  * street_lamp points (3): one on the carriageway edge is pushed to the kerb,
    arms aimed over the nearest road.
"""
import math
from shapely.geometry import Point
from ks import D, ground, surfaces, roads as RO

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06,
       "playground": .06, "pitch": .06, "flowerbed": .06}

BILLBOARD = (5617.2, -5969.71)


def _pts(cell, kind):
    return [p for p in D.points.get(kind, ()) if p["cell"] == cell]


def _cls(sf, x, y):
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return k
    return None


def _z(sf, x, y):
    return ground(x, y) + _DZ.get(_cls(sf, x, y), 0.0)


def _aim(x, y):
    pt = Point(x, y)
    best = None
    for r in RO.drivable():
        ln = RO.line(r)
        d = ln.distance(pt)
        if best is None or d < best[0]:
            best = (d, ln)
    if best is None:
        return 0.0
    ln = best[1]
    q = ln.interpolate(ln.project(pt))
    return math.degrees(math.atan2(q.y - y, q.x - x))


def _billboard(m, x, y, rot, lod):
    """Two galvanised posts, a framed blank panel facing rot, faces 3 cm off the frame."""
    g = ground(x, y) + .06
    a = math.radians(rot)
    ux, uy = math.cos(a), math.sin(a)              # panel normal
    wx, wy = -uy, ux                               # panel width axis
    for s in (-2.2, 2.2):
        px, py = x + wx * s, y + wy * s
        m.tube("metal", [(px, py, g - .25), (px, py, g + 3.2)], .11, 8 if lod == 0 else 6, "#8f9294")
    m.box("metal", (x, y, g + 4.3), (6.0, .16, 2.3), rot, "#7d8083")
    for sgn in (1, -1):
        n = sgn * .11
        c = [(x + ux * n - wx * 2.8, y + uy * n - wy * 2.8, g + 3.35),
             (x + ux * n + wx * 2.8, y + uy * n + wy * 2.8, g + 3.35),
             (x + ux * n + wx * 2.8, y + uy * n + wy * 2.8, g + 5.25),
             (x + ux * n - wx * 2.8, y + uy * n - wy * 2.8, g + 5.25)]
        if sgn < 0:
            c = c[::-1]
        m.quad("plastic", *c, "#d6d4ce")
    if lod == 0:                                   # back braces post-to-frame
        for s in (-2.2, 2.2):
            m.tube("metal", [(x + wx * s, y + wy * s, g + 3.1),
                             (x - ux * 1.1, y - uy * 1.1, g + 4.5)], .045, 4, "#8f9294")


def build(cell, m, lod):
    x, y = BILLBOARD
    rot = _aim(x, y)                               # panel normal points at the service road
    _billboard(m, x, y, rot, lod)


def place(cell):
    sf = surfaces(cell)
    for p in _pts(cell, "street_lamp"):
        x, y = p["x"], p["y"]
        if RO.in_lane(x, y, .2):
            q = RO.push_out(x, y, .5)
            if q is None:
                continue
            x, y = q
        yield "lights/lamp_steel", x, y, _z(sf, x, y), _aim(x, y), 1.0
