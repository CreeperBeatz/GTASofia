"""c33_-5 — the big park of Studentski grad between the dorm blocks and the
telecom college. The shared modules already plant the 150 trees, the four benches
on the little paved plaza and the bus shelter; this file adds what a park needs
at street level: a gravel walking loop round the plaza with two spurs, a path
from the east lobe towards the college, flowerbeds with shrubs at the plaza and
the roadside billboard the map puts at (4893.9, -2561.2).
"""
import math
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box

PATH_W = 1.8            # gravel loop / spurs
PATH_DZ = 0.09          # over the 0.06 grass, clear of the 0.13 paving
PLAZA = (4863.0, -2464.0)
LOOP_R = 11.0
BILLBOARD = (4894.0, -2545.0)
BB_W, BB_H, BB_Z = 3.6, 1.7, 3.1      # panel width, height, centre above ground


def _park(cell):
    for a in D.in_cell("areas", cell):
        if a["id"] == "w66479768":
            return Polygon(a["ring"])
    return None


def _path(m, park, pts, w=PATH_W, dz=PATH_DZ):
    g = LineString(pts).buffer(w / 2, join_style=2, cap_style=2).intersection(park)
    if not g.is_empty: m.drape("gravel", g, dz, 4)


def build(cell, m, lod):
    if lod: return
    park = _park(cell)
    if park is None: return
    bx = cell_box(cell)

    # walking loop round the bench plaza, clipped to the park
    loop = Point(*PLAZA).buffer(LOOP_R, resolution=24).exterior
    g = LineString(loop).buffer(PATH_W / 2, join_style=2, cap_style=2).intersection(park)
    m.drape("gravel", g, PATH_DZ, 4)

    # spurs: south-west towards the trees, east towards the college side
    _path(m, park, [(4855, -2472), (4830, -2495), (4812, -2504)])
    _path(m, park, [(4872, -2466), (4900, -2470), (4916, -2468)])
    _path(m, park, [(4958, -2538), (4940, -2520), (4922, -2492), (4916, -2472)])

    # flowerbeds at the plaza: dark soil ring, shrubs planted by place()
    for cx, cy in ((4852, -2470), (4866, -2473)):
        m.drape("soil", Point(cx, cy).buffer(1.6), 0.15, 4, "#6f6a5e")
        m.drape("kerb", Point(cx, cy).buffer(1.8).difference(Point(cx, cy).buffer(1.6)), 0.16, 4)

    _billboard(m, BILLBOARD[0], BILLBOARD[1], 180)


def _billboard(m, x, y, rot):
    """Two steel posts and a double-sided ad panel, back of the park facing the road."""
    g = ground(x, y)
    a = math.radians(rot)
    dx, dy = math.cos(a), math.sin(a)
    for s in (-1, 1):
        px, py = x - dy * s * (BB_W / 2 - 0.4), y + dx * s * (BB_W / 2 - 0.4)
        m.box("metal_dark", (px, py, g + 1.3), (0.12, 0.12, 2.6))
    m.box("flat", (x, y, g + BB_Z), (BB_W, 0.06, BB_H), rot=rot, color="#c9c5bb")
    m.box("metal_dark", (x, y, g + BB_Z + BB_H / 2 + 0.03), (BB_W + 0.1, 0.1, 0.08), rot=rot)
    m.box("metal_dark", (x, y, g + BB_Z - BB_H / 2 - 0.03), (BB_W + 0.1, 0.1, 0.08), rot=rot)


def place(cell):
    g = ground(4855, -2470) + 0.06
    yield "furniture/bench_iron", 4855, -2470, g, 200, 1.0
    g = ground(4851, -2458) + 0.06
    yield "furniture/bench_iron", 4851, -2458, g, 100, 1.0
    for cx, cy in ((4852, -2470), (4866, -2473)):
        for i in range(5):
            a = math.radians(i * 72 + 20)
            g = ground(cx + math.cos(a) * 0.9, cy + math.sin(a) * 0.9) + 0.15
            yield "trees/shrub", cx + math.cos(a) * 0.9, cy + math.sin(a) * 0.9, g, i * 37, 0.8 + 0.1 * (i % 2)