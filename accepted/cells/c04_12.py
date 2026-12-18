"""c04_12: DG 145 "Balgarka" kindergarten and its fenced yard, the long shop row
(LAVA / cafes) on the service street, garage sheds, and the park to the south-east.

The yard gets what every Sofia kindergarten has: playground sets on a sand bed,
shade sails, a sandbox, benches for the parents. The shop row gets a couple of
cafe tables; the park gets benches under the trees.
"""
import math
from shapely.geometry import Point, box, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

B = box(-1000, 800, -800, 1000)
KDG = Polygon([(-990.9, 908.6), (-1036.6, 867.4), (-1009.8, 849.4), (-962.0, 827.0), (-950.1, 841.6), (-939.4, 852.2)]) & B
KDG_BLD = D.by_id["w167324182"].poly().buffer(.6) if "w167324182" in D.by_id else None


def _ctx(cell):
    return surfaces(cell), [b for b in D.in_cell("buildings", cell)]


def _ok(x, y, S, bs, lane=.35):
    p = Point(x, y)
    if not B.contains(p): return False
    if R.in_lane(x, y, lane): return False
    if KDG_BLD is not None and KDG_BLD.contains(p): return False
    for b in bs:
        if b.poly().buffer(-.25).contains(p): return False
    return True


def _z(x, y, S):
    p = Point(x, y)
    for k, dz in (("pavement", .13), ("path_paved", .13), ("yard", .06), ("grass", .06), ("playground", .06), ("parking", 0.0)):
        g = S.get(k)
        if g is not None and g.covers(p): return ground(x, y) + dz
    return ground(x, y)


def _sail(m, x, y, z, pts, col, r):
    """shade sail: three steel poles + a sagging fabric triangle (two tris per side pair)"""
    H = 3.4 + r.uniform(-.2, .3)
    tops = []
    for (px, py) in pts:
        m.tube("metal", [(px, py, z), (px, py, z + H)], .05, 6, "#7d8286")
        tops.append((px, py, z + H - .12))
    cx = sum(p[0] for p in tops) / 3; cy = sum(p[1] for p in tops) / 3; cz = sum(p[2] for p in tops) / 3 - .5
    for i in range(3):
        m.tri("fabric", [tops[i], tops[(i + 1) % 3], (cx, cy, cz)], color=col)


def build(cell, m, lod):
    if lod >= 1: return
    S, bs = _ctx(cell); r = rng(cell, "c04_12")
    # ---- sandbox: timber frame, sand inside, in the middle of the yard
    sx, sy = -986.0, 883.0
    if KDG.covers(Point(sx, sy)) and _ok(sx, sy, S, bs, .2):
        z = _z(sx, sy, S); a = math.radians(38)
        m.box("wood", (sx, sy, z + .13), (2.6, 2.6, .26), 38, color="#9a7b52")
        m.box("sand", (sx, sy, z + .27), (2.3, 2.3, .03), 38)
    # ---- two shade sails over the playground
    for pts, col in (
        (((-992.0, 888.0), (-984.0, 892.0), (-988.5, 897.0)), "#c8503c"),
        (((-980.0, 876.0), (-973.0, 881.5), (-979.5, 884.5)), "#3f7d8a"),
    ):
        if all(KDG.covers(Point(*p)) and not R.in_lane(*p, .2) for p in pts):
            _sail(m, 0, 0, _z(pts[0][0], pts[0][1], S), pts, col, r)


def place(cell):
    S, bs = _ctx(cell); r = rng(cell, "c04_12")
    # ---- kindergarten yard: playground sets, bell by the gate, benches for the parents
    yard = (("slide", -989.5, 890.5, 200), ("swing", -983.0, 893.0, 30), ("climbing_frame", -992.5, 894.5, 90),
            ("spring_rider", -985.5, 879.0, 140), ("seesaw", -979.5, 886.5, 60))
    for name, x, y, rot in yard:
        if KDG.covers(Point(x, y)) and _ok(x, y, S, bs, .25):
            yield "furniture/" + name, x, y, _z(x, y, S), rot, 1.0
    for name, x, y in (("bell_blue", -968.0, 846.0), ("bell_green", -972.0, 850.5)):
        if _ok(x, y, S, bs, .25): yield "furniture/" + name, x, y, _z(x, y, S), r.uniform(0, 360), 1.0
    for x, y, rot in ((-975.0, 866.0, 115), (-979.0, 862.0, 115), (-970.5, 858.5, -65)):
        if _ok(x, y, S, bs, .25): yield "furniture/bench", x, y, _z(x, y, S), rot, 1.0
    for x, y in ((-966.0, 852.0), (-973.5, 856.0)):
        if _ok(x, y, S, bs, .25): yield "furniture/bin_steel", x, y, _z(x, y, S), r.uniform(0, 360), 1.0
    # ---- the shop row (LAVA Bulgaria / cafes): a few tables out on the pavement
    for x, y in ((-954.9, 900.8), (-957.3, 898.6), (-952.4, 902.9)):
        if _ok(x, y, S, bs, .25): yield "furniture/picnic_table", x, y, _z(x, y, S), r.uniform(0, 180), 1.0
    x, y = -951.0, 904.5
    if _ok(x, y, S, bs, .25): yield "furniture/bin_steel", x, y, _z(x, y, S), 0, 1.0
    # ---- the park: benches under every third tree, bins where paths cross
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell and B.contains(Point(p["x"], p["y"]))]
    for i, p in enumerate(trees):
        if i % 9: continue
        x, y = p["x"] + 2.6, p["y"] - 1.2
        if _ok(x, y, S, bs, .3):
            yield "furniture/bench", x, y, _z(x, y, S), math.degrees(math.atan2(p["y"] - y, x - p["x"])) + 180, 1.0