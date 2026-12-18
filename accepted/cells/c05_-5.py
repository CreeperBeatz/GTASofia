"""Streets and courtyards of c05_-5 (fountain plaza, dog park, parking edge).

The fountain at the crossroads gets concrete planters and benches the data does
not list. The dog park gets the worn footpaths the dogs have walked between its
gates and benches, worn spots and a water trough. place() adds the plaza bins
and the shrubs edging the plaza, the park and the strip south of the parking.
The two houses by the park are almost fully built over, so their yards get none
of this.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box, roads

CELL = "c05_-5"

PATH_W = 1.2          # worn footpath width inside the dog park
PATH_DZ = 0.09        # drape above terrain: over the grass/path_unpaved drapes
SOIL = "#c6cdd6"      # dusty worn town dirt
SOIL2 = "#ced5dd"
PLANTER = 1.3         # square concrete planter, metres
PLANTER_H = 0.5
CONC = "#96928a"
TROUGH_W, TROUGH_D, TROUGH_H = 1.4, 0.7, 0.45    # dog water trough
WATER = "#4d7c94"


def _gz(dz):
    return lambda xs, ys: ground(xs, ys) + dz


def _path(m, pts, w=PATH_W, color=SOIL):
    """a worn dirt footpath, slightly bent so it was walked, not drawn"""
    r = rng(pts[0], pts[-1], "path")
    q = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) / 3.5))
        for k in range(1, n + 1):
            t = k / n
            j = r.uniform(-.5, .5) if k < n else 0.
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dy) or 1.
            q.append((a[0] + dx * t - dy / L * j, a[1] + dy * t + dx / L * j))
    m.ribbon("soil", q, w, _gz(PATH_DZ), color)


def _patch(m, x, y, rx, ry, ang=0.0, color=SOIL2, dz=PATH_DZ):
    """an oval worn spot"""
    t = np.linspace(0, 2 * math.pi, 9, endpoint=False)
    ca, sa = math.cos(ang), math.sin(ang)
    ring = [(x + rx * math.cos(a) * ca - ry * math.sin(a) * sa,
             y + rx * math.cos(a) * sa + ry * math.sin(a) * ca) for a in t]
    m.drape("soil", Polygon(ring), dz, 2, color)


def _planter(m, x, y, ang=0.0):
    """a concrete planter box with soil inside, for the fountain plaza"""
    z = ground(x, y)
    m.box("concrete", (x, y, z + PLANTER_H / 2), (PLANTER, PLANTER, PLANTER_H), ang, CONC)
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    h = PLANTER / 2 - .15
    ring = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in
            ((-h, -h), (h, -h), (h, h), (-h, h))]
    m.drape("soil", Polygon(ring), PLANTER_H - .04, 2, "#b9c2cc")


def _trough(m, x, y, ang=0.0):
    """a dog water trough: concrete block, water just under the rim"""
    z = ground(x, y)
    m.box("stone", (x, y, z + TROUGH_H / 2), (TROUGH_W, TROUGH_D, TROUGH_H), ang, "#a09c92")
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    hw, hd = TROUGH_W / 2 - .12, TROUGH_D / 2 - .1
    ring = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in
            ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd))]
    m.polygon("water", [(p[0], p[1]) for p in ring], z + TROUGH_H - .02, WATER)


def build(cell, m, lod):
    if cell != CELL: return
    # ---- fountain plaza: planters and a worn stopping spot around the fountain
    #      (the two big buildings leave only a narrow notch here, nothing else fits)
    _planter(m, -682.5, -2452.5, 8)
    _planter(m, -673., -2451., -6)
    _patch(m, -679, -2452, 2.8, 2.0, .3)
    if not lod: _patch(m, -688, -2446, 1.6, 1.3, 0)

    # ---- dog park: worn paths between the gates and the benches, spots, water trough
    _path(m, [(-770, -2464), (-762, -2452), (-758, -2440), (-756, -2430)])
    _path(m, [(-758, -2442), (-772, -2443), (-786, -2443)], w=1.0)
    _patch(m, -766, -2448, 2.0, 1.5, .5)
    _patch(m, -752, -2462, 2.0, 1.5, -.4)
    _trough(m, -762, -2446, 20)
    if not lod:
        _patch(m, -770, -2447, 1.6, 1.3, .2)
        _patch(m, -784, -2456, 1.8, 1.4, 0)


def place(cell):
    if cell != CELL: return
    g = ground
    # benches at the fountain plaza, facing the fountain at (-679, -2450)
    fx, fy = -679., -2450.
    for bx, by in ((-674., -2448.), (-677., -2446.)):
        rot = math.degrees(math.atan2(fy - by, fx - bx))
        yield "furniture/bench", bx, by, g(bx, by) + .06, rot, 1.0
    # bins at the plaza corners
    yield "furniture/bin_steel", -674., -2450., g(-674., -2450.) + .06, 20., 1.0
    yield "furniture/bin_steel", -688., -2444., g(-688., -2444.) + .06, 200., 1.0
    # shrubs: plaza edges, dog-park corners, and a green strip south of the parking
    for x, y, s in ((-690., -2450., .85), (-692., -2446., .9), (-660., -2442., .9),
                    (-665., -2455., 1.0), (-668., -2440., .85),
                    (-790., -2430., .9), (-760., -2468., .85), (-752., -2452., .9),
                    (-750., -2422., .95), (-738., -2420., .9), (-722., -2418., .85),
                    (-710., -2416., .9)):
        yield "trees/shrub", x, y, g(x, y) + .06, 0., s