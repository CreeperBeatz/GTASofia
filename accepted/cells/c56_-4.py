"""c56_-4: south-west end of zh.k. Druzha-1 (bl.165-169 panel slabs) + the low retail /
industrial row along "Amsterdam". Courtyards between the slabs get paved stair walks,
grass courts and benches; the shop row gets forecourts, bollards, bins and parked cars."""
import math
from shapely.geometry import Polygon, Point
from ks import D, ground, rng, cell_box, surfaces, roads as R

SLABS = ("w167327051", "w167327052", "w167327053", "w167327054", "w167327055")
COURTS = (("w167327053", "w167327054", 8.5), ("w167327054", "w167327055", 8.5),
          ("w167327051", "w167327052", 7.5), ("w167327052", "w167327055", 6.5))
SHOPS = ("w468559608", "w468559611", "w468559617", "w468559619", "w1458015619",
         "w167326480", "w1056990587", "w468559599", "w468559621")


def _base(cell):
    """Ground where paving/grass can be draped: cell minus buildings, roads, pavement, paths, parking."""
    S = surfaces(cell)
    g = cell_box(cell)
    for k in ("building", "cut", "carriageway", "tram_bed", "water", "pavement", "path_paved", "cycleway", "parking"):
        g = g.difference(S.get(k) or Polygon())
    return g


def _strip(p, q, w):
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * w / 2, dx / L * w / 2
    return Polygon([(p[0] + px, p[1] + py), (q[0] + px, q[1] + py), (q[0] - px, q[1] - py), (p[0] - px, p[1] - py)])


def _ring_pt(b, i, at):
    r = b["ring"]
    p, q = r[i], r[(i + 1) % len(r)]
    L = math.dist(p, q)
    t = min(max(at, 0.0), L) / L
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


def _out_normal(b, i):
    r = b["ring"]
    p, q = r[i], r[(i + 1) % len(r)]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    return dy / L, -dx / L          # CCW ring: (dy, -dx) points outwards


def _shop_edge(b):
    """Longest free edge that faces a street: the shopfront."""
    es = [e for e in b["edges"] if e["party"] < .5] or b["edges"]
    e = max(es, key=lambda e: e["len"] * (2.0 if e.get("road_dist", 99) < 25 else 1.0))
    return e["i"], e["len"]


def build(cell, m, lod):
    base = _base(cell)

    # ---- stair walks between the entrances of every slab, + a branch out into the court
    for sid in SLABS:
        b = D.by_id[sid]
        pts = []
        for e in b.get("entrances") or []:
            p = _ring_pt(b, e["edge"], e.get("at", 0.0))
            nx, ny = _out_normal(b, e["edge"])
            pts.append(p)
            m.drape("paving", _strip(p, (p[0] + nx * 4.5, p[1] + ny * 4.5), 2.0).intersection(base), .12, 3.0)
        for a, c in zip(pts, pts[1:]):
            m.drape("paving", _strip(a, c, 1.8).intersection(base), .12, 3.0)

    # ---- grass courts between paired slabs
    for a, c, rad in COURTS:
        ba, bc = D.by_id[a], D.by_id[c]
        mx = (ba["centre"][0] + bc["centre"][0]) / 2
        my = (ba["centre"][1] + bc["centre"][1]) / 2
        g = Point(mx, my).buffer(rad, 12).intersection(base)
        if not g.is_empty:
            m.drape("grass", g, .09, 4.0)

    # ---- shop forecourts: paved band in front of every street-facing wall
    for sid in SHOPS:
        b = D.by_id[sid]
        i, L = _shop_edge(b)
        p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        nx, ny = _out_normal(b, i)
        m.drape("paving", _strip((p[0] + nx * 3.2, p[1] + ny * 3.2), (q[0] + nx * 3.2, q[1] + ny * 3.2), 3.0).intersection(base), .12, 3.0)

    # ---- worn dirt patches in the industrial strip south of the shops
    # (0.08 so the strip stands 2 cm above the yard drape at 0.06)
    for x0, x1, y0, y1 in ((9446, 9490, -2240, -2234), (9519, 9558, -2268, -2262), (9402, 9440, -2210, -2204)):
        m.drape("gravel", Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]).intersection(base), .08, 4.0)

    # ---- worn service tracks through the industrial strip
    for p, q in (((9470, -2246), (9470, -2292)), ((9520, -2234), (9520, -2288)),
                 ((9440, -2228), (9440, -2272)), ((9560, -2226), (9560, -2280))):
        m.drape("gravel", _strip(p, q, 2.5).intersection(base), .08, 3.0)

    # ---- weedy grass lots in the open plaza west of the shop row
    for x0, x1, y0, y1 in ((9402, 9468, -2262, -2216), (9474, 9514, -2270, -2240)):
        m.drape("grass", Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]).intersection(base), .09, 4.0)


def _cls_z(S, x, y):
    for k in ("pavement", "path_paved", "parking"):
        g = S.get(k)
        if g is not None and g.contains(Point(x, y)):
            return float(ground(x, y)) + .13
    return float(ground(x, y)) + .06


