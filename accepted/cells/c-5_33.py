"""c-5_33: the south end of Люлин 2 (bl. 218, 219 panel slabs, bl. 236/237 brick, ДГ №31).
The generic modules leave the courtyards as bare grass: people here walk from the parking and the
stops to the stair doors along dirt, not on the lawn. Added: worn gravel paths along the slab
facades and to the entrances, bins and benches by the doors, a recycling container pair, flower
beds by the kindergarten fence, park lamps in the courtyard. Nothing moves, nothing in lanes."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

CX, CY = -2700, 5100


# ---------------------------------------------------------------- helpers (copied, files stand alone)
def _open(S):
    gs = [S[c] for c in ("grass", "yard", "bare", "industrial", "wood") if c in S and not S[c].is_empty]
    return shapely.union_all(gs) if gs else None


def _near():
    return [b for b in D.buildings if abs(b.centre[0] - CX) < 260 and abs(b.centre[1] - CY) < 260]


def _blocked(x, y, near):
    if R.in_lane(x, y): return True
    for b in near:
        if b.poly().buffer(-.3).contains(Point(x, y)): return True
    return False


def worn_path(m, S, near, pts, width=1.6, mat="gravel", dz=.09, color=None, step=4):
    """A worn path people actually take: soft strip on the open ground, clipped off roads and buildings."""
    g = LineString(pts).buffer(width / 2, cap_style=1).intersection(_open(S))
    for b in near:
        if g.is_empty: break
        if b.poly().buffer(.4).intersects(g): g = g.difference(b.poly().buffer(.4))
    if not g.is_empty: m.drape(mat, g, dz, step=step, color=color)


def bed(m, x, y, r):
    """Small flower bed: soil box with a few leaf cards, as along the ДГ fence and stair doors."""
    zg = ground(x, y)
    m.box("soil", (x, y, zg + .12), (r * 2, r * 1.4, .24), color="#6b5a44")
    rr = rng("c-5_33", "bed", round(x), round(y))
    for j in range(6):
        m.box("leaf", (x + rr.uniform(-r * .8, r * .8), y + rr.uniform(-r * .5, r * .5), zg + .3),
              (.34, .34, .34), color=["#8a8f4a", "#7a8f5a", "#96904e", "#a06a4a"][j % 4])


# ---------------------------------------------------------------- the ground
def build(cell, m, lod):
    S = surfaces(cell)
    near = _near()
    open_ = _open(S)
    if open_ is None: return
    step = 4 if lod == 0 else 8

    # worn paths: along the two panel slabs to their stair doors, brick doors to the service road,
    # parking -> playground, and the stub east of bl. 237
    worn_path(m, S, near, [(-2727, 5095), (-2716, 5110), (-2704, 5124), (-2695, 5140)], 1.6, step=step)
    worn_path(m, S, near, [(-2647, 5147), (-2635, 5160), (-2626, 5175), (-2618, 5186)], 1.6, step=step)
    worn_path(m, S, near, [(-2753, 5039), (-2762, 5041), (-2770, 5042)], 1.5, mat="soil", color="#8f8776", step=step)
    worn_path(m, S, near, [(-2799, 5079), (-2790, 5083), (-2783, 5086)], 1.5, mat="soil", color="#8f8776", step=step)
    worn_path(m, S, near, [(-2682, 5163), (-2670, 5170), (-2661, 5177)], 1.5, step=step)
    if lod > 0: return

    # flower beds: by the stair doors of 218/219 and along the ДГ fence outside
    for (x, y, r) in [(-2724.5, 5096.5, .9), (-2694, 5142, .9), (-2645.5, 5148, .9), (-2617.5, 5186.5, .9),
                      (-2723, 5103, .8), (-2719, 5126, .8)]:
        bed(m, x, y, r)


def place(cell):
    S = surfaces(cell)
    near = _near()
    z = lambda x, y: ground(x, y) + (.13 if any(S.get(c) and not S[c].is_empty and shapely.contains(S[c], Point(x, y)) for c in ("pavement", "path_paved")) else .02)

    def ok(x, y): return not _blocked(x, y, near)

    # benches and bins at the stair doors (bench fronts face the path, i.e. the wall normal)
    for nm, x, y, rot in [("furniture/bench_iron", -2726.5, 5094.5, 144), ("furniture/bench_iron", -2646.5, 5146, 144),
                          ("furniture/bench", -2696, 5139, 144), ("furniture/bench", -2618.5, 5184.5, 144),
                          ("furniture/bench", -2745, 5062, 200), ("furniture/bench", -2722, 5056, 200)]:
        if ok(x, y): yield nm, x, y, z(x, y), rot, 1.0
    for nm, x, y in [("furniture/bin_steel", -2728.5, 5093.5), ("furniture/bin_steel", -2729.6, 5093.0),
                     ("furniture/bin_steel", -2648.5, 5145), ("furniture/bin_steel", -2649.6, 5144.5),
                     ("furniture/bin_steel", -2697, 5138), ("furniture/bin_steel", -2620, 5183.5)]:
        if ok(x, y): yield nm, x, y, z(x, y), 0, 1.0
    # recycling container pair at the mapped point, bikes by the first stair of 218
    for nm, x, y, rot in [("furniture/container", -2701.4, 5152.6, 35), ("furniture/container_green", -2700.2, 5153.6, 35),
                          ("furniture/bike_rack", -2722.5, 5092.5, 56)]:
        if ok(x, y): yield nm, x, y, z(x, y), rot, 1.0
    # a table by the playground
    if ok(-2662, 5180): yield "furniture/picnic_table", -2662, 5180, z(-2662, 5180), 20, 1.0
    # courtyard lamps where the street lights do not reach
    for x, y in [(-2740, 5070), (-2660, 5155), (-2692, 5152), (-2770, 5046)]:
        if ok(x, y): yield "lights/lamp_park", x, y, z(x, y), 0, 1.0