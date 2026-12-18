"""c52_04 (ж.к. Дружба 2, бл. 25 / бл. 28 / к-н Колумб): the ground between the blocks.

What the shared modules leave empty here: the worn footpaths residents cut from the
staircases of бл. 28 and бл. 25 across the yard to the brick row and to the tram
stop, a bench by each staircase group turned to its path, and a bin where the paths
meet. All of it on grass / yard, never in a traffic lane, never inside a building.
Heights from ground(); lod 0 only - at distance a courtyard path is noise."""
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
ALLOW = ("grass", "yard", "bare")          # worn paths live on open ground only
BLOCKS = ("w16299795", "w16299774", "m2866319314", "w463682098", "m2875419379")
GRAVEL = ("#d8d2c6", "#c8c2b6", "#bcb6aa")   # the worn tones the terrain yard patches use


def _cls(sf, x, y):
    p = Point(x, y)
    for k in ORDER:
        g = sf.get(k)
        if g is not None and g.contains(p): return k
    return "yard"


def _z(sf, x, y, extra=0.0):
    return ground(x, y) + DZ.get(_cls(sf, x, y), .06) + extra


def _footprints():
    return [Polygon(D.by_id[i]["ring"], D.by_id[i].get("holes") or []) for i in BLOCKS]


def build(cell, m, lod):
    if lod > 0: return m                                  # far view: the yard reads as it is
    sf = surfaces(cell)
    foot = _footprints()
    box = Polygon([(8600, -800), (8800, -800), (8800, -600), (8600, -600)])
    allow = None
    for k in ALLOW:
        g = sf.get(k)
        if g is not None: allow = g if allow is None else allow.union(g)
    # ---- worn paths: бл. 28 south-east corner to бл. 25 north-west, branch to the
    #      brick row, and a strip down the brick row's west face towards the tram
    paths = [
        ([(8700, -713), (8712, -720), (8726, -729), (8740, -740), (8748, -748)], 2.2),
        ([(8712, -720), (8696, -710), (8684, -700), (8674, -690)], 1.6),
        ([(8645, -664), (8646, -676), (8647, -690), (8651, -702)], 1.8),
        ([(8700, -713), (8690, -724), (8678, -732)], 1.5),
    ]
    for pts, w in paths:
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(box)
        g = g.intersection(allow)
        for f in foot: g = g.difference(f)
        if g.is_empty or g.area < .5: continue
        r = rng(pts[0][0], pts[0][1], "path")
        m.drape("gravel", g, .085, 2, r.choice(GRAVEL))
    return m


def place(cell):
    sf = surfaces(cell)
    foot = _footprints()
    out = []
    # bench by each path junction, facing along it; bin where the two main paths meet
    for (x, y, fx, fy, name) in ((8727.0, -731.0, 8740, -740, "furniture/bench_iron"),
                                 (8687.0, -698.5, 8674, -690, "furniture/bench"),
                                 (8647.0, -684.0, 8646, -676, "furniture/bench_flat"),
                                 (8713.5, -721.5, 8700, -713, "furniture/bin_steel")):
        if R.in_lane(x, y, .3): continue
        p = Point(x, y)
        if any(f.contains(p) for f in foot): continue
        rot = math.degrees(math.atan2(fy - y, fx - x))
        out.append((name, x, y, _z(sf, x, y, .03), rot, 1.0))
    return out