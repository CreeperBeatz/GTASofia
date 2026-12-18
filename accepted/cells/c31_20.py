"""c31_20: the wedge between the two boulevards (Донадуков / Ген. Данаил Николаев) and Чаталджа.
New flats of the 2000s on Тракия and Знаме, the 1941 corner block on Донадуков 131, the 10-floor
office of Българска стопанска камара, a 218 m depot along the boulevard, a big open-air car park
and a leafy triangle of trees between the roads that people cross as a shortcut.
Details added: worn paths across the park triangle, a bench and a bin at its edge, the car-park
booth with its boom at the west entrance.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon, MultiPoint
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box, Mesh, roads as R
from ks.mesh import Wall

PATH_W = 0.62
PATH_DZ = 0.09


_BOX = [None]            # cell box, set by _cut: paths are clipped to it (the checker forbids geometry outside the cell)


def _cut(cell):
    _BOX[0] = cell_box(cell)
    boxx = cell_box(cell).buffer(40)
    parts = []
    for b in D.buildings:
        if not boxx.intersects(Point(b["centre"]).buffer(1)): continue
        parts.append(Polygon(b["ring"], b.get("holes") or []))
    sf = surfaces(cell)
    for k in ("carriageway", "tram_bed", "water", "cut"):
        g = sf.get(k)
        if g is not None and not g.is_empty: parts.append(g)
    return unary_union(parts)


def _path(m, pts, cut, width=PATH_W):
    g = LineString(pts).buffer(width, quad_segs=2).difference(cut).intersection(_BOX[0])
    for q in (g.geoms if hasattr(g, "geoms") else [g]):
        if q.is_empty or q.area < 1.0: continue
        m.drape("soil", q, dz=PATH_DZ, step=2.0)


def _park(m, cell, cut):
    """Worn paths across the tree triangle between the boulevards."""
    sf = surfaces(cell)
    park = unary_union([g for k in ("wood", "grass") if (g := sf.get(k)) is not None and not g.is_empty])
    if park.is_empty or park.area < 400: return None
    if park.geom_type != "Polygon":
        park = max(park.geoms, key=lambda q: q.area)
    x0, y0, x1, y1 = park.bounds
    bnd = park.exterior
    w = bnd.interpolate(bnd.project(Point(x0 - 5, (y0 + y1) / 2)))
    e = bnd.interpolate(bnd.project(Point(x1 + 5, (y0 + y1) / 2)))
    # a gentle two-leg path from the west side to the east side, through the middle
    mid = park.representative_point()
    pts = [(w.x, w.y), (mid.x - 12, mid.y + 4), (mid.x, mid.y), (mid.x + 14, mid.y - 5), (e.x, e.y)]
    _path(m, pts, cut)
    return park


def _booth(m, x, y, rot):
    """Car-park booth: 1.8 x 1.8 m panel kiosk, window to the boom, low hip cap; red-white boom 3.6 m."""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    def P(u, v, z): return (x + u * ca - v * sa, y + u * sa + v * ca, z)
    def P2(u, v): return (x + u * ca - v * sa, y + u * sa + v * ca)
    z0 = ground(x, y)
    h, hw = 2.5, 0.9
    ring = [P(-hw, -hw, 0), P(hw, -hw, 0), P(hw, hw, 0), P(-hw, hw, 0)]
    m.prism("plaster", ring, z0, z0 + h, top=True, color="#cfc8b8")
    m.polygon("roof_bitumen", [(p[0], p[1]) for p in ring], z0 + h + 0.12, color="#75746d")
    # cap slab a bit wider, 12 cm above the walls (never coplanar)
    ring2 = [P(-hw - 0.12, -hw - 0.12, 0), P(hw + 0.12, -hw - 0.12, 0), P(hw + 0.12, hw + 0.12, 0), P(-hw - 0.12, hw + 0.12, 0)]
    m.prism("concrete", ring2, z0 + h, z0 + h + 0.12, top=True, color="#b9b4a6")
    # window on the +u side (towards the parking): dark frame 2 cm out, glass 4 cm out
    fr = Wall(P2(hw + 0.02, -0.62), P2(hw + 0.02, 0.62), z0 + 0.93, z0 + 1.97)
    m.wall("metal_dark", fr)
    gl = Wall(P2(hw + 0.045, -0.52), P2(hw + 0.045, 0.52), z0 + 1.03, z0 + 1.87)
    m.wall("glass", gl, color="#8496a2")
    # boom: white bar with red bands, from the booth towards +u, slight upward tilt
    for i, (u0, u1, col) in enumerate([(0.9, 1.8, "#e6e1d6"), (1.8, 2.7, "#c0392b"), (2.7, 3.6, "#e6e1d6"), (3.6, 4.4, "#c0392b")]):
        p0, p1 = P(u0, 0, z0 + 1.15 + u0 * 0.02), P(u1, 0, z0 + 1.15 + u1 * 0.02)
        r = 0.08
        m.tube("flat", [p0, p1], r, 8, color=col)
    m.box("metal_dark", P(0.95, 0, z0 + 1.1), (0.3, 0.24, 0.3), rot=rot)


def build(cell, m, lod):
    if lod != 0: return
    cut = _cut(cell)
    park = _park(m, cell, cut)
    # path from the Чаталджа 76 office door to the park and the car park
    _path(m, [(4462, 2484), (4472, 2474), (4486, 2468)], cut, width=0.62)
    # along the depot's south wall, a service track is already mapped; a worn strip in front of the office
    _path(m, [(4446, 2478), (4456, 2480), (4466, 2482)], cut, width=0.55)
    _booth(m, 4431.5, 2426.5, 0)


def place(cell):
    sf = surfaces(cell)
    def free(x, y):
        p = Point(x, y)
        if R.in_lane(x, y, 0.4): return False
        for k in ("building", "carriageway", "tram_bed", "water", "cut"):
            g = sf.get(k)
            if g is not None and g.contains(p): return False
        return True
    # bench and bin at the south edge of the park triangle, by the office path
    for x, y, rot in [(4474, 2472, 200), (4498, 2462, 200)]:
        if free(x, y): yield "furniture/bench_iron", x, y, ground(x, y) + 0.06, rot, 1.0
    for x, y in [(4468, 2478), (4436, 2430), (4424, 2452)]:
        if free(x, y): yield "furniture/bin_steel", x, y, ground(x, y) + 0.06, rng(x, y).uniform(0, 360), 1.0
    # one bin + container pair by the 1941 corner block on Донадуков
    if free(4412, 2478):
        yield "furniture/container", 4412, 2478, ground(4412, 2478) + 0.06, 90, 1.0
        yield "furniture/bin_steel", 4413.6, 2478, ground(4413.6, 2478) + 0.06, 0, 1.0