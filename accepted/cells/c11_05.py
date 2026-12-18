"""c11_05 hand-made details: the big park by бул. България / tram.

Worn and paved paths through the grass and the wood, a stone-edged flowerbed at the
park entrance by the tram stop, benches, park lamps, picnic tables and shrubs that
are not in the map data but belong to a park people actually use.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import Mesh, D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c11_05"
BOX = (400, -600, 600, -400)

PAVE_DZ, GRAVEL_DZ, SOIL_DZ = .13, .03, .08       # paved path, wood path, flowerbed soil
KERB_H, KERB_W = .16, .22                          # stone edging of the flowerbed


def _poly(pts, w):
    return LineString(pts).buffer(w / 2, cap_style=2, join_style=2)


def _ok(x, y, margin=.4):
    """Not in a traffic lane, not inside a building, inside the cell."""
    if not (BOX[0] + 1 < x < BOX[2] - 1 and BOX[1] + 1 < y < BOX[3] - 1): return False
    if R.in_lane(x, y): return False
    for b in D.in_cell("buildings", CELL):
        if b.poly().buffer(margin).contains(Point(x, y)): return False
    return True


def _path(m, pts, w, mat, dz, color=None):
    g = _poly(pts, w)
    m.drape(mat, g, dz, step=3.0, color=color)


def build(cell, m, lod):
    r = rng(cell, "park")
    # ---- the main paved path: tram stop -> park centre -> bench row at the west edge
    _path(m, [(521, -549), (508, -544), (494, -533), (485, -520), (481, -512)], 2.6, "paving", PAVE_DZ)
    _path(m, [(481, -512), (468, -522), (457, -539), (453, -545)], 2.2, "paving", PAVE_DZ)
    # ---- side path west to the car park, and a gravel footpath into the wood
    _path(m, [(481, -512), (470, -501), (461, -489)], 1.8, "gravel", GRAVEL_DZ)
    _path(m, [(481, -512), (495, -492), (506, -468), (514, -444), (519, -420)], 1.8, "gravel", GRAVEL_DZ)
    _path(m, [(506, -468), (521, -462), (533, -452)], 1.4, "gravel", GRAVEL_DZ, color="#cfc4a8")

    # ---- flowerbed at the tram-stop entrance: soil + stone kerb ring
    cx, cy, rx, ry = 500.0, -538.0, 3.6, 2.4
    if all(_ok(cx + rx * math.cos(t), cy + ry * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)[:-1]):
        e = sbox(cx - rx, cy - ry, cx + rx, cy + ry)
        from shapely.geometry import Polygon
        ell = Polygon([(cx + rx * math.cos(t), cy + ry * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 24)])
        m.drape("soil", ell, SOIL_DZ, 2.0, "#6b5138")
        if not lod:
            n = 26
            for i in range(n):
                t0 = 2 * math.pi * i / n; t1 = 2 * math.pi * (i + 1) / n
                x0, y0 = cx + rx * math.cos(t0), cy + ry * math.sin(t0)
                x1, y1 = cx + rx * math.cos(t1), cy + ry * math.sin(t1)
                mx, my = (x0 + x1) / 2, (y0 + y1) / 2
                L = math.hypot(x1 - x0, y1 - y0) + .04
                rot = math.degrees(math.atan2(y1 - y0, x1 - x0))
                m.box("stone", (mx, my, ground(mx, my) + SOIL_DZ + KERB_H / 2 - .04), (L, KERB_W, KERB_H), rot, color="#aca396", bottom=False)


def place(cell):
    """Park furniture that is not tied to a map point."""
    g = lambda x, y: ground(x, y) + .06
    # benches along the paths, turned towards them
    for x, y, tx, ty in [(505, -541, 494, -533), (487, -516, 481, -512), (459, -536, 468, -522),
                         (497, -494, 481, -512), (512, -447, 519, -420), (452, -543, 462, -528)]:
        if not _ok(x, y): continue
        rot = math.degrees(math.atan2(ty - y, tx - x))
        yield "furniture/bench", x, y, g(x, y), rot, .95
    # picnic tables in the wood clearing
    for x, y in [(510, -469), (528, -450)]:
        if not _ok(x, y, 1.2): continue
        yield "furniture/picnic_table", x, y, g(x, y), 20.0, 1.0
    # park lamps at the junctions and along the wood path
    for x, y in [(516, -547), (489, -521), (503, -486), (517, -437)]:
        if not _ok(x, y): continue
        yield "lights/lamp_park", x, y, g(x, y), 0.0, 1.0
    # shrubs in the flowerbed, a bin by the tram stop
    for x, y in [(498, -537), (502, -539), (500, -536)]:
        if _ok(x, y, .2): yield "trees/shrub", x, y, ground(x, y) + .08, rng(x, y, "shrub").uniform(0, 360), 1.1
    if _ok(517, -546, .2): yield "furniture/bin_steel", 517, -546, ground(517, -546) + .13, 0.0, 1.0