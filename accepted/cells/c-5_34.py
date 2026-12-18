"""c-5_34: Люлин 1/2 between Ген. Кутинчев and Проф. Станишев: three 8-floor slabs (bl. 216, 217, 31),
the ДКЦ 12 clinic with the market row, two bus stops and a small football pitch.
The courtyards are bare grass and the shop street has no street furniture: added worn paths along the
slab facades to the stair doors, bins and benches at the doors and stops, a recycling pair, café tables
by the grill, flower beds at the clinic and market, park lamps in the yards."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

CX, CY = -2700, 5300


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
    """Small flower bed: soil box with a few leaf cards."""
    zg = ground(x, y)
    m.box("soil", (x, y, zg + .12), (r * 2, r * 1.4, .24), color="#6b5a44")
    rr = rng("c-5_34", "bed", round(x), round(y))
    for j in range(6):
        m.box("leaf", (x + rr.uniform(-r * .8, r * .8), y + rr.uniform(-r * .5, r * .5), zg + .3),
              (.34, .34, .34), color=["#8a8f4a", "#7a8f5a", "#96904e", "#a06a4a"][j % 4])


# ---------------------------------------------------------------- the ground
def build(cell, m, lod):
    S = surfaces(cell)
    near = _near()
    if _open(S) is None: return
    step = 4 if lod == 0 else 8

    # worn paths along the slab facades (stair doors), parking -> 216, pitch, clinic front
    worn_path(m, S, near, [(-2620, 5214), (-2635, 5225), (-2649, 5236), (-2664, 5247), (-2680, 5256), (-2694, 5267)], 1.6, step=step)
    worn_path(m, S, near, [(-2727, 5244), (-2742, 5254), (-2757, 5263), (-2772, 5274)], 1.6, step=step)
    worn_path(m, S, near, [(-2648, 5281), (-2663, 5292), (-2678, 5303), (-2692, 5314)], 1.5, step=step)
    worn_path(m, S, near, [(-2757, 5218), (-2748, 5228), (-2740, 5238)], 1.5, mat="soil", color="#8f8776", step=step)
    worn_path(m, S, near, [(-2632, 5348), (-2622, 5358), (-2612, 5368)], 1.5, step=step)
    if lod > 0: return

    # flower beds: flanking the clinic door, by the market corner and the slab doors
    for (x, y, r) in [(-2750.5, 5319.5, .9), (-2754.0, 5322.0, .9), (-2734.5, 5310.0, .8),
                      (-2621.5, 5213, .9), (-2728, 5243, .9), (-2650, 5282.5, .9)]:
        bed(m, x, y, r)


def place(cell):
    S = surfaces(cell)
    near = _near()
    z = lambda x, y: ground(x, y) + (.13 if any(S.get(c) and not S[c].is_empty and shapely.contains(S[c], Point(x, y)) for c in ("pavement", "path_paved")) else .02)

    def ok(x, y): return not _blocked(x, y, near)

    # benches: around the playground, at the clinic door, at the shelter-less stop, by the market
    for nm, x, y, rot in [("furniture/bench", -2770, 5237, 320), ("furniture/bench", -2781, 5246, 140),
                          ("furniture/bench_iron", -2749.5, 5319.5, 55), ("furniture/bench", -2735.5, 5334, 145),
                          ("furniture/bench", -2726.5, 5295.5, 130), ("furniture/bench", -2621, 5212.5, 34)]:
        if ok(x, y): yield nm, x, y, z(x, y), rot, 1.0
    # bins at the doors and the two stops
    for nm, x, y in [("furniture/bin_steel", -2740.5, 5296), ("furniture/bin_steel", -2739, 5294.5),
                     ("furniture/bin_steel", -2699.5, 5289.5), ("furniture/bin_steel", -2736.5, 5335.5),
                     ("furniture/bin_steel", -2622.5, 5211.5), ("furniture/bin_steel", -2729, 5241.5),
                     ("furniture/bin_steel", -2651, 5281.5)]:
        if ok(x, y): yield nm, x, y, z(x, y), 0, 1.0
    # recycling pair at the mapped point; waste containers behind the market row
    for nm, x, y, rot in [("furniture/container", -2641.6, 5311.6, 55), ("furniture/container_green", -2640.4, 5312.6, 55),
                          ("furniture/container", -2722.5, 5302.5, 135), ("furniture/bin_stone", -2742.5, 5300.5, 0)]:
        if ok(x, y): yield nm, x, y, z(x, y), rot, 1.0
    # café tables of the grill (Сръбска скара) on its street side
    for nm, x, y, rot in [("furniture/picnic_table", -2729.5, 5352.5, 135), ("furniture/bench_flat", -2728.0, 5350.8, 135),
                          ("furniture/bench_flat", -2731.0, 5354.2, 315)]:
        if ok(x, y): yield nm, x, y, z(x, y), rot, 1.0
    # clinic street: info board, post box, bike rack, lamps in the yards
    for nm, x, y, rot in [("furniture/info_board", -2771.7, 5338.7, 145), ("furniture/postbox", -2762.5, 5331.2, 325),
                          ("furniture/bike_rack", -2623.5, 5213.5, 34)]:
        if ok(x, y): yield nm, x, y, z(x, y), rot, 1.0
    for x, y in [(-2700, 5240), (-2745, 5262), (-2660, 5330), (-2760, 5215)]:
        if ok(x, y): yield "lights/lamp_park", x, y, z(x, y), 0, 1.0