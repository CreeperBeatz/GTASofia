"""c23_-3 (the warehouse yard south of Сребърна): life around the halls that the map
does not draw - waste containers and a couple of trash bags by the hall doors, pallet
stacks and an oil-drum cluster on the apron. Gates, lifts and the fence lines at the
yard entrance come from the data via the barriers module."""
import math
from ks import ground

# waste-container spots on the open apron south of the big hall w166216914 and north
# of hall w166215171 (checked clear of lanes and footprints)
CONTAINERS = ((2902.0, -2051.0, 195.0), (2918.0, -2051.5, 190.0), (2940.0, -2148.0, 90.0))
BAGS = ((2905.0, -2049.0), (2921.0, -2049.6), (2943.5, -2146.0))


def _yard(m, lod):
    if lod >= 1:
        return
    # pallet stacks: three boards on bearers, two heights, by the hall's south wall
    for (x, y, rot, n) in ((2895.0, -2050.0, 90.0, 4), (2933.0, -2049.6, 90.0, 2), (2948.0, -2146.5, 0.0, 3)):
        gz = ground(x, y)
        for k in range(n):
            m.box("wood", (x, y, gz + 0.07 + 0.15 * k), (1.2, 0.8, 0.12), rot=rot, color="#a8977c")
            m.box("wood", (x, y, gz + 0.01 + 0.15 * k), (1.2, 0.8, 0.06), rot=rot, color="#8f7f66")
    # oil drums in an L, weathered
    r_cols = ["#7c6a54", "#6e7d84", "#8a5f43", "#5f6a6e"]
    for i, (dx, dy) in enumerate(((0, 0), (0.75, 0.1), (0.35, 0.72), (1.1, 0.8))):
        x, y = 2950.0 + dx, -2049.0 + dy
        gz = ground(x, y)
        m.tube("metal", [(x, y, gz), (x, y, gz + 0.88)], 0.29, 8, r_cols[i])
        m.tube("metal_dark", [(x, y, gz + 0.30), (x, y, gz + 0.36)], 0.30, 8, "#57534b")
        m.tube("metal_dark", [(x, y, gz + 0.58), (x, y, gz + 0.64)], 0.30, 8, "#57534b")


def build(cell, m, lod):
    _yard(m, lod)


def place(cell):
    for x, y, rot in CONTAINERS:
        yield "furniture/container", x, y, float(ground(x, y)), rot, 1.0
    for x, y in BAGS:
        yield "furniture/trashbag", x, y, float(ground(x, y)), (x * 37 + y * 13) % 360, 1.0