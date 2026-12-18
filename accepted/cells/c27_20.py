"""c27_20 - Krasno Selo NW corner.

Old village quarter (Dunav / Rositsa / Stara Planina, 1905-1939 houses) west and centre,
1950-68 plastered blocks around it, Vasil Levski blvd on the east edge with shops below,
Knyaginya Dondukov blvd along the south (tram line runs there), post-1995 offices on
Chernomen street. School at Stara Planina 13 pokes into the west edge, a hospital block
and a clinic sit on Rositsa 21 in the north, a kindergarten between the blocks.

This file adds what the generic modules leave empty: worn gravel footpaths across the
courtyards, a clipped hedge round the kindergarten yard, and street furniture the OSM
data does not map (benches, bins, waste containers, a cafe terrace at VL 114, bollards,
concrete blocks round the building site).
"""
import math
from shapely.geometry import Point
from ks import ground, rng, surfaces, cell_box, kit
from ks import roads

# ------------------------------------------------------------------ worn courtyard paths
# [(polyline, width m)] - gravel, a few cm above the terrain so they read over grass/yard
PATHS = [
    ([(3663, 2491), (3672, 2489), (3681, 2489), (3689, 2491)], 1.6),   # central court, plaza -> Dunav side
    ([(3640, 2490), (3633, 2490), (3626, 2490)], 1.4),                 # court west arm by Dunav 20/22
    ([(3697, 2511), (3692, 2506), (3687, 2502)], 1.5),                 # kindergarten -> plaza
    ([(3683, 2569), (3680, 2566), (3678, 2563)], 1.5),                 # hospital benches -> Rositsa pavement
    ([(3601, 2478.5), (3601.5, 2481), (3601, 2483.5)], 1.2),           # school yard notch
    ([(3649, 2546.5), (3648, 2549), (3647, 2553), (3648, 2557)], 1.4), # Rositsa 15 door -> south lawn
]

# ------------------------------------------------------------------ hedges [(polyline, height m)]
HEDGES = [
    ([(3689, 2521), (3694, 2508), (3704, 2512)], 1.3),                 # kindergarten yard, south side
]


def build(cell, m, lod):
    for pts, w in PATHS:
        m.ribbon("gravel", pts, w, lambda xs, ys: ground(xs, ys) + .085)
    for i, (pts, h) in enumerate(HEDGES):
        r = rng(cell, "hedge", i)
        kit.hedge(m, pts, [ground(x, y) for x, y in pts], h, lod, r)


# ===============================================================================
#  street furniture the map does not carry
# ===============================================================================
_ON_PAVE = ("pavement", "path_paved", "steps")

def _spots(cell):
    """Yield (name, x, y, rot, scale) candidates, cleaned: inside the cell, out of
    traffic lanes, standing on a sensible surface, z on the ground (+pavement top)."""
    S = surfaces(cell)
    B = cell_box(cell)
    r = rng(cell, "place")
    for name, x, y, rot, sc in _CANDS:
        if not B.contains(Point(x, y)): continue
        if roads.in_lane(x, y, .35):
            q = roads.push_out(x, y, .6)
            if q is None or math.dist(q, (x, y)) > 4: continue
            x, y = q
        cls = None
        for c, g in S.items():
            if g is not None and not g.is_empty and g.contains(Point(x, y)): cls = c; break
        if cls in ("building", "cut", "carriageway", "tram_bed", "water"): continue
        z = ground(x, y) + (.13 if cls in _ON_PAVE else 0)
        yield name, x, y, z, rot + r.uniform(-6, 6), sc * r.uniform(.94, 1.06)


# name, x, y, rot (props face +x), scale
_CANDS = [
    # --- benches: paved plaza between the Stara Planina blocks
    ("bench_iron", 3685, 2498, 190, 1.0),
    ("bench", 3689, 2495, 160, 1.0),
    # --- Stara Planina pavement, west of the plaza
    ("bench", 3627, 2447, 20, 1.0),
    ("bin_steel", 3623, 2449, 0, 1.0),
    # --- school yard notch (Stara Planina 13), the 3 m slot between the wings
    ("bench", 3601.3, 2481, 90, 1.0),
    ("drinking_fountain", 3600.9, 2478.7, 0, 1.0),
    # --- kindergarten front
    ("bench", 3698, 2509, 200, 1.0),
    # --- court behind Kaden 57 / VL 97 (yard slot north of the block)
    ("bench_iron", 3731.2, 2445, 90, 1.0),
    ("bin_steel", 3730.5, 2444.5, 0, 1.0),
    ("postbox", 3732.5, 2446.5, 90, 1.0),
    # --- VL east pavement, opposite the shops
    ("bench", 3777, 2457, 180, 1.0),
    ("bin_steel", 3775.5, 2458.5, 0, 1.0),
    # --- hospital on Rositsa
    ("bench", 3680, 2568, 250, 1.0),
    ("bench", 3683, 2570, 230, 1.0),
    ("bin_steel", 3678, 2566, 0, 1.0),
    # --- restaurant terrace at VL 114 ("Huaxinglou" two-storey pavilion), on the pavement strip
    ("picnic_table", 3761, 2527, 15, 1.0),
    ("picnic_table", 3759.7, 2530.5, -35, 1.0),
    ("bench", 3759.5, 2525.5, 170, 1.0),
    ("bin_steel", 3760.5, 2532.5, 0, 1.0),
    ("bollard", 3757, 2523, 0, 1.0),
    ("bollard", 3759, 2525, 0, 1.0),
    ("bollard", 3761, 2526, 0, 1.0),
    # --- Magnolia by Iskar 54-58
    ("picnic_table", 3611.5, 2575.5, 60, 1.0),
    # --- waste containers by the block courts (truck-along-the-road, bags beside)
    ("container", 3710, 2487, 90, 1.0),
    ("trashbag", 3709, 2484.5, 0, 1.0),
    ("container", 3678.5, 2508.5, 0, 1.0),
    ("container_green", 3680, 2421, 90, 1.0),
    ("trashbag", 3679.5, 2506.5, 0, .9),
    ("container", 3617, 2555, 0, 1.0),
    # --- building site at Stara Planina / Dunav: concrete blocks and bags
    ("block", 3678, 2517, 20, 1.0),
    ("block", 3681, 2514, -40, 1.0),
    ("block", 3686, 2512, 70, 1.0),
    ("trashbag", 3684, 2516, 0, 1.1),
    ("trashbag", 3688, 2519, 0, .9),
]


def place(cell):
    for name, x, y, z, rot, sc in _spots(cell):
        yield "furniture/" + name, x, y, z, rot, sc