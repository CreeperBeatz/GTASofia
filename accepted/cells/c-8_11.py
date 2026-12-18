"""c-8_11 (Ovcha kupel 2, west end): the transit node by the metro entrance, the
playground point in the grass at the west, worn paths from the block entrances to
the footways, benches and bins.

There is no paved path to the playground (it is a mapped point, not an area) and
nothing between the metro entrance, the two elevators and the gate, so those are
the places people actually walk on grass. Thin soil sheets at .10 clear the grass
(.06) and the yard apron (.08); the sand pad under the playground equipment sits
2 cm above the soil.
"""
import functools
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import Mesh, D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-8_11"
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


def pad(m, centre, radius, mat, dz, step=2):
    lane, hard, soft, bx = _clip()
    g = Point(centre).buffer(radius, 16).difference(hard).intersection(soft).intersection(bx)
    for part in shapely.get_parts(g):
        if part.geom_type == "Polygon" and part.area > .5:
            m.drape(mat, part, dz, step)


def build(cell, m, lod):
    step = 2 if lod == 0 else 6
    # the playground point in the grass: trodden circle, sand under the equipment
    pad(m, (-3362, 680), 5.5, "soil", 0.085, step)
    pad(m, (-3362, 680), 3.2, "sand", 0.11, step)
    # playground <-> the footway that runs east
    worn(m, [(-3360, 684), (-3352, 692), (-3347, 700), (-3345, 706)], 2.0, step=step)
    # transit node: metro entrance <-> elevator <-> gate, on the grass between them
    worn(m, [(-3331, 780), (-3338, 784), (-3345, 787)], 2.0, step=step)
    worn(m, [(-3326, 776), (-3325, 782), (-3325, 790)], 2.0, step=step)
    # бл.5 entrance to the service road
    worn(m, [(-3305, 628), (-3303, 640)], 2.2, step=step)
    # the brick block at the west to its footway
    worn(m, [(-3370, 776), (-3371, 760), (-3370, 744)], 2.0, step=step)
    # through the construction site to the road at the north
    worn(m, [(-3240, 772), (-3230, 766), (-3222, 760)], 3.0, step=step)


def place(cell):
    z = lambda x, y: float(ground(x, y))
    r = rng("c-8_11", "place")
    # playground equipment (the point has no area, so nothing is auto-placed here)
    yield "furniture/swing", -3363.5, 681.0, z(-3363.5, 681) + .08, 20 + r.uniform(-10, 10), 1.0
    yield "furniture/slide", -3360.0, 678.0, z(-3360, 678) + .08, 115 + r.uniform(-10, 10), 1.0
    yield "furniture/climbing_frame", -3365.0, 677.5, z(-3365, 677.5) + .08, 200 + r.uniform(-10, 10), 1.0
    yield "furniture/bench", -3357.5, 678.5, z(-3357.5, 678.5) + .06, 250 + r.uniform(-6, 6), 1.0
    yield "furniture/bin_steel", -3358.5, 682.0, z(-3358.5, 682) + .06, r.uniform(0, 360), 1.0
    # transit node: benches facing the metro entrance, bins by the elevators
    yield "furniture/bench", -3334.5, 784.5, z(-3334.5, 784.5) + .06, 300 + r.uniform(-6, 6), 1.0
    yield "furniture/bench", -3344.0, 785.5, z(-3344, 785.5) + .06, 90 + r.uniform(-6, 6), 1.0
    yield "furniture/bin_steel", -3330.5, 781.5, z(-3330.5, 781.5) + .06, r.uniform(0, 360), 1.0
    yield "furniture/bin_stone", -3346.0, 784.5, z(-3346, 784.5) + .06, r.uniform(0, 360), 1.0
    # waste containers behind бл.5 and by the east end of бл.6
    yield "furniture/container", -3310.0, 632.0, z(-3310, 632) + .06, 90 + r.uniform(-8, 8), 1.0
    yield "furniture/container", -3298.0, 640.0, z(-3298, 640) + .06, 90 + r.uniform(-8, 8), 1.0