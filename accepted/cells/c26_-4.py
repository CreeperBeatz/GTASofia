"""c26_-4 - the zoo's north-west quarter: the big grazing enclosures (bison, camel, zebra)
with their moats, the playground and the path in from Филип Кутев. The generic modules
already draw the fences and the benches of the map; this adds a brick flower ring by the
gate and a bench by the playground."""
import math
from ks import D, ground, rng

BRICK = "#a06a52"
SOIL = "#5d4a37"


def _ring(cx, cy, r, n=12):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def build(cell, m, lod):
    # brick flower ring beside the gate at (3574,-2322), on the grass
    cx, cy = 3577, -2326
    z = ground(cx, cy)
    m.prism("brick", _ring(cx, cy, 1.05), z - .05, z + .45, holes=[_ring(cx, cy, .8)], color=BRICK)
    m.polygon("soil", _ring(cx, cy, .82), z + .3, color=SOIL)
    if lod == 0:
        r = rng("c26_-4", "ring")
        for i in range(5):                      # a few dry grass tufts in the ring
            a = r.uniform(0, 2 * math.pi); rr = r.uniform(0, .5)
            x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
            m.tube("grass_dry", [(x, y, z + .3), (x + r.uniform(-.1, .1), y + r.uniform(-.1, .1), z + r.uniform(.5, .8))], .03, 3, "#a89a6a")


def place(cell):
    g = ground
    yield "furniture/bench", 3475, -2230, g(3475, -2230) + .06, -143, 1.0     # by the playground
    yield "furniture/bench_iron", 3576, -2319, g(3576, -2319) + .06, -124, 0.95
    yield "furniture/bin_steel", 3577, -2323, g(3577, -2323) + .13, 0, 1.0
    # shrubs in the flower ring
    for dx, dy in ((.0, .0), (.35, .2), (-.3, -.25)):
        yield "trees/shrub_b", 3577 + dx, -2326 + dy, g(3577, -2326) + .28, 0, .8