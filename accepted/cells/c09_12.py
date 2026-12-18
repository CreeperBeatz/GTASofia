"""Lagera West c09_12: the kindergarten ДГ №142 with its fence, gate and sand yard,
the worn path from the gate to the playground in the east yard, the clothes lines in
the yard between бл. 16 / 18 / 26, and park lights over the car park behind бл. 41А.
Sizes in metres; everything sits on ground(x, y)."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c09_12"
_SF = None

# surface -> height above the terrain (same table the props use)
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
    """Split a polyline where it would cross a traffic lane; keep the free runs."""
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
    """A worn footpath: flat strip draped on the terrain, broken at the driveways."""
    for run in _runs(pts):
        m.ribbon(mat, run, width, lambda xs, ys: ground(xs, ys) + dz)


def _pad(m, cx, cy, w, h, mat="sand", dz=.05, rot=0.0):
    a = math.radians(rot)
    ring = [(cx + u * math.cos(a) - v * math.sin(a), cy + u * math.sin(a) + v * math.cos(a))
            for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    m.drape(mat, Polygon(ring), dz, 1.0)


def _sample(pts, s=2.4):
    """Points every ~s metres along a polyline."""
    out = [tuple(pts[0])]
    for p, q in zip(pts, pts[1:]):
        n = max(1, int(math.dist(p, q) / s))
        for k in range(1, n + 1):
            t = k / n
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def _fence(m, pts, h=1.6, gap=None, color="#6d7377"):
    """Posts + two rails along a sampled polyline; skip stretches over a lane,
    inside a building (бл. 43 touches the yard's west edge) or within `gap`
    (x, y, r) of a point (the gate)."""
    for p, q in zip(pts, pts[1:]):
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        if math.dist(p, q) < .05 or R.in_lane(mx, my, .3):
            continue
        if _cls(mx, my) == "building":
            continue
        if gap and math.hypot(mx - gap[0], my - gap[1]) < gap[2]:
            continue
        z0 = ground(*p)
        m.tube("metal", [(p[0], p[1], z0), (p[0], p[1], z0 + h)], .035, 5, color)
        for rz in (.55, 1.1):
            m.tube("metal", [(p[0], p[1], z0 + rz), (q[0], q[1], ground(*q) + rz)], .022, 4, color)


def _clothes_line(m, x, y, length=6.0, along=0.0):
    """Two steel posts and one sagging line, like every yard between the blocks."""
    a = math.radians(along)
    dx, dy = math.cos(a) * length / 2, math.sin(a) * length / 2
    z0 = ground(x, y)
    for s in (-1, 1):
        px, py = x + dx * s, y + dy * s
        m.tube("metal", [(px, py, ground(px, py)), (px, py, ground(px, py) + 2.1)], .03, 5, "#7b8288")
    m.tube("metal", [(x - dx, y - dy, z0 + 2.05), (x, y, z0 + 1.95), (x + dx, y + dy, z0 + 2.05)], .008, 4, "#3f4448")


def build(cell, m, lod):
    if lod > 0:
        return                                   # ground-level detail only from close in

    # ---- the kindergarten fence: west / north / east sides of the ДГ №142 yard
    #      (the ring is [40, 751, 140, 859]; only the y >= 800 part is in this cell),
    #      gate gap on the north at x ~ 84 where the vertex sits in the data
    ring = None
    for a in D.in_cell("areas", cell):
        if a["kind"] == "amenity=kindergarten":
            ring = a["ring"]
    if ring:
        xs = [p[0] for p in ring]
        ys = [p[1] for p in ring]
        x0, x1, y1 = min(xs), max(xs), max(ys)
        fence = _sample([(x0, 800.2), (x0, y1), (x1, y1), (x1, 800.2)], 2.4)
        # drop posts that бл. 43 or a lane already occupies
        fence = [p for p in fence
                 if _cls(*p) != "building" and not R.in_lane(*p, .3)]
        _fence(m, fence, 1.6, gap=(83.5, y1, 2.6))

    # ---- worn paths people actually take
    _path(m, [(83.5, 858.5), (84, 855), (86, 854)], 1.5)                       # gate -> entrance
    _path(m, [(86, 854.5), (95, 854), (105, 851), (112, 848), (115, 840),
              (116, 830), (117, 820), (117, 813)], 1.3)                        # gate -> east yard
    _path(m, [(166, 858), (152, 856), (145, 853)], 1.4)                        # бл. 16 door -> yard
    _path(m, [(60, 919), (70, 915), (80, 913)], 1.4)                           # car park -> 41А door

    # ---- sand under the kindergarten playground in the east yard
    _pad(m, 118, 808, 8, 6, rot=5)

    # ---- paved apron in front of the kindergarten entrance
    _pad(m, 86, 853.5, 9, 4, mat="paving", dz=.12, rot=-3)

    # ---- clothes lines in the yard between бл. 16 / 18 / 26
    _clothes_line(m, 154, 850, 6.0, 0)
    _clothes_line(m, 148, 858, 5.0, 90)


def place(cell):
    r = rng(cell, "c0912p")

    # ---- playground set on the sand in the kindergarten east yard
    for nm, x, y, rot in (("swing", 116, 807, 20), ("slide", 121, 811, 200),
                          ("seesaw", 114, 812, 80), ("spring_rider", 119.5, 803.5, 350)):
        if R.in_lane(x, y, .6):
            continue
        yield f"furniture/{nm}", x, y, ground(x, y) + .05, rot, 1.0

    # ---- benches: one facing the playground, one by the бл. 16 clothes-line yard
    for x, y, rot in ((112, 818, 90), (146, 854, 270)):
        if R.in_lane(x, y, .6) or _cls(x, y) == "building":
            continue
        yield "furniture/bench", x, y, _z(x, y), rot + r.uniform(-5, 5), .95 + .1 * r.random()

    # ---- shrubs along the inside of the kindergarten west fence
    for x, y in ((48, 852), (45, 855), (50, 848)):
        if R.in_lane(x, y, .6) or _cls(x, y) == "building":
            continue
        yield "trees/shrub", x, y, _z(x, y), r.uniform(0, 360), .8 + .4 * r.random()

    # ---- park lights over the car park behind бл. 41А and by the 16/18 yard
    for x, y in ((52, 899), (146, 881), (146, 901), (159, 861), (72, 914)):
        if R.in_lane(x, y, .6) or _cls(x, y) == "building":
            continue
        yield "lights/lamp_park", x, y, _z(x, y), 0, 1.0