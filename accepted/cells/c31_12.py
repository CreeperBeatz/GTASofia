"""c31_12: the east end of the literary park - the "Езерото с лилиите" pond with its ring of
benches, the busts of Стефан Тошев and Радко Димитриев, "Черните забрадки", the sculpture by
the water, the memorial to Каталей и Философов, and the BTA bus stops on the boulevard.

The shared modules give the forest, the water, the paved paths, the statues and the bus stops;
this file adds the flower beds that circle the busts and the memorial, the worn dirt shortcuts
between stop -> pond -> busts (which is how the park is actually crossed), the paving pads
under the bronze, and the benches and board that face them.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces, cell_box

# ---- busts / memorials that get a bed and a bench (D.points, cell c31_12)
FIGURES = [                                    # x, y, bench spot, bench looks at the figure
    (4421.6, 911.9, 4419.4, 909.8),            # Стефан Тошев (bust)
    (4477.8, 869.6, 4475.6, 867.7),            # Радко Димитриев (bust)
    (4485.3, 840.8, 4483.2, 838.9),            # Черните забрадки
    (4599.3, 935.9, 4596.9, 934.4),            # В. В. Каталей и Д. А. Философов (memorial)
]                                             # the sculpture at (4421.4, 854.5) stands by the
                                              # water - no bed there, it would sit in the pond
WALKS = [                                     # worn dirt shortcuts, polyline points
    [(4530.0, 933.0), (4510.0, 916.0), (4490.0, 895.0), (4462.0, 868.0), (4443.0, 858.0)],   # BTA stop -> pond ring
    [(4424.0, 876.0), (4422.5, 893.0), (4421.6, 908.5)],                                     # pond -> Тошев
    [(4478.5, 866.5), (4483.0, 852.0), (4485.0, 843.0)],                                     # Димитриев -> забрадки
    [(4487.0, 842.0), (4495.0, 860.0), (4500.0, 880.0)],                                     # забрадки -> north walk
]


def _surface_mask(cell):
    """Everything that is not bare ground: worn paths and beds must not lie on it."""
    s = surfaces(cell)
    keep = ("building", "carriageway", "path_paved", "pavement", "steps", "water", "pitch", "tram_bed", "parking", "yard")
    g = shapely.union_all([s[k] for k in keep if k in s]) if any(k in s for k in keep) else shapely.Polygon()
    return g


def _wear(m, cell, pts, width, box, mask):
    r = rng(pts[0][0], pts[0][1], "wear")
    line = LineString(pts).intersection(box)
    if line.is_empty or line.length < 3: return
    parts = [line.interpolate(t).buffer(width * .5 * r.uniform(.7, 1.25), 6)
             for t in np.arange(0.0, line.length + .1, .7)]
    g = shapely.union_all(parts).difference(mask)
    if not g.is_empty and g.area > 2:
        m.drape("soil", g, .10, 3)


def _pad(m, x, y, w, h, ang, mask, mat="paving", dz=.12):
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    ring = [(x + ca * u - sa * v, y + sa * u + ca * v) for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    g = Polygon(ring).difference(mask)
    if not g.is_empty and g.area > 1:
        m.drape(mat, g, dz, 2)


def _bed(m, x, y, r_out, r_in, mask):
    g = Point(x, y).buffer(r_out, 14).difference(Point(x, y).buffer(r_in, 10)).difference(mask)
    if g.is_empty or g.area < .5: return
    m.drape("soil", g, .17, 2)
    ring = [(x + math.cos(a) * r_out, y + math.sin(a) * r_out) for a in np.linspace(0, 2 * math.pi, 19)]
    m.tube("kerb", [(px, py, ground(px, py) + .20) for px, py in ring], .07, 5, "#a29d92")


def build(cell, m, lod):
    if lod: return
    box = cell_box(cell)
    mask = _surface_mask(cell)
    for pts in WALKS:
        _wear(m, cell, pts, 1.5, box, mask)
    for x, y, _, _ in FIGURES:
        _pad(m, x, y, 3.4, 3.4, 20, mask)
        _bed(m, x, y, 1.6, 1.05, mask)         # flower bed ring around the plinth


def place(cell):
    s = surfaces(cell)                                   # stand on the surface underfoot
    pave = shapely.union_all([s[k] for k in ("path_paved", "pavement", "steps", "yard") if k in s]) \
        if any(k in s for k in ("path_paved", "pavement", "steps", "yard")) else shapely.Polygon()

    def z(x, y):
        return ground(x, y) + (.13 if pave.contains(Point(x, y)) else .06)

    for fx, fy, bx, by in FIGURES:
        rot = math.degrees(math.atan2(fy - by, fx - bx))
        yield "furniture/bench", bx, by, z(bx, by), rot + rng(bx, by, "seat").uniform(-4, 4), 1.0
    # the furniture module skips artwork_type=bust: put the mapped bronze where it belongs
    for x, y in ((4421.6, 911.9), (4477.8, 869.6)):
        r = rng(x, y, "bust")
        yield "furniture/statue", x, y, z(x, y), r.uniform(200, 340), .8
    yield "furniture/info_board", 4434.0, 882.0, z(4434.0, 882.0), 60.0, 1.0     # by the pond loop, faces the walk
    yield "furniture/bin_steel", 4534.0, 936.5, z(4534.0, 936.5), 60.0, 1.0     # by the BTA stop
    for x, y, s_ in ((4419.0, 914.0, 1.0), (4487.0, 842.8, .85), (4596.5, 938.0, 1.05)):
        yield "trees/shrub", x, y, ground(x, y) + .06, rng(x, y, "shrub").uniform(0, 360), s_