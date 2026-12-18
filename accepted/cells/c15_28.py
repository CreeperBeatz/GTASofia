"""c15_28 — the old Krasno Selo village core (NW of the cell) plus the shop frontages of the
two brick blocks. What the shared ground modules do not know about: worn dirt lanes between the
1930s houses, clotheslines and wire garden fences in the yards, a couple of benches by the
playgrounds and bins by the block entrances."""
import math

import shapely
from shapely.geometry import LineString, Point

from ks.data import D, ground, rng, surfaces

PATH_DZ = 0.09          # worn dirt sits above grass (.06) and yard patches (.045...08)
PATH_W = 1.5
LINE_H = 1.9            # clothesline height
FENCE_H = 1.55          # wire garden fence

# ---- the village: worn lanes (hand-placed from the yard plan, all off the roads)
ROUTES = [
    [(1228, 4063.5), (1238, 4063.5), (1248, 4063.0), (1258, 4062.5), (1268, 4062.0), (1276, 4061.0)],  # lane along the 9035 row
    [(1228, 4064.0), (1228.5, 4072.0), (1229.0, 4080.0), (1230.0, 4088.0)],                            # up the west side of 9035
    [(1227, 4088.5), (1238, 4089.0), (1248, 4089.0), (1258, 4088.5)],                                  # strip in front of the chitalishte
    [(1244, 4063.2), (1244, 4066.2)],                                                                  # 9035 door
    [(1252, 4089.0), (1252, 4091.8)],                                                                  # chitalishte door
    [(1230, 4088.0), (1230, 4090.8)],                                                                  # 8864 door
    [(1300, 4071.0), (1308, 4075.5), (1316, 4080.0), (1322, 4083.0)],                                  # blk2 entrance to the service road
]
CLOTHESLINES = [
    ((1240, 4087.2), (1254, 4087.2)),   # front of the chitalishte
    ((1243, 4065.3), (1254, 4065.3)),   # between lane and 9035 wall
    ((1226, 4074.0), (1234, 4074.5)),   # west of 9035, east of the road
    ((1291, 4090.0), (1291, 4100.0)),   # east of 9171
]
FENCES = [
    [(1214.5, 4090.3), (1227.5, 4090.3)],   # south of 8864, gate left open at the door
    [(1266, 4076.8), (1288, 4076.8)],       # south of 9171
]
BENCHES = [                                    # x, y, rot_deg (facing the playground)
    (1352.0, 4036.0, -38.0),                  # west of playground 1
    (1322.0, 4176.5, 30.0),                   # south-west corner of playground 2
]
BINS = [
    (1258.9, 4047.2),   # blk1 staircase entrance
    (1301.7, 4071.7),   # blk2 staircase entrance
]


def _box(cell, inset=0.4):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return shapely.box(x0 + inset, y0 + inset, x1 - inset, y1 - inset)


def _paths(m, cell, routes, w=PATH_W, step=2.0):
    bx = _box(cell)
    for pts in routes:
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1).intersection(bx)
        if not g.is_empty:
            m.drape("soil", g, PATH_DZ, step)


def _post(m, x, y, h, r=0.05):
    z = ground(x, y)
    m.tube("wood", [(x, y, z - 0.05), (x, y, z + h)], r, 5, "#9c8465")


CLOTH = ["#b9c2c9", "#cfc8b8", "#a9b7a4", "#c9b3ab", "#b4bcc4", "#d3cbb6"]


def _wire_pt(a, b, za, zb, h, sag, t):
    """Point at fraction t along the sagging wire a->b (two straight halves through the low mid)."""
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (za + zb) / 2 + h - sag)
    if t < 0.5:
        u = t * 2
        return tuple((1 - u) * s + u * e for s, e in zip((a[0], a[1], za + h), mid))
    u = (t - 0.5) * 2
    return tuple((1 - u) * s + u * e for s, e in zip(mid, (b[0], b[1], zb + h)))


