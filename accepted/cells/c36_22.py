"""Place details for c36_22 (Suhata reka NW): the yard of bl. 10 and its car
park, the strip between bl. 11 and the residential street, the two football
pitches and the canal embankment footway.

What is here: worn dirt lines where people actually walk (door to parking, door
to pitch, across the street to the pitches), a spine along bl. 11, benches under
the tree row at the pitch and on the footway looking at the water. Nothing here
moves a road, a tree or a building.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces

# ---- surface classes and their heights above the terrain (as ground/ modules) ----
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06, "bare": .06, "industrial": .06,
       "parking": .00}
GRASSY = ("grass", "yard", "wood", "bare", "playground", "pitch", "flowerbed", "parking")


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
    dirt on; roads and pavements stop the run by themselves"""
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


# ---- paths ---------------------------------------------------------------------
PATHS = [
    # bl. 10: from the staircase doors up to the service road in front
    [(5424, 2874), (5432, 2882), (5440, 2888)],
    # bl. 10 west end down to the car park
    [(5410, 2860), (5414, 2848), (5420, 2836), (5428, 2822)],
    # the car park: a line from the far corner to the bl. 10 door side
    [(5448, 2848), (5442, 2830), (5438, 2812), (5436, 2802)],
    # car park round the east wing of bl. 10 to the strip behind it
    [(5466, 2852), (5472, 2864), (5478, 2876), (5484, 2886)],
    # the strip between bl. 11 and the residential street, door to door
    [(5486, 2886), (5508, 2889), (5530, 2895), (5550, 2901)],
    # across the residential street to the pitches (two crossings)
    [(5500, 2890), (5499, 2878), (5498, 2866), (5497, 2854)],
    [(5522, 2896), (5521, 2884), (5520, 2872), (5519, 2860)],
    # along the north edge of the pitches, joining the two crossings under the trees
    [(5497, 2854), (5510, 2850), (5524, 2846), (5538, 2842)],
    # the strip keeps going east towards the shops
    [(5550, 2901), (5562, 2906), (5574, 2911)],
    # from the service road north of bl. 11 towards the canal
    [(5516, 2914), (5520, 2922), (5524, 2930), (5528, 2937)],
]

# benches: the tree row at the north edge of the pitches looking onto them,
# one in the bl. 10 court, two in the strip, three on the canal footway
BENCHES = [
    (5497, 2857, 250), (5505, 2859, 255), (5526, 2862, 260), (5540, 2866, 265),
    (5460, 2862, 10),
    (5490, 2884, 200), (5520, 2892, 200),
    (5476, 2904, 95), (5496, 2917, 90), (5514, 2924, 85),
]


def build(cell, m, lod):
    site = Site(cell)
    step = 2 if lod == 0 else 4
    for pts in PATHS:
        worn(m, site, pts, w=2.2 if lod == 0 else 2.0, dz=.10, step=step)


def place(cell):
    site = Site(cell)
    r = rng(cell, "det")
    for x, y, rot in BENCHES:
        yield "furniture/bench_iron", x, y, site.z(x, y), rot + r.uniform(-5, 5), 0.95 + .1 * r.random()