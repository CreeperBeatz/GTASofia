"""Lagera West c08_12: the yard between бл. 42 / 42А and the Хайдушка поляна 2 block,
the small houses at the forest edge with their clothes lines and beds, and the
playground the data names at (-94, 805). Sizes in metres; heights from ground(x, y)."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c08_12"
_SF = None

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}


def _sf():
    global _SF
    if _SF is None:
        _SF = surfaces(CELL)
    return _SF


def _cls(x, y):
    pt = Point(x, y)
    for k, g in _sf().items():
        if g is not None and shapely.covers(g, pt):
            return k
    return None


def _z(x, y):
    return ground(x, y) + _DZ.get(_cls(x, y) or "", 0.0)


def _runs(pts):
    out, run = [], []
    for p in pts:
        if R.in_lane(p[0], p[1], .5):
            if len(run) > 1:
                out.append(run)
            run = []
        else:
            run.append(p)
    if len(run) > 1:
        out.append(run)
    return out


def _path(m, pts, width=1.5, mat="gravel", dz=.03):
    for run in _runs(pts):
        m.ribbon(mat, run, width, lambda xs, ys: ground(xs, ys) + dz)


def _pad(m, cx, cy, w, h, mat="sand", dz=.05, rot=0.0):
    a = math.radians(rot)
    ring = [(cx + u * math.cos(a) - v * math.sin(a), cy + u * math.sin(a) + v * math.cos(a))
            for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    m.drape(mat, Polygon(ring), dz, 1.0)


def _clothes_line(m, x, y, length=6.0, along=0.0):
    a = math.radians(along)
    dx, dy = math.cos(a) * length / 2, math.sin(a) * length / 2
    z0 = ground(x, y)
    for s in (-1, 1):
        px, py = x + dx * s, y + dy * s
        m.tube("metal", [(px, py, ground(px, py)), (px, py, ground(px, py) + 2.1)], .03, 5, "#7b8288")
    m.tube("metal", [(x - dx, y - dy, z0 + 2.05), (x, y, z0 + 1.95), (x + dx, y + dy, z0 + 2.05)], .008, 4, "#3f4448")


def build(cell, m, lod):
    if lod > 0:
        return
    # ---- worn paths: 2Б entrance east to the playground, 42А entrance to its yard
    _path(m, [(-131, 819), (-118, 821), (-106, 817), (-98, 810)], 1.4)
    _path(m, [(-94, 806), (-88, 812), (-80, 816)], 1.2)
    _path(m, [(-72, 822), (-66, 828), (-60, 834)], 1.4)
    _path(m, [(-66, 828), (-58, 826), (-50, 828)], 1.2)

    # ---- sand under the playground the data names
    _pad(m, -94, 805, 9, 7, rot=6)

    # ---- clothes lines and vegetable beds in the yards of the small houses
    #      (the open strips between the service road at x~-27 and the houses at x~-5..0)
    for x, y, a in ((-14, 843, 90), (-20, 890, 0), (-14, 812, 90)):
        _clothes_line(m, x, y, 6.0, a)
    for cx, cy, w, h in ((-20, 830, 3.5, 2.2), (-22, 874, 3, 2.0), (-16, 902, 3.5, 2.2), (-22, 936, 4, 2.5)):
        _pad(m, cx, cy, w, h, mat="soil", dz=.04)

    # ---- a low wire fence with timber posts around one bed, the way people actually do it
    ring = [(-19, 899.5), (-13, 899.5), (-13, 904.5), (-19, 904.5)]
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        n = max(1, int(math.dist(p, q) / 2.0))
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            ax, ay = p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0
            bx, by = p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1
            za, zb = ground(ax, ay), ground(bx, by)
            m.tube("wood", [(ax, ay, za), (ax, ay, za + 1.0)], .045, 5, "#6b4a33")
            for rz in (.45, .9):
                m.tube("metal", [(ax, ay, za + rz), (bx, by, zb + rz)], .006, 4, "#5a5f63")


def place(cell):
    r = rng(cell, "c0812p")

    # ---- playground set on the point the data names
    for nm, dx, dy, rot in (("swing", -2.0, -0.5, 20), ("slide", 2.0, 1.0, 200)):
        x, y = -94 + dx, 805 + dy
        if R.in_lane(x, y, .6):
            continue
        yield f"furniture/{nm}", x, y, ground(x, y) + .05, rot, 1.0

    # ---- benches: one by the 42А entrance, one under the trees by 2Б, one by the path
    for x, y, rot in ((-64, 830, 0), (-56, 826, 270), (-128, 820, 0), (-90, 812, 90)):
        if R.in_lane(x, y, .6) or _cls(x, y) == "building":
            continue
        yield "furniture/bench", x, y, _z(x, y), rot + r.uniform(-5, 5), .95 + .1 * r.random()

    # ---- waste containers: groups by the 42А and бл. 42 entrances
    for x, y, rot, n in ((-60, 822, 90, 2), (-30, 868, 90, 2), (-120, 818, 0, 1)):
        for i in range(n):
            xx, yy = x + 1.5 * i * math.cos(math.radians(rot)), y + 1.5 * i * math.sin(math.radians(rot))
            if R.in_lane(xx, yy, .6) or _cls(xx, yy) == "building":
                continue
            yield "furniture/container", xx, yy, _z(xx, yy), rot + r.uniform(-5, 5), 1.0

    # ---- park lights at the edges of the two car parks
    for x, y in ((-46, 806), (-30, 912), (-70, 900)):
        if R.in_lane(x, y, .6) or _cls(x, y) == "building":
            continue
        yield "lights/lamp_park", x, y, _z(x, y), 0, 1.0