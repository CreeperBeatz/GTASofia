"""c-3_36: the retail box on Сливница and the village-like north end. Paved apron in
front of the shops; benches and a bin there, an unpaved lane link among the houses."""
import math
from shapely.geometry import Point
from ks import D, ground, surfaces

CELL = "c-3_36"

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
    # gravel link among the north-end houses (the retail apron lies in c-3_35, not here)
    _path(m, [(-2350, 5660), (-2330, 5663), (-2310, 5662)], 2.0, mat="gravel", dz=0.08)
    _path(m, [(-2310, 5662), (-2317, 5673), (-2324, 5677)], 2.0, mat="gravel", dz=0.08)

def place(cell):
    spots = [
        ("furniture/bench", -2340, 5662, 0),
        ("furniture/bin_steel", -2338, 5660, 0),
        ("furniture/bench", -2322, 5670, 90),
    ]
    for name, x, y, rot in spots:
        if _open(x, y):
            yield name, x, y, ground(x, y), rot, 1.0