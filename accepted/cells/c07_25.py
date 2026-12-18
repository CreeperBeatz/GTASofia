"""c07_25 - ж.к. Илинден / кв. Гевгелийски: worn paths from the stairwell doors of
bl.136/146 and the tower, benches by the entrance of bl.10, and the small
playground the map names at the north-west corner (swing + slide).
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, cell_box


def _ccw(b):
    R = [tuple(p) for p in b["ring"]]
    a = sum(R[i][0] * R[(i + 1) % len(R)][1] - R[(i + 1) % len(R)][0] * R[i][1] for i in range(len(R)))
    return R, (1.0 if a > 0 else -1.0)


def _wall_pt(b, edge_i, at):
    R, s = _ccw(b)
    p, q = R[edge_i], R[(edge_i + 1) % len(R)]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    return (p[0] + ux * at, p[1] + uy * at), (s * uy, -s * ux)


def _strip(m, cell, p, n, L, w, mat, dz=.10, step=4.0):
    g = LineString([p, (p[0] + n[0] * L, p[1] + n[1] * L)]).buffer(w / 2, cap_style=2)
    g = g.intersection(cell_box(cell))
    if g.is_empty:
        return
    m.drape(mat, g, dz, step)


def _region(cell):
    from ks.data import locate
    reg = locate(cell)[0]
    if reg:
        D.use(reg)


def build(cell, m, lod):
    if lod > 0:
        return
    _region(cell)
    r = rng(cell, "yard")

    # worn gravel from the stairwell doors to the pavement
    for bid in ("w167325317", "w167325293", "w167325150"):
        b = D.by_id.get(bid)
        if not b:
            continue
        eds = {ed["i"]: ed for ed in b["edges"]}
        for e in (b.get("entrances") or []):
            p, n = _wall_pt(b, e["edge"], e["at"])
            rd = (eds.get(e["edge"]) or {}).get("road_dist")
            L = 11.0 if rd is None else max(5.0, min(13.0, rd - 1.0))
            _strip(m, cell, (p[0] + n[0] * .8, p[1] + n[1] * .8), n, L * r.uniform(.85, 1.15), 2.0, "gravel")

    # one longer worn shortcut across the grass between bl.136 and the bus stop
    _strip(m, cell, (-336.0, 3424.0), (0.31, -0.95), 26.0, 1.8, "gravel")
    _strip(m, cell, (-330.0, 3442.0), (-0.55, 0.84), 22.0, 1.8, "gravel")


def place(cell):
    _region(cell)
    from ks import roads as R
    g = lambda x, y: float(ground(x, y)) + .06

    def ok(x, y):
        return not R.in_lane(x, y, .4)

    # benches: one by the tower door, one under the trees on Ivan Gruzhev side of bl.146
    for x, y, rot in ((-390.5, 3419.5, 160), (-244.0, 3547.0, -80), (-231.5, 3551.0, -75)):
        if ok(x, y):
            yield "furniture/bench", x, y, g(x, y), rot, 1.0

    # the mapped playground at the north-west corner: swing + slide
    for name, x, y, rot in (("furniture/swing", -395.0, 3555.0, 30), ("furniture/slide", -391.8, 3558.0, 210)):
        if ok(x, y):
            yield name, x, y, g(x, y), rot, 1.0