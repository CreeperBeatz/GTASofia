"""c38_22 - Suhata reka NW: Пазар Герена on the shoulder of the ravine. The covered hall
w166920855 (utility "hall") anchors the market; low shop rows hug Река Велека and Русалски лък,
the transport depot w166926365 closes the north side. Open-air stalls stand on the paved square
beside the hall, the park (Парк Герена) starts east of Русалски лък with footways and benches.

Standalone file (no imports from other gen/cells files)."""
import math
import numpy as np
import shapely

from ks import Mesh, ground, rng

# ---- named sizes (metres) -------------------------------------------------
STALL_W = 3.0         # stall footprint along the front
STALL_D = 2.4         # stall depth
POST_H = 2.30         # front posts
BACK_H = 1.95         # back posts (awning falls to the front)
TABLE_H = 0.82        # trading table
AWN_STRIPS = 6        # striped awning
PAV = 0.13            # paving drape
LAWN = 0.06           # grass drape
STRIPE_A = "#6d382c"  # muted market red, sun-faded
STRIPE_B = "#c8bda6"  # sun-bleached canvas
WOOD = "#5d4530"      # weathered planks


def _stall(m, x, y, rot, r):
    """One open-air market stall: 4 posts, a plank table with crates, striped awning.
    rot: degrees; the open (customer) side faces +x before rotation."""
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def P(u, v):                              # local (along front, depth) -> world
        return (x + u * cr - v * sr, y + u * sr + v * cr)
    z = ground(x, y) + PAV
    a, b = -STALL_W / 2 + .1, STALL_W / 2 - .1
    d0, d1 = -STALL_D / 2 + .1, STALL_D / 2 - .1
    for u in (a, b):
        for v, h in ((d0, POST_H), (d1, BACK_H)):
            px, py = P(u, v)
            m.tube("metal_dark", [(px, py, z), (px, py, z + h)], .04, sides=6)
    # awning: sloped canvas from back-top to front-top, striped along the front
    t = rng("stall", x, y)
    for i in range(AWN_STRIPS):
        u0 = -STALL_W / 2 + i * STALL_W / AWN_STRIPS
        u1 = u0 + STALL_W / AWN_STRIPS
        p0, q0 = P(u0, d0 - .15), P(u1, d0 - .15)
        p1, q1 = P(u0, d1 + .1), P(u1, d1 + .1)
        col = STRIPE_A if (i + int(t.random() * 2)) % 2 else STRIPE_B
        m.quad("fabric", (*p0, z + POST_H), (*q0, z + POST_H), (*q1, z + BACK_H), (*p1, z + BACK_H), color=col)
        m.quad("fabric", (*p0, z + POST_H), (*p0, z + POST_H - .22), (*q0, z + POST_H - .22), (*q0, z + POST_H), color=col)  # valance
    # table with two crates of produce
    tp0, tp1 = P(a + .15, d0 + .35), P(b - .15, d0 + .35)
    tq0, tq1 = P(a + .15, d0 + 1.15), P(b - .15, d0 + 1.15)
    ring = [tp0, tp1, tq1, tq0]
    ar = sum(ring[i][0] * ring[(i + 1) % 4][1] - ring[(i + 1) % 4][0] * ring[i][1] for i in range(4))
    if ar < 0: ring = ring[::-1]
    m.prism("wood", ring, z + .05, z + TABLE_H, walls=True, top=True, color=WOOD)
    for k in (-.7, .55):
        cx, cy = P(k + t.uniform(-.1, .1), d0 + .75)
        s = t.uniform(.30, .42)
        m.box("wood", (cx, cy, z + TABLE_H + s / 2), (s, s * .8, s), rot=rot + t.uniform(-12, 12), color=WOOD)


def build(cell, m, lod):
    if lod > 0:
        return                                    # far view keeps the plain ground
    r = rng("c38_22")
    # open-air stalls: two on the south shoulder of the hall, three along Русалски лък east of it
    for x, y, rot in ((5892.0, 2806.0, 0), (5894.5, 2807.2, 8)):
        _stall(m, x, y, rot, r)                   # face north toward the hall
    for x, y, rot in ((5907.0, 2817.0, 180), (5907.0, 2822.0, 180), (5903.0, 2830.0, 205)):
        _stall(m, x, y, rot, r)                   # face west toward the hall
    # crates and a couple of sacks by the depot wall
    for k in range(3):
        m.box("wood", (5888.0 + k * .8, 2847.5, ground(5888, 2847.5) + PAV + .25), (.6, .5, .5), rot=r.uniform(-8, 8), color=WOOD)


def place(cell):
    gp = lambda x, y: ground(x, y) + PAV
    gl = lambda x, y: ground(x, y) + LAWN
    out = [
        # market square west walk (between Река Велека and the shop rows)
        ("furniture/bin_steel", 5846.0, 2806.0, gp(5846.0, 2806.0), 0, 1.0),
        ("furniture/info_board", 5846.0, 2826.0, gp(5846.0, 2826.0), 90, 1.0),
        ("furniture/bench_iron", 5843.0, 2830.0, gp(5843.0, 2830.0), 90, 1.0),
        ("furniture/bike_rack", 5843.0, 2840.0, gp(5843.0, 2840.0), 90, 1.0),
        # park footways: benches look over the ravine side
        ("furniture/bench", 5957.0, 2845.0, gp(5957.0, 2845.0), 250, 1.0),
        ("furniture/bin_steel", 5963.0, 2930.0, gp(5963.0, 2930.0), 0, 1.0),
        ("furniture/bench", 5975.0, 2860.0, gl(5975.0, 2860.0), 200, 1.0),
        ("furniture/bench", 5990.0, 2900.0, gl(5990.0, 2900.0), 270, 1.0),
        ("furniture/bench", 5945.0, 2975.0, gl(5945.0, 2975.0), 150, 1.0),
        ("furniture/bike_rack", 5910.0, 2804.0, gp(5910.0, 2804.0), 60, 1.0),
    ]
    return iter(out)