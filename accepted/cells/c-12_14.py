"""c-12_14 - the back of the old АПК „Средец": a workshop-and-warehouse cluster on the
end of the dirt service road, and the abandoned greenhouses (оранжерии) now a scrub
field with a long pond along the old irrigation channel. Details: concrete footing
strips and one rusted hoop left of the greenhouses, worn paths from every door,
waste containers and parked cars at the cluster."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

SOIL_DZ = .10

# the irrigation channel / pond axis: from (-4143,1282) to (-4105,1345)
_U = (0.517, 0.856)          # along the channel, north-east
_V = (0.856, -0.517)         # across it, east-south-east
_P0 = (-4124.0, 1313.0)      # pond centre


def _sf(cell):
    return surfaces(cell)


def _z(cell, x, y):
    z = float(ground(x, y))
    s = _sf(cell)
    for cls, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13),
                    ("path_unpaved", .02), ("carriageway", .0), ("parking", .0),
                    ("yard", .06), ("grass", .06), ("wood", .06), ("industrial", .06),
                    ("bare", .02)):
        g = s.get(cls)
        if g is not None and g.contains(Point(x, y)):
            return z + dz
    return z + .06


def _clean(cell, g):
    s = _sf(cell)
    for cls in ("carriageway", "building", "water", "tram_bed"):
        o = s.get(cls)
        if o is not None:
            g = g.difference(o.buffer(.6 if cls == "carriageway" else .25))
    return g


def _worn(m, cell, lines, w=1.2):
    """Worn dirt strips. The drape step is 6 m: on the 2 m grid a narrow diagonal
    strip is cut into slivers and the triangulation leaves zigzag holes in it."""
    cb = cell_box(cell)
    for seg in lines:
        g = _clean(cell, LineString(seg).buffer(w / 2, cap_style=2)).intersection(cb)
        if not g.is_empty and g.area > .4:
            m.drape("soil", g, SOIL_DZ, 6.0)


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _door_path(m, cell, bid, w=1.4):
    b = D.by_id.get(bid)
    if not b: return
    E = [(e["i"], e) for e in b.get("edges") or [] if e.get("party", 0) < .5]
    if not E: return
    i, e = min(E, key=lambda t: t[1].get("road_dist", 99))
    rd = e.get("road_dist", 99)
    if rd < 3.4: return          # wall stands practically on the carriageway: no room for a path
    off = min(1.6, rd - 3.0)
    Rr = _ccw(b.ring)
    p, q = np.array(Rr[i], float), np.array(Rr[(i + 1) % len(Rr)], float)
    n = np.array(e["normal"], float)
    _worn(m, cell, [(tuple(p + n * off), tuple(q + n * off))], w=w)


def _greenhouses(m, cell, r):
    """Footing strips of the old greenhouses: pairs of low concrete walls along the
    channel, most of it gone, a few rusted hoops left standing."""
    box = cell_box(cell).buffer(-3)
    s = _sf(cell)
    avoid = [s.get(c) for c in ("carriageway", "building", "water", "path_paved", "path_unpaved")]
    avoid = [a for a in avoid if a is not None]
    segs = []
    for off in (-22.0, -14.0, 14.0, 22.0):
        for side in (-3.25, 3.25):
            o = off + side
            c = np.array(_P0) + np.array(_V) * o
            t = -20.0
            while t < 20.0:
                L = 6.0
                a = c + np.array(_U) * t
                b = a + np.array(_U) * L
                g = LineString([tuple(a), tuple(b)]).buffer(.16, cap_style=2)
                g = g.intersection(box)
                if g.is_empty: t += L + .5; continue
                bad = any(not g.is_empty and g.intersection(o2).area > .05 for o2 in avoid if not o2.is_empty)
                if not bad:
                    segs.append((a, b))
                t += L + .5
    for a, b in segs:
        za, zb = float(ground(*a)), float(ground(*b))
        zm = (za + zb) / 2
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        m.box("concrete", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, zm + .21),
              (float(np.hypot(b[0] - a[0], b[1] - a[1])), .38, .46), ang,
              "#8a867b" if r.random() < .5 else "#817d73")
    # one rusted hoop, half collapsed, over two tunnels on the east side
    for k, off in enumerate((14.0, 22.0)):
        c = np.array(_P0) + np.array(_V) * off
        t = -2.0 + k * 9.0
        p = c + np.array(_U) * t
        Rr = 3.25
        pts = []
        for i in range(9):
            a = math.pi * i / 8.0
            drop = .0 if i in (0, 8) else (.9 if (k == 1 and i > 5) else 0.0)
            pts.append((p[0] + math.cos(a) * Rr * _V[0], p[1] + math.cos(a) * Rr * _V[1],
                        float(ground(p[0], p[1])) + .3 + math.sin(a) * Rr - drop))
        m.tube("metal", pts, .05, 5, "#7c5a40" if k == 0 else "#6e7a72")
    # brick rubble: two piles where a footing has been dug up
    for vo, tu in ((-14.0 - 3.25, -6.0), (-22.0 + 3.25, 9.0)):
        base = np.array(_P0) + np.array(_V) * vo + np.array(_U) * tu
        for k in range(5):
            p = base + np.array(_V) * r.uniform(-1.2, 1.2) + np.array(_U) * r.uniform(-1.2, 1.2)
            zz = float(ground(p[0], p[1])) + .06
            sz = r.uniform(.2, .5)
            m.box("brick", (p[0], p[1], zz + sz * .3), (sz, sz * .7, sz * .5), r.uniform(0, 180), "#a8604a")


def _crate(m, x, y, rot, r):
    z = float(ground(x, y)) + .06
    h = .55 + r.random() * .35
    m.box("wood", (x, y, z + h / 2), (1.0, .7, h), rot, "#8d7a5c" if r.random() < .5 else "#7c6a4e", bottom=False)


def build(cell, m, lod):
    r = rng(cell, "detail")
    _door_path(m, cell, "w243156409")
    _door_path(m, cell, "w243156413")
    _door_path(m, cell, "w243156417")
    # worn path from the turning loop into the greenhouse field
    _worn(m, cell, [((-4137, 1260), (-4121, 1276), (-4107, 1291))], w=1.2)
    if lod >= 1: return
    _greenhouses(m, cell, r)
    _crate(m, -4143, 1243, 150, r)
    _crate(m, -4116, 1261, 60, r)


def place(cell):
    r = rng(cell, "place")
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == cell]
    bld = surfaces(cell).get("building")

    def ok(x, y):
        if R.in_lane(x, y, margin=.4): return False
        if bld is not None and bld.contains(Point(x, y)): return False
        return not any((x - tx) ** 2 + (y - ty) ** 2 < 6 for tx, ty in trees)

    cars = [(-4062, 1218, 154), (-4086, 1228, 154), (-4106, 1230, 154),
            (-4142, 1262, 90), (-4147, 1256, 90)]
    names = ["hatch", "punto", "logan", "saloon", "compact"]
    for (x, y, rot), nm in zip(cars, names):
        x, y = R.push_out(x, y, gap=.8)
        if ok(x, y):
            yield f"vehicles/{nm}", x, y, _z(cell, x, y), rot, 1.0
    if ok(-4046, 1212):
        yield "vehicles/ducato", -4046, 1212, _z(cell, -4046, 1212), 154, 1.0
    for x, y, rot in [(-4139, 1240, 150), (-4170, 1300, 60)]:
        if ok(x, y):
            yield "furniture/container", x, y, _z(cell, x, y), rot, 1.0
    for x, y in [(-4127, 1240), (-4121, 1257), (-4168, 1298)]:
        if ok(x, y):
            yield "furniture/trashbag", x, y, _z(cell, x, y), r.uniform(0, 360), 1.0
    for x, y in [(-4131, 1240), (-4166, 1302), (-4088, 1231)]:
        if ok(x, y):
            yield "furniture/block", x, y, _z(cell, x, y), r.uniform(0, 90), 1.0