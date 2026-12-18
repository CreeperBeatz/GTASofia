"""c51_04 (ж.к. Дружба 1, бл. 82-84): the courtyard between the panel slabs.

The terrain module leaves the yard between the blocks as worn grass; people here cut
real paths across it - from the Апостолов pavement to the playground and round to the
stair entrances of бл. 84. Here: those worn paths (gravel over dirt), a bench by the
playground for the parents, a clothes line in the sunny corner and a bin by the path.
Heights from ground(); nothing in a traffic lane, nothing inside a building.
lod 0 only - at 700 m a courtyard path is not worth a triangle."""
import math
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
      "pitch": .06, "flowerbed": .06, "parking": .0, "carriageway": .0,
      "tram_bed": .0, "water": .0, "yard": .06, "bare": .06, "industrial": .06}
ORDER = ("building", "cut", "carriageway", "tram_bed", "water", "steps", "cycleway",
         "pavement", "path_paved", "path_unpaved", "parking", "playground",
         "flowerbed", "pitch", "wood", "grass", "bare", "industrial", "yard")
SLABS = ("w16348523", "w16348568", "w16348509", "w166109944", "w1429777364", "w306223772")


def _cls(sf, x, y):
    p = Point(x, y)
    for k in ORDER:
        g = sf.get(k)
        if g is not None and g.contains(p): return k
    return "yard"


def _z(sf, x, y, extra=0.0):
    return ground(x, y) + DZ.get(_cls(sf, x, y), .06) + extra


def _footprints():
    return [Polygon(D.by_id[i]["ring"], D.by_id[i].get("holes") or []) for i in SLABS]


def build(cell, m, lod):
    if lod > 0: return m                                  # far view: the yard reads as it is
    sf = surfaces(cell)
    foot = _footprints()
    box = Polygon([(8400, -800), (8600, -800), (8600, -600), (8400, -600)])
    # ---- worn paths cut across the yard between бл. 83 and бл. 84
    paths = [
        ([(8452, -742), (8478, -748), (8503, -752), (8516, -760), (8530, -762)], 2.2),
        ([(8503, -752), (8510, -735), (8516, -718), (8528, -708), (8534, -704)], 1.8),
        ([(8503, -752), (8497, -742), (8494, -730)], 1.5),
        ([(8452, -742), (8462, -720), (8470, -700)], 1.5),
        ([(8431, -671), (8444, -678), (8452, -698), (8452, -722), (8452, -742)], 1.6),
    ]
    for pts, w in paths:
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(box)
        for f in foot: g = g.difference(f)
        if g.is_empty or g.area < .5: continue
        m.drape("gravel", g, .085, 2, "#cfc4b0")
    # ---- a clothes line in the sunny corner: two poles, one sagging wire
    ax, ay, bx, by = 8512.0, -744.0, 8517.0, -748.5
    za, zb = _z(sf, ax, ay) + 2.25, _z(sf, bx, by) + 2.25
    for px, py in ((ax, ay), (bx, by)):
        z0 = _z(sf, px, py)
        m.tube("metal", [(px, py, z0), (px, py, z0 + 2.3)], .035, 6)
    pts = []
    for i in range(5):
        t = i / 4.0
        pts.append((ax + (bx - ax) * t, ay + (by - ay) * t, za + (zb - za) * t - .14 * math.sin(math.pi * t)))
    m.tube("metal", pts, .012, 4)
    return m


def place(cell):
    sf = surfaces(cell)
    foot = _footprints()
    out = []
    # bench by the playground turned to it; bench on the path towards бл. 82; bin by the path
    for (x, y, fx, fy, name) in ((8501.5, -747.5, 8507, -753, "furniture/bench_iron"),
                                 (8513.5, -722.0, 8508, -735, "furniture/bench"),
                                 (8466.0, -745.5, 8478, -748, "furniture/bin_steel")):
        if R.in_lane(x, y, .3): continue
        p = Point(x, y)
        if any(f.contains(p) for f in foot): continue
        rot = math.degrees(math.atan2(fy - y, fx - x))
        out.append((name, x, y, _z(sf, x, y, .03), rot, 1.0))
    return out