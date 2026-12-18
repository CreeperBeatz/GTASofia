"""c27_-4 - the zoo's north-east corner: the "Гиганти" and "Примати" halls, the gate row
along the fence and the housing row on Чавдар Мутафов. Adds a brick flower ring and a
bike rack by the gate, benches where the path widens."""
import math
from ks import D, ground, rng

BRICK = "#a06a52"
SOIL = "#5d4a37"


def _ring(cx, cy, r, n=12):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def build(cell, m, lod):
    cx, cy = 3684, -2328
    z = ground(cx, cy)
    m.prism("brick", _ring(cx, cy, 1.05), z - .05, z + .45, holes=[_ring(cx, cy, .8)], color=BRICK)
    m.polygon("soil", _ring(cx, cy, .82), z + .3, color=SOIL)
    if lod == 0:
        r = rng("c27_-4", "ring")
        for i in range(5):
            a = r.uniform(0, 2 * math.pi); rr = r.uniform(0, .5)
            x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
            m.tube("grass_dry", [(x, y, z + .3), (x + r.uniform(-.1, .1), y + r.uniform(-.1, .1), z + r.uniform(.5, .8))], .03, 3, "#a89a6a")


def place(cell):
    g = ground
    yield "furniture/bike_rack", 3682, -2326, g(3682, -2326) + .06, 0, 1.0
    yield "furniture/bench", 3684, -2323, g(3684, -2323) + .06, 180, 1.0
    yield "furniture/bin_steel", 3681, -2331, g(3681, -2331) + .06, 0, 1.0
    for dx, dy in ((.0, .0), (.35, .2), (-.3, -.25)):
        yield "trees/shrub_b", 3684 + dx, -2328 + dy, g(3684, -2328) + .28, 0, .8