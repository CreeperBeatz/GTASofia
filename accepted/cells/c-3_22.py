"""c-3_22: the wooded west end of the Люлин park.

Hand-made details on top of the shared ground modules:
  - a worn gravel apron around each of the three abandoned brick outbuildings,
  - worn soil footpaths cut from the Централна алея to each hut door,
place(): benches, bins, a picnic table and a park info board on the grass
outside the aleia's lane buffer.
Stands alone (no imports from other gen/cells files).
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from ks import Mesh, ground, rng, D

DZ = 0.16      # drape above grass_dry (.09-.115) and paving (.13); below the 0.2 m lane-check floor

# the Централна алея (width 3, gravel) centre line, from the map data
ALEIA = [(-2199.0, 2908.0), (-2211.0, 2904.0), (-2221.0, 2900.0),
         (-2235.0, 2894.0), (-2258.0, 2883.0), (-2276.0, 2874.0),
         (-2315.0, 2855.0), (-2325.0, 2851.0), (-2332.0, 2846.0)]

# the three abandoned huts: w429862236, w429862238, w429862239
HUTS = [(-2321.6, 2873.9), (-2312.9, 2885.9), (-2298.0, 2900.2)]


def _draped(m, g, mat, dz=DZ, step=2.0):
    if g is not None and not g.is_empty and g.area > 0.5:
        m.drape(mat, g, dz, step=step)


def build(cell, m, lod):
    bx = D.cells[cell]["bounds"]
    keep = box(bx[0] - 1.5, bx[1] - 1.5, bx[2] + 1.5, bx[3] + 1.5)
    if lod:                                       # far: one flat patch per hut
        for (hx, hy) in HUTS:
            _draped(m, Point(hx, hy).buffer(3.5).intersection(keep), "flat")
        return
    # worn gravel aprons around the huts
    for (hx, hy) in HUTS:
        _draped(m, Point(hx, hy).buffer(3.6).intersection(keep), "gravel")
    # worn soil paths: from the nearest aleia point to each hut door
    aleia = LineString(ALEIA)
    for (hx, hy) in HUTS:
        np_ = aleia.interpolate(aleia.project(Point(hx, hy)))
        # start at the aleia edge (1.8 m off the centre line), not on the path itself
        dx, dy = hx - np_.x, hy - np_.y
        L = math.hypot(dx, dy) or 1.0
        start = (np_.x + dx / L * 1.8, np_.y + dy / L * 1.8)
        strip = LineString([start, (hx, hy)]).buffer(0.9, cap_style=2)
        _draped(m, strip.intersection(keep), "soil", DZ + 0.01, step=1.0)


def place(cell):
    g = lambda x, y: ground(x, y) + DZ
    yield "furniture/bench", -2225.5, 2903.0, g(-2225.5, 2903.0), 255.0, 1.0   # by the aleia bend
    yield "furniture/bench", -2262.0, 2886.5, g(-2262.0, 2886.5), 240.0, 1.0   # mid-park, faces the trees
    yield "furniture/picnic_table", -2317.0, 2866.0, g(-2317.0, 2866.0), 110.0, 1.0
    yield "furniture/bin_steel", -2322.0, 2860.0, g(-2322.0, 2860.0), 0.0, 1.0
    yield "furniture/bin_steel", -2296.0, 2894.0, g(-2296.0, 2894.0), 0.0, 1.0
    yield "furniture/info_board", -2312.5, 2859.0, g(-2312.5, 2859.0), 30.0, 1.0