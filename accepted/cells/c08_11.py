"""Lagera West c08_11: courtyards of the бл. 1 / 80А-80Б-80В group, the two school-yard
playgrounds, the neighbourhood pool, the Балкантон works edge and the mural on
Хайдушка поляна 6. Sizes in metres; everything sits on ground(x, y)."""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c08_11"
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


def _path(m, pts, width=1.5, mat="gravel", dz=.03, color=None):
    """A worn footpath: flat strip draped on the terrain, broken at the driveways."""
    for run in _runs(pts):
        m.ribbon(mat, run, width, lambda xs, ys: ground(xs, ys) + dz, color)


def _pad(m, cx, cy, w, h, mat="sand", dz=.05, color=None, rot=0.0):
    a = math.radians(rot)
    ring = [(cx + u * math.cos(a) - v * math.sin(a), cy + u * math.sin(a) + v * math.cos(a))
            for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    m.drape(mat, Polygon(ring), dz, 1.0, color)


def _tube_fence(m, pts, h=1.5, gap=None, mat="metal", color="#6d7377", rails=(.55, 1.05)):
    """Posts + two rails along a polyline; skip the stretch within `gap` (x, y, r) of a point."""
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        if math.dist(p, q) < .05:                    # closing duplicate would make a zero tube
            continue
        if gap:
            gx, gy, gr = gap
            if math.hypot((p[0] + q[0]) / 2 - gx, (p[1] + q[1]) / 2 - gy) < gr:
                continue
        z0 = ground(*p)
        m.tube(mat, [(p[0], p[1], z0), (p[0], p[1], z0 + h)], .035, 5, color)
        for rz in rails:
            m.tube(mat, [(p[0], p[1], z0 + rz), (q[0], q[1], ground(*q) + rz)], .022, 4, color)
    p = pts[-1]
    z0 = ground(*p)
    m.tube(mat, [(p[0], p[1], z0), (p[0], p[1], z0 + h)], .035, 5, color)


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
    r = rng(cell, "c0811")

    # ---- worn paths people actually take: entrances -> benches -> playgrounds -> pool
    _path(m, [(-45, 672), (-60, 672), (-76, 674), (-93, 677), (-104, 671), (-118, 662), (-128, 654)], 1.6)
    _path(m, [(-93, 676), (-97, 664), (-101, 655), (-104, 648)], 1.3)          # spur to the second playground
    _path(m, [(-51, 622), (-49, 632), (-44, 641)], 1.5)                        # бл. 1 entrance -> parking
    _path(m, [(-88, 688), (-86, 698), (-85, 707)], 1.3)                        # courtyard -> pool gate
    _path(m, [(-115, 683), (-111, 676), (-106, 671)], 1.2)                     # works gate -> playground

    # ---- sand under the two playgrounds the data names
    _pad(m, -129, 652, 10, 8, rot=8)
    _pad(m, -105, 669, 12, 9, rot=-6)

    # ---- the pool: low rail fence all round, gate gap on the north where the path arrives
    pool = None
    for a in D.in_cell("areas", cell):
        if a["kind"] == "leisure=swimming_pool":
            pool = Polygon(a["ring"])
    if pool is not None:
        fence = pool.buffer(1.4, join_style=1).exterior
        pts = [tuple(fence.interpolate(t).coords[0]) for t in
               [fence.project(Point(-85, 707)) + i * 2.4 for i in range(int(fence.length / 2.4) + 1)]]
        pts = [p for p in pts if -199 < p[0] < 1 and 601 < p[1] < 799]
        # close the loop: append the first point again
        if pts:
            pts.append(pts[0])
        _tube_fence(m, pts, 1.4, gap=(-85, 736.5, 2.2))

    # ---- the mural the data names on Хайдушка поляна 6 (artwork_type=mural at -111, 694)
    b = D.by_id["w498919856"]
    tgt = Point(-111, 694)
    ring = b.ring
    best, bi = 1e9, 0
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        d = LineString([p, q]).distance(tgt)
        if d < best:
            best, bi = d, i
    p, q = ring[bi], ring[(bi + 1) % len(ring)]
    L = math.dist(p, q)
    u = max(1.5, min(L - 1.5, LineString([p, q]).project(tgt)))
    from ks import Wall
    w = Wall(p, q, b.zg, b.zg + 4.0)
    v0 = 1.15
    W, H = 2.6, 1.7
    m.quad("flat", w.at(u - W / 2, v0, .04), w.at(u + W / 2, v0, .04), w.at(u + W / 2, v0 + H, .04), w.at(u - W / 2, v0 + H, .04), color="#41626e")
    m.quad("flat", w.at(u - W / 2 + .15, v0 + .15, .06), w.at(u - .1, v0 + .15, .06), w.at(u - .1, v0 + H - .2, .06), w.at(u - W / 2 + .15, v0 + H - .2, .06), color="#c99a2e")
    m.quad("flat", w.at(u + .15, v0 + .55, .06), w.at(u + W / 2 - .15, v0 + .55, .06), w.at(u + W / 2 - .15, v0 + H - .15, .06), w.at(u + .15, v0 + H - .15, .06), color="#b0664a")
    m.tri("flat", [w.at(u - W / 2 + .3, v0 + H - .55, .06), w.at(u + .05, v0 + H - .55, .06), w.at(u - .25, v0 + H - .15, .06)], color="#e8e4d8")

    # ---- clothes lines in the strip between the works fence and the small houses
    for x, y, a in ((-172, 746, 0), (-158, 762, 10), (-146, 764, 90)):
        _clothes_line(m, x, y, 6.0, a)

    # ---- a couple of vegetable beds behind the small houses of Baba Iliytza
    for cx, cy, w, h in ((-64, 640, 4, 2.5), (-58, 638, 3, 2.0), (-154, 754, 4, 2.5)):
        _pad(m, cx, cy, w, h, mat="soil", dz=.04)


def place(cell):
    r = rng(cell, "c0811p")

    # ---- playground sets on the two points the data names
    for (px, py), items in (((-129, 652), (("swing", -2.2, -0.5, 15), ("slide", 2.0, 1.0, 190))),
                            ((-105, 669), (("swing", -3.0, 0.5, 350), ("slide", 2.6, -1.2, 160),
                                           ("seesaw", 0.4, 2.6, 80), ("spring_rider", -1.5, -2.8, 20)))):
        for nm, dx, dy, rot in items:
            x, y = px + dx, py + dy
            if R.in_lane(x, y, .6):
                continue
            yield f"furniture/{nm}", x, y, ground(x, y) + .05, rot, 1.0

    # ---- benches along the new paths, one facing the pool
    for x, y, rot in ((-70, 671, 270), (-99, 660, 200), (-84.5, 706, 90)):
        if R.in_lane(x, y, .6):
            continue
        yield "furniture/bench", x, y, _z(x, y), rot + r.uniform(-4, 4), .95 + .1 * r.random()

    # ---- waste containers by the 80А entrance and by the works gate
    for x, y, rot, n in ((-40, 668, 20, 2), (-118, 679, 65, 2)):
        for i in range(n):
            xx, yy = x + 1.5 * i * math.cos(math.radians(rot)), y + 1.5 * i * math.sin(math.radians(rot))
            if R.in_lane(xx, yy, .6):
                continue
            yield "furniture/container", xx, yy, _z(xx, yy), rot + r.uniform(-4, 4), 1.0

    # ---- park lights in the two car parks between the blocks
    for x, y in ((-52, 712), (-40, 705), (-10, 634)):
        if R.in_lane(x, y, .6) or _cls(x, y) == "building":
            continue
        yield "lights/lamp_park", x, y, _z(x, y), 0, 1.0