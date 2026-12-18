"""Cell c00_-9 (Boyana East, x -1800..-1600, y -3400..-3200): the villa mahala between
Севастократор Калоян, 788-ма, Белите брези, Копитото, Поп Евстати Витошки and the
Воденичница foot lane - 1-2 floor lime-wash and ochre houses of the 1920-70s on big
planted plots, a few 4-floor brick and 2000s blocks on Белите брези and Копитото,
the Villa Boyana hotel and the restaurant at пл. Сборище, the neighbourhood park with
a playground on the slope above Поп Евстати Витошки.

What is added here (the shared modules leave these empty):
  - worn dirt paths from every house front door to the nearest pavement
  - gravel aprons in front of the garage / shed doors
  - small fenced kitchen gardens behind ~6 houses: low wooden stake fence, dug soil,
    rows, a clothes line with a couple of cloths
  - desire lines across the park grass, benches and a bin under the trees,
    the playground set on its mapped node, benches at the street corners
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

PATH_W = 1.1           # m, worn path width
DZ_PATH = 0.09         # m: yard/grass sit at 0.06, +3 cm so the path shows
DZ_SOIL = 0.08
SOIL = "#c9beaa"       # light tint: vertex colour can only darken the soil texture
GRAVEL_DZ = 0.10
FENCE_H = 1.15         # m, low wooden stake fence of the gardens
CLOTH = ["#b7bdbf", "#a8b0a0", "#c4b8a8", "#8f9aa5", "#b9a8a0"]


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
    return dict(sf=sf, free=pick(("grass", "yard", "bare")), hs=hs, lane=lane,
                paved=pick(("pavement", "path_paved", "path_unpaved", "parking", "cycleway")),
                cb=sbox(*D.cells[cell]["bounds"]))


def _cls_at(sf, x, y):
    for k in ("pavement", "path_paved", "carriageway", "yard", "grass", "wood"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return k
    return "yard"


def worn(m, ctx, pts, width=PATH_W, dz=DZ_PATH, color=SOIL, lod=0):
    """A worn path: strip along the line, kept only on dirt ground clear of lanes and buildings."""
    ls = LineString(pts).buffer(width / 2, cap_style=1, join_style=2)
    piece = ls.intersection(ctx["free"]).difference(ctx["hs"].buffer(.4)).difference(ctx["lane"]).difference(ctx["paved"])
    if piece.is_empty or piece.area < 2.5:
        return
    m.drape("soil", piece, dz, 2.0 if not lod else 5.0, color)


def pad(m, ctx, x, y, r, mat="gravel", dz=GRAVEL_DZ, color=None):
    piece = Point(x, y).buffer(r, 12).intersection(ctx["free"]).difference(ctx["hs"]).difference(ctx["lane"])
    if piece.is_empty or piece.area < 2:
        return
    m.drape(mat, piece, dz, 2.0, color)


def _house_front(b):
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
        f = _house_front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        start = (mx + nx * 1.0, my + ny * 1.0)
        if ctx["paved"].is_empty:
            continue
        _, q = nearest_points(Point(start), ctx["paved"])
        if math.dist(start, (q.x, q.y)) > 80:
            continue
        worn(m, ctx, [start, (q.x, q.y)], lod=lod)


def _garden_fence(m, ring_pts, r, hs=None):
    """Low wooden stake fence around a rectangle of garden: stakes every ~1.8 m, two rails.
    Stakes that would stand inside a neighbour are skipped (the garden then opens to it)."""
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
            bad = hs is not None and hs.buffer(.3).covers(Point(p[0], p[1]))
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


# ------------------------------------------------------------------ the cell itself
def build(cell, m, lod):
    if lod >= 2:
        return
    ctx = _ctx(cell)
    r = rng(cell, "cell")
    houses, utils = [], []
    for b in D.in_cell("buildings", cell):
        if b["kind"] in ("utility",):
            utils.append(b["id"])
        elif (b["kind"] in ("house", "apartments", "yes")) and (b["levels"] or 1) <= 3:
            houses.append(b["id"])

    # worn dirt paths: every house front, so the yards stay readable
    _doorstep_paths(m, ctx, houses, every=1, lod=lod)

    # gravel aprons in front of the garage / shed doors
    for bid in utils:
        b = D.by_id.get(bid)
        if not b:
            continue
        f = _house_front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        pad(m, ctx, mx + nx * 2.6, my + ny * 2.6, 2.2 + r.random())

    # desire lines across the park grass: two short cuts from the foot lane into the park
    park = None
    for a in D.in_cell("areas", cell):
        if a["kind"] == "leisure=park":
            park = Polygon(a["ring"], a.get("holes") or ())
    if park is not None and lod == 0:
        edge = park.boundary
        for t in (.30, .55, .80):
            p = edge.interpolate(t, normalized=True)
            q = park.centroid
            line = [p, Point(p.x + (q.x - p.x) * .45, p.y + (q.y - p.y) * .45)]
            worn(m, ctx, [(line[0].x, line[0].y), (line[1].x, line[1].y)], width=1.4, lod=0)
        # and a footpath from the playground node to the nearest pavement
        for p in D.points.get("playground", ()):
            if p.get("cell") != cell or ctx["paved"].is_empty:
                continue
            x, y = float(p["x"]), float(p["y"])
            _, q = nearest_points(Point(x, y), ctx["paved"])
            if math.dist((x, y), (q.x, q.y)) < 60:
                worn(m, ctx, [(x, y), (q.x, q.y)], width=1.3, lod=0)

    if lod >= 1:
        return
    # small fenced kitchen gardens beside/behind some houses, with a clothes line
    made = 0
    for bid in houses:
        if made >= 7:
            break
        b = D.by_id.get(bid)
        if not b or (b["levels"] or 1) > 2:
            continue
        if rng(bid, "garden").random() > .5:
            continue
        f = _house_front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f            # outward normal of the street front
        cx, cy = b.poly().centroid.coords[0]
        cx, cy = float(cx), float(cy)
        rr = rng(bid, "garden")
        gw, gd = 4.5 + 1.5 * rr.random(), 5.0 + 2.0 * rr.random()
        # try: behind, then left, then right of the house, each at two distances
        tries = []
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
            tries.append((corners, piece))
            break
        if not tries:
            continue
        corners, piece = tries[0]
        made += 1
        _garden_fence(m, corners, rng(bid, "fence"), ctx["hs"])
        # dug soil inside, a strip of it greener (rows)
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
        # clothes line inside the garden
        if rng(bid, "line").random() < .8:
            a = np.array([gx, gy]) + np.array([ca, sa]) * (gw / 2 - 1.0)
            bb = np.array([gx, gy]) - np.array([ca, sa]) * (gw / 2 - 1.0)
            if not (ctx["hs"].buffer(.4).covers(Point(*a)) or ctx["hs"].buffer(.4).covers(Point(*bb))):
                _clothesline(m, a, bb, rng(bid, "cloth"), 1 + int(rng(bid, "cloth2").random() * 3))


def place(cell):
    """Playground set on its mapped node, benches and a bin in the park and at the corners."""
    r = rng(cell, "props")
    sf = surfaces(cell)
    cb = sbox(*D.cells[cell]["bounds"])
    park = None
    for a in D.in_cell("areas", cell):
        if a["kind"] == "leisure=park":
            park = Polygon(a["ring"], a.get("holes") or ())

    def z_at(x, y):
        k = _cls_at(sf, x, y)
        return float(ground(x, y)) + (0.13 if k in ("pavement", "path_paved") else 0.06)

    def face(x, y, toward):
        return math.degrees(math.atan2(toward[1] - y, toward[0] - x))

    # ---- the playground: the node is mapped, the equipment is not
    for p in D.points.get("playground", ()):
        if p.get("cell") != cell:
            continue
        x, y = float(p["x"]), float(p["y"])
        # the playground sits on a slope: sample the ground under each piece, not at the node
        for name, ox, oy, ang, sc in (("swing", -2.6, -1.2, 20.0, 1.0),
                                      ("slide", 2.8, 0.6, 190.0, 1.0),
                                      ("seesaw", 0.4, -3.0, 95.0, 0.9),
                                      ("bin_steel", -4.5, 3.4, 0.0, 1.0)):
            px, py = x + ox, y + oy
            yield f"furniture/{name}", px, py, float(ground(px, py)) + 0.06, \
                ang + r.uniform(-6, 6), sc

    # ---- benches in the park: under trees, looking at the nearest foot path
    paths = sf.get("path_paved")
    trees = [p for p in D.points.get("tree", ()) if p.get("cell") == cell]
    n = 0
    for p in trees:
        if n >= 5:
            break
        x, y = float(p["x"]), float(p["y"])
        if park is None or not park.contains(Point(x, y)):
            continue
        if R.in_lane(x, y, .5):
            continue
        q = None
        if paths is not None and not paths.is_empty:
            _, q = nearest_points(Point(x, y), paths)
            q = (q.x, q.y)
        if q is None:
            continue
        bx, by = x + (q[0] - x) * .18, y + (q[1] - y) * .18
        if R.in_lane(bx, by, .4):
            continue
        yield "furniture/bench", bx, by, z_at(bx, by), face(bx, by, q), 0.95 + .1 * r.random()
        n += 1
    # one bin where the park meets the foot lane
    if park is not None:
        p = park.boundary.interpolate(.5, normalized=True)
        bx, by = p.x - 1.2, p.y - 1.2
        if not R.in_lane(bx, by, .4):
            yield "furniture/bin_steel", bx, by, z_at(bx, by), 30.0, 1.0

    # ---- picnic tables: one by the playground, two on the park lawn near the foot lane
    def _off_lane(x, y, dist, want=("grass", "yard"), inside=None):
        """First of 8 directions around (x,y) that lands on open ground clear of traffic."""
        for k in range(8):
            a = math.radians(45 * k)
            px, py = x + dist * math.cos(a), y + dist * math.sin(a)
            if _cls_at(sf, px, py) in want and not R.in_lane(px, py, .8) \
               and (inside is None or inside.contains(Point(px, py))):
                return px, py
        return None

    spots = []
    for p in D.points.get("playground", ()):
        if p.get("cell") == cell:
            s = _off_lane(float(p["x"]), float(p["y"]), 5.0)
            if s:
                spots.append(s)
    if park is not None:
        for t in (.28, .58):
            p = park.boundary.interpolate(t, normalized=True)
            s = _off_lane(p.x, p.y, 2.5, inside=park.buffer(-1.0))
            if s:
                spots.append(s)
    for k, (x, y) in enumerate(spots):
        yield "furniture/picnic_table", x, y, z_at(x, y), 20.0 + 70.0 * k + r.uniform(-10, 10), 1.0

    # ---- benches at the two street corners where the streets meet the park lane
    for (x, y, tx, ty) in ((-1683.0, -3352.0, -1684.0, -3360.0), (-1692.0, -3330.0, -1690.0, -3338.0)):
        if R.in_lane(x, y, .4):
            continue
        yield "furniture/bench_iron", x, y, z_at(x, y), face(x, y, (tx, ty)), 1.0