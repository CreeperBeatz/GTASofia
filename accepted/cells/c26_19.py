"""c26_19 hand-made details: the yard of ДГ №195 „Братя Мормареви“ (mapped
amenity=kindergarten, box 3508.2,2226.3 - 3538.5,2263.1). The kindergarten
building itself is a diagonal wedge across the plot, so the free yard is an L:
a west strip and a bigger north-east field. The shared furniture module only
auto-places playground equipment for leisure=playground areas, so this file
places a slide, a climbing frame, a swing and a spring rider in the open L and
adds a sandpit with timber edging in the north-east field.
Standalone file: no imports from other gen/cells files."""
import math
from ks import ground, rng

SAND = (3529.8, 2249.5, 3533.8, 2252.5)      # sandpit 4 x 3 m, north-east field
TIMBER_H = .25

# equipment inside the free L, clear of the building wedge and the fences
EQUIP = [
    ("furniture/slide", 3509.6, 2254.5, 0.0),
    ("furniture/climbing_frame", 3532.0, 2256.5, 0.0),
    ("furniture/swing", 3531.0, 2245.0, 90.0),
    ("furniture/spring_rider", 3527.5, 2244.0, 0.0),
]


def place(cell):
    for name, x, y, rot in EQUIP:
        yield name, x, y, ground(x, y) + .06, rot, 1.0


def build(cell, m, lod):
    if lod > 1:
        return
    sx0, sy0, sx1, sy1 = SAND
    z = ground((sx0 + sx1) / 2, (sy0 + sy1) / 2)
    if lod == 0:
        m.polygon("sand", [(sx0, sy0), (sx1, sy0), (sx1, sy1), (sx0, sy1)], z + .12, color="#c9b98e")
        for (a, b) in (((sx0, sy0), (sx1, sy0)), ((sx1, sy0), (sx1, sy1)),
                       ((sx1, sy1), (sx0, sy1)), ((sx0, sy1), (sx0, sy0))):
            za, zb = ground(*a), ground(*b)
            m.quad("wood", (*a, za), (*b, zb), (*b, zb + TIMBER_H), (*a, za + TIMBER_H), "#8a6f52")