"""c50_04 - Druzhba NW south: бл. 85 and the two kindergartens of ДГ №13 „Калинка“,
then the industrial yard of sheds. Detail here: the point-playground at the west end
(sand disc + sets, no area mapped so nothing is auto-built), flower beds between the
kindergarten and 5036-та, and two stacked material piles in the yard.

All placements checked against roads.in_lane and building footprints at write time.
"""
import math
import shapely
from shapely.geometry import Polygon
from ks import D, ground, rng

# ---- sizes in metres ----------------------------------------------------------
PLAY = (8206.0, -782.0)          # mapped playground point by the footway
PLAY_R = 6.0
SETS = [("furniture/swing", 8204.0, -780.0, 200.0), ("furniture/slide", 8209.0, -784.0, 20.0),
        ("furniture/climbing_frame", 8206.0, -787.0, 90.0), ("furniture/seesaw", 8201.0, -785.0, 160.0)]
BENCHES = [(8210.0, -788.0, 45.0), (8198.0, -776.0, 120.0),
           (8240.0, -752.0, 90.0), (8262.0, -750.0, 90.0)]
BINS = [(8225.0, -752.0), (8208.0, -792.0), (8238.0, -756.0)]
BEDS = [(8240.0, -756.5, 1.6), (8256.0, -754.0, 1.6)]        # x, y, radius
# yard piles: x, y, rotation of the long side
PILES = [(8368.0, -744.0, 20.0), (8300.0, -620.0, -70.0)]
PILE_L, PILE_W = 2.6, 1.1        # pallet stack footprint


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


def _pile(m, x, y, rot, r):
    """Pallet stack with a bundle of pipes on top, the way yard storage looks."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    gz = ground(x, y)
    for k in range(4):                                    # pallets, slightly askew
        m.box("wood", (x, y, gz + 0.08 + k * 0.16), (PILE_L, PILE_W, 0.14), rot + r.uniform(-3, 3), color="#8a6a42")
    for k in range(3):                                    # pipes along the long side
        u = -0.35 + 0.35 * k
        px, py = x + 0.0 * c - u * s, y + 0.0 * s + u * c
        m.tube("metal", [(px - 1.1 * c, py - 1.1 * s, gz + 0.72 + k * 0.02),
                         (px + 1.1 * c, py + 1.1 * s, gz + 0.72 + k * 0.02)], 0.11, 6, "#8e8b83")


def build(cell, m, lod):
    r = rng(cell, "c50_04")
    m.drape("sand", shapely.Polygon(_disc(PLAY[0], PLAY[1], PLAY_R)), 0.06, 4 if lod == 0 else 8)
    for (bx, by, br) in BEDS:
        m.drape("soil", shapely.Polygon(_disc(bx, by, br)), 0.08, 4)
        for k in range(3):
            a = 2 * math.pi * k / 3 + r.uniform(-0.3, 0.3)
            _bush(m, bx + 0.9 * math.cos(a), by + 0.9 * math.sin(a),
                  r.uniform(0.6, 0.9), r.uniform(0.4, 0.6), "#77855f")
    for (x, y, rot) in PILES:
        _pile(m, x, y, rot, r)


def place(cell):
    for (n, x, y, rot) in SETS:
        yield n, x, y, ground(x, y) + 0.06, rot, 1.0
    for (x, y, rot) in BENCHES:
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.06, rot, 1.0
    for (x, y) in BINS:
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.06, rng(x, y, "bin").uniform(0, 360), 1.0