"""c37_-3: sports halls, zigzag Building B with ground-floor shops, small faculty
building, boulevard Свети Климент Охридски on the east. Adds the roadside billboard
and paved entrance aprons along Building B."""
from shapely.geometry import box
from ks import D, ground

def _billboard(m, x, y):
    """Two-post roadside billboard facing west towards the boulevard."""
    z = ground(x, y)
    for dy in (-2.7, 2.7):
        m.box("concrete", (x + .3, y + dy, z + .08), (.7, .7, .2), 0, "#b9b5ac")
        m.tube("metal_dark", [(x + .3, y + dy, z), (x + .3, y + dy, z + 4.35)], .10, 6, "#565a5d")
    m.box("metal_dark", (x + .22, y, z + 5.5), (.10, 6.9, 2.9), 0, "#4c5053")
    m.box("metal", (x + .12, y, z + 5.5), (.08, 6.5, 2.5), 0, "#8a949b")

def build(cell, m, lod):
    if lod:
        return
    _billboard(m, 5793.0, -2008.8)
    # ---- paved aprons at the two Building B entrances (east side, by the one-way street)
    m.drape("paving_slab", box(5712, -2056, 5722, -2046), .10, 4)
    m.drape("paving_slab", box(5712, -2128, 5722, -2116), .10, 4)

def place(cell):
    g = ground
    yield "furniture/bin_steel", 5722.8, -2053.0, g(5722.8, -2053.0) + .12, 0, 1.0
    yield "furniture/bin_steel", 5722.8, -2124.0, g(5722.8, -2124.0) + .12, 0, 1.0
    yield "furniture/bench", 5721.0, -2126.0, g(5721.0, -2126.0) + .10, 180, 1.0