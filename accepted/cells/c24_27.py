"""c24_27 - the bare yard behind the warehouses and the little football pitch.
Dirt tracks between the halls, worn gravel at the doors, a beaten path to the
pitch gate, benches and a bin beside the pitch, work vans by the big hall."""
import math
import shapely
from shapely import affinity
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng
from ks import roads as RO

CELL = "c24_27"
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
    r = rng("c24_27_cells")
    # dirt tracks between the halls and out to the pitch gate
    m.ribbon("soil", [(3012, 3888), (3024, 3872), (3040, 3858), (3062, 3850), (3088, 3850)], 2.4, lambda xs, ys: ground(xs, ys) + .02)
    m.ribbon("soil", [(3062, 3850), (3080, 3868), (3096, 3884), (3112, 3898)], 1.8, lambda xs, ys: ground(xs, ys) + .02)
    m.ribbon("soil", [(3112, 3898), (3130, 3908), (3148, 3916), (3158, 3922)], 1.6, lambda xs, ys: ground(xs, ys) + .02)
    # worn gravel at the doors of the three halls
    _patch(m, 3022, 3856, 10, 3.5, "gravel", rot=-6)
    _patch(m, 3090, 3850, 12, 4, "gravel", rot=4)
    _patch(m, 3050, 3915, 7, 3.5, "gravel", rot=25)
    # oil and damp stains on the bare yard
    for x, y in ((3057, 3856), (3072, 3848), (3035, 3862), (3005, 3895), (3095, 3878)):
        _patch(m, x + r.uniform(-1, 1), y, r.uniform(1.2, 2.6), r.uniform(.8, 1.7), "soil", .03, r.uniform(0, 180))


def place(cell):
    lane, rails, hs, pav = _guards(cell)

    def put(name, x, y, rot=0.0):
        if not _free(x, y, cell): return
        z = ground(x, y) + (.13 if pav is not None and pav.contains(Point(x, y)) else 0)
        yield name, round(x, 1), round(y, 1), round(z, 2), rot, 1.0

    # benches and a bin at the pitch gate (pitch starts at x 3158)
    for q in [("furniture/bench", 3155.5, 3928, 0), ("furniture/bench", 3155.5, 3934, 0),
              ("furniture/bin_steel", 3155, 3921, 90), ("furniture/bin_steel", 3089, 3851, 15)]:
        yield from put(*q)
    # work vans and a container by the halls
    for q in [("vehicles/ducato", 3079, 3848.5, 88), ("vehicles/minivan", 3052, 3852, 95),
              ("vehicles/hatch", 3030, 3853, 175), ("furniture/container", 3008, 3857, 6),
              ("furniture/container_green", 3016, 3856, 1)]:
        yield from put(*q)
    # bollards closing the yard against the pitch
    for y in range(3904, 3916, 4):
        yield from put("furniture/bollard", 3154.5, y, 0)
    yield from put("furniture/hydrant", 3098, 3852, 30)