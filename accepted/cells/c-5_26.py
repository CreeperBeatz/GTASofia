"""c-5_26: the wooded south slope of Lyulin-6: the big car parks east and south, the two
warehouses on their old asphalt, two small houses, and the footway that runs along the
south edge of the wood. The generic modules give the trees, the carparks and the road;
this file adds the worn dirt lines the data leaves empty: from the houses and the gate to
the footway and the carparks, a pair of connectors through the wood edge, plus the bins,
benches and waste containers these entrances need. Nothing is invented; every path is
trimmed to ground that takes feet and stops at the pavement.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c-5_26"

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
    # ---- house m1725023638 and the south car park up to the footway
    _path(m, [(-2760, 3650), (-2759, 3660), (-2759, 3666)])
    _path(m, [(-2745, 3652), (-2748, 3660), (-2752, 3666)], PATH_W2)
    _path(m, [(-2779, 3646), (-2781, 3651)], PATH_W2)               # house west corner to the footway
    # ---- the east strip: from the grass between wood and car park down to the footway end
    _path(m, [(-2650, 3682), (-2668, 3700), (-2682, 3720)])
    # ---- house m1734723776 (north) diagonally through the wood edge to the footway
    _path(m, [(-2661, 3775), (-2668, 3752), (-2676, 3735)])
    # ---- warehouse w26670483 north corner towards the east service road
    _path(m, [(-2630, 3680), (-2624, 3688)], PATH_W2)


def place(cell):
    if cell != CELL:
        return
    spots = [
        # waste containers by the two houses and the warehouse
        ("furniture/container", -2735.0, 3651.0, 30),
        ("furniture/container_green", -2732.0, 3653.0, 30),
        ("furniture/container", -2626.0, 3682.0, 20),
        # bins where people pass: footway by the house, the gate, the car park
        ("furniture/bin_steel", -2756.0, 3663.0, 0),
        ("furniture/bin_steel", -2624.0, 3737.0, 0),
        ("furniture/bin_steel", -2748.0, 3649.0, 0),
        # a bench with its back to the wood, on the footway bend
        ("furniture/bench", -2753.0, 3671.0, 200),
    ]
    for name, x, y, rot in spots:
        if not _free(x, y):
            continue
        r = rng(x, y, "cellprop")
        yield name, x, y, round(_z(x, y), 2), rot + r.uniform(-4, 4), 1.0