"""c57_-5 (Druzhba 1, бл. 172/173): a concrete waste enclosure in the courtyard
between the two blocks, benches and bins around the playground and the parking,
a bike rack by the бл. 172 entrance."""
import math
from ks import ground, rng, roads

# waste enclosure: L of concrete walls in the yard between 172 and 173, clear of the road
WALLS = [((9685.4, -2436.8), (9689.4, -2436.8)),     # south wall
         ((9689.4, -2436.8), (9689.4, -2432.6))]     # east wall, open to the road side
WALL_H = 1.9
WALL_T = 0.2

def _z(x, y):
    return float(ground(x, y))

def _wall(m, p, q, h, t):
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    rot = math.degrees(math.atan2(dy, dx))
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    z0 = _z(mx, my) - .1
    m.box("concrete", (mx, my, z0 + h / 2), (L, t, h), rot=rot, color="#b0aca0")
    m.box("concrete", (mx, my, z0 + h + .04), (L + .1, t + .1, .08), rot=rot, color="#8f8b80")  # coping
    # concrete pad in front
    m.box("concrete", (mx - dy / L * 1.4, my + dx / L * 1.4, _z(mx, my) + .02), (L, 2.6, .08), rot=rot, color="#a5a196")

def build(cell, m, lod):
    for p, q in WALLS:
        _wall(m, p, q, WALL_H, WALL_T)
    # a few weeds/patches on the pad edge: skip, keep it clean. Lod 1: same, it is small.

def place(cell):
    z = lambda x, y: float(ground(x, y))
    # benches: two around the playground, two in the 172/173 courtyard, one by the lamp
    for bx, by, rot in [(9622.0, -2410.0, 40.0), (9617.0, -2401.0, 120.0),
                        (9685.0, -2435.0, 180.0), (9689.0, -2431.0, 90.0),
                        (9662.0, -2426.0, 20.0)]:
        yield "furniture/bench", bx, by, z(bx, by), rot, 1.0
    # bins: playground, inside the waste enclosure, two by the parking
    for bx, by in [(9619.0, -2404.0), (9687.0, -2434.6), (9668.0, -2460.0), (9676.0, -2445.0)]:
        yield "furniture/bin_steel", bx, by, z(bx, by), 0.0, 1.0
    # bike rack at the бл. 172 entrance by the service road
    yield "furniture/bike_rack", 9686.0, -2494.0, z(9686.0, -2494.0), 15.0, 1.0