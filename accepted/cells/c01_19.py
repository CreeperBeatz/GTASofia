"""Cell c01_19 (Fakulteta Southeast / Факултета – югоизток, x -1600..-1400, y 2200..2400):
the self-built (samostroid) quarter of small one-storey houses on the numbered lanes
312-та / 312А / 311-та and under Суходолска, with its garages and a warehouse in the
south-west and the big scrub-and-trees wedge (natural=scrub, 18 000 m2) in the north-west.

What is added here (the shared modules leave these empty):
  - worn dirt paths from every house / garage front door to the pavement they use
  - the informal footpath along the tree belt at the south edge of the wedge,
    with two spurs into the grass, where people actually cut across
  - gravel aprons in front of the garage, shed, warehouse and industrial doors
  - small fenced vegetable gardens with a clothes line beside ~9 houses
  - clothes lines strung in the side yards of the houses on the east lane
  - benches, a picnic table and waste bins under the trees of the wedge
Nothing tall goes near a carriageway or into a building footprint."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

PATH_W = 1.25          # m, worn path width
DZ_PATH = 0.09         # m: yard/grass sit at 0.06, +3 cm so the path shows
DZ_SOIL = 0.08
PATHC = "#a89a84"      # worn footpath: vertex colour can only darken the soil texture,
                       # so this tint is what makes the path read against green grass
SOIL = "#7d7060"       # darker, richer soil for the fenced vegetable gardens
GRAVEL_DZ = 0.10
FENCE_H = 1.15         # m, low wooden stake fence of the gardens
CLOTH = ["#b7bdbf", "#a8b0a0", "#c4b8a8", "#8f9aa5", "#b9a8a0"]

# the footpath of the north-west wedge: along the tree belt, plus spurs into the grass
WEDGE = [
    [(-1458, 2288), (-1480, 2284), (-1505, 2281), (-1530, 2279), (-1555, 2282), (-1578, 2278), (-1594, 2274)],
    [(-1537, 2327), (-1540, 2305), (-1538, 2288), (-1530, 2279)],
    [(-1505, 2281), (-1502, 2300), (-1506, 2322), (-1512, 2340)],
]


# ------------------------------------------------------------------ shared helpers
def _ctx(cell):
    sf = surfaces(cell)
    pick = lambda names: unary_union([sf[n] for n in names if n in sf and not sf[n].is_empty]) \
        if any(n in sf and not sf[n].is_empty for n in names) else shapely.GeometryCollection()
    near = sbox(*D.cells[cell]["bounds"]).buffer(30)
    lane = unary_union([R.line(r).buffer(r["width"] / 2 + .25, cap_style=2)
                        for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                        and R.line(r).intersects(near)] or [Point(1e7, 1e7)])
    hs = unary_union([b.poly() for b in D.buildings if b.poly().intersects(near)] or [Point(1e7, 1e7)])
    return dict(sf=sf, free=pick(("grass", "yard", "bare", "wood")), hs=hs, lane=lane,
                paved=pick(("pavement", "path_paved", "path_unpaved", "parking", "cycleway")),
                cb=sbox(*D.cells[cell]["bounds"]))


def worn(m, ctx, pts, width=PATH_W, dz=DZ_PATH, color=PATHC, lod=0):
    """A worn path: strip along the line, kept only on dirt ground clear of lanes and buildings."""
    ls = LineString(pts).buffer(width / 2, cap_style=1, join_style=2).intersection(ctx["cb"])
    piece = ls.intersection(ctx["free"]).difference(ctx["hs"].buffer(.4)).difference(ctx["lane"]).difference(ctx["paved"])
    if piece.is_empty or piece.area < 2.5:
        return
    m.drape("soil", piece, dz, 2.0 if not lod else 5.0, color)


def pad(m, ctx, x, y, r, mat="gravel", dz=GRAVEL_DZ, color=None):
    piece = Point(x, y).buffer(r, 12).intersection(ctx["free"]).difference(ctx["hs"]).difference(ctx["lane"])
    if piece.is_empty or piece.area < 2:
        return
    m.drape(mat, piece, dz, 2.0, color)


def _front(b):
    """(midpoint, outward normal) of the edge that faces the nearest street."""
    Rg = b["ring"]
    best = None
    for e in b.get("edges") or []:
        if not e.get("road"):
            continue
        d = e.get("road_dist", 99)
        if best is None or d < best[0]:
            best = (d, e)
    if best is None:
        return None
    e = best[1]; i = e["i"]
    p = np.asarray(Rg[i], float); q = np.asarray(Rg[(i + 1) % len(Rg)], float)
    mid = (p + q) / 2
    n = np.asarray(e["normal"], float)
    return mid, n


def _doorstep_paths(m, ctx, ids, every=1, lod=0):
    for k, bid in enumerate(ids):
        if k % every:
            continue
        b = D.by_id.get(bid)
        if not b:
            continue
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        start = (mx + nx * 1.0, my + ny * 1.0)
        if ctx["paved"].is_empty:
            continue
        _, q = nearest_points(Point(start), ctx["paved"])
        if math.dist(start, (q.x, q.y)) > 60:
            continue
        worn(m, ctx, [start, (q.x, q.y)], lod=lod)


def _garden_fence(m, ring_pts, r, hs=None):
    """Low wooden stake fence around a rectangle of garden: stakes every ~1.8 m, two rails.
    Stakes that would stand inside a neighbour or in a lane are skipped."""
    P = [np.asarray(p, float) for p in ring_pts]
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        L = float(np.hypot(*(b - a)))
        if L < .5:
            continue
        u = (b - a) / L
        n = int(max(2, round(L / 1.8)))
        ok = []
        for k in range(n + 1):
            p = a + u * (L * k / n)
            bad = (hs is not None and hs.buffer(.3).covers(Point(p[0], p[1]))) or R.in_lane(p[0], p[1], .2)
            ok.append(not bad)
            if bad:
                continue
            zg = float(ground(p[0], p[1]))
            h = FENCE_H - .1 * r.random()
            m.box("wood", (p[0], p[1], zg + h / 2), (.07, .07, h), math.degrees(math.atan2(u[1], u[0])), "#7d6a52")
        for h in (.55, .95):                                          # rails only between two standing stakes
            run = []
            for k in range(n + 1):
                if ok[k]:
                    run.append(a + u * (L * k / n))
                else:
                    if len(run) > 1:
                        m.tube("wood", [[p[0], p[1], float(ground(p[0], p[1])) + h] for p in run], .022, 4, "#8a765c")
                    run = []
            if len(run) > 1:
                m.tube("wood", [[p[0], p[1], float(ground(p[0], p[1])) + h] for p in run], .022, 4, "#8a765c")


def _clothesline(m, a, b, r, n_cloth=2):
    """Two posts and a slightly sagging line between them, a couple of cloths hanging."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    za, zb = float(ground(a[0], a[1])), float(ground(b[0], b[1]))
    for p, z in ((a, za), (b, zb)):
        if R.in_lane(p[0], p[1], .2):
            return
        m.box("wood", (p[0], p[1], z + .95), (.08, .08, 1.9), 0, "#7d6a52")
    mid = (a + b) / 2
    m.tube("rail", [[a[0], a[1], za + 1.82], [mid[0], mid[1], (za + zb) / 2 + 1.72], [b[0], b[1], zb + 1.82]], .012, 4, "#9a9a94")
    for k in range(n_cloth):
        t = .25 + .5 * r.random()
        p = a + (b - a) * t
        z = (za + zb) / 2 + 1.72
        w = .7 + .4 * r.random(); h = .9 + .5 * r.random()
        u = (b - a) / max(1e-6, np.hypot(*(b - a)))
        q0 = p - u * w / 2; q1 = p + u * w / 2
        m.quad("fabric", [q0[0], q0[1], z - .04], [q1[0], q1[1], z - .04], [q1[0], q1[1], z - .04 - h], [q0[0], q0[1], z - .04 - h], r.choice(CLOTH))


