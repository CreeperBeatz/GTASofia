"""Place details for c37_22 (Suhata reka NW): the courtyards between the three
panel slabs (bl. 12/13/14), the playgrounds and the foot of bl. 18.

What a resident's courtyard looks like: a worn dirt line from door to door across
the grass (the pavement is 2 m away but nobody walks straight), benches under the
young trees of the court, a link from the court to the shop row east of bl. 14.
Nothing here moves a road, a tree or a building.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces

# ---- surface classes and their heights above the terrain (as ground/ modules) ----
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06, "bare": .06, "industrial": .06}
GRASSY = ("grass", "yard", "wood", "bare", "playground", "pitch", "flowerbed", "industrial")


class Site:
    """surface lookup + height, same conventions as gen/props/furniture.py"""

    def __init__(self, cell):
        self.sf = surfaces(cell)

    def cls(self, x, y):
        pt = Point(x, y)
        for k in ("building", "cut", "carriageway", "tram_bed", "water"):
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt):
                return k
        for k, g in self.sf.items():
            if g is not None and shapely.covers(g, pt):
                return k
        return None

    def z(self, x, y):
        return float(ground(x, y)) + _DZ.get(self.cls(x, y), 0.0)


def worn(m, site, pts, w=1.8, mat="soil", dz=.08, step=2):
    """worn dirt path: draped only where the surface is something you can walk
    dirt on (grass, yard, bare); roads and pavements stop the run by themselves"""
    line = LineString(pts)
    n = max(2, int(line.length))
    runs, cur = [], []
    for i in range(n + 1):
        p = line.interpolate(i * line.length / n)
        if site.cls(p.x, p.y) in GRASSY:
            cur.append((p.x, p.y))
        else:
            if len(cur) > 2:
                runs.append(cur)
            cur = []
    if len(cur) > 2:
        runs.append(cur)
    for run in runs:
        m.drape(mat, LineString(run).buffer(w / 2, cap_style=1, join_style=1), dz=dz, step=step)


# ---- the courts: front paths of each slab, offset 4 m off the wall -------------
# bl. 12 south face (5580,2935)-(5674,2962) and bl. 13 north face, court A with
# the service road through it; bl. 13 south face and bl. 14 north face, court B
# with Ivan Bozhilov street through it.
PATHS = [
    # court A, bl. 12 side
    [(5581, 2930), (5620, 2941), (5660, 2953), (5676, 2957)],
    # court A, bl. 13 side
    [(5593, 2892), (5630, 2903), (5665, 2913), (5687, 2919)],
    # court A cross links over the service road
    [(5596, 2893), (5600, 2910), (5602, 2929)],
    [(5636, 2902), (5640, 2920), (5643, 2940)],
    [(5672, 2912), (5674, 2930), (5676, 2950)],
    # court B, bl. 13 side
    [(5598, 2873), (5635, 2884), (5670, 2894), (5692, 2900)],
    # court B, bl. 14 side
    [(5611, 2818), (5645, 2828), (5680, 2838), (5705, 2845)],
    # court B cross links over Ivan Bozhilov
    [(5618, 2820), (5620, 2845), (5622, 2872)],
    [(5660, 2831), (5663, 2855), (5666, 2883)],
    # from court B east end towards the shops and the pedestrian square of bl. 18
    [(5705, 2845), (5725, 2856), (5745, 2866), (5762, 2874)],
    # bl. 18 entrance front, along the pedestrian square
    [(5750, 2862), (5765, 2856), (5780, 2850), (5795, 2846)],
]

# benches: under the mapped trees of the courts, looking at the court
BENCHES = [
    (5608, 2921, 265), (5643, 2942, 265), (5673, 2951, 265),   # court A
    (5625, 2861, 265), (5659, 2872, 265), (5683, 2881, 265),   # court B
    (5630, 2870, 90), (5660, 2936, 270),                       # by the playgrounds
    (5716, 2902, 90),                                          # east of bl. 13
    (5760, 2878, 200), (5750, 2862, 200),                      # bl. 18 square
]


def build(cell, m, lod):
    site = Site(cell)
    step = 2 if lod == 0 else 12
    for pts in PATHS:
        worn(m, site, pts, w=2.2 if lod == 0 else 2.0, dz=.10, step=step)


def place(cell):
    site = Site(cell)
    r = rng(cell, "det")
    for x, y, rot in BENCHES:
        yield "furniture/bench_iron", x, y, site.z(x, y), rot + r.uniform(-5, 5), 0.95 + .1 * r.random()