"""c-3_35: the 137. СУ school yard, the old houses at the south end and the shop row
plaza. Paved entrance apron + a path to the shops; benches and bins at the school."""
import math
from shapely.geometry import Point
from ks import D, ground, surfaces

CELL = "c-3_35"

def _open(x, y):
    """open ground: not inside a building, not on a carriageway"""
    for b in D.buildings:
        xs = [p[0] for p in b["ring"]]; ys = [p[1] for p in b["ring"]]
        if min(xs) - 1 <= x <= max(xs) + 1 and min(ys) - 1 <= y <= max(ys) + 1:
            if b.poly().contains(Point(x, y)):
                return False
    sf = surfaces(CELL)
    cw = sf.get("carriageway")
    if cw is not None and cw.contains(Point(x, y)):
        return False
    return True

def _path(m, pts, w, mat="paving_slab", dz=0.15):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy)
        if L < .1: continue
        nx, ny = -dy / L * w / 2, dx / L * w / 2
        ring = [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]
        m.polygon(mat, ring, z=lambda xs, ys, dz=dz: ground(xs, ys) + dz)

def _apron(m, x0, y0, x1, y1, mat="paving_slab", dz=0.15):
    m.polygon(mat, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z=lambda xs, ys, dz=dz: ground(xs, ys) + dz)

def build(cell, m, lod):
    if lod > 1: return
    # school east entrance apron and the path north towards the shop row
    _apron(m, -2297, 5455, -2288, 5475)
    _path(m, [(-2292, 5475), (-2292, 5540)], 2.0)
    # the old houses' front yard path at the south end
    _path(m, [(-2306, 5408), (-2290, 5412), (-2279, 5424)], 2.0, mat="paving_slab")
    # paved forecourt on the lawn strip in front of the shop row (between the bend of the road and the shopfronts)
    _apron(m, -2306, 5586, -2296, 5599)

def place(cell):
    spots = [
        ("furniture/bench", -2290, 5462, 0), ("furniture/bench", -2290, 5468, 0),
        ("furniture/bin_steel", -2291, 5471, 0),
        ("furniture/bike_rack", -2300, 5540, 0),
        ("furniture/bench", -2300, 5545, 0),
        ("furniture/bench", -2303, 5594, 90),
        ("furniture/bin_steel", -2300, 5590, 0),
    ]
    for name, x, y, rot in spots:
        if _open(x, y):
            yield name, x, y, ground(x, y), rot, 1.0