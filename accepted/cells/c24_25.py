"""c24_25 - the rail freight / customs depot south of Клокотница street.
Worn gravel yards between the depot sheds, oil stains at the workshop doors,
a concrete loading apron in front of the big hall, bins and bollards where the
small shops meet the pavement."""
import math
import shapely
from shapely import affinity
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng
from ks import roads as RO

CELL = "c24_25"
_C = {}


def _guards(cell):
    """(lane, rails, buildings) shapes that props must stay out of, and the pavement."""
    if cell not in _C:
        bx = D.cells[cell]["bounds"]; near = sbox(*bx).buffer(30)
        lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 + .3, cap_style=2)
                                  for r in RO.drivable() if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)] or [Point(1e7, 1e7)])
        rails = shapely.union_all([RO.line(r).buffer(3.0) for r in D.roads if "rail" in (r.get("kind") or "") and RO.line(r).intersects(near)] or [Point(1e7, 1e7)])
        hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)] or [Point(1e7, 1e7)])
        try: pav = D.surfaces(cell).get("pavement")
        except Exception: pav = None
        for g in (lane, rails, hs): shapely.prepare(g)
        _C[cell] = (lane, rails, hs, pav)
    return _C[cell]


def _free(x, y, cell, margin=.8):
    bx = D.cells[cell]["bounds"]
    if not (bx[0] + margin <= x <= bx[2] - margin and bx[1] + margin <= y <= bx[3] - margin): return False
    lane, rails, hs, _ = _guards(cell); p = Point(x, y)
    return not (lane.contains(p) or rails.contains(p) or hs.contains(p))


def _ell(x, y, rx, ry, rot=0):
    e = Point(0, 0).buffer(1, 10)
    return affinity.translate(affinity.rotate(affinity.scale(e, rx, ry, origin=(0, 0)), rot, origin=(0, 0)), x, y)


def _patch(m, x, y, rx, ry, mat, dz=.02, rot=0, color=None):
    m.drape(mat, _ell(x, y, rx, ry, rot), dz, 4.0, color)


def build(cell, m, lod):
    r = rng("c24_25_cells")
    # worn gravel where trucks turn between the depot sheds
    _patch(m, 3062, 3447, 9, 4.5, "gravel", rot=10)
    _patch(m, 3027, 3418, 12, 3.5, "gravel", rot=-4)
    _patch(m, 3140, 3470, 8, 5, "gravel", rot=20)
    # worn dirt path through the shop cluster courtyard
    m.ribbon("soil", [(3088, 3443.5), (3099, 3446), (3110, 3446.5)], 2.2, lambda xs, ys: ground(xs, ys) + .02)
    m.ribbon("soil", [(3104, 3468), (3106, 3462), (3103, 3452)], 1.8, lambda xs, ys: ground(xs, ys) + .02)
    # oil stains at the workshop and garage doors
    for x, y in ((3103, 3485.5), (3131, 3485.2), (3058, 3442), (3029, 3416), (3067, 3444)):
        _patch(m, x + r.uniform(-1, 1), y, r.uniform(1.2, 2.4), r.uniform(.8, 1.6), "soil", .03, r.uniform(0, 180))


def place(cell):
    lane, rails, hs, pav = _guards(cell)

    def put(name, x, y, rot=0.0):
        if not _free(x, y, cell): return
        z = ground(x, y) + (.13 if pav is not None and pav.contains(Point(x, y)) else 0)
        yield name, round(x, 1), round(y, 1), round(z, 2), rot, 1.0

    # bins and a couple of bags where the shop row meets the yard
    for q in [("furniture/bin_steel", 3120.5, 3446.6, 20),
              ("furniture/bin_steel", 3040.5, 3416.5, 90),
              ("furniture/trashbag", 3121.6, 3445.9, 0),
              ("furniture/trashbag", 3122.4, 3445.2, 120), ("furniture/trashbag", 3041.7, 3417.2, 0)]:
        yield from put(*q)
    # bollards guarding the hall forecourt, west of where the service road swings past the wall
    for x in range(3100, 3132, 9):
        yield from put("furniture/bollard", x, 3486.6, 0)
    # bollards between the shops and the through road
    for x, y in ((3099, 3440), (3090, 3466.5), (3094, 3467)):
        yield from put("furniture/bollard", x, y, 0)
    yield from put("furniture/hydrant", 3102.5, 3433.5, 40)
    yield from put("furniture/container_green", 3095, 3406.5, 8)
    yield from put("furniture/cabinet", 3053, 3441.5, 180)