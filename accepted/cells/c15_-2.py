"""c15_-2: the west yard of the three Goce Delchev slabs and the trailhead where
406-ta bends into Yuhen park.

Yard life the generic modules leave empty: clothes lines strung between two steel
posts in the strips between the slabs and the road (the Bulgarian "gradina" between
the blocks), a bench and a bin at the two stair gaps, and the info board + bench at
the park trailhead by the bus stop on the bend.
"""
import math
from ks import D, ground, rng

POST_H = 2.10        # clothes-line post height above ground, m
WIRE_R = 0.016       # wire radius
GALV = "#8d9194"     # galvanised post
WIRE = "#7e8286"     # sun-grey wire
WOOD = "#8a6a42"
# centre-line strips: (post a x, y, post b x, y, n clothes) - kept >= 1.5 m off the
# carriageway buffer and clear of the slab walls and the tree row
LINES = (
    (1236.1, -1836.6, 1243.9, -1835.4, 3),   # south of bl. 255B, parallel to it
    (1243.0, -1853.0, 1243.0, -1859.5, 2),   # east strip between slab and road
    (1209.0, -1863.0, 1209.0, -1870.0, 0),   # west yard, a line still empty
)
CLOTH = ["#c9c0ab", "#a8b4ba", "#b8968a", "#93a08c", "#bfb298", "#7f8a94", "#a2968a"]


def _wire_pt(ax, ay, za, bx, by, zb, h, sag, t):
    return (ax + (bx - ax) * t, ay + (by - ay) * t,
            za + (zb - za) * t + h - sag * math.sin(math.pi * t))


def _clothesline(m, ax, ay, bx, by, nc, r):
    za, zb = ground(ax, ay), ground(bx, by)
    for x, y, z in ((ax, ay, za), (bx, by, zb)):
        m.tube("metal", [(x, y, z - 0.05), (x, y, z + POST_H)], 0.035, 5, GALV)
        m.tube("metal_dark", [(x, y, z + POST_H - 0.01), (x, y, z + POST_H + 0.035)], 0.05, 5, GALV)
    ang = math.degrees(math.atan2(by - ay, bx - ax))
    for h, sag in ((2.00, 0.10), (1.72, 0.15)):
        pts = [_wire_pt(ax, ay, za, bx, by, zb, h, sag, i / 6) for i in range(7)]
        m.tube("metal_dark", pts, WIRE_R, 4, WIRE)
        for t in sorted(r.uniform(0.12, 0.88) for _ in range(nc)):
            x, y, z = _wire_pt(ax, ay, za, bx, by, zb, h, sag, t)
            cw, ch = r.uniform(0.45, 0.85), r.uniform(0.55, 0.95)
            m.box("fabric", (x, y, z - ch / 2 - 0.02), (cw, 0.03, ch),
                  rot=ang + r.uniform(-9, 9), color=r.choice(CLOTH))


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "lines")
    for ax, ay, bx, by, nc in LINES:
        _clothesline(m, ax, ay, bx, by, nc, r)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench", 1397.5, -1931.0, 190),       # bus stop / trailhead, faces the road
        ("furniture/info_board", 1381.0, -1934.0, 60),   # park path meets 406-ta on the bend
        ("furniture/bench", 1222.0, -1812.0, 90),        # by the little house, faces its yard
        ("furniture/bin_steel", 1230.0, -1899.0, 0),     # stair gap between the slabs
        ("furniture/bench", 1216.0, -1972.0, 0),         # gap between bl. 6 and the long slab
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()