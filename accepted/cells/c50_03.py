"""c50_03 - Druzhba NW: the park between T-Market and 5038-ма, the point-playground
south of it (mapped point, no leisure=playground area, so no auto surfacing), benches
along the park path, bins and bollards at the supermarket car park.

Nothing here touches a traffic lane: verified against roads.in_lane at write time.
"""
import math
import shapely
from shapely.geometry import Polygon
from ks import D, ground, rng

# ---- sizes in metres ----------------------------------------------------------
PLAY = (8385.0, -823.0)          # mapped playground point (south of the park)
PLAY_R = 6.5                     # sand disc radius
BED_R = 2.0                      # flower bed radius in the park
# benches stand 3 m south-east of the diagonal park path, facing back at it
BENCHES = [(8318.7, -937.2, 128.0), (8341.1, -919.6, 128.0),
           (8363.5, -902.0, 128.0), (8385.9, -884.4, 128.0)]
BEDS = [(8316.8, -934.8), (8339.2, -917.2), (8361.6, -899.6), (8384.0, -882.0)]
BINS = [(8300.0, -945.0), (8395.0, -860.0), (8380.0, -826.0)]
BOLLARDS = [(8293.0, -965.0), (8293.0, -958.0), (8293.0, -951.0)]
# playground sets around the point, on the sand
SETS = [("furniture/swing", 8382.0, -820.0, 205.0), ("furniture/slide", 8389.0, -824.0, 25.0),
        ("furniture/climbing_frame", 8386.0, -828.0, 95.0), ("furniture/seesaw", 8380.0, -826.0, 160.0),
        ("furniture/spring_rider", 8390.0, -820.0, 45.0)]


def _disc(x, y, r, n=10):
    return [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _bush(m, x, y, h, rad, color):
    """One low-poly leafy bush: frustum of hedge cards, standing on the ground."""
    gz = ground(x, y) + 0.05
    n = 7
    lo = [(x + rad * math.cos(2 * math.pi * i / n), y + rad * math.sin(2 * math.pi * i / n), gz) for i in range(n)]
    md = [(x + rad * 0.62 * math.cos(2 * math.pi * i / n), y + rad * 0.62 * math.sin(2 * math.pi * i / n), gz + h * 0.62) for i in range(n)]
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for i in range(n):
        j = (i + 1) % n
        m.quad("hedge", lo[i], lo[j], md[j], md[i], color, uv)
    m.polygon("hedge", [(p[0], p[1]) for p in md], gz + h * 0.62, [], color, up=True)


def build(cell, m, lod):
    r = rng(cell, "c50_03")
    # the mapped playground point gets its sand disc here (no area -> areas.py skips it)
    m.drape("sand", shapely.Polygon(_disc(PLAY[0], PLAY[1], PLAY_R)), 0.06, 4 if lod == 0 else 8)
    # flower beds with a ring of bushes along the park path
    for (bx, by) in BEDS:
        m.drape("soil", shapely.Polygon(_disc(bx, by, BED_R)), 0.08, 4)
        for k in range(4):
            a = 2 * math.pi * k / 4 + r.uniform(-0.3, 0.3)
            _bush(m, bx + 1.15 * math.cos(a), by + 1.15 * math.sin(a),
                  r.uniform(0.7, 1.0), r.uniform(0.5, 0.7), "#77855f")
        _bush(m, bx, by, r.uniform(0.9, 1.2), 0.6, "#6d7c55")


def place(cell):
    for (n, x, y, rot) in SETS:
        yield n, x, y, ground(x, y) + 0.06, rot, 1.0
    for (x, y, rot) in BENCHES:
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.06, rot, 1.0
    for (x, y) in BINS:
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.06, rng(x, y, "bin").uniform(0, 360), 1.0
    for (x, y) in BOLLARDS:
        yield "furniture/bollard", x, y, ground(x, y) + 0.02, 0.0, 1.0