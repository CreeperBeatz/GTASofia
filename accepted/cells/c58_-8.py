"""c58_-8 - the NE edge of zh.k. Druzhba 2 along bul. Prof. Tsvetan Lazarov.

blk. 304 (14-floor tower, 1991) with its front yard to the north: worn paths from the
entrances to the pavement, benches and bins by the doors. North of that the old Druzhba
industrial yard (Techno Park Sofia offices, warehouses): gravel aprons, oil stains by the
warehouse doors, a worn track from the gate to the office door.
"""
import math
import shapely
from shapely.geometry import Polygon, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R


def _worn(m, pts, w, mat="gravel", dz=0.09, color="#c9c5bb"):
    """A worn desire-line: flat strip lying on the terrain (terrain mesh is at +0.05)."""
    m.ribbon(mat, pts, w, lambda xs, ys: ground(xs, ys) + dz, color)


def _patch(m, ring, mat, dz, color):
    m.drape(mat, Polygon(ring), dz, 2.0, color)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "details")

    # ---------------- blk. 304 front yard ----------------
    # paved pad in front of the post-office entrance (facade at y ~ -3174, x ~ 9818)
    _patch(m, [(9811, -3174.5), (9825, -3174.5), (9825, -3168.5), (9811, -3168.5)],
           "paving_slab", 0.11, "#c6c2b8")
    # worn path along the facade from the pad east, then north to the pavement by the crossing
    # (flat details must clear the grass at +0.06 and the building aprons at +0.08)
    _worn(m, [(9825, -3170.5), (9838, -3169.5), (9850, -3167.5), (9858, -3163.5),
              (9861, -3155), (9862, -3146), (9862, -3141)], 1.7, "gravel", 0.09, "#c4c0b6")
    # a second short track from the north-east corner of the block to the service road
    _worn(m, [(9858, -3163.5), (9866, -3160), (9872, -3158)], 1.4, "gravel", 0.09, "#c4c0b6")
    if lod == 0:
        # bins alcove: a low concrete slab where the bins stand by the doors
        _patch(m, [(9817.5, -3171.5), (9821.5, -3171.5), (9821.5, -3169.5), (9817.5, -3169.5)],
               "concrete", 0.13, "#a9a69e")

    # ---------------- the industrial yard to the north ----------------
    # gravel apron + oil stains along the south face of the big warehouse (9933, -3080)
    if lod == 0:
        _patch(m, [(9898, -3096), (9968, -3096), (9968, -3090), (9898, -3090)],
               "gravel", 0.10, "#b5ab97")
        for u, v in ((9908, -3093.5), (9922, -3094), (9941, -3093.5), (9955, -3094)):
            _patch(m, [(u - 2.2, v - 1.2), (u + 2.2, v - 1.2), (u + 2.2, v + 1.4), (u - 2.2, v + 1.4)],
                   "soil", 0.12, "#98a4b0")
        # worn track from the gate (9824, -3113) to the office door and along the yard
        _worn(m, [(9824, -3113), (9821, -3116), (9816, -3118)], 2.2, "gravel", 0.09, "#c6c2b6")
        _worn(m, [(9824, -3113), (9836, -3108), (9850, -3102), (9862, -3096)], 2.6, "gravel", 0.09, "#c6c2b6")
        # track between the two warehouses
        _worn(m, [(9902, -3060), (9902, -3048), (9906, -3036)], 2.6, "gravel", 0.09, "#c6c2b6")


def place(cell):
    g = ground
    # benches by the tower doors, under the poplars of the front yard
    yield "furniture/bench_iron", 9814.5, -3172.0, g(9814.5, -3172.0) + 0.11, 90, 1.0
    yield "furniture/bench_iron", 9833.0, -3167.5, g(9833.0, -3167.5) + 0.09, 100, 1.0
    # bins by the entrances and by the pavement corner
    yield "furniture/bin_steel", 9819.5, -3170.6, g(9819.5, -3170.6) + 0.13, 0, 1.0
    yield "furniture/bin_steel", 9821.0, -3170.6, g(9821.0, -3170.6) + 0.13, 0, 1.0
    yield "furniture/bin_steel", 9859.5, -3162.0, g(9859.5, -3162.0) + 0.09, 0, 1.0
    # waste containers in the industrial yard
    # (the warehouse's south wall runs diagonally: at x 9946 it is at y ~ -3094.5)
    yield "furniture/container", 9946.0, -3097.4, g(9946.0, -3097.4) + 0.10, 0, 1.0
    yield "furniture/container_green", 9896.0, -3097.5, g(9896.0, -3097.5) + 0.10, 0, 1.0
    # bike rack by the Techno Park office gate
    yield "furniture/bike_rack", 9826.5, -3115.0, g(9826.5, -3115.0) + 0.08, 20, 1.0