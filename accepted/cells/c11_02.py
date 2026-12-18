"""c11_02 (Мотописта park + бл. 38 + бл. 13): a gravel clearing where the park
paths meet, an info board, benches and a bin around it, picnic tables in the wood."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, rng, ground, surfaces
from ks import roads as RO

CELL = "c11_02"


def _free(x, y, gap=.4):
    if RO.in_lane(x, y, gap): return False
    p = Point(x, y)
    for b in D.buildings:
        if b.poly().buffer(.2).contains(p): return False
    return True


def _z(x, y):
    sf = surfaces(CELL)
    for cls in ("pavement", "path_paved", "steps"):
        g = sf.get(cls)
        if g is not None and g.contains(Point(x, y)): return ground(x, y) + .13
    return ground(x, y) + .06


JX, JY = 449.0, -1076.0          # where the mapped 1.4 m park paths meet


def build(cell, m, lod):
    if cell != CELL: return
    box = shapely.box(*D.cells[CELL]["bounds"])
    # gravel clearing where the park paths meet (grass .06, pavement .13)
    m.drape("gravel", Point(JX, JY).buffer(2.8).intersection(box), .09, 4)
    # worn spur from the clearing towards blk 13 along the tree line
    m.drape("gravel", LineString([(JX, JY), (462, -1090), (476, -1102)]).buffer(1.0).intersection(box), .09, 4)


def place(cell):
    if cell != CELL: return
    r = rng(CELL, "park")
    x, y = JX - 3.4, JY + 1.2            # info board at the clearing, facing the paths
    if _free(x, y): yield "furniture/info_board", x, y, _z(x, y), 120 + r.uniform(-8, 8), 1.0
    x, y = JX + 3.0, JY - 1.0            # bin beside it
    if _free(x, y): yield "furniture/bin_steel", x, y, _z(x, y), 0, 1.0
    for x, y in ((JX - 2.0, JY - 3.0), (JX + 2.6, JY + 2.6)):   # benches looking into the park
        if _free(x, y): yield "furniture/bench_iron", x, y, _z(x, y), 200 + r.uniform(-10, 10), 1.0
    for x, y in ((430, -1090), (466, -1120)):   # picnic tables deeper in the wood
        if _free(x, y): yield "furniture/picnic_table", x, y, _z(x, y), r.uniform(0, 180), 1.0