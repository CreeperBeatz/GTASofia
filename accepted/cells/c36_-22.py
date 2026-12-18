"""Streets and courtyards of c36_-22: the ring-road side.

Mapped features no generic module places, read straight from the data:
  * street_lamp points (10) along the ring road and the service roads ->
    lights/lamp_steel in place(), arm aimed over the road; the ones the map
    puts on the carriageway are pushed to the kerb first;
  * the ring of 8 flagpoles on the grass north of IKEA -> build() geometry
    (concrete base, steel pole, finial, tricolour hung from the top);
  * lighting masts around the two parking areas (w134565451 here, the north
    corner of w134565452) - big surface lots with no mapped lighting.
"""
import math
from shapely.geometry import Point
from ks import D, ground, surfaces, roads as RO

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06,
       "playground": .06, "pitch": .06, "flowerbed": .06}
_OKS = ("pavement", "path_paved", "cycleway", "grass", "yard", "path_unpaved", "parking", "bare")
FLAG = ("#eceae4", "#1e7d4f", "#b52a25")          # white, green, red, hung from the top

# lighting masts: inside the parking polygons, clear of lanes and buildings
MASTS = ((5418.3, -5953.9), (5479.1, -5908.9), (5463.0, -5966.3), (5435.9, -5896.9), (5414.1, -5976.0))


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
    """Rotation so a lamp arm points over the nearest road centreline."""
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


def _flagpole(m, x, y, dx, dy, lod):
    """Concrete base, tapered-look steel pole, ball finial, tricolour hanging outwards."""
    g = ground(x, y) + .06
    m.box("concrete", (x, y, g + .16), (.44, .44, .44), 0, "#b3aea2")
    h = 9.0
    m.tube("metal", [(x, y, g + .3), (x, y, g + h)], .06, 8 if lod == 0 else 6, "#b9bcc0")
    if lod == 0:
        m.revolve("metal", [(.0, .0), (.07, .02), (.09, .10), (.0, .20)], (x, y, g + h), 8, "#c9ccd0")
    L, sh, dr = 2.0, .38, .14
    zt = g + h - .10
    for k, col in enumerate(FLAG):
        za, zb = zt - k * sh, zt - (k + 1) * sh
        m.quad("fabric", (x + dx * .06, y + dy * .06, za), (x + dx * L, y + dy * L, za - dr),
               (x + dx * L, y + dy * L, zb - dr), (x + dx * .06, y + dy * .06, zb), col)


def _mast(m, x, y, lod):
    """Galvanised parking mast: one pole, one crossbar, four flood heads."""
    g = ground(x, y)
    m.tube("metal", [(x, y, g - .3), (x, y, g + 9.6)], .13, 8 if lod == 0 else 6, "#93969a")
    m.tube("metal", [(x - 1.2, y, g + 9.35), (x + 1.2, y, g + 9.35)], .05, 6, "#8f9294")
    for s in (-.85, -.28, .28, .85):
        m.box("metal_dark", (x + s, y, g + 9.12), (.5, .34, .26), 0, "#43464a")


def build(cell, m, lod):
    poles = _pts(cell, "flagpole")
    if poles:
        cx = sum(p["x"] for p in poles) / len(poles)
        cy = sum(p["y"] for p in poles) / len(poles)
        for p in poles:
            dx, dy = p["x"] - cx, p["y"] - cy
            l = math.hypot(dx, dy) or 1.0
            _flagpole(m, p["x"], p["y"], dx / l, dy / l, lod)
    for x, y in MASTS:
        _mast(m, x, y, lod)


def place(cell):
    sf = surfaces(cell)
    for p in _pts(cell, "street_lamp"):
        x, y = p["x"], p["y"]
        if RO.in_lane(x, y, .2):
            q = RO.push_out(x, y, .5)               # map puts them on the carriageway edge
            if q is None:
                continue
            x, y = q
        yield "lights/lamp_steel", x, y, _z(sf, x, y), _aim(x, y), 1.0
