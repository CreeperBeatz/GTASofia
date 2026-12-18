"""Cell c24_06 — Резиденция "Лозенец": the fenced 1930s estate + the mansion.

A 57 000 m² gated estate with 203 trees, a concrete perimeter fence and the
old mansion (public, 2 floors) on its north edge, entrance facing the street.
The estate interior is private and quiet; what this cell adds is the public
face: a paved walk to the mansion door, flowerbeds flanking it, low hedges,
benches on the pavement and stone bollards at the gate.
"""
import math
import shapely
from shapely.geometry import Point, box
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces, cell_box
from ks import roads as R

# the mansion main entrance, computed from the OSM building outline:
# edge 0 (north face) from (3137.8, -208.9) to (3083.8, -212.4), entrance at 27.26 m
_DOOR = (3110.6, -210.7)


def _open(S, x, y, margin=1.2, B=None):
    if R.in_lane(x, y, margin):
        return False
    if B is None:
        bx = cell_box("c24_06").buffer(15)
        B = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(bx)]) or shapely.Point(1e7, 1e7)
    if B.buffer(-.3).contains(Point(x, y)):
        return False
    return True


def _hedge(m, x, y, w, h, rot):
    a = math.radians(rot)
    z0 = ground(x, y)
    for da in (0.0, math.pi / 2):
        dx, dy = math.cos(a + da), math.sin(a + da)
        m.quad("hedge",
               (x - dx * w / 2, y - dy * w / 2, z0),
               (x + dx * w / 2, y + dy * w / 2, z0),
               (x + dx * w / 2, y + dy * w / 2, z0 + h),
               (x - dx * w / 2, y - dy * w / 2, z0 + h),
               uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def build(cell, m, lod):
    if lod > 0:
        return
    S = surfaces(cell)
    bx = cell_box("c24_06").buffer(15)
    B = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(bx)]) or shapely.Point(1e7, 1e7)
    r = rng(cell, "details")

    # ---- the mansion approach: the bare strip north of the estate line belongs to
    # c24_07; here we only dress the estate side — flowerbeds flanking the steps
    for side in (-1, 1):
        fx, fy = _DOOR[0] + side * 8.5, -205.5
        bed = box(fx - 3.0, fy - 1.5, fx + 3.0, fy + 1.5)
        b = S.get("building")
        if b is not None:
            bed = bed.difference(b.buffer(.3))
        m.drape("soil", bed, dz=.10, step=2.0)
        # a row of low clipped hedges behind each bed, and shrub balls in it
        for i in range(4):
            hx = fx - 2.1 + i * 1.4
            _hedge(m, hx, fy + 1.2, 1.2, .7, r.uniform(-5, 5))
        for i in range(3):
            sx = fx - 1.8 + i * 1.8 + r.uniform(-.3, .3)
            sy = fy - .5 + r.uniform(-.5, .5)
            if _open(S, sx, sy, .6, B):
                m.drape("grass", shapely.Point(sx, sy).buffer(r.uniform(.5, .8), resolution=8), dz=.14, step=2.0,
                        color=(.75, .85, .7))

    # ---- worn spot at the gate
    m.drape("soil", shapely.Point(3012.9, -364.5).buffer(1.6, resolution=8).intersection(cell_box("c24_06").buffer(1.5)), dz=.08, step=2.0)


def place(cell):
    """Benches on the pavement by the mansion, bollards at the estate gate."""
    S = surfaces(cell)
    bx = cell_box("c24_06").buffer(15)
    B = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(bx)]) or shapely.Point(1e7, 1e7)
    r = rng(cell, "place")
    out = []

    def ok(x, y, margin=1.0):
        return _open(S, x, y, margin, B)

    # benches: a pair on the paved path in front of the mansion, a few along the fence
    for x, y, rot in [(3100.0, -208.3, 180), (3121.0, -208.0, 170)]:
        if ok(x, y, .8):
            out.append(("furniture/bench_iron", x, y, ground(x, y), rot + r.uniform(-5, 5), 1.0))
    for x, y in [(3060, -214), (3035, -235), (3018, -300), (3016, -340)]:
        if ok(x, y, 1.2):
            out.append(("furniture/bench", x, y, ground(x, y), r.uniform(0, 360), .92 + .16 * r.random()))

    # stone bollards flanking the gate (3012.9, -366.8), pushed off the lane
    for i in range(-2, 3):
        x, y = 3012.9 + i * 2.6, -366.8
        if i == 0:
            continue                                 # the gate opening itself stays clear
        q = R.push_out(x, y, .8) or (x, y)
        if not ok(q[0], q[1], .8):
            continue
        out.append(("furniture/bollard_stone", q[0], q[1], ground(q[0], q[1]), 0.0, 1.0))

    # shrubs in the flowerbeds in front of the mansion (the beds themselves are in build())
    for side in (-1, 1):
        for i in range(5):
            x = _DOOR[0] + side * 8.5 - 2.4 + i * 1.2 + r.uniform(-.2, .2)
            y = -205.6 + r.uniform(-.7, .7)
            if ok(x, y, .6):
                out.append(("trees/shrub", x, y, ground(x, y), r.uniform(0, 360), .55 + .3 * r.random()))

    # a drinking fountain + info board near the mansion entrance (it is public)
    if ok(3116.5, -206.0, 1.0):
        out.append(("furniture/info_board", 3116.5, -206.0, ground(3116.5, -206.0), 200.0, 1.0))
    return out