def _garden(m, ctx, b, r):
    """A small fenced vegetable garden beside a house; returns its centre or None."""
    f = _front(b)
    if not f:
        return None
    (mx, my), (nx, ny) = f            # outward normal of the street front
    cx, cy = b.poly().centroid.coords[0]
    cx, cy = float(cx), float(cy)
    rr = rng(b.id, "garden")
    gw, gd = 4.5 + 1.5 * rr.random(), 5.0 + 2.0 * rr.random()
    for side, dep in ((0, 5.5 + 2.5 * rr.random()), (1, 3.5 + 2.0 * rr.random()), (-1, 3.5 + 2.0 * rr.random()),
                      (1, 6.0), (-1, 6.0), (0, 8.0)):
        if side == 0:
            gx, gy = cx - nx * dep, cy - ny * dep
            ang = math.atan2(-ny, -nx)
        else:
            gx, gy = cx + ny * side * dep, cy - nx * side * dep
            ang = math.atan2(-ny, -nx) + side * math.pi / 2
        ang += (rr.random() - .5) * .5
        ca, sa = math.cos(ang), math.sin(ang)
        corners = [np.array([gx, gy]) + np.array([ca * u - sa * v, sa * u + ca * v])
                   for u, v in ((-gw / 2, -gd / 2), (gw / 2, -gd / 2), (gw / 2, gd / 2), (-gw / 2, gd / 2))]
        poly = Polygon(corners)
        if not ctx["cb"].buffer(-2.5).covers(poly):
            continue
        if poly.intersection(ctx["hs"].buffer(.6)).area > 5.0:
            continue                                            # the fence would run into a neighbour
        piece = poly.intersection(ctx["free"]).difference(ctx["hs"].buffer(.5)).difference(ctx["lane"])
        if piece.is_empty or piece.area < .5 * poly.area:
            continue
        _garden_fence(m, corners, rng(b.id, "fence"), ctx["hs"])
        soil = piece.buffer(-.25)
        m.drape("soil", soil, DZ_SOIL, 2.0, SOIL)
        if soil.area > 12:
            rows = poly.buffer(-1.2)
            for k in range(3):
                strip = LineString([corners[0] + (corners[1] - corners[0]) * (0.2 + .3 * k),
                                    corners[3] + (corners[2] - corners[3]) * (0.2 + .3 * k)]).buffer(.22)
                st = strip.intersection(rows)
                if not st.is_empty and st.area > 1:
                    m.drape("grass", st, DZ_SOIL + .05, 2.0, "#8fa06a")
        if rng(b.id, "cloth").random() < .8:
            a = np.array([gx, gy]) + np.array([ca, sa]) * (gw / 2 - 1.0)
            bb = np.array([gx, gy]) - np.array([ca, sa]) * (gw / 2 - 1.0)
            if not (ctx["hs"].buffer(.4).covers(Point(*a)) or ctx["hs"].buffer(.4).covers(Point(*bb))):
                _clothesline(m, a, bb, rng(b.id, "cloth2"), 1 + int(rng(b.id, "cloth3").random() * 3))
        return (gx, gy)
    return None


