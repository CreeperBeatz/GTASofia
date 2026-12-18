"""c57_-3: the workshop sheds behind "Dataks": a paved walk along the Hidroizomat works,
gravel aprons between the small sheds, containers, bins, cabinets and parked cars."""
import math
from shapely.geometry import Polygon, Point
from ks import D, ground, rng, cell_box, surfaces, roads as R


def _base(cell):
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


def _out_normal(b, i):
    r = b["ring"]
    p, q = r[i], r[(i + 1) % len(r)]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    return dy / L, -dx / L


def _street_edge(b):
    es = [e for e in b["edges"] if e["party"] < .5] or b["edges"]
    e = max(es, key=lambda e: e["len"] * (2.0 if e.get("road_dist", 99) < 25 else 1.0))
    return e["i"], e["len"]


def _cls_z(S, x, y):
    for k in ("pavement", "path_paved", "parking"):
        g = S.get(k)
        if g is not None and g.contains(Point(x, y)):
            return float(ground(x, y)) + .13
    return float(ground(x, y)) + .06


def build(cell, m, lod):
    base = _base(cell)
    # ---- Hidroizomat works: paved walk along the Dataks frontage
    b = D.by_id["w167326433"]
    i, L = _street_edge(b)
    p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
    nx, ny = _out_normal(b, i)
    m.drape("paving", _strip((p[0] + nx * 3.0, p[1] + ny * 3.0), (q[0] + nx * 3.0, q[1] + ny * 3.0), 3.0).intersection(base), .12, 3.0)

    # ---- gravel aprons between the small sheds of the east cluster
    # (0.08 so the strip stands 2 cm above the yard drape at 0.06)
    for x0, x1, y0, y1 in ((9764, 9784, -2211, -2206), (9741, 9768, -2205, -2200),
                           (9779, 9800, -2216, -2212), (9728, 9742, -2182, -2178)):
        m.drape("gravel", Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]).intersection(base), .08, 4.0)

    # ---- worn service track beside the sheds
    m.drape("gravel", _strip((9748, -2140), (9766, -2185), 3.0).intersection(base), .08, 3.0)

    # ---- worn gravel aprons hugging the blank hall walls and the shop frontage
    for bid in ("w1420327208", "w167326520"):
        b = D.by_id[bid]
        i, L = _street_edge(b)
        p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        nx, ny = _out_normal(b, i)
        a = (p[0] + nx * 1.5, p[1] + ny * 1.5)
        c = (q[0] + nx * 1.5, q[1] + ny * 1.5)
        m.drape("gravel", _strip(a, c, 6.0).intersection(base), .08, 4.0)
    m.drape("gravel", _strip((9662, -2112), (9700, -2128), 2.5).intersection(base), .08, 3.0)


