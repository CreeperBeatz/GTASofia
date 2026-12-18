"""Cell c38_-2: УСБАЛО hospital campus edge — gate barriers, vending machine,
benches and bins on the campus paths. Standalone: helpers copied, no cross-imports."""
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


def _gate(m, cell, x, y):
    """parking barrier: machine at the side of the road, arm across the lane"""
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
    _rbox(m, "concrete", mx, my, z - .05, z + .12, .8, .7, ang, "#a5a199")          # plinth
    _rbox(m, "metal", mx, my, z + .12, z + 1.05, .4, .35, ang, "#7d8286")           # machine
    # open gate: arm raised, leaning back over the machine, never over the lane
    ax, ay = mx - px * .25, my - py * .25
    _rbox(m, "metal", ax, ay, z + 1.05, z + 4.3, .12, .12, ang, "#c9c7c2")
    _rbox(m, "metal", ax, ay, z + 3.9, z + 4.3, .14, .14, ang, "#96402e")           # red tip


def build(cell, m, lod):
    r = rng(cell, "gate")
    for x, y in ((5927.08, -1842.08), (5969.2, -1913.3), (5808.96, -1963.09)):
        _gate(m, cell, x, y)
    # vending machine on the campus path (front towards the plaza)
    vx, vy = 5986.73, -1804.72
    z = float(ground(vx, vy)) + .13
    rot = -124.0                                             # front towards the plaza
    _rbox(m, "metal", vx, vy, z, z + 1.85, .95, .8, rot, "#68707a")
    a = math.radians(rot)
    fx, fy = vx + math.cos(a) * .5, vy + math.sin(a) * .5
    _rbox(m, "glass", fx, fy, z + .75, z + 1.7, .04, .7, rot, "#39424a")
    _rbox(m, "metal", vx, vy, z - .02, z + .1, 1.0, .85, rot, "#8f8b83")


# ---- props ----------------------------------------------------------------------
def place(cell):
    sf = surfaces(cell)
    for x, y, rot, kind in (
            (5972.0, -1824.0, 115, "bench"),          # campus plaza, towards the path
            (5966.0, -1876.0, 0, "bench_iron"),       # pavement by the east road
            (5934.0, -1812.0, 90, "bench"),           # south gate pavement
            (5977.0, -1820.0, 0, "bin_steel"),        # plaza bin
            (5929.0, -1821.0, 0, "bin_steel"),        # by the post box
            (5988.0, -1842.0, 180, "bin_steel")):     # by the playground path
        c = _stand(sf, x, y)
        if not c:
            continue
        rb = rng(x, y, "a7seat")
        z = float(ground(x, y)) + _DZ.get(c, 0.0)
        yield "furniture/" + kind, x, y, z, rot + rb.uniform(-5, 5), 1.0