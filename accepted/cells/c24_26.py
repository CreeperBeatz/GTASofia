"""c24_26 - the paved apron of the freight rail yard.
Grey concrete paving, worn dirt tracks from the service road to the warehouse
doors, oil stains by the halls, bins, a work van or two and a container row."""
import math
import shapely
from shapely import affinity
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng
from ks import roads as RO

CELL = "c24_26"
_C = {}


def _guards(cell):
    if cell not in _C:
        bx = D.cells[cell]["bounds"]; near = sbox(*bx).buffer(30)
        lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 + .3, cap_style=2)
                                  for r in RO.drivable() if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)] or [Point(1e7, 1e7)])
        rails = shapely.union_all([RO.line(r).buffer(3.0) for r in D.roads if "rail" in (r.get("kind") or "") and RO.line(r).intersects(near)] or [Point(1e7, 1e7)])
        hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)] or [Point(1e7, 1e7)])
        try: pav = D.surfaces(cell).get("path_paved")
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
    r = rng("c24_26_cells")
    # worn dirt along the yard, where shunting gear waits and forklifts run
    m.ribbon("soil", [(3188, 3790), (3168, 3778), (3146, 3770), (3120, 3766)], 2.4, lambda xs, ys: ground(xs, ys) + .02)
    m.ribbon("soil", [(3040, 3752), (3056, 3748), (3072, 3752), (3084, 3760)], 2.0, lambda xs, ys: ground(xs, ys) + .02)
    m.ribbon("soil", [(3030, 3640), (3060, 3630), (3095, 3620)], 1.8, lambda xs, ys: ground(xs, ys) + .02)
    # gravel and oil on the apron
    _patch(m, 3046, 3606, 10, 3.5, "gravel", rot=8)
    _patch(m, 3152, 3758, 9, 4, "gravel", rot=-12)
    _patch(m, 3060, 3700, 7, 3.5, "gravel", rot=30)
    for x, y in ((3100, 3764), (3138, 3764), (3078, 3762), (3055, 3612), (3122, 3610)):
        _patch(m, x + r.uniform(-1, 1), y, r.uniform(1.2, 2.6), r.uniform(.8, 1.7), "soil", .03, r.uniform(0, 180))


def place(cell):
    lane, rails, hs, pav = _guards(cell)

    def put(name, x, y, rot=0.0):
        if not _free(x, y, cell): return
        z = ground(x, y) + (.13 if pav is not None and pav.contains(Point(x, y)) else 0)
        yield name, round(x, 1), round(y, 1), round(z, 2), rot, 1.0

    # bins and work gear on the open apron east of the construction site
    for q in [("furniture/bin_steel", 3122, 3766.5, 15), ("furniture/bin_steel", 3086, 3766, 195),
              ("furniture/bin_steel", 3033, 3746, 80), ("furniture/bin_steel", 3140, 3622, 15),
              ("furniture/trashbag", 3123.2, 3765.6, 0), ("furniture/trashbag", 3141.4, 3621.2, 0),
              ("furniture/trashbag", 3034.2, 3745.2, 0)]:
        yield from put(*q)
    # work vans and cars parked clear of the tracks
    for q in [("vehicles/ducato", 3106, 3761, 90), ("vehicles/minivan", 3131, 3760, 92),
              ("vehicles/hatch", 3049, 3755, 65), ("vehicles/ducato", 3152, 3626, 105),
              ("vehicles/minivan", 3163, 3618, 100), ("vehicles/hatch", 3175, 3612, 95),
              ("vehicles/logan", 3028, 3742, 70)]:
        yield from put(*q)
    # container row south of the construction site
    for q in [("furniture/container", 3060, 3636, 4), ("furniture/container_green", 3068, 3634, 2),
              ("furniture/cabinet", 3089, 3762.5, 180), ("furniture/container", 3188, 3632, 96),
              ("furniture/container_green", 3190, 3641, 94)]:
        yield from put(*q)
    # bollard row in front of the long hall
    for x in range(3082, 3168, 9):
        yield from put("furniture/bollard", x, 3765.2, 0)