"""c38_-10: forest fringe with a single house at the x=6000 seam - mostly wood floor.
What is added: the worked yard west of the house (gravel), a worn spur, a wood pile,
fallen logs and stumps in the clearings between the trees. The paved path that winds through
the wood belongs to ground/paths; this file only keeps the floor of the forest believable."""
import math
import shapely
from ks import ground, rng

def _poly(ring): return shapely.geometry.Polygon(ring)

def _drape(m, mat, ring, dz, step=3.0, color=None):
    m.drape(mat, _poly(ring), dz=dz, step=step, color=color)

def _log(m, x, y, rot, L=4.5, rad=.26):
    a = math.radians(rot)
    zg = ground(x, y)
    m.tube("bark", [(x - math.cos(a) * L / 2, y - math.sin(a) * L / 2, zg + rad * .8),
                    (x + math.cos(a) * L / 2, y + math.sin(a) * L / 2, zg + rad * .8)], rad, 7, color="#75593c")

def _stump(m, x, y, h=.45, rad=.34):
    zg = ground(x, y)
    m.tube("bark", [(x, y, zg - .1), (x, y, zg + h)], rad, 7, color="#75593c")

def _woodpile(m, x, y, rot=0, w=1.7, d=.95, h=.95):
    zg = ground(x, y)
    m.box("wood", (x, y, zg + h / 2), (w, d, h), rot=rot, color="#8a6f4d")
    a = math.radians(rot); ux, uy = math.cos(a), math.sin(a)
    r = rng("c38_-10", "pile")
    for i in range(6):
        ox = (i % 3 - 1) * .5 + r.uniform(-.04, .04)
        oz = .22 + (i // 3) * .42 + r.uniform(-.03, .03)
        m.tube("bark", [(x - uy * (d / 2 + .02) + ux * ox, y + ux * (d / 2 + .02) + uy * ox, zg + oz),
                        (x - uy * (d / 2 - .06) + ux * ox, y + ux * (d / 2 - .06) + uy * ox, zg + oz)], .15, 6, color="#75593c")

def build(cell, m, lod):
    if lod >= 1:
        _drape(m, "gravel", [(5984, -3416.5), (6000, -3416.5), (6000, -3403.5), (5984, -3403.5)], .08, 16)
        return
    # --- yard west of the house (the east half is drawn by c39_-10 up to x=6000)
    _drape(m, "gravel", [(5984, -3416.5), (6000, -3416.5), (6000, -3403.5), (5984, -3403.5)], .08)
    _drape(m, "soil", [(5985, -3410.5), (5995, -3410.5), (5995, -3407.5), (5985, -3407.5)], .1)   # worn spur
    # --- forest floor: landing and stumps where the wood is thin
    _log(m, 5880, -3470, 20)
    _log(m, 5884.5, -3472.5, 35, L=3.2)
    _stump(m, 5890, -3455)
    _stump(m, 5905.5, -3480.5)
    _stump(m, 5872, -3488)
    _woodpile(m, 5958, -3432, rot=90)
    m.box("wood", (5962.5, -3433.5, ground(5962.5, -3433.5) + .07), (1.2, 1.0, .14), rot=-15, color="#9a7d55")

def place(cell):
    g = ground
    yield "vehicles/hatch", 5990, -3409.5, g(5990, -3409.5) + .08, 90, 1.0
    yield "trees/shrub", 5930, -3440, g(5930, -3440) + .06, 0, .8
    yield "trees/shrub", 5900, -3420, g(5900, -3420) + .06, 0, .9
    yield "trees/shrub", 5975, -3445, g(5975, -3445) + .06, 0, .7