def place(cell):
    S = surfaces(cell)
    CB = cell_box(cell)
    SB = S.get("building") or Polygon()
    r = rng(cell, "place")

    def ok(x, y, marg=.4):
        if not CB.contains(Point(x, y)):
            return False
        if SB.contains(Point(x, y)):
            return False
        return not R.in_lane(x, y, marg)

    def park(x, y, ang, marg=.5):
        """A car: pushed out of the driving lane if the spot is too close to it."""
        if not CB.contains(Point(x, y)):
            return None
        if SB.contains(Point(x, y)):
            return None
        if R.in_lane(x, y, marg):
            q = R.push_out(x, y, .8)
            if q is None:
                return None
            x, y = q
        return x, y, float(ground(x, y)) + .06, ang + r.uniform(-4, 4)

    # ---- benches and bins on the grass courts
    for a, c, rad in COURTS:
        ba, bc = D.by_id[a], D.by_id[c]
        mx = (ba["centre"][0] + bc["centre"][0]) / 2
        my = (ba["centre"][1] + bc["centre"][1]) / 2
        for k in range(2):
            ang = r.uniform(0, 2 * math.pi)
            x, y = mx + math.cos(ang) * (rad - 2.0), my + math.sin(ang) * (rad - 2.0)
            if not ok(x, y):
                continue
            yield "furniture/bench_iron", x, y, _cls_z(S, x, y), math.degrees(math.atan2(my - y, mx - x)) - 90, .95 + .1 * r.random()
        x, y = mx + r.uniform(-3, 3), my + r.uniform(-3, 3)
        if ok(x, y):
            yield "furniture/bin_steel", x, y, _cls_z(S, x, y), r.uniform(0, 360), 1.0

    # ---- a small playground on the green side of the court between bl.167 and bl.168
    for name, x, y in (("swing", 9435, -2353), ("slide", 9439, -2341), ("climbing_frame", 9443, -2329)):
        if ok(x, y):
            yield "furniture/" + name, x, y, _cls_z(S, x, y), r.uniform(0, 360), 1.0

    # ---- bollards and bins along the shop forecourts, parked cars in front
    for sid in SHOPS:
        b = D.by_id[sid]
        i, L = _shop_edge(b)
        p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        nx, ny = _out_normal(b, i)
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        for t in (0.18, 0.5, 0.82):
            x = p[0] + (q[0] - p[0]) * t + nx * 2.2
            y = p[1] + (q[1] - p[1]) * t + ny * 2.2
            if ok(x, y, .3):
                yield "furniture/bollard", x, y, _cls_z(S, x, y), ang, 1.0
        x = p[0] + (q[0] - p[0]) * .3 + nx * 1.2
        y = p[1] + (q[1] - p[1]) * .3 + ny * 1.2
        if ok(x, y, .3):
            yield "furniture/bin_steel", x, y, _cls_z(S, x, y), ang, 1.0
        for t in (0.25, 0.45, 0.68):                       # cars nose-in at the kerb
            x = p[0] + (q[0] - p[0]) * t + nx * 5.0
            y = p[1] + (q[1] - p[1]) * t + ny * 5.0
            if not ok(x, y, .5):
                continue
            yield "vehicles/" + r.choice(["hatch", "saloon", "wagon", "tucson", "punto"]), x, y, _cls_z(S, x, y), ang + r.uniform(-3, 3), 1.0

    # ---- industrial strip: containers, cabinets, a few cars and shrubs
    for x, y, nm, rot in ((9448, -2232, "container", 15), (9463, -2234, "container_green", -8),
                          (9426, -2243, "container", 80), (9540, -2270, "container_green", 12)):
        if ok(x, y, .5):
            yield "furniture/" + nm, x, y, float(ground(x, y)) + .06, rot, 1.0
    for x, y in ((9421, -2262), (9408, -2256), (9560, -2290)):
        if ok(x, y, .3):
            yield "furniture/cabinet", x, y, float(ground(x, y)) + .06, r.uniform(0, 360), 1.0
    for x, y in ((9443, -2208), (9452, -2206), (9516, -2250)):
        if ok(x, y, .5):
            yield "vehicles/" + r.choice(["hatch", "logan", "minivan"]), x, y, float(ground(x, y)) + .06, r.uniform(0, 360), 1.0
    for x, y in ((9436, -2216), (9470, -2244), (9552, -2216)):
        if ok(x, y, .3):
            yield "trees/thuja", x, y, float(ground(x, y)) + .06, 0, r.uniform(.9, 1.2)

    # ---- young trees and stored material in the empty industrial strip
    for x, y, nm, sc in ((9490, -2244, "thuja", 1.0), (9466, -2256, "thuja", 1.1),
                         (9526, -2232, "plane", .45), (9442, -2226, "plane", .5),
                         (9556, -2244, "lime", .5), (9410, -2240, "plane", .5),
                         (9420, -2262, "lime", .5), (9452, -2250, "thuja", 1.0)):
        if ok(x, y, .5):
            yield "trees/" + nm, x, y, float(ground(x, y)) + .06, r.uniform(0, 360), sc
    for x, y, nm in ((9452, -2230, "block"), (9428, -2241, "trashbag"), (9542, -2266, "block")):
        if ok(x, y, .3):
            yield "furniture/" + nm, x, y, float(ground(x, y)) + .06, r.uniform(0, 360), 1.0
    for x, y in ((9478, -2262), (9544, -2260), (9418, -2266)):
        a = park(x, y, r.uniform(0, 360))
        if a:
            yield "vehicles/" + r.choice(["hatch", "logan", "minivan", "ducato"]), a[0], a[1], a[2], a[3], 1.0