"""c-10_18 (Овча купел NW2, ул. Суходолска): the small-workshop industrial park.
Concrete aprons and worn tracks between the sheds, a parking court by the shop,
bins and containers where the workshops meet the road. Lod 1: nothing."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

SOIL_TINTS = ("#9b9484", "#948d7e", "#a09888", "#8d8678")
GRAVEL_TINTS = ("#b6b2aa", "#aca8a0", "#beb9b1")
CONC_TINTS = ("#a8a49c", "#9e9a92", "#b0aca4")
MARK = "#c9c6bc"


def _roads2d(cell):
    ls = []
    for r in D.in_cell("roads", cell):
        if r["kind"] == "steps" or r.get("bridge") or r.get("tunnel"): continue
        ls.append(LineString([tuple(p[:2]) for p in r["pts"]]).buffer(float(r.get("width") or 4) / 2 + .35, cap_style=2))
    return unary_union(ls) if ls else None


def _net(cell):
    ls = []
    for r in D.in_cell("roads", cell):
        if r["kind"] == "steps": continue
        pts = [tuple(p[:2]) for p in r["pts"]]
        if len(pts) > 1: ls.append(LineString(pts))
    return unary_union(ls) if ls else None


def _track(m, r, a, b, bx, cut, w=2.6):
    """A worn dirt track: soil with a gravel wheel-rut core, gently crooked.
    Stays inside the cell and off the carriageways."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < 4: return
    t = d / L; n = np.array([-t[1], t[0]])
    k = max(2, int(L / 7))
    pts = [tuple(a)] + [tuple(a + d * i / k + n * r.uniform(-.8, .8)) for i in range(1, k)] + [tuple(b)]
    line = LineString(pts)
    for mat, ww, dz, tints in (("soil", w / 2, .06, SOIL_TINTS), ("gravel", w * .26, .07, GRAVEL_TINTS)):
        g = line.buffer(ww, cap_style=2).intersection(bx).difference(cut)
        if g.is_empty: continue
        parts = [g] if g.geom_type == "Polygon" else list(g.geoms)
        for p in parts:
            if p.geom_type == "Polygon" and p.area >= .5:
                m.drape(mat, p, dz, 3, r.choice(tints))


def _pad(m, r, poly, dz=.10):
    g = poly
    if g.is_empty or g.area < 2: return
    parts = [g] if g.geom_type == "Polygon" else list(g.geoms)
    for p in parts:
        if p.geom_type == "Polygon" and p.area >= 2:
            m.drape("concrete", p, dz, 3, r.choice(CONC_TINTS))


def _bays(m, r, c, ang, n=5, depth=5.0, w=2.6):
    """Faded parking-bay lines on a concrete court; c centre, ang = along the row."""
    t = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
    nn = np.array([-t[1], t[0]])
    c = np.asarray(c, float)
    z = lambda X, Y: ground(X, Y) + .12
    for i in range(n + 1):
        a = c - t * (n * w / 2) + t * (i * w)
        b = a + nn * depth
        m.ribbon("marking", [tuple(a), tuple(b)], .10, z, MARK)


def _frame(ring):
    R_ = np.asarray(ring, float)
    d = np.roll(R_, -1, 0) - R_
    L = np.hypot(d[:, 0], d[:, 1])
    i = int(np.argmax(L))
    return math.degrees(math.atan2(d[i, 1], d[i, 0]))


def build(cell, m, lod):
    if lod: return
    bx = cell_box(cell)
    net = _net(cell)
    cut = _roads2d(cell)
    bs = D.in_cell("buildings", cell)
    polys = {b["id"]: Polygon(b["ring"]) for b in bs if Polygon(b["ring"]).is_valid}
    big = {i: p for i, p in polys.items() if p.area > 100}
    allb = unary_union(list(polys.values()))

    # --- worn tracks: every workshop to the nearest road
    if net is not None:
        for i, p in big.items():
            a, b = nearest_points(p, net)
            _track(m, rng(cell, "track", i), (a.x, a.y), (b.x, b.y), bx, cut)

    # --- tracks along the workshop rows (they face each other across the yards)
    rows = (("w167324443", "w167323420", "w542660318"), ("w542660306", "w542660305", "w542660331"))
    for row in rows:
        for a, b in zip(row, row[1:]):
            if a in polys and b in polys:
                pa, pb = nearest_points(polys[a], polys[b])
                _track(m, rng(cell, "trackrow", a), (pa.x, pa.y), (pb.x, pb.y), bx, cut, 2.4)

    # --- concrete aprons around the workshops, cut back from the lanes
    lanes = cut
    for i, p in big.items():
        apron = p.buffer(2.8).intersection(bx).difference(allb).difference(lanes)
        _pad(m, rng(cell, "apron", i), apron)

    # --- parking court in front of the shop (w167324334) on the Суходолска side
    p = polys.get("w167324334")
    if p is not None:
        ang = _frame(p.exterior.coords)
        t = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
        n = np.array([-t[1], t[0]])
        mid = np.array(p.centroid.coords)[0]
        c = mid - n * 8
        court = Polygon([c - t * 9, c + t * 9, c + t * 9 - n * 6, c - t * 9 - n * 6]).intersection(bx).difference(lanes)
        _pad(m, rng(cell, "court"), court)
        _bays(m, rng(cell, "bays"), c - n * 2.5, ang, n=5, depth=5.0)


def place(cell):
    r = rng(cell, "props")
    bs = {b["id"]: Polygon(b["ring"]) for b in D.in_cell("buildings", cell) if Polygon(b["ring"]).is_valid}

    def spot(bid, dx, dy):
        p = bs.get(bid)
        if p is None: return None
        c = np.array(p.centroid.coords)[0]
        x, y = c[0] + dx, c[1] + dy
        if R.in_lane(x, y, .4):
            q = R.push_out(x, y, .7)
            if q is None: return None
            x, y = q
        if any(q.buffer(.8).contains(Point(x, y)) for q in bs.values()): return None
        return x, y, ground(x, y)

    for bid, dx, dy, rot in (("w167324334", 12, -8, 4), ("w167324443", -16, 8, -6),
                             ("w167323420", 14, -12, 12), ("w542660318", -12, 10, 0),
                             ("w167323928", 12, 10, -8), ("w542660304", 10, -8, 6),
                             ("w167324159", -14, 6, 88)):
        s = spot(bid, dx, dy)
        if s is None: continue
        x, y, z = s
        k = r.random()
        if k < .3: yield "furniture/container", x, y, z, rot + r.uniform(-6, 6), 1.0
        elif k < .55: yield "furniture/container_green", x, y, z, rot + r.uniform(-6, 6), 1.0
        elif k < .85: yield "furniture/bin_steel", x, y, z, rot + r.uniform(-15, 15), 1.0
        else: yield "furniture/bench", x, y, z, rot + r.uniform(-8, 8), 1.0
    for bid, dx, dy in (("w167324334", -10, 6), ("w167323928", -8, -10)):
        s = spot(bid, dx, dy)
        if s: yield "furniture/trashbag", s[0], s[1], s[2], r.uniform(0, 360), 1.0