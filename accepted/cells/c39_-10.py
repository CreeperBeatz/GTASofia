"""c39_-10: the shed cluster on the east fringe - four utility sheds around a worked yard.
Gravel apron, dirt spur to the track, wire fence with a gate, tyre stacks, oil drums, pallets,
a parked van and minivan; the west half of the house yard at x=6000 that spills over from c38_-10."""
import math
import shapely
from ks import ground, rng

def _poly(ring): return shapely.geometry.Polygon(ring)

def _drape(m, mat, ring, dz, step=3.0, color=None):
    m.drape(mat, _poly(ring), dz=dz, step=step, color=color)

def _fence(m, runs, h=1.65, post_every=3.0, wires=(.45, .95, 1.45)):
    for run in runs:
        posts = [run[0]]
        for a, b in zip(run, run[1:]):
            n = max(1, int(math.dist(a, b) // post_every))
            posts += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
        for (x, y) in posts:
            zg = ground(x, y)
            m.box("wood", (x, y, zg + h / 2 - .08), (.09, .09, h + .16), bottom=False, color="#6f5a40")
        for zw in wires:
            for a, b in zip(run, run[1:]):
                m.tube("metal_dark", [(a[0], a[1], ground(*a) + zw), (b[0], b[1], ground(*b) + zw)], .02, 4, caps=False, color="#55585a")

def _tyres(m, x, y, n=2):
    zg = ground(x, y)
    for k in range(n):
        pts = [(x + .34 * math.cos(a), y + .34 * math.sin(a), zg + .12 + k * .24) for a in [i * math.pi / 4 for i in range(8)]]
        m.tube("rubber", pts + [pts[0]], .11, 6, caps=False)

def _drum(m, x, y, h=.9, col="#8a5f43"):
    zg = ground(x, y)
    m.tube("metal", [(x, y, zg), (x, y, zg + h)], .29, 8, color=col)

def _pallet(m, x, y, rot=0):
    m.box("wood", (x, y, ground(x, y) + .07), (1.2, 1.0, .14), rot=rot, color="#9a7d55")
    m.box("wood", (x, y, ground(x, y) + .2), (1.2, .12, .05), rot=rot, color="#8a6f4d")

def build(cell, m, lod):
    if lod >= 1:
        _drape(m, "gravel", [(6127, -3453), (6160, -3453), (6160, -3419), (6127, -3419)], .08, 16)
        _drape(m, "gravel", [(6000, -3416), (6006, -3416), (6006, -3404), (6000, -3404)], .08, 16)
        return
    # --- worked yard apron around the four sheds + the house yard half at the cell edge
    _drape(m, "gravel", [(6127, -3453), (6160, -3453), (6160, -3419), (6127, -3419)], .08)
    _drape(m, "soil", [(6109, -3449.5), (6130, -3449.5), (6130, -3444.5), (6109, -3444.5)], .1)   # spur to the track
    _drape(m, "gravel", [(6000, -3416), (6006, -3416), (6006, -3404), (6000, -3404)], .08)
    # --- wire fence: west and south, gate gap towards the spur
    _fence(m, [[(6127.5, -3452.6), (6127.5, -3422)],
               [(6127.5, -3452.8), (6135.5, -3452.8)], [(6140, -3452.8), (6159.5, -3452.8)]])
    # --- clutter between the sheds
    _tyres(m, 6139.5, -3448.6, 2)
    _tyres(m, 6150.6, -3441.6, 1)
    _drum(m, 6141.2, -3441.2, .9, "#8a5f43")
    _drum(m, 6156.6, -3428.6, .9, "#7c6a54")
    _drum(m, 6133.2, -3444.2, .9, "#6f7a70")
    _pallet(m, 6145.8, -3438.6, 15)
    _pallet(m, 6153.2, -3436.2, -10)
    _pallet(m, 6131.5, -3430.5, 40)
    for (x, y, w, d) in ((6135, -3447, 4, 2), (6150, -3430, 3, 2)):      # worn dirt between the sheds
        _drape(m, "soil", [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)], .1)
    m.box("plastic", (6144.6, -3435.5, ground(6144.6, -3435.5) + .3), (.6, .6, .6), rot=25, color="#8b8274")  # crate

def place(cell):
    g = ground
    yield "vehicles/ducato", 6140.5, -3443.5, g(6140.5, -3443.5) + .08, 90, 1.0
    yield "vehicles/minivan", 6152, -3435, g(6152, -3435) + .08, 160, 1.0
    yield "trees/shrub", 6120.5, -3430, g(6120.5, -3430) + .06, 0, .9
    yield "trees/shrub", 6165, -3449, g(6165, -3449) + .06, 0, .8
    yield "trees/shrub", 6110, -3420, g(6110, -3420) + .06, 0, 1.0