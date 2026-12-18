"""c34_-4 — the Studentski grad sports ground: eight artificial-turf pitches and
clay courts behind a fence, with the REWE / office blocks on Никола Габровски to
the west. The shared modules build the fence, the gates, the turf with lines and
goals, the benches at the south-east corner; this file adds the gravel walkways
between them: a spur from the pavement by the bus stop to the lift gate, and a
cross path through the gaps between the pitches, plus a picnic table and an
information board by the south-east benches.
"""
import math
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box

PATH_W = 2.0
PATH_DZ = 0.09          # over grass 0.06 / yard, never coplanar with anything


def _path(m, pts, w=PATH_W, keep=None):
    g = LineString(pts).buffer(w / 2, join_style=2, cap_style=2)
    if keep is not None: g = g.intersection(keep)
    if not g.is_empty: m.drape("gravel", g, PATH_DZ, 4)


def build(cell, m, lod):
    if lod: return
    bx = cell_box(cell)
    sf = surfaces(cell)
    free = None
    for k in ("carriageway", "pitch", "parking", "building"):
        g = sf.get(k)
        if g is not None: free = g if free is None else free.difference(g)
    if free is None: free = bx

    # pitch complex = everything fenced between x 5019 and 5178
    complex_ = sbox(5019, -2298, 5178, -2219)
    gaps = free.intersection(complex_)

    # bus stop pavement -> lift gate at the west entrance
    _path(m, [(5014, -2330), (5017, -2310), (5020, -2285), (5024, -2262)], keep=free)

    # cross path through the gaps between the pitches, west gate to east gate
    _path(m, [(5026, -2256), (5045, -2250), (5062, -2244), (5090, -2242),
              (5120, -2244), (5150, -2248), (5177, -2255)], keep=gaps)

    # worn dirt at the two gates
    for cx, cy in ((5025, -2257), (5177, -2256)):
        m.drape("grass_dry", Point(cx, cy).buffer(1.6), 0.10, 4, "#c9cfc4")


def place(cell):
    g = ground(5192, -2394) + 0.06
    yield "furniture/picnic_table", 5192, -2394, g, 12, 1.0
    g = ground(5186, -2395) + 0.06
    yield "furniture/info_board", 5186, -2395, g, 30, 1.0   # front faces the path