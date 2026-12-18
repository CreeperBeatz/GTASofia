"""c35_-5 - the park block of the Technical University Sofia campus (4-ти блок).

The 115 x 70 m U-shaped faculty block stands at the east edge of the cell behind
the Rosario-street pavement; between pavement and facade is a 10-12 m strip of
lawn with the block's own entrance doors. What is missing there: worn footpaths
from the pavement to the doors and a bit of gravel at the entrances.
The park itself (trees, benches, lamps) is placed by the props modules.
"""
from shapely.geometry import box
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces, cell_box

# --- cell box (m) ----------------------------------------------------------------
X0, Y0, X1, Y1 = 5200.0, -2600.0, 5400.0, -2400.0

# --- worn footpaths from the pavement to the block facade (x ~ 5369.5).
# Two carriageway bands run between (Rosario-street west x~5340-5350, service road
# east x~5357-5366): the footpath crosses the east one on a raised paving table.
PATH_W = 1.7          # m, width of a worn footpath
DZ_DIRT = 0.085       # above the grass (0.06), below the pavement (0.13)
PATHS = [
    [(5352.0, -2477.0), (5356.4, -2476.8)], [(5366.5, -2476.6), (5369.5, -2476.4)],
    [(5352.0, -2503.0), (5356.4, -2503.2)], [(5366.5, -2503.4), (5369.5, -2503.6)],
    [(5352.0, -2531.0), (5356.4, -2531.2)], [(5366.5, -2531.4), (5370.0, -2531.6)],
]
CROSSES = [                            # raised crossing tables over the service road
    (-2478.0, -2474.4), (-2504.4, -2500.8), (-2532.4, -2528.8),
]
# gravel aprons right at the facade, where feet grind the grass away
APRONS = [
    box(5364.0, -2480.0, 5369.6, -2472.0),
    box(5364.0, -2508.0, 5369.6, -2500.0),
    box(5364.5, -2536.0, 5370.0, -2528.0),
]
DZ_GRAVEL = 0.095
DZ_TABLE = 0.03        # paving table 3 cm over the carriageway (0.00)


def build(cell, m, lod):
    if lod > 1:
        return m
    for pts in PATHS:
        m.ribbon("soil", pts, PATH_W, lambda xs, ys: ground(xs, ys) + DZ_DIRT)
    for y0, y1 in CROSSES:
        m.drape("paving_slab", box(5356.2, y0, 5366.8, y1), DZ_TABLE, 2.0)
    for g in APRONS:
        m.drape("gravel", g, DZ_GRAVEL, 2.0)
    return m