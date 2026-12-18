"""c20_10 - the museum forecourt at bul. Bulgaria 1 (w27773757, historic pavilion).

The museum wing inside this cell is the quad (2309,400)-(2331,420)-(2337,413)-
(2323,400); its NE facade looks over a 4 m service road onto a narrow unpaved
forecourt path (2288,418)-(2328,425) with a lawn strip between path and road.
Here: two concrete planters with flowers on that lawn strip, iron benches on the
forecourt looking at the facade, a stone bin between them and an info board at
the west end. Heights are ground(x, y) + dz; nothing stands in a lane or outside
the cell (the museum's main entrance itself is south of the cell line).
"""
import math
from ks import ground, rng
from shapely.geometry import Point

FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#a83a5a", "#c2b04a"]


def _clump(m, x, y, z, w, h, color):
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot) * w / 2, math.sin(rot) * w / 2
        m.tri("plastic", [(x - ca, y - sa, z), (x + ca, y + sa, z), (x + ca, y + sa, z + h),
                          (x - ca, y - sa, z), (x + ca, y + sa, z + h), (x - ca, y - sa, z + h)],
              None, color)


def _planter(m, x, y, r):
    """1.3 m concrete planter with soil and flowers, as along Sofia pavements."""
    z = ground(x, y) + .03
    m.box("concrete", (x, y, z + .24), (1.3, 1.3, .48), 0, "#a8a49b")
    m.box("soil", (x, y, z + .46), (1.1, 1.1, .06), 0, "#6a5646")
    for _ in range(14):
        cx, cy = x + r.uniform(-.45, .45), y + r.uniform(-.45, .45)
        _clump(m, cx, cy, z + .49, r.uniform(.4, .7), r.uniform(.22, .4), r.choice(FLOWERS))


def build(cell, m, lod):
    if cell != "c20_10": return
    r = rng("c20_10", "forecourt")
    # planters on the lawn strip between the service road and the forecourt path
    _planter(m, 2306.0, 411.0, r)
    _planter(m, 2313.0, 416.5, r)


def place(cell):
    if cell != "c20_10": return
    # iron benches on the forecourt, turned towards the museum wing
    yield "furniture/bench_iron", 2300.0, 417.7, ground(2300.0, 417.7) + .07, -25.0, 1.0
    yield "furniture/bench_iron", 2312.0, 420.2, ground(2312.0, 420.2) + .07, -50.0, 1.0
    # stone bin between the two benches
    yield "furniture/bin_stone", 2305.5, 418.9, ground(2305.5, 418.9) + .07, 30.0, 1.0
    # info board at the west end of the forecourt, facing the path
    yield "furniture/info_board", 2295.0, 419.8, ground(2295.0, 419.8) + .07, 250.0, 1.0