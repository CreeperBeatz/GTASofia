"""c-9_12 (zh-k Ovcha kupel 2 north end: MBAL "Doverie", bl. 44-46, bl. 39B, the cafe kiosk):
the hospital forecourt gets its paved walk, beds and benches; the two dog parks get a
bench and a bin each; the bus stops get their sign poles; the cafe gets a terrace."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "playground": .06, "flowerbed": .06, "parking": 0.0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
FLOWER = ["#b04a3c", "#c8a03c", "#c7c2b4", "#a05a78", "#c0703c"]
LEAF = ["#5a7a4a", "#66855a", "#4f6f45"]


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)

    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    free = U(("yard", "grass", "bare")).difference(U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "parking", "industrial"))).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _path(m, sf, pts, width, mat="paving", lift=.04):
    g = LineString(pts).buffer(width / 2, cap_style=2, join_style=2)
    for k in ("pavement", "path_paved", "playground", "yard", "grass", "bare", "path_unpaved"):
        gg = sf.get(k)
        if gg is None or gg.is_empty: continue
        piece = g.intersection(gg)
        if piece.is_empty or piece.area < 3: continue
        m.drape(mat, piece, _DZ.get(k, 0.0) + lift, 2.0)


def _bed(m, free, x, y, w, h, rot, r):
    """A kerbed flower bed. Skipped when a corner would fall off the free ground
    or into a traffic lane."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    t = .12
    corners = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in
               [(-w / 2 - t, -h / 2 - t), (w / 2 + t, -h / 2 - t), (w / 2 + t, h / 2 + t), (-w / 2 - t, h / 2 + t)]]
    if not all(free.contains(Point(*c)) for c in corners): return False
    if any(R.in_lane(cx, cy, .3) for cx, cy in corners): return False
    z = float(ground(x, y)) + .06
    def P(u, v): return (x + u * ca - v * sa, y + u * sa + v * ca)
    for (u0, v0, u1, v1) in [(-w / 2 - t, -h / 2 - t, w / 2 + t, -h / 2), (-w / 2 - t, h / 2, w / 2 + t, h / 2 + t),
                             (-w / 2 - t, -h / 2, -w / 2, h / 2), (w / 2, -h / 2, w / 2 + t, h / 2)]:
        a, b = P(u0, v0), P(u1, v1)
        m.box("concrete", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + .09), (abs(b[0] - a[0]) + t, abs(b[1] - a[1]) + t, .18), rot=rot, color="#a9a294")
    m.box("soil", (x, y, z + .05), (w, h, .1), rot=rot, color="#6a5340")
    for i in range(int(w * h * 1.4)):
        u, v = r.uniform(-w / 2 + .25, w / 2 - .25), r.uniform(-h / 2 + .25, h / 2 - .25)
        fx, fy = P(u, v)
        hgt = r.uniform(.14, .34)
        m.box("leaf", (fx, fy, z + .1 + hgt / 2), (.3, .3, hgt), rot=r.uniform(0, 90), color=r.choice(LEAF + [r.choice(FLOWER)]))
    return True