def _clothesline(m, a, b, h=LINE_H, sag=0.15, seed=0):
    _post(m, a[0], a[1], h)
    _post(m, b[0], b[1], h)
    za, zb = ground(*a), ground(*b)
    m.tube("metal_dark", [(a[0], a[1], za + h), _wire_pt(a, b, za, zb, h, sag, 0.5), (b[0], b[1], zb + h)], 0.012, 4, "#4a4d50", caps=False)
    r = rng(seed)
    n = r.randint(2, 4)
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L, dx / L                      # across the line
    for k in range(n):
        t = (k + 0.6 + r.random() * 0.4) / (n + 0.5)
        if t > 0.94:
            continue
        x, y, z = _wire_pt(a, b, za, zb, h, sag, t)
        w = 0.55 + r.random() * 0.35
        drop = 0.6 + r.random() * 0.3
        splay = (r.random() - 0.5) * 0.16
        m.quad("fabric", (x - dx / L * w / 2, y - dy / L * w / 2, z), (x + dx / L * w / 2, y + dy / L * w / 2, z),
               (x + dx / L * w / 2 + px * splay, y + dy / L * w / 2 + py * splay, z - drop),
               (x - dx / L * w / 2 + px * splay, y - dy / L * w / 2 + py * splay, z - drop),
               CLOTH[r.randrange(len(CLOTH))])


def _wire_fence(m, pts, h=FENCE_H, spacing=2.6):
    line = LineString(pts)
    n = max(1, round(line.length / spacing))
    posts = [line.interpolate(i / n, normalized=True) for i in range(n + 1)]
    for p in posts:
        _post(m, p.x, p.y, h, 0.045)
    for wh in (0.55, 1.05, h - 0.1):
        m.tube("metal_dark", [(p.x, p.y, ground(p.x, p.y) + wh) for p in posts], 0.011, 4, "#4a4d50", caps=False)


def build(cell, m, lod):
    if lod > 0:
        return
    _paths(m, cell, ROUTES)
    for a, b in CLOTHESLINES:
        _clothesline(m, a, b, seed=cell + str(a))
    for pts in FENCES:
        _wire_fence(m, pts)


def _z(x, y):
    """Bench sits on whatever is under it: pavement / playground +0.14, else grass +0.07."""
    s = surfaces(_CELL)
    p = Point(x, y)
    for k in ("pavement", "playground", "path_paved"):
        g = s.get(k)
        if g is not None and not g.is_empty and g.contains(p):
            return ground(x, y) + 0.14
    return ground(x, y) + 0.07


_CELL = None


def place(cell):
    global _CELL
    _CELL = cell
    from ks import roads as R
    for x, y, rot in BENCHES:
        yield "furniture/bench", x, y, _z(x, y), rot, 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.08, 0.0, 1.0
    # benches under the trees that line the village lanes
    from ks.data import D as _D
    trees = [p for p in _D.points["tree"] if p.get("cell") == cell]
    routes = [LineString(r) for r in ROUTES[:3]]
    s = surfaces(cell)
    hs = shapely.union_all([shapely.Polygon(b["ring"]) for b in _D.in_cell("buildings", cell)])
    got = 0
    for i, t in enumerate(trees):
        if got >= 3:
            break
        if i % 7:
            continue
        x, y = t["x"], t["y"]
        near = min(routes, key=lambda r: r.distance(Point(x, y)), default=None)
        if near is None or near.distance(Point(x, y)) > 9:
            continue
        if R.in_lane(x, y, 1.0) or hs.contains(Point(x, y)):
            continue
        g = s.get("grass")
        if g is not None and not g.is_empty and not g.contains(Point(x, y)):
            continue
        q = near.interpolate(near.project(Point(x, y)))
        rot = math.degrees(math.atan2(q.y - y, q.x - x))
        bx, by = x + 1.6 * math.cos(math.radians(rot)), y + 1.6 * math.sin(math.radians(rot))
        if R.in_lane(bx, by, 0.6) or hs.contains(Point(bx, by)):
            continue
        yield "furniture/bench", round(bx, 2), round(by, 2), ground(bx, by) + 0.07, round(rot, 1), 1.0
        got += 1