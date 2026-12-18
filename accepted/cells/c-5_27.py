"""c-5_27: the open grass field north of the 662 slab and the service road, wrapped by the
footway loop and the tree rows, with the big car park at the east and the north parking
strip beyond the wood. The generic modules give the footway, the trees and the parked
cars; this file adds the worn dirt lines across the empty grass: from the service road to
the loop, from the loop to the north and east carparks, and the benches and bins the loop
and the street lamp need. Nothing is invented; every path is trimmed to ground that takes
feet and stops at the pavement.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c-5_27"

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
    # ---- the 662 south doors across the strip to the yard
    _path(m, [(-2754, 3827), (-2752, 3834), (-2748, 3840)], PATH_W2)
    # ---- service road by the 662 slab up to the footway loop
    _path(m, [(-2745, 3842), (-2742, 3855), (-2738, 3866)])
    _path(m, [(-2760, 3846), (-2758, 3856), (-2752, 3864)], PATH_W2)
    # ---- loop north end diagonally across the field to the north parking strip
    _path(m, [(-2740, 3920), (-2720, 3940), (-2700, 3960), (-2682, 3978)])
    # ---- loop east end across to the big east car park
    _path(m, [(-2735, 3882), (-2700, 3878), (-2672, 3872), (-2658, 3866)])
    # ---- loop north-west up through the grass to the north footway and the wood
    _path(m, [(-2786, 3926), (-2776, 3942), (-2768, 3956)], PATH_W2)


def place(cell):
    if cell != CELL:
        return
    spots = [
        # benches on the loop: one at the south-east corner, one on the east side
        # looking at the knoll, one by the street lamp on the north footway
        ("furniture/bench_iron", -2743.0, 3872.0, 135),
        ("furniture/bench", -2737.0, 3902.0, 180),
        ("furniture/bench_iron", -2781.0, 3963.0, 45),
        # bins at the loop ends and at the two car park edges
        ("furniture/bin_steel", -2741.0, 3917.0, 0),
        ("furniture/bin_steel", -2736.0, 3870.0, 0),
        ("furniture/bin_steel", -2660.0, 3862.0, 0),
        ("furniture/bin_steel", -2782.0, 3961.0, 0),
        # a waste container where the 662 residents drop bags, by the service road
        ("furniture/container", -2745.0, 3838.0, 90),
    ]
    for name, x, y, rot in spots:
        if not _free(x, y):
            continue
        r = rng(x, y, "cellprop")
        yield name, x, y, round(_z(x, y), 2), rot + r.uniform(-4, 4), 1.0