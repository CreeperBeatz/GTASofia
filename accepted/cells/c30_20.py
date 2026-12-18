"""c30_20: the block between bul. Княз Александър Дондуков (south) and the green strip north of
Стара планина. Old 4-6 floor co-ops on Чаталджа / Малкара, 1950-70s, houses in between, new
flats and two towers on Стара планина, a hospital pavilion (Бяло море 8) at the west end.
What the generic modules leave empty: the two courtyard strips between the building rows
(worn dirt paths people actually take between stairwells and the street), the little park
north of the block (path from the gate, benches under the trees) and the daily clutter of
a big block: waste containers by the back entrances, benches, bins.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box, roads as R

# ---- sizes (m)
PATH_W = 0.62            # half-width of a worn path
PATH_DZ = 0.09           # above terrain: grass/yard sit at 0.06, so the path lies on top of them
BENCH_DZ = 0.13          # pavement
# surfaces a worn path may cross (everything else is cut out of it)
_OK = ("grass", "yard", "bare", "wood", "path_paved", "path_unpaved", "playground", "pitch", "flowerbed", "industrial", "soil")


_BOX = [None]            # cell box, set by _cut: paths are clipped to it (the checker forbids geometry outside the cell)


def _cut(cell):
    """Everything a worn path must not lie on: buildings (and their courtyards-holes), roads, water."""
    _BOX[0] = cell_box(cell)
    boxx = cell_box(cell).buffer(40)
    parts = []
    for b in D.buildings:
        if not boxx.intersects(Point(b["centre"]).buffer(1)): continue
        parts.append(Polygon(b["ring"], b.get("holes") or []))
    sf = surfaces(cell)
    for k in ("carriageway", "tram_bed", "water", "parking", "cut"):
        g = sf.get(k)
        if g is not None and not g.is_empty: parts.append(g)
    return unary_union(parts)


def _path(m, pts, cut, width=PATH_W, mat="soil", tint=None):
    g = LineString(pts).buffer(width, quad_segs=2)
    g = g.difference(cut).intersection(_BOX[0])
    for q in (g.geoms if hasattr(g, "geoms") else [g]):
        if q.is_empty or q.area < 1.0: continue
        m.drape(mat, q, dz=PATH_DZ, step=2.0, color=tint)


def build(cell, m, lod):
    if lod != 0: return
    cut = _cut(cell)
    # courtyard A: between the backs of the two Dondukov rows and the Чаталджа row
    _path(m, [(4204, 2471), (4228, 2473), (4262, 2471), (4292, 2473), (4322, 2475), (4352, 2479), (4382, 2477), (4402, 2481)], cut)
    # courtyard A service arm along the backs of the second row
    _path(m, [(4236, 2456), (4270, 2458), (4300, 2460), (4332, 2465), (4366, 2468), (4392, 2466)], cut, width=0.55)
    # courtyard B: between the Чаталджа houses and the Стара планина row
    _path(m, [(4204, 2537), (4246, 2543), (4282, 2533), (4312, 2535), (4350, 2541), (4396, 2545)], cut)
    # the little park north of Стара планина: from the gate and from two stairwell doors
    _path(m, [(4249, 2567), (4252, 2580), (4258, 2592), (4272, 2598)], cut, width=0.62)
    _path(m, [(4284, 2566), (4288, 2578), (4296, 2588), (4312, 2594), (4330, 2596)], cut, width=0.62)
    _path(m, [(4352, 2568), (4354, 2580), (4362, 2590)], cut, width=0.55)
    # hospital pavilion: a paved-ish apron path to its door on the north side
    _path(m, [(4230, 2552), (4236, 2556), (4244, 2557)], cut, width=0.62, mat="paving_slab")


def place(cell):
    """Benches under the courtyard trees, waste containers by the back entrances, bins."""
    sf = surfaces(cell)
    def free(x, y):
        p = Point(x, y)
        if R.in_lane(x, y, 0.4): return False
        for k in ("building", "carriageway", "tram_bed", "water", "cut"):
            g = sf.get(k)
            if g is not None and g.contains(p): return False
        return True
    # benches: (x, y, rot facing) -- next to mapped trees, facing the path / street
    for x, y, rot in [(4238, 2461, 270), (4327, 2478, 250), (4297, 2587, 180), (4355, 2580, 90), (4243, 2556, 0)]:
        if free(x, y): yield "furniture/bench", x, y, ground(x, y) + 0.06, rot, 1.0
    # waste containers + a bin beside them, by the back (north) entrances of the second row
    for x, y, rot in [(4247, 2456, 0), (4331, 2464, 0), (4386, 2465, 0), (4352, 2540, 90)]:
        if not free(x, y): continue
        z = ground(x, y) + 0.06
        yield "furniture/container", x, y, z, rot, 1.0
        yield "furniture/bin_steel", x + 1.8, y, z, rot + rng(x, y).uniform(-20, 20), 1.0
    # bins by the shop row entrances on Dondukov and the hospital door
    for x, y in [(4256, 2455), (4300, 2457), (4370, 2468), (4240, 2554)]:
        if free(x, y): yield "furniture/bin_steel", x, y, ground(x, y) + 0.06, rng(x, y).uniform(0, 360), 1.0