"""c-4_35: courtyards of the bl.17/18 panel blocks, the modern flats row and the kindergarten.
Paved links between entrances + the kindergarten yard apron; benches, bins and the
playground corner placed as props."""
import math
from shapely.geometry import Point
from ks import D, ground, surfaces

CELL = "c-4_35"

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
    """a walked strip of width w following pts, draped on the terrain"""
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
    # bl.17 <-> the modern flats row
    _path(m, [(-2556, 5451), (-2545, 5452), (-2545, 5476)], 2.5)
    # north along the flats to the kindergarten yard
    _path(m, [(-2545, 5476), (-2546, 5520)], 2.5)
    # kindergarten entrance apron (south side)
    _apron(m, -2566, 5519, -2544, 5527)
    # playground pad in the open yard pocket between the kindergarten wings
    _apron(m, -2582, 5535, -2573, 5545, mat="gravel", dz=0.08)
    # bench pad between bl.17 and bl.18
    _apron(m, -2556, 5420, -2548, 5426)

def place(cell):
    spots = [
        ("furniture/bench", -2560, 5524, 0), ("furniture/bench", -2552, 5524, 0),
        ("furniture/bin_steel", -2556, 5522, 0),
        ("furniture/bench", -2547, 5500, 90), ("furniture/bench", -2547, 5518, 90),
        ("furniture/slide", -2578, 5543, 20), ("furniture/swing", -2576, 5540, -15),
        ("furniture/climbing_frame", -2580, 5538, 0),
        ("furniture/bench", -2577, 5536, 0),
        ("furniture/bike_rack", -2560, 5452, 0),
        ("furniture/bench", -2552, 5423, 0), ("furniture/bin_steel", -2549, 5422, 0),
    ]
    for name, x, y, rot in spots:
        if _open(x, y):
            yield name, x, y, ground(x, y), rot, 1.0