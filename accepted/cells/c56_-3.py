"""c56_-3: the Datecs / Sofstroi-beton industrial park north of "Amsterdam". Yards get
gravel aprons in front of the warehouses, a paved entrance court at the Datecs block,
containers, bins, cabinets and parked cars between the sheds."""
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
    # ---- Datecs block: paved entrance court along its street side
    b = D.by_id["w468559610"]
    i, L = _street_edge(b)
    p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
    nx, ny = _out_normal(b, i)
    m.drape("paving", _strip((p[0] + nx * 3.5, p[1] + ny * 3.5), (q[0] + nx * 3.5, q[1] + ny * 3.5), 4.0).intersection(base), .12, 3.0)

    # ---- gravel aprons in front of the big warehouses and at the concrete plant
    # (0.08 so the strip stands 2 cm above the yard drape at 0.06)
    for x0, x1, y0, y1 in ((9386, 9462, -2135, -2128), (9366, 9371, -2174, -2123),
                           (9547, 9574, -2102, -2096)):
        m.drape("gravel", Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]).intersection(base), .08, 4.0)

    # ---- worn gravel service strips hugging the long blank warehouse walls
    for bid in ("w167326531", "w167326782", "w167326768"):
        b = D.by_id[bid]
        i, L = _street_edge(b)
        p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        nx, ny = _out_normal(b, i)
        a = (p[0] + nx * 1.5, p[1] + ny * 1.5)
        c = (q[0] + nx * 1.5, q[1] + ny * 1.5)
        m.drape("gravel", _strip(a, c, 6.0).intersection(base), .08, 4.0)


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

    b = D.by_id["w468559610"]
    i, L = _street_edge(b)
    p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
    nx, ny = _out_normal(b, i)
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    for t in (0.2, 0.35, 0.5, 0.65, 0.8):                      # cars nose-in at the court
        a = park(p[0] + (q[0] - p[0]) * t + nx * 7.5, p[1] + (q[1] - p[1]) * t + ny * 7.5, ang)
        if a:
            yield "vehicles/" + r.choice(["saloon", "hatch", "wagon", "tucson", "merc"]), a[0], a[1], a[2], a[3], 1.0
    for t in (0.12, 0.88):                                    # bollards guard the court edge
        x = p[0] + (q[0] - p[0]) * t + nx * 1.6
        y = p[1] + (q[1] - p[1]) * t + ny * 1.6
        if ok(x, y, .3):
            yield "furniture/bollard", x, y, _cls_z(S, x, y), ang, 1.0
    for t in (0.3, 0.7):
        x = p[0] + (q[0] - p[0]) * t + nx * 1.2
        y = p[1] + (q[1] - p[1]) * t + ny * 1.2
        if ok(x, y, .3):
            yield "furniture/bin_steel", x, y, _cls_z(S, x, y), ang, 1.0

    for x, y, nm, rot in ((9407, -2129, "container", 2), (9443, -2125, "container", -6),
                          (9447, -2129, "container_green", 3), (9439, -2053, "container", 0)):
        if ok(x, y, .5):
            yield "furniture/" + nm, x, y, float(ground(x, y)) + .06, rot, 1.0
    for x, y in ((9435, -2141), (9451, -2113), (9475, -2093)):
        if ok(x, y, .3):
            yield "furniture/cabinet", x, y, float(ground(x, y)) + .06, r.uniform(0, 360), 1.0
    for x, y in ((9447, -2045), (9451, -2045), (9560, -2098), (9556, -2070),
                 (9420, -2120), (9460, -2118)):
        a = park(x, y, r.uniform(0, 360))
        if a:
            yield "vehicles/" + r.choice(["hatch", "logan", "minivan", "ducato"]), a[0], a[1], a[2], a[3], 1.0
    for x, y in ((9516, -2062), (9534, -2052), (9508, -2064)):
        if ok(x, y, .3):
            yield "trees/thuja", x, y, float(ground(x, y)) + .06, 0, r.uniform(.9, 1.2)

    # ---- thuja rows screening the blank warehouse walls
    for bid in ("w167326531", "w167326782", "w167326768"):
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

    # ---- young plane / lime trees in the empty south-east yard
    for x, y, nm, sc in ((9556, -2134, "plane", .5), (9532, -2122, "plane", .45),
                         (9520, -2146, "lime", .55), (9508, -2176, "thuja", 1.0),
                         (9424, -2194, "plane", .5), (9430, -2134, "thuja", 1.0)):
        if ok(x, y, .5):
            yield "trees/" + nm, x, y, float(ground(x, y)) + .06, r.uniform(0, 360), sc
    for x, y in ((9424, -2176), (9436, -2160)):                  # cars in the empty south-west yard
        a = park(x, y, r.uniform(0, 360))
        if a:
            yield "vehicles/" + r.choice(["hatch", "logan", "vaz"]), a[0], a[1], a[2], a[3], 1.0

    # ---- stored material at the concrete plant
    for x, y, nm in ((9451, -2131, "block"), (9443, -2131, "trashbag"), (9449, -2127, "block")):
        if ok(x, y, .3):
            yield "furniture/" + nm, x, y, float(ground(x, y)) + .06, r.uniform(0, 360), 1.0