def place(cell):
    S = surfaces(cell)
    CB = cell_box(cell)
    SB = S.get("building") or Polygon()
    r = rng(cell, "yard")

    def ok(x, y, marg=.4):
        if not CB.contains(Point(x, y)):
            return False
        if SB.contains(Point(x, y)):
            return False
        return not R.in_lane(x, y, marg)

    def park(x, y, ang, marg=.5):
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

    b = D.by_id["w167326433"]
    i, L = _street_edge(b)
    p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
    nx, ny = _out_normal(b, i)
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    for t in (0.15, 0.3, 0.45, 0.6, 0.75, 0.9):                # workers' cars at the walk
        a = park(p[0] + (q[0] - p[0]) * t + nx * 5.5, p[1] + (q[1] - p[1]) * t + ny * 5.5, ang)
        if a:
            yield "vehicles/" + r.choice(["hatch", "logan", "saloon", "punto", "vaz"]), a[0], a[1], a[2], a[3], 1.0
    for x, y in ((9663, -2141), (9643, -2121), (9623, -2157)):
        if ok(x, y, .3):
            yield "furniture/bin_steel", x, y, _cls_z(S, x, y), r.uniform(0, 360), 1.0

    b = D.by_id["w167326529"]
    i, L = _street_edge(b)
    p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
    nx, ny = _out_normal(b, i)
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    for t in (0.25, 0.75):
        x = p[0] + (q[0] - p[0]) * t + nx * 1.8
        y = p[1] + (q[1] - p[1]) * t + ny * 1.8
        if ok(x, y, .3):
            yield "furniture/bollard", x, y, _cls_z(S, x, y), ang, 1.0

    for x, y, nm, rot in ((9743, -2193, "container", 4), (9767, -2181, "container_green", -5),
                          (9731, -2177, "container", 60), (9723, -2173, "container_green", 15)):
        if ok(x, y, .5):
            yield "furniture/" + nm, x, y, float(ground(x, y)) + .06, rot, 1.0
    for x, y in ((9747, -2165), (9715, -2129), (9775, -2173)):
        if ok(x, y, .3):
            yield "furniture/cabinet", x, y, float(ground(x, y)) + .06, r.uniform(0, 360), 1.0
    for x, y in ((9743, -2125), (9763, -2141), (9719, -2141), (9755, -2157)):
        a = park(x, y, r.uniform(0, 360))
        if a:
            yield "vehicles/" + r.choice(["hatch", "logan", "minivan", "wagon"]), a[0], a[1], a[2], a[3], 1.0
    for x, y in ((9686, -2016), (9694, -2016), (9770, -2138)):
        if ok(x, y, .3):
            yield "trees/thuja", x, y, float(ground(x, y)) + .06, 0, r.uniform(.9, 1.2)

    # ---- thuja rows screening the blank hall walls
    for bid in ("w1420327208", "w167326520"):
        b = D.by_id[bid]
        i, L = _street_edge(b)
        p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        nx, ny = _out_normal(b, i)
        n = max(2, int(L // 9))
        for k in range(n + 1):
            t = k / n
            x = p[0] + (q[0] - p[0]) * t + nx * 3.0
            y = p[1] + (q[1] - p[1]) * t + ny * 3.0
            if ok(x, y, .5):
                yield "trees/thuja", x, y, float(ground(x, y)) + .08, r.uniform(0, 360), r.uniform(.8, 1.1)

    # ---- plane / lime trees, benches and cars in the open plaza
    for x, y, nm, sc in ((9738, -2122, "plane", .5), (9750, -2158, "plane", .45),
                         (9714, -2134, "lime", .55), (9672, -2146, "lime", .5),
                         (9708, -2194, "plane", .5), (9732, -2182, "lime", .55)):
        if ok(x, y, .5):
            yield "trees/" + nm, x, y, float(ground(x, y)) + .06, r.uniform(0, 360), sc
    for x, y in ((9716, -2186), (9740, -2176)):                  # cars in the south plaza
        a = park(x, y, r.uniform(0, 360))
        if a:
            yield "vehicles/" + r.choice(["hatch", "logan", "wagon"]), a[0], a[1], a[2], a[3], 1.0
    for x, y in ((9744, -2126), (9720, -2142)):
        if ok(x, y, .3):
            yield "furniture/bench_iron", x, y, _cls_z(S, x, y), math.degrees(math.atan2(-2134 - y, 9722 - x)) - 90, 1.0
    for x, y, nm, rot in ((9756, -2136, "container", 8), (9762, -2129, "trashbag", 0),
                          (9755, -2131, "block", 0), (9760, -2144, "cabinet", 90)):
        if ok(x, y, .4):
            yield "furniture/" + nm, x, y, float(ground(x, y)) + .06, rot, 1.0
    for x, y in ((9748, -2148), (9730, -2140)):
        a = park(x, y, r.uniform(0, 360))
        if a:
            yield "vehicles/" + r.choice(["hatch", "logan", "wagon"]), a[0], a[1], a[2], a[3], 1.0