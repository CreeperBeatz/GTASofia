"""c-5_25: the four Lyulin-6 blocks along bul. Д-р Петър Дертлиев (647-650) with the
service road and warehouse behind them, and two old houses in the fields to the south.
The generic modules give the blocks, the road and the trees; this file adds what the map
data leaves empty: worn dirt desire lines through the bare courtyards between the blocks
(from the pavements and the bus stops to the entrances), paths between the southern
houses from the mapped gate, and the benches / bins / waste containers the courtyards
need. Nothing is invented: every path ends where the pavement or the carriageway starts.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c-5_25"

# ---- sizes (m) -------------------------------------------------------------------
PATH_W = 0.8          # worn dirt desire line
PATH_W2 = 0.6         # narrow branch
PATH_DZ = 0.075       # soil sits above the grass (0.06) and the bare patches
PATH_OK = ("grass", "yard", "bare", "wood", "industrial")   # a worn path never crosses paving

_BD = {}


def _site():
    if "S" not in _BD:
        _BD["S"] = surfaces(CELL)
        _BD["P"] = [b.poly() for b in D.buildings if b.get("cell") == CELL]
        for p in _BD["P"]:
            shapely.prepare(p)
    return _BD["S"], _BD["P"]


_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "yard": 0.06,
       "bare": 0.05, "industrial": 0.03, "parking": 0.0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


def _cls(x, y):
    S, _ = _site()
    pt = Point(x, y)
    for k in _BLOCK:
        g = S.get(k)
        if g is not None and shapely.covers(g, pt):
            return k
    for k, g in S.items():
        if g is not None and k not in _BLOCK and shapely.covers(g, pt):
            return k
    return None


def _z(x, y):
    return float(ground(x, y)) + _DZ.get(_cls(x, y), 0.06)


def _free(x, y):
    """a prop may stand here: not in a lane, not in a building, on ground that takes feet"""
    S, polys = _site()
    if R.in_lane(x, y, 0.25):
        return False
    pt = Point(x, y)
    if any(p.buffer(-0.3).contains(pt) for p in polys):
        return False
    c = _cls(x, y)
    return c in ("grass", "yard", "bare", "wood", "industrial", "pavement", "path_paved", "path_unpaved")


def _trim(pts):
    """split a drafted polyline into the runs that stay on walkable ground"""
    S, _ = _site()
    ln = LineString(pts)
    n = max(2, int(ln.length / 0.5))
    ts = np.linspace(0, ln.length, n + 1)
    runs, cur = [], []
    for t in ts:
        p = ln.interpolate(t)
        c = None
        pt = Point(p)
        for k in PATH_OK:
            g = S.get(k)
            if g is not None and shapely.covers(g, pt):
                c = k
                break
        if c:
            cur.append((p.x, p.y))
        else:
            if len(cur) > 1:
                runs.append(cur)
            cur = []
    if len(cur) > 1:
        runs.append(cur)
    return [r for r in runs if LineString(r).length > 2.5]


def _path(m, pts, w=PATH_W):
    for run in _trim(pts):
        m.drape("soil", LineString(run).buffer(w / 2, cap_style=1, join_style=1), PATH_DZ, 2.0)


def build(cell, m, lod):
    if cell != CELL or lod >= 1:
        return
    # ---- courtyards north of the boulevard: worn lines along the fronts and through
    #      the bare yard west of the tower (the blocks' south faces stand on the road)
    _path(m, [(-2712, 3493), (-2708, 3495), (-2704, 3496)])          # 649 tower front door
    _path(m, [(-2740, 3492), (-2738, 3498), (-2735, 3504), (-2733, 3510)])   # bare yard, diagonal
    _path(m, [(-2750, 3494), (-2748, 3500), (-2746, 3506)], PATH_W2) # bare yard, second branch
    _path(m, [(-2668, 3519), (-2662, 3517), (-2656, 3515)])          # 680 east door
    _path(m, [(-2761, 3549), (-2761, 3544)], PATH_W2)                # 644 north door, from the service road
    # ---- the two houses in the fields: from the mapped gate along the front
    _path(m, [(-2798, 3470), (-2790, 3472), (-2782, 3471), (-2776, 3468)])
    _path(m, [(-2776, 3468), (-2766, 3460), (-2756, 3454), (-2744, 3452), (-2732, 3451), (-2727, 3451)])
    _path(m, [(-2727, 3451), (-2725, 3458), (-2724, 3466), (-2723, 3473)])
    _path(m, [(-2760, 3454), (-2758, 3462), (-2756, 3470)], PATH_W2)


def place(cell):
    if cell != CELL:
        return
    spots = [
        # benches on the pavement side, sitters look at the road / the courtyard
        ("furniture/bench_iron", -2717.0, 3497.0, 268),
        ("furniture/bench", -2683.0, 3500.0, 180),
        ("furniture/bench_iron", -2645.0, 3505.0, 270),
        # bins by the two bus stops and at the courtyard doors
        ("furniture/bin_steel", -2711.0, 3495.0, 0),
        ("furniture/bin_steel", -2664.0, 3500.0, 0),
        ("furniture/bin_steel", -2724.0, 3502.0, 0),
        ("furniture/bin_steel", -2644.0, 3502.0, 0),
        # waste containers off the service road behind 644, and by the warehouse yard
        ("furniture/container", -2774.0, 3558.0, 64),
        ("furniture/container_green", -2771.0, 3560.0, 64),
        ("furniture/container", -2606.0, 3587.0, 10),
    ]
    for name, x, y, rot in spots:
        if not _free(x, y):
            continue
        r = rng(x, y, "cellprop")
        yield name, x, y, round(_z(x, y), 2), rot + r.uniform(-4, 4), 1.0