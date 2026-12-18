"""c-7_11 (Ovcha kupel 1/2 border): the green belt between BeHome and бл.401А,
the track at the south, the two construction shells. Mostly grass and trees with
the odd footway at the north; the walks people made are worn into the grass:
from the crossing down through the trees to BeHome, from бл.401А to the track,
between the houses, and a gravel apron at the construction entrances.
"""
import functools
import shapely
from shapely.geometry import LineString, box as sbox
from ks import Mesh, D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-7_11"
PATH_DZ = 0.10
SOFT = ("grass", "yard", "bare", "wood", "industrial")
HARD = ("building", "carriageway", "parking", "pavement", "path_paved", "path_unpaved",
        "steps", "water", "cycleway", "pitch", "playground", "flowerbed")


@functools.lru_cache(None)
def _clip():
    bx = cell_box(CELL)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 + .05, cap_style=2)
                              for r in R.drivable()
                              if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(bx)]
                             or [sbox(1e9, 1e9, 1e9 + 1, 1e9 + 1)])
    sf = surfaces(CELL)
    hard = shapely.union_all([sf[k] for k in HARD if k in sf] or [sbox(1e9, 1e9, 1e9 + 1, 1e9 + 1)])
    soft = shapely.union_all([sf[k] for k in SOFT if k in sf] or [sbox(1e9, 1e9, 1e9 + 1, 1e9 + 1)])
    return lane, hard, soft, bx


def worn(m, pts, width, dz=PATH_DZ, step=2):
    lane, hard, soft, bx = _clip()
    g = LineString(pts).buffer(width / 2, cap_style=1, join_style=1)
    g = g.difference(lane).difference(hard).intersection(soft).intersection(bx)
    for part in shapely.get_parts(g):
        if part.geom_type == "Polygon" and part.area > 1.0:
            m.drape("soil", part, dz, step)


def build(cell, m, lod):
    step = 2 if lod == 0 else 6
    # the crossing at the north, down through the trees to the BeHome front
    worn(m, [(-3112, 794), (-3120, 778), (-3128, 762), (-3132, 748)], 2.2, step=step)
    # along the BeHome front (its street side is the diagonal SE face)
    worn(m, [(-3147, 681), (-3129, 703), (-3109, 733), (-3104, 746)], 2.4, step=step)
    # from the BeHome front across to where people park their cars in the trees
    worn(m, [(-3109, 733), (-3101, 724), (-3094, 714), (-3088, 704), (-3083, 697)], 2.0, step=step)
    # бл.401А west entrance down to the dirt track
    worn(m, [(-3048, 712), (-3050, 692), (-3052, 674)], 2.2, step=step)
    # the two houses to the service road at the east
    worn(m, [(-3016, 762), (-3006, 752), (-3000, 746)], 2.0, step=step)
    # бл.52Б towards the residential lane
    worn(m, [(-3157, 770), (-3146, 774), (-3136, 778)], 2.0, step=step)
    # gravel aprons at the two construction shells
    lane, hard, soft, bx = _clip()
    for p in (sbox(-3172, 596, -3140, 601), sbox(-3146, 610, -3124, 615)):
        g = p.difference(hard).intersection(soft).intersection(bx)
        for part in shapely.get_parts(g):
            if part.geom_type == "Polygon" and part.area > 1.0:
                m.drape("gravel", part, 0.09, step)


def place(cell):
    z = lambda x, y: float(ground(x, y))
    r = rng("c-7_11", "place")
    # benches where the tree path bends, looking over the green
    yield "furniture/bench", -3121.0, 776.0, z(-3121, 776) + .06, 120 + r.uniform(-6, 6), 1.0
    yield "furniture/bench", -3130.0, 756.0, z(-3130, 756) + .06, 60 + r.uniform(-6, 6), 1.0
    # a bench at the car-park end of the connector, facing back over it
    yield "furniture/bench", -3098.5, 721.0, z(-3098.5, 721) + .06, 30 + r.uniform(-8, 8), 1.0
    # bins: by the crossing, at the BeHome door, at бл.52Б
    yield "furniture/bin_steel", -3110.0, 795.0, z(-3110, 795) + .13, r.uniform(0, 360), 1.0
    yield "furniture/bin_steel", -3087.0, 701.0, z(-3087, 701) + .06, r.uniform(0, 360), 1.0
    yield "furniture/bin_steel", -3111.0, 731.0, z(-3111, 731) + .06, r.uniform(0, 360), 1.0
    yield "furniture/bin_stone", -3155.0, 771.0, z(-3155, 771) + .06, r.uniform(0, 360), 1.0
    # waste containers at the BeHome service side
    yield "furniture/container", -3161.0, 689.0, z(-3161, 689) + .06, -35 + r.uniform(-6, 6), 1.0
    yield "furniture/container", -3158.0, 687.0, z(-3158, 687) + .06, -35 + r.uniform(-6, 6), 1.0