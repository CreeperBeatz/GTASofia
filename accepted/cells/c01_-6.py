"""c01_-6 (Boyana east, forested south slope): a garage cooperative below a wooded hill,
a small pond with a footway loop around it, and worn earth where people shortcut.

What this file adds on top of the ground modules (lod 0 only):
  - a worn soil strip along the footway between the pond and the trees, and at the
    footway bend south-west of the pond (desire lines, broken by rng);
  - a gravel shoulder ring around the service road that loops the garage;
  - a worn dirt verge in front of the garage shutters where cars stand;
place(): two cars in the garage yard, two benches and a bin by the pond, an info board
at the pond corner.  Standalone: helpers are copied in, nothing is imported from
other cell files.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, box as shbox
from ks import D, ground, rng, surfaces

SOIL_DZ = 0.08          # worn earth sits on top of the grass/wood drape (0.06)
GRAVEL_DZ = 0.08        # gravel shoulders likewise
WEAR_STEP = 1.0         # drape grid for the thin worn strips


def _avoid(cell):
    """Surfaces a worn patch must never lie on: traffic, water, buildings, paved ways."""
    sf = surfaces(cell)
    keep = ("carriageway", "water", "building", "path_paved", "pavement", "steps", "parking")
    gs = [sf[k] for k in keep if k in sf and not sf[k].is_empty]
    return shapely.union_all(gs) if gs else None


def _clip(cell, g):
    b = D.cells[cell]["bounds"]
    q = g.intersection(shbox(b[0] + .5, b[1] + .5, b[2] - .5, b[3] - .5))
    return q if not q.is_empty else None


def _runs(pts, step, gap, r):
    """Polyline cut into runs of <= ~step metres with random gaps (worn paths are not continuous)."""
    P = [tuple(pts[0])]
    for a, b in zip(np.asarray(pts, float)[:-1], np.asarray(pts, float)[1:]):
        n = max(1, int(math.dist(a, b) / step))
        P += [tuple(a + (b - a) * k / n) for k in range(1, n + 1)]
    runs, cur = [], [P[0]]
    for p in P[1:]:
        if gap and r.random() < gap:
            if len(cur) > 1: runs.append(cur)
            cur = [p]
        else:
            cur.append(p)
    if len(cur) > 1: runs.append(cur)
    return runs


def _wear(m, cell, pts, width, mat, dz, r, gap=.12, tint=None):
    av = _avoid(cell)
    for run in _runs(pts, 1.5, gap, r):
        g = LineString(run).buffer(width / 2, cap_style=2, join_style=2)
        if av is not None: g = g.difference(av)
        g = _clip(cell, g)
        if g is not None: m.drape(mat, g, dz, WEAR_STEP, tint)


def build(cell, m, lod):
    if lod: return                                     # far away: worn earth is not visible
    r = rng(cell, "wear")
    sf = surfaces(cell)
    road = [(-1595.8, -2768.6), (-1581.8, -2766.3), (-1572.6, -2762.8), (-1567.3, -2758.5),
            (-1565.3, -2755.3), (-1564.0, -2753.2), (-1559.6, -2747.5), (-1551.7, -2742.7),
            (-1548.4, -2738.3), (-1547.7, -2734.4), (-1548.8, -2729.5), (-1551.0, -2725.8),
            (-1555.4, -2723.2), (-1560.0, -2721.9), (-1564.4, -2723.2), (-1566.8, -2727.1),
            (-1567.1, -2734.3), (-1566.6, -2742.5), (-1565.3, -2747.7), (-1564.9, -2750.8),
            (-1565.3, -2755.3)]
    # gravel shoulder around the service loop, minus the asphalt itself
    g = LineString(road).buffer(2.9, cap_style=2, join_style=2).difference(sf.get("carriageway", LineString().buffer(0)))
    g = _clip(cell, g)
    if g is not None: m.drape("gravel", g, GRAVEL_DZ, 2.0)
    # worn dirt in front of the shutters (east wall of the garage), between wall and loop
    _wear(m, cell, [(-1569.6, -2737.5), (-1569.0, -2730.0), (-1568.0, -2724.0), (-1565.5, -2720.5)],
          1.6, "soil", SOIL_DZ, r, gap=.05)
    # desire line along the footway that runs between pond and trees
    _wear(m, cell, [(-1504.6, -2620.0), (-1506.0, -2632.0), (-1508.0, -2644.0), (-1510.5, -2656.0),
                    (-1512.5, -2666.0), (-1513.5, -2674.0)], 1.0, "soil", SOIL_DZ, r)
    # and along the unpaved footway bend south-west of the pond
    _wear(m, cell, [(-1504.0, -2680.0), (-1510.0, -2678.6), (-1516.0, -2677.6), (-1520.0, -2677.0)],
          1.2, "soil", SOIL_DZ, r, gap=.18)
    # short cut from the bend to the benches on the pond corner
    _wear(m, cell, [(-1516.0, -2678.0), (-1517.5, -2680.5), (-1516.0, -2684.0)], .8, "soil", SOIL_DZ, r, gap=.2)


def place(cell):
    g = ground
    yield "vehicles/compact", -1563.0, -2733.0, g(-1563.0, -2733.0), 90, 1.0
    yield "vehicles/hatch", -1562.0, -2739.0, g(-1562.0, -2739.0), 90, 1.0
    yield "furniture/bench", -1509.0, -2640.0, g(-1509.0, -2640.0), 0, 1.0
    yield "furniture/bench", -1517.5, -2680.5, g(-1517.5, -2680.5), 45, 1.0
    yield "furniture/bin_steel", -1512.0, -2650.0, g(-1512.0, -2650.0), 0, 1.0
    yield "furniture/info_board", -1501.0, -2680.0, g(-1501.0, -2680.0), 90, 1.0