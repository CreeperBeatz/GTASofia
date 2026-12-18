"""c15_29 — the tower on its little plaza, the big playground on the Kumаново side and the row of
1930s houses west of it. Cell geometry the ground modules do not know: the worn ring path around
the tower, door paths through the house row, one clothesline and a wire fence in the back yards,
benches along the playground, bins by the two panel entrances."""
import math

import shapely
from shapely.geometry import LineString, Point

from ks.data import D, ground, rng, surfaces

PATH_DZ = 0.09
PATH_W = 1.5
LINE_H = 1.9
FENCE_H = 1.55

ROUTES = [
    [(1326, 4336.5), (1320, 4332.5)],          # tower ring -> north-east pavement
    [(1315, 4340.0), (1313.5, 4337.0)],        # tower ring -> north pavement
    [(1207.5, 4228.5), (1212.0, 4227.0)],      # 9853 door to the west street
    [(1245.5, 4250.5), (1247.0, 4249.0)],      # 99997 door
    [(1232.5, 4231.5), (1235.5, 4233.5)],      # between the two small houses
]
TOWER = (1309.0, 4322.0, 16.0, 19.0)           # cx, cy, inner r, outer r
CLOTHESLINES = [
    ((1230.5, 4291.0), (1230.5, 4297.0)),      # back yard east of 30031
]
FENCES = [
    [(1207.5, 4287.3), (1214.5, 4287.3)],      # south of 30031, gate open in the middle
    [(1218.5, 4287.3), (1227.5, 4287.3)],
]
BENCHES = [                                    # x, y, rot: along the north edge of the playground, facing it
    (1325.0, 4242.0, -90.0),
    (1345.0, 4242.0, -90.0),
    (1365.0, 4242.0, -90.0),
]
BINS = [
    (1280.8, 4237.4),   # panel 166929150 staircase
    (1321.5, 4271.4),   # panel 166929186 staircase
]

_CELL = None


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
    cx, cy, r0, r1 = TOWER
    g = Point(cx, cy).buffer(r1, resolution=14).difference(Point(cx, cy).buffer(r0, resolution=14))
    m.drape("soil", g.intersection(_box(cell)), PATH_DZ, 2.0)
    _paths(m, cell, ROUTES)
    for a, b in CLOTHESLINES:
        _clothesline(m, a, b, seed=cell + str(a))
    for pts in FENCES:
        _wire_fence(m, pts)


def _z(x, y):
    s = surfaces(_CELL)
    p = Point(x, y)
    for k in ("pavement", "playground", "path_paved"):
        g = s.get(k)
        if g is not None and not g.is_empty and g.contains(p):
            return ground(x, y) + 0.14
    return ground(x, y) + 0.07


def place(cell):
    global _CELL
    _CELL = cell
    from ks import roads as R
    for x, y, rot in BENCHES:
        yield "furniture/bench", x, y, _z(x, y), rot, 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.08, 0.0, 1.0
    # a bench in the shade of a tree near the tower ring or the house row
    from ks.data import D as _D
    trees = [p for p in _D.points["tree"] if p.get("cell") == cell]
    lines = [LineString(r) for r in ROUTES]
    lines.append(Point(*TOWER[:2]).buffer(21, resolution=10).exterior)
    s = surfaces(cell)
    hs = shapely.union_all([shapely.Polygon(b["ring"]) for b in _D.in_cell("buildings", cell)])
    got = 0
    for i, t in enumerate(trees):
        if got >= 2:
            break
        if i % 11:
            continue
        x, y = t["x"], t["y"]
        p = Point(x, y)
        near = min(lines, key=lambda r: r.distance(p))
        if near.distance(p) > 8:
            continue
        if R.in_lane(x, y, 1.0) or hs.contains(p):
            continue
        g = s.get("grass")
        if g is not None and not g.is_empty and not g.contains(p):
            continue
        q = near.interpolate(near.project(p))
        rot = math.degrees(math.atan2(q.y - y, q.x - x))
        bx, by = x + 1.6 * math.cos(math.radians(rot)), y + 1.6 * math.sin(math.radians(rot))
        if R.in_lane(bx, by, 0.6) or hs.contains(Point(bx, by)):
            continue
        yield "furniture/bench", round(bx, 2), round(by, 2), ground(bx, by) + 0.07, round(rot, 1), 1.0
        got += 1