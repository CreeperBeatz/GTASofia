"""Place details for c36_21 (Suhata reka NW): the school yard of the Todoryni
kukli school, the allotment gardens south of the towers, the worn paths of the
green wedge between Petrohan and Yoakim Gruev streets and the benches of the
tower entrances and the fitness corner.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box
from ks import D, ground, rng, surfaces

# ---- surface classes and their heights above the terrain (as ground/ modules) ----
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06, "bare": .06, "industrial": .06,
       "parking": .00}
GRASSY = ("grass", "yard", "bare", "playground", "pitch", "flowerbed", "parking")   # not "wood": the mapped wood paths are already walkable, an overlay on them tears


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
    # allotment garden: gate, main aisle, rows
    [(5445, 2679), (5445, 2695), (5445, 2710)],
    [(5445, 2700), (5437, 2700), (5434, 2698)],
    [(5445, 2700), (5453, 2700), (5455, 2698)],
    # (the gate out of the garden and the main line of the wedge are mapped wood
    # paths already - the worn dirt only continues them where it is plain grass)
    # the green wedge: branch from the wood path to the tower doors
    [(5488, 2606), (5496, 2622), (5506, 2640), (5514, 2650), (5520, 2654)],
    # desire path from the car park past the fitness corner to the towers
    [(5543, 2652), (5546, 2668), (5550, 2684), (5553, 2694)],
    # bl. 213 door from the street
    [(5414, 2620), (5408, 2615), (5404, 2612)],
]

# school yard: paved walk from the crossing to the school door
SCHOOL_WALK = [(5519, 2717), (5524, 2720), (5529, 2724)]

# allotment garden: fenced plots, beds, one greenhouse, a clothes line.
# the fence keeps 1 m clear of the apartment east of it and of Todoryni kukli street north of it
GARDEN = box(5432, 2678, 5452, 2709)
BEDS = [box(5434, 2682, 5438, 2688), box(5434, 2693, 5438, 2699), box(5434, 2702, 5438, 2708),
        box(5447, 2682, 5451, 2688), box(5447, 2693, 5451, 2699), box(5447, 2702, 5451, 2708)]
GREENHOUSE = (5441, 2705, 3.0, 4.0, 2.3)          # x, y, w, d, h
CLOTHESLINE = (5440, 2700, 0, 6.0)               # x, y, rot, length

BENCHES = [
    (5545, 2742, 90), (5560, 2740, 90),            # school yard, towards the pitches
    (5553, 2693, 0),                               # fitness corner
    (5470, 2611, 45),                              # green wedge, under the trees
    (5547, 2655, 0),                               # car park edge
]
HOUSE_LINE = (5461, 2745, 20, 6.0)                # clothes line of a house yard


def fence(m, site, ring, lod):
    """low wire fence: steel tube posts every 2.5 m, two wires; stands on the ground"""
    line = LineString(list(ring.exterior.coords))
    n = max(2, int(line.length / 2.5))
    sides = 6 if lod == 0 else 4
    zb = site.z(*ring.centroid.coords[0])
    for i in range(n + 1):
        p = line.interpolate(i * line.length / n)
        z0 = site.z(p.x, p.y)
        m.tube("metal_dark", [(p.x, p.y, z0 - .1), (p.x, p.y, z0 + 1.25)], .03, sides, color="#54565a")
    for h in (.55, 1.05):
        m.tube("metal_dark", [(x, y, zb + h) for x, y in line.coords], .012, 4, color="#6a6c70")


def clothesline(m, site, x, y, rot, L, lod):
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    px, py = ca * L / 2, sa * L / 2
    sides = 6 if lod == 0 else 4
    z0 = site.z(x, y)
    for sx in (-1, 1):
        m.tube("metal_dark", [(x + sx * px, y + sx * py, z0 - .1), (x + sx * px, y + sx * py, z0 + 1.9)], .035, sides, color="#54565a")
    m.tube("metal_dark", [(x - px, y - py, z0 + 1.8), (x + px, y + py, z0 + 1.8)], .012, 4, color="#6a6c70")
    if lod == 0:                                     # a few things hanging
        for i, col in enumerate(("#c8c2b4", "#8fa3b8", "#b86a5a")):
            u = -L / 2 + 1.2 + i * 1.6
            hx, hy = x + ca * u, y + sa * u
            hz = site.z(hx, hy)
            m.quad("fabric", (hx - sa * .35, hy + ca * .35, hz + 1.7), (hx + sa * .35, hy - ca * .35, hz + 1.7),
                   (hx + sa * .35, hy - ca * .35, hz + 1.1), (hx - sa * .35, hy + ca * .35, hz + 1.1), color=col)


def build(cell, m, lod):
    site = Site(cell)
    step = 2 if lod == 0 else 4
    for pts in PATHS:
        worn(m, site, pts, w=2.2 if lod == 0 else 2.0, dz=.10, step=step)
    worn(m, site, SCHOOL_WALK, w=2.5, mat="paving", dz=.13, step=step)
    if lod == 0:
        # garden: fence, beds, greenhouse, clothes line
        fence(m, site, GARDEN, lod)
        for b in BEDS:
            m.drape("soil", b, dz=.10, step=2)
        gx, gy, gw, gd, gh = GREENHOUSE
        z0 = site.z(gx, gy)
        m.box("glass", (gx, gy, z0 + gh / 2 + .1), (gw, gd, gh), color="#cfd8d4")
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.tube("wood", [(gx + sx * gw / 2, gy + sy * gd / 2, z0 - .1), (gx + sx * gw / 2, gy + sy * gd / 2, z0 + gh + .1)], .05, 4, color="#6b5a44")
        clothesline(m, site, *CLOTHESLINE, lod)
        clothesline(m, site, *HOUSE_LINE, lod)


def place(cell):
    site = Site(cell)
    r = rng(cell, "det")
    for x, y, rot in BENCHES:
        yield "furniture/bench_iron", x, y, site.z(x, y), rot + r.uniform(-5, 5), 0.95 + .1 * r.random()