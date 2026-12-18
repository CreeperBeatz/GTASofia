"""c27_09: villa row on Borova gora + the park strip south of it + playground.

Shared modules already do: street, tram, trees, playground, benches/bins from data.
This cell adds the park edge along the mapped park footway: clipped hedges on its
wood side with gaps where side paths enter, benches towards the park, and a park
map board at the footway head. Nothing in the traffic lane.
"""
import math
import numpy as np
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

# the park footway, from its mapped surface (centre line, west to east)
PL = [(3621.9, 316.6), (3643.3, 329.8), (3702.7, 346.7), (3759.4, 361.0), (3795.0, 375.2)]


def _frame(a, b):
    d = np.array(b) - np.array(a); L = float(np.hypot(*d)); u = d / L
    return np.array(a), u, np.array([u[1], -u[0]]), L            # origin, along, towards the park, length


SEGS = [_frame(PL[i], PL[i + 1]) for i in range(len(PL) - 1)]


def _pt(seg, t, off):
    o, u, n, L = SEGS[seg]
    return o + u * (L * t) + n * off


def _z(x, y, sf):
    """Ground z with the right surface offset for a thing standing there."""
    p = Point(x, y); dz = .06
    for k in ("pavement", "path_paved", "path_unpaved", "wood", "grass", "yard", "bare", "playground"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.covers(p):
            dz = {"pavement": .13, "path_paved": .13, "path_unpaved": .02}.get(k, .06)
            break
    return float(ground(x, y)) + dz


def build(cell, m, lod):
    if lod > 1: return
    r = rng(cell, "parkedge")
    # clipped hedge along the park side of the footway, two segments with gaps
    for seg, t0, t1 in ((1, .08, .48), (1, .62, .97), (2, .18, .72)):
        n = 8
        P = np.array([_pt(seg, t0 + (t1 - t0) * i / (n - 1), 1.7) for i in range(n)])
        if any(R.in_lane(x, y, .3) for x, y in P): continue
        zz = np.array([float(ground(x, y)) for x, y in P])
        kit.hedge(m, P, zz, .85, lod, r)


def place(cell):
    sf = surfaces(cell)
    # benches at the wood edge of the footway, towards the park
    for seg, t in ((1, .28), (1, .60), (2, .30)):
        x, y = _pt(seg, t, 1.15)
        if R.in_lane(x, y, .3): continue
        rot = math.degrees(math.atan2(SEGS[seg][2][1], SEGS[seg][2][0]))
        yield "furniture/bench_iron", x, y, _z(x, y, sf), rot + rng(round(x), round(y), "bp").uniform(-5, 5), 1.0
    # park map board at the head of the footway, facing the arriving walker
    x, y = _pt(0, .35, 1.5)
    if not R.in_lane(x, y, .3):
        yield "furniture/info_board", x, y, _z(x, y, sf), math.degrees(math.atan2(-SEGS[0][1][1], -SEGS[0][1][0])), 1.0