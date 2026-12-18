"""c58_13 - the Lufthansa Technik hangar and its yard, the old village houses along the
lane to the south-west, a small industrial shed by the east service road.
Details: concrete apron along the hangar's south wall with a row of bollards, worn
footways between the village houses, containers in the yard east of the hangar."""
import math
import numpy as np
import shapely
from ks import Mesh, Wall, ground, rng, surfaces, cell_box, D
from ks import roads as RO

# the hangar's south wall runs from (9803,1091) to (9914,1069); outward normal points south
_WALL_A, _WALL_B = np.array([9803.0, 1091.0]), np.array([9914.0, 1069.0])
_WN = np.array([_WALL_B[1] - _WALL_A[1], -( _WALL_B[0] - _WALL_A[0])])
_WN = _WN / np.linalg.norm(_WN)


def _clip(g, clip):
    g = g.intersection(clip)
    return g if not g.is_empty else None


def _houses_near(clip):
    bx = clip.buffer(25)
    return shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(bx)])


def build(cell, m, lod):
    clip = cell_box(cell)
    hs = _houses_near(clip)
    roads = shapely.union_all([RO.line(r).buffer(r["width"] / 2 + .3, cap_style=2)
                               for r in RO.drivable() if RO.line(r).intersects(clip.buffer(30))])
    r = rng(cell, "wear")
    step = 4 if lod == 0 else 8

    # ---- concrete strip hugging the hangar's south wall (the service road runs right
    # along it, so there is no room for a full apron)
    mid = (_WALL_A + _WALL_B) / 2
    g = _clip(shapely.LineString([tuple(_WALL_A + _WN * .6), tuple(_WALL_B + _WN * .6)]).buffer(1.8, cap_style=2), clip)
    if g is not None:
        m.drape("concrete", g.difference(hs).difference(roads), .07, step)

    # ---- gravel yard between the hangar and the service road that wraps its east side
    # (the box starts at the wall, so the wedge the bollards stand in gets gravel too)
    g = _clip(shapely.box(9914, 1072, 9962, 1168), clip)
    if g is not None:
        m.drape("gravel", g.difference(hs).difference(roads), .05, step)

    # ---- worn village footways between the houses and to the lane
    for pts, wd in (
        ([(9825, 1038), (9828, 1048), (9834, 1058), (9842, 1062), (9850, 1058), (9853, 1052)], 1.1),
        ([(9834, 1058), (9836, 1068), (9837, 1076)], 1.0),
        ([(9828, 1048), (9820, 1046), (9812, 1042)], .9),
        ([(9842, 1062), (9846, 1070), (9850, 1076)], .9),
    ):
        g = _clip(shapely.LineString(pts).buffer(wd + r.uniform(-.1, .2)), clip)
        if g is not None:
            m.drape("gravel", g.difference(hs), .09, step, color="#c8bfae")

    # ---- gravel yard patch by the small industrial shed (9947..9971, 1115..1158)
    g = _clip(shapely.box(9940, 1108, 9978, 1164), clip)
    if g is not None:
        m.drape("gravel", g.difference(hs).difference(roads), .05, step)


def place(cell):
    # bollards along the hangar's east wall, 9 m apart, 3 m outside it
    _EA, _EB = np.array([9916.0, 1078.0]), np.array([9926.0, 1158.0])
    _en = np.array([_EB[1] - _EA[1], -(_EB[0] - _EA[0])])
    _en = _en / np.linalg.norm(_en)
    for t in np.arange(.05, .98, .11):
        p = _EA + (_EB - _EA) * t + _en * 3.0
        x, y = float(p[0]), float(p[1])
        if not RO.in_lane(x, y, .3):
            yield "furniture/bollard", round(x, 2), round(y, 2), round(ground(x, y) + .05, 2), 0, 1.0
    # steel lamps along the two service roads (no light poles in the data)
    sf = surfaces(cell)
    okc = ("pavement", "path_paved", "grass", "yard", "path_unpaved", "parking", "bare")

    def clsat(x, y):
        p = shapely.Point(x, y)
        for k in okc:
            g = sf.get(k)
            if g is not None and shapely.contains(g, p):
                return k
        return None

    hs = _houses_near(cell_box(cell))
    seen = []
    n = 0
    for r in D.in_cell("roads", cell):
        if r["width"] < 4:
            continue
        ln = RO.line(r)
        L = ln.length
        for s in np.arange(12.0, L - 6.0, 38.0):
            if n >= 6:
                break
            p = ln.interpolate(float(s))
            a, b = ln.interpolate(max(0., s - .5)), ln.interpolate(min(L, s + .5))
            nn = np.array([-(b.y - a.y), b.x - a.x])
            nn = nn / (np.linalg.norm(nn) or 1)
            for side in (1, -1):
                q = shapely.Point(p.x + nn[0] * side * (r["width"] / 2 + 1.7), p.y + nn[1] * side * (r["width"] / 2 + 1.7))
                if RO.in_lane(q.x, q.y, .3) or shapely.contains(hs, q):
                    continue
                k = clsat(q.x, q.y)
                if k is None or any(q.distance(o) < 14 for o in seen):
                    continue
                seen.append(q)
                n += 1
                yield "lights/lamp_steel", round(q.x, 2), round(q.y, 2), round(ground(q.x, q.y) + .06, 2), \
                    round(math.degrees(math.atan2(p.y - q.y, p.x - q.x)), 1), 1.0
    # containers in the yard between hangar and east service road
    for x, y, rot in ((9938, 1176, 100), (9941, 1184, 100), (9936, 1168, 96)):
        if not RO.in_lane(x, y, .3):
            yield "furniture/container", x, y, round(ground(x, y) + .06, 2), rot, 1.0