# ------------------------------------------------------------------ the cell itself
def build(cell, m, lod):
    if lod > 1:
        return
    from ks import classify
    ctx = _ctx(cell)
    r = rng(cell, "cell")
    houses, utils = [], []
    for b in D.buildings:
        if b.cell != cell:
            continue
        a = classify.arch(b)
        (utils if a == "utility" else houses).append(b.id)

    # worn dirt paths: house / garage front doors to the pavement they use
    _doorstep_paths(m, ctx, houses, every=1, lod=lod)
    _doorstep_paths(m, ctx, utils, every=2, lod=lod)

    # the wedge footpath along the tree belt and its spurs (jittered so it is not ruler-straight)
    rw = rng(cell, "wedge")
    for pts in WEDGE:
        jp = [(x + (rw.uniform(-1.6, 1.6) if 0 < i < len(pts) - 1 else 0),
               y + (rw.uniform(-1.2, 1.2) if 0 < i < len(pts) - 1 else 0)) for i, (x, y) in enumerate(pts)]
        worn(m, ctx, jp, width=1.4, lod=lod)

    # gravel aprons in front of the garage / shed / warehouse doors
    for bid in utils:
        b = D.by_id.get(bid)
        if not b:
            continue
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        pad(m, ctx, mx + nx * 2.6, my + ny * 2.6, 2.2 + r.random())

    if lod >= 1:
        return

    # small fenced vegetable gardens beside/behind some houses, each with a clothes line
    hset = {b.id: b for b in D.buildings if b.cell == cell}
    made = 0
    for bid in houses:
        if made >= 9:
            break
        b = hset.get(bid)
        if not b or (b["levels"] or 1) > 2:
            continue
        if rng(bid, "gardenpick").random() > .5:
            continue
        if _garden(m, ctx, b, r):
            made += 1

    # clothes lines strung in the back yards of a few houses on the east lane
    for bid in ("w425412629", "w425412610", "w425412599", "w425412676"):
        b = hset.get(bid)
        if not b:
            continue
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        cx, cy = b.poly().centroid.coords[0]
        cx, cy = float(cx), float(cy)
        Rg = [np.asarray(p, float) for p in b["ring"]]
        dmax = max(float((p - np.array([cx, cy])) @ np.array([-nx, -ny])) for p in Rg)
        base = np.array([cx, cy]) - np.array([nx, ny]) * (dmax + 2.6)     # behind the house
        perp = np.array([ny, -nx])
        a, bb = base + perp * 3.0, base - perp * 3.0
        mid = base
        bad = [q for q in (a, mid, bb) if ctx["hs"].buffer(.4).covers(Point(*q)) or ctx["lane"].covers(Point(*q))]
        if bad:
            continue
        _clothesline(m, a, bb, rng(bid, "yardline"), 2)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "props")
    out = [
        ("furniture/bench_iron", -1574.6, 2284.6, 262),     # under the tree belt, by the wedge path
        ("furniture/bench", -1538.6, 2324.8, 150),          # under the north wedge tree
        ("furniture/picnic_table", -1556.0, 2283.0, 20),    # the wedge clearing
        ("furniture/bin_steel", -1546.0, 2280.6, 90),       # middle of the wedge path
        ("furniture/bin_steel", -1443.0, 2358.5, 0),        # east lane, by the houses
        ("furniture/container", -1546.5, 2226.0, 12),       # the walled yard in the south-west
    ]
    for n, x, y, rot in out:
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()
    # a few fruit trees in the side yards of the east-lane houses
    for x, y in ((-1455.5, 2341.0), (-1451.0, 2326.5), (-1440.5, 2318.0), (-1428.0, 2296.5)):
        yield "trees/fruit", x, y, ground(x, y), r.uniform(0, 360), 0.8 + 0.25 * r.random()