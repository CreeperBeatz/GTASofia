"""Cell c38_-1: patient parking gate, playground by the path, benches and bins.
Standalone: helpers copied, no cross-imports."""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box, roads

# ---- small helpers (same in every cell file) -----------------------------------
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "yard": 0.0}
_OK = ("pavement", "path_paved", "cycleway", "path_unpaved", "grass",
       "wood", "playground", "pitch", "yard")


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt):
            return k
    return None


def _stand(sf, x, y):
    c = _cls(sf, x, y)
    if c not in _OK or roads.in_lane(x, y, .3):
        return None
    return c


def _road_dir(cell, x, y):
    """direction (deg) of the nearest mapped road line at (x, y)"""
    best = None
    for r in D.in_cell("roads", cell):
        if len(r["pts"]) < 2:
            continue
        g = LineString(r["pts"])
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if best is None or d < best[0]:
            loc = shapely.line_locate_point(g, q)
            p2 = shapely.line_interpolate_point(g, min(loc + 1.0, g.length))
            best = (d, math.degrees(math.atan2(p2.y - q.y, p2.x - q.x)))
    return best[1] if best else 0.0


def _rbox(m, mat, cx, cy, z0, z1, L, W, rot, color=None):
    """axis-aligned box rotated by rot (deg) around (cx, cy)"""
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    ring = [(cx + u * ca - v * sa, cy + u * sa + v * ca)
            for u, v in ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))]
    m.prism(mat, ring, z0, z1, color=color)


def build(cell, m, lod):
    # barrier at the patient-parking entrance on the service road
    x, y = 5830.0, -1788.0
    ang = _road_dir(cell, x, y)
    pa = math.radians(ang + 90)
    px, py = math.cos(pa), math.sin(pa)
    z = float(ground(x, y))
    sf = surfaces(cell)
    q = roads.push_out(x, y, .8)                            # machine just off the lane
    if q is None or not _stand(sf, q[0], q[1]):
        q = roads.push_out(x, y, 1.2)
    mx, my = q if q else (None, None)
    if mx is None:
        return                                              # no free side: no gate in the lane
    _rbox(m, "concrete", mx, my, z - .05, z + .12, .8, .7, ang, "#a5a199")
    _rbox(m, "metal", mx, my, z + .12, z + 1.05, .4, .35, ang, "#7d8286")
    ax, ay = mx - px * .25, my - py * .25
    _rbox(m, "metal", ax, ay, z + 1.05, z + 4.3, .12, .12, ang, "#c9c7c2")
    _rbox(m, "metal", ax, ay, z + 3.9, z + 4.3, .14, .14, ang, "#96402e")


# ---- props ----------------------------------------------------------------------
def place(cell):
    sf = surfaces(cell)
    for x, y, rot, kind in (
            (5880.0, -1621.0, 90, "bench"),           # path by the playground
            (5936.0, -1622.0, 0, "bench_iron"),       # path by the pitch
            (5940.0, -1680.0, 90, "bench"),           # pavement mid-block
            (5897.0, -1617.0, 0, "bin_steel"),        # playground bin
            (5943.0, -1618.0, 0, "bin_steel"),        # pitch bin
            (5925.0, -1695.0, 0, "bin_steel")):       # path bin
        c = _stand(sf, x, y)
        if not c:
            continue
        rb = rng(x, y, "a7seat")
        z = float(ground(x, y)) + _DZ.get(c, 0.0)
        yield "furniture/" + kind, x, y, z, rot + rb.uniform(-5, 5), 1.0
    # the mapped playground point has no area, so its equipment is placed by hand
    px, py = 5901.54, -1614.49
    z = float(ground(px, py)) + .06
    for name, dx, dy, rot in (("swing", -2.5, 1.0, 0), ("slide", 2.0, .5, 180),
                              ("climbing_frame", -1.0, -3.0, 0), ("spring_rider", 3.5, -2.5, 90)):
        xx, yy = px + dx, py + dy
        c = _stand(sf, xx, yy)
        if not c:
            continue
        yield "furniture/" + name, xx, yy, float(ground(xx, yy)) + _DZ.get(c, 0.0), rot, 1.0