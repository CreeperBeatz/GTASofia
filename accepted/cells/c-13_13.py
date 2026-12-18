"""c-13_13 - north-west city edge: a row of garages and workshops on the service road
off bul. Президент Линкълн / ул. Никола Хрелков, two village houses on the south,
a dirt track and a culverted ditch crossing the grass. Details: worn dirt paths from
every door to the road, wire-fenced yard plots with clothes lines, gravel maintenance
strip along the ditch, scattered industrial clutter and parked cars on the shoulder."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

SOIL_DZ = .10          # worn dirt path above terrain (grass/yard sit at .06)
GRAVEL_DZ = .08


def _sf(cell):
    return surfaces(cell)


def _z(cell, x, y):
    """Prop stand height: terrain + the dz of the surface class under the point."""
    z = float(ground(x, y))
    s = _sf(cell)
    for cls, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13),
                    ("path_unpaved", .02), ("carriageway", .0), ("parking", .0),
                    ("tram_bed", .0), ("yard", .06), ("grass", .06), ("wood", .06),
                    ("industrial", .06), ("bare", .02)):
        g = s.get(cls)
        if g is not None and g.contains(Point(x, y)):
            return z + dz
    return z + .06


def _clean(cell, g):
    """Keep a worn path off asphalt, buildings and water. The carriageway buffer is
    .6 so no strip point lands in the traffic lane (lane = carriageway edge + .4)."""
    s = _sf(cell)
    for cls in ("carriageway", "building", "water", "tram_bed"):
        o = s.get(cls)
        if o is not None:
            g = g.difference(o.buffer(.6 if cls == "carriageway" else .25))
    return g


def _worn(m, cell, lines, w=1.2, mat="soil", dz=SOIL_DZ):
    """Worn dirt strips. The drape step is 6 m: on the 2 m grid a narrow diagonal
    strip is cut into slivers and the triangulation leaves zigzag holes in it."""
    cb = cell_box(cell)
    for seg in lines:
        g = _clean(cell, LineString(seg).buffer(w / 2, cap_style=2)).intersection(cb)
        if not g.is_empty and g.area > .4:
            m.drape(mat, g, dz, 6.0)


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _door_path(m, cell, bid, w=1.4):
    """Worn strip along the road-facing wall of a building: where people walk to the door."""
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


def _fence_runs(m, runs, h=1.05, post_step=2.8):
    """Thin metal-post fence with two wires; each run is a list of 2D points."""
    for pts in runs:
        P = [np.array(p, float) for p in pts]
        for a, b in zip(P[:-1], P[1:]):
            L = float(np.hypot(*(b - a)))
            n = max(1, int(round(L / post_step)))
            for k in range(n + 1):
                p = a + (b - a) * (k / n)
                zz = float(ground(p[0], p[1]))
                m.tube("metal_dark", [(p[0], p[1], zz - .1), (p[0], p[1], zz + h)], .035, 4, "#6f6b64")
        for wh in (.45, .88):
            for a, b in zip(P[:-1], P[1:]):
                za, zb = float(ground(a[0], a[1])), float(ground(b[0], b[1]))
                m.tube("metal", [(a[0], a[1], za + wh), (b[0], b[1], zb + wh)], .012, 3, "#8b877e")


def _clothes(m, a, b, r):
    za, zb = float(ground(*a)), float(ground(*b))
    for p, zz in ((a, za), (b, zb)):
        m.tube("metal_dark", [(p[0], p[1], zz - .1), (p[0], p[1], zz + 1.9)], .03, 4, "#77736b")
    m.tube("metal", [(a[0], a[1], za + 1.85), (b[0], b[1], zb + 1.85)], .018, 3, "#a9a49a")
    a3, b3 = np.array(a, float), np.array(b, float)
    for t, wd, col in ((.35, 1.0, "#a8a294"), (.6, .8, "#8f9aa5")):
        p = a3 + (b3 - a3) * t
        zz = float(ground(p[0], p[1])) + 1.8
        d = (b3 - a3) / np.linalg.norm(b3 - a3)
        n = np.array([-d[1], d[0]]) * wd / 2
        m.quad("fabric", (p[0] - n[0], p[1] - n[1], zz), (p[0] + n[0], p[1] + n[1], zz),
               (p[0] + n[0] + d[0] * .12, p[1] + n[1] + d[1] * .12, zz - .8),
               (p[0] - n[0] + d[0] * .12, p[1] - n[1] + d[1] * .12, zz - .8), color=col)


def _crate(m, x, y, rot, r):
    z = float(ground(x, y)) + .06
    h = .55 + r.random() * .35
    m.box("wood", (x, y, z + h / 2), (1.0, .7, h), rot, "#8d7a5c" if r.random() < .5 else "#7c6a4e", bottom=False)


def _barrow(m, x, y, rot):
    z = float(ground(x, y)) + .06
    a = math.radians(rot)
    m.box("metal", (x, y, z + .45), (.9, .55, .3), rot, "#6e7a72", bottom=False)
    for s in (-1, 1):
        m.tube("metal_dark", [(x - math.cos(a) * .5, y - math.sin(a) * .5 * s, z + .45),
                              (x - math.cos(a) * .8, y - math.sin(a) * .8 * s, z + .55)], .02, 4, "#5c5f5e")
    m.tube("rubber", [(x + math.cos(a) * .45, y + math.sin(a) * .45, z + .16),
                      (x + math.cos(a) * .45, y + math.sin(a) * .45, z + .32)], .16, 8, "#26282a")


def _pipe_stack(m, x, y, rot, r):
    z = float(ground(x, y)) + .06
    a = math.radians(rot)
    d = (math.cos(a), math.sin(a))
    for off, n in ((0, 4), (.28, 3)):
        for k in range(n):
            t = (k - (n - 1) / 2) * .3
            cx, cy = x + d[0] * t, y + d[1] * t
            m.tube("concrete", [(cx - d[1] * .5, cy + d[0] * .5, z + .16 + off),
                                (cx + d[1] * .5, cy - d[0] * .5, z + .16 + off)], .15, 8, "#9d9a92")


def build(cell, m, lod):
    r = rng(cell, "detail")
    # ---- worn paths: garage doors to the service road, houses to the track
    for bid in ("w1448361490", "w1448361489", "w239560092", "w242434994", "w167324413"):
        _door_path(m, cell, bid)
    _worn(m, cell, [((-4353, 1015), (-4352, 1049)),      # house 532985158 -> track
                    ((-4386, 1017), (-4360, 1040)),      # small industrial -> track
                    ((-4236, 1012), (-4222, 1032)),      # house 239560095 -> track end
                    ((-4222, 1032), (-4205, 1040)),
                    ((-4203, 1066), (-4228, 1078))],     # shed 1448361495 -> road
                   w=1.3)
    # gravel maintenance strip along the culverted ditch
    ditch = [(-4304, 1046), (-4296, 1048), (-4292, 1070), (-4284, 1084), (-4277, 1096),
             (-4268, 1096), (-4264, 1114), (-4253, 1121)]
    g = _clean(cell, LineString(ditch).buffer(.9, cap_style=2)).intersection(cell_box(cell))
    if not g.is_empty: m.drape("gravel", g, GRAVEL_DZ, 2.0)

    if lod >= 1: return

    # ---- village plot: fenced vegetable garden, clothes lines north of the two houses
    veg = Polygon([(-4368, 1022), (-4352, 1022), (-4352, 1034), (-4368, 1034)])
    gg = _clean(cell, veg)
    if not gg.is_empty: m.drape("soil", gg, .12, 2.0, color="#7b6a52")
    _fence_runs(m, [[(-4368, 1022), (-4352, 1022), (-4352, 1034), (-4368, 1034), (-4368, 1022)]], .85, post_step=2.2)
    for ky in (1024.0, 1027.0, 1030.0, 1033.0):          # rows of vegetables
        m.box("grass", (-4360, ky, float(ground(-4360, ky)) + .22), (14.5, .5, .26), 0,
              "#5d6e46" if int(ky) % 2 else "#66754b")
    _clothes(m, (-4349, 1017), (-4343, 1020), r)
    _clothes(m, (-4218, 1014), (-4212, 1017), r)

    # ---- industrial clutter standing on the ground
    _crate(m, -4218, 1031, 20, r)
    _crate(m, -4217, 1033, 70, r)
    _crate(m, -4242, 1127, 15, r)
    _barrow(m, -4206, 1035, 115)
    _pipe_stack(m, -4244, 1090, 25, r)


def place(cell):
    r = rng(cell, "place")
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p.get("cell") == cell]
    bld = surfaces(cell).get("building")

    def ok(x, y):
        if R.in_lane(x, y, margin=.4): return False
        if bld is not None and bld.contains(Point(x, y)): return False
        return not any((x - tx) ** 2 + (y - ty) ** 2 < 6 for tx, ty in trees)

    cars = [(-4230, 1103, 82), (-4235, 1097, 82), (-4228, 1080, 310), (-4220, 1054, 310),
            (-4214, 1136, 90), (-4207, 1137, 90), (-4224, 1136, 90)]
    names = ["hatch", "logan", "punto", "compact", "saloon", "vaz", "wagon"]
    for (x, y, rot), nm in zip(cars, names):
        x, y = R.push_out(x, y, gap=.8)
        if ok(x, y):
            yield f"vehicles/{nm}", x, y, _z(cell, x, y), rot, 1.0
    for x, y, rot in [(-4247, 1091, 20), (-4229, 1046, 105)]:
        if ok(x, y):
            yield "furniture/container", x, y, _z(cell, x, y), rot, 1.0
    for x, y in [(-4246, 1093), (-4228, 1044), (-4212, 1046)]:
        if ok(x, y):
            yield "furniture/trashbag", x, y, _z(cell, x, y), r.uniform(0, 360), 1.0
    for x, y in [(-4218, 1024), (-4208, 1062)]:
        if ok(x, y):
            yield "furniture/block", x, y, _z(cell, x, y), r.uniform(0, 90), 1.0