def _cafe_table(m, x, y, r, umbrella=True):
    """A round cafe table with a faded parasol."""
    z = float(ground(x, y)) + .06
    m.revolve("metal", [( .28, 0), (.28, .04), (.05, .06), (.05, .72), (.0, .72)], (x, y, z), 10, "#8a8d90")
    m.revolve("tiles", [(0, .72), (.55, .74), (.55, .78), (0, .78)], (x, y, z), 14, "#d8d2c2")
    if umbrella:
        m.tube("metal_dark", [(x, y, z + .7), (x, y, z + 2.3)], .03, 6, "#6e7174")
        m.revolve("fabric", [(0, 2.42), (.30, 2.30), (1.35, 1.98), (1.35, 1.94), (0, 2.36)], (x, y, z), 10,
                  r.choice(["#a8503c", "#b08a3c", "#5f7a8a"]))


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    r = rng(cell, "doverie")

    # ---- hospital forecourt: walk from the main door north to the pavement, then a
    #      branch south-east to the cafe kiosk. (The old frontage strip ran straight
    #      through the north strip of the block and is gone.)
    _path(m, sf, [(-3462.5, 804), (-3461.5, 816), (-3461, 828), (-3460, 842)], 3.0)
    _path(m, sf, [(-3460, 842), (-3450, 836), (-3441, 829), (-3434, 821), (-3432, 816.5)], 1.8, lift=.06)

    # ---- beds in the forecourt, kept by the hospital gardeners
    _bed(m, free, -3469.0, 804.0, 5.0, 1.4, 0, r)
    _bed(m, free, -3468.0, 823.0, 1.4, 5.0, 90, r)
    _bed(m, free, -3457.0, 815.0, 5.0, 1.4, 0, r)

    # ---- bl. 45 door connector from the pavement
    _path(m, sf, [(-3481, 956), (-3482.5, 961), (-3484, 964)], 1.8)

    # ---- the cafe kiosk terrace on its east side
    tx, ty = -3430.0, 812.0
    if free.contains(sbox(tx - 3.2, ty - 2.6, tx + 3.2, ty + 2.6)) or _cls(sf, tx, ty) in ("yard", "pavement", "path_paved"):
        _cafe_table(m, tx - .8, ty - .9, r)
        _cafe_table(m, tx + .9, ty + .8, r, umbrella=False)
        # planter boxes along the terrace edge
        for (px, py) in [(tx - 2.4, ty + 1.8), (tx + 2.4, ty - 1.6)]:
            if _cls(sf, px, py) not in _BLOCK:
                m.box("wood", (px, py, float(ground(px, py)) + .3), (1.2, .5, .6), rot=15, color="#8a6a48")
                m.box("leaf", (px, py, float(ground(px, py)) + .72), (1.0, .4, .35), rot=15, color=r.choice(LEAF))


def place(cell):
    sf, free = _site(cell)

    def ok(x, y, wants=("yard", "grass", "pavement", "path_paved", "path_unpaved", "playground")):
        return _cls(sf, x, y) in wants and not R.in_lane(x, y, .3)

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", .06)

    out = []
    # hospital forecourt: benches turned to the door walk, bins at both ends
    for (bx, by, rot) in [(-3467.5, 820, 0), (-3454.5, 821, 180), (-3462, 836, 0)]:
        if ok(bx, by):
            out.append(("furniture/bench", bx, by, z(bx, by), rot + rng(bx, by, "br").uniform(-6, 6), 1.0))
    for (bx, by) in [(-3457, 830), (-3470, 832), (-3444, 829)]:
        if ok(bx, by):
            out.append(("furniture/bin_steel", bx, by, z(bx, by), rng(bx, by, "bn").uniform(0, 360), 1.0))
    # dog parks: a bench and a bin inside each, by the fence
    for (bx, by, rot) in [(-3545, 868, 90), (-3524, 877, 200)]:
        if ok(bx, by):
            out.append(("furniture/bench", bx, by, z(bx, by), rot, 1.0))
    if ok(-3537, 872):
        out.append(("furniture/bin_steel", -3537, 872, z(-3537, 872), 40, 1.0))
    # the two mapped bus stops: sign pole pushed out of the lane, facing the road
    for p in D.points.get("stop", ()):
        if p.get("cell") != "c-9_12": continue
        x, y = p["x"], p["y"]
        q = R.push_out(x, y, 1.2)
        if q is None: continue
        qx, qy = q
        if R.in_lane(qx, qy, .3): continue
        rot = math.degrees(math.atan2(y - qy, x - qx))
        out.append(("furniture/bus_sign", qx, qy, float(ground(qx, qy)) + _DZ.get(_cls(sf, qx, qy) or "", .06), rot, 1.0))
    return out