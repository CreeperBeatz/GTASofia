"""Cell c-19_17 (Suhodol centre, x -5600..-5400, y 1800..2000): the old village core
along Bul. "Beli brod" and the short link from Kiril Hristov: 1940-1990 single and
two-storey houses with yards, a colony of barns and sheds on the service lane in the
west, the 4-floor cooperative block at the north-east corner, orchard grass everywhere.

What is added here (the shared modules leave these empty):
  - worn dirt paths from every house / shed front door to the pavement or road they use
  - gravel aprons in front of the barn, shed and garage doors
  - small fenced kitchen-gardens beside ~7 houses: wooden stakes or wire-and-steel-posts,
    soil beds with rows, a clothes line with cloths
  - a bench by the big trees where the road bends north towards the church,
    waste containers by the shed colony on the service lane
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
FENCE_H = 1.10         # m, low stake / post fence of the gardens
WIRE_H = 1.05
CLOTH = ["#b7bdbf", "#a8b0a0", "#c4b8a8", "#8f9aa5", "#b9a8a0", "#c9c2b0"]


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


def worn(m, ctx, pts, width=PATH_W, dz=DZ_PATH, color=SOIL, lod=0):
    """A worn path: strip along the line, kept only on dirt ground clear of lanes and buildings."""
    ls = LineString(pts).buffer(width / 2, cap_style=1, join_style=2)
    piece = ls.intersection(ctx["free"]).difference(ctx["hs"].buffer(.4)).difference(ctx["lane"]).difference(ctx["paved"])
    if piece.is_empty or piece.area < 2.5:
        return
    m.drape("soil", piece, dz, 2.0 if not lod else 6.0, color)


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
        if math.dist(start, (q.x, q.y)) > 80:
            continue
        worn(m, ctx, [start, (q.x, q.y)], lod=lod)


def _stake_fence(m, ring_pts, r, hs=None):
    """Low wooden stake fence: stakes every ~1.6 m, two rails. Stakes inside a neighbour are skipped."""
    P = [np.asarray(p, float) for p in ring_pts]
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        L = float(np.hypot(*(b - a)))
        if L < .5:
            continue
        u = (b - a) / L
        n = int(max(2, round(L / 1.6)))
        ok = []
        for k in range(n + 1):
            p = a + u * (L * k / n)
            bad = (hs is not None and hs.buffer(.3).covers(Point(p[0], p[1]))) or R.in_lane(p[0], p[1], .3)
            ok.append(not bad)
            if bad:
                continue
            zg = float(ground(p[0], p[1]))
            h = FENCE_H - .12 * r.random()
            m.box("wood", (p[0], p[1], zg + h / 2), (.07, .07, h), math.degrees(math.atan2(u[1], u[0])), "#7d6a52")
        for h in (.5, .92):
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


def _wire_fence(m, ring_pts, r, hs=None):
    """Farm yard fence: thin steel posts every ~2.4 m, three strands of wire between them."""
    P = [np.asarray(p, float) for p in ring_pts]
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        L = float(np.hypot(*(b - a)))
        if L < .5:
            continue
        u = (b - a) / L
        n = int(max(2, round(L / 2.4)))
        tops = []
        for k in range(n + 1):
            p = a + u * (L * k / n)
            bad = (hs is not None and hs.buffer(.3).covers(Point(p[0], p[1]))) or R.in_lane(p[0], p[1], .3)
            if bad:
                tops.append(None)
                continue
            zg = float(ground(p[0], p[1]))
            h = WIRE_H - .08 * r.random()
            m.box("wood", (p[0], p[1], zg + h / 2), (.07, .07, h), math.degrees(math.atan2(u[1], u[0])), "#7d6a52")
            tops.append((p[0], p[1], zg + h))
        for h in (.35, .68, 1.0):
            for j in range(len(tops) - 1):
                p0, p1 = tops[j], tops[j + 1]
                if p0 and p1:
                    m.tube("metal", [[p0[0], p0[1], ground(p0[0], p0[1]) + h],
                                     [p1[0], p1[1], ground(p1[0], p1[1]) + h]], .008, 3, "#8f9490")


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
    UT = {"garage", "garages", "carport", "shed", "warehouse", "industrial", "hangar", "roof",
          "guardhouse", "construction", "greenhouse", "static_caravan", "toilets", "parking",
          "abandoned", "annexe", "utility"}
    houses, utils = [], []
    for b in D.buildings:
        if b.cell != cell:
            continue
        if b["kind"] in UT:
            utils.append(b.id)
        elif (b["levels"] or 1) <= 3:
            houses.append(b.id)

    # worn dirt paths: house and shed front doors to the pavement / road they use
    _doorstep_paths(m, ctx, houses, every=1 if not lod else 2, lod=lod)
    _doorstep_paths(m, ctx, utils, every=2, lod=lod)

    # gravel aprons in front of the barn / shed / garage doors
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

    # small fenced kitchen-gardens beside some houses, with a clothes line
    made = 0
    hset = {b.id: b for b in D.buildings if b.cell == cell}
    for bid in houses:
        if made >= 7:
            break
        b = hset.get(bid)
        if not b or (b["levels"] or 1) > 2:
            continue
        if rng(bid, "garden").random() > .5:
            continue
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f            # outward normal of the street front
        cx, cy = b.poly().centroid.coords[0]
        cx, cy = float(cx), float(cy)
        rr = rng(bid, "garden")
        gw, gd = 4.5 + 1.5 * rr.random(), 5.0 + 2.0 * rr.random()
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
            tries.append((corners, piece, gx, gy, ca, sa))
            break
        if not tries:
            continue
        corners, piece, gx, gy, ca, sa = tries[0]
        made += 1
        if rr.random() < .55:
            _stake_fence(m, corners, rng(bid, "fence"), ctx["hs"])
        else:
            _wire_fence(m, corners, rng(bid, "wfence"), ctx["hs"])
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
        if rng(bid, "line").random() < .8:
            a = np.array([gx, gy]) + np.array([ca, sa]) * (gw / 2 - 1.0)
            bb = np.array([gx, gy]) - np.array([ca, sa]) * (gw / 2 - 1.0)
            if not (ctx["hs"].buffer(.4).covers(Point(*a)) or ctx["hs"].buffer(.4).covers(Point(*bb))):
                _clothesline(m, a, bb, rng(bid, "cloth"), 1 + int(rng(bid, "cloth2").random() * 3))


def place(cell):
    """A bench by the trees where Beli brod bends north, waste containers by the shed colony."""
    r = rng(cell, "props")
    cb = sbox(*D.cells[cell]["bounds"])
    hs = [b.poly() for b in D.buildings if b.cell == cell]
    sf = surfaces(cell)
    grass = sf.get("grass")

    def ok(x, y, on_grass=True):
        if not cb.buffer(-2.0).covers(Point(x, y)):
            return False
        if R.in_lane(x, y, .6):
            return False
        if any(p.covers(Point(x, y)) for p in hs):
            return False
        if on_grass and (grass is None or not grass.covers(Point(x, y))):
            return False
        return True

    # bench under the trees at the north bend of the road, looking back over the village
    trees = [p for p in D.points.get("tree", ()) if p.get("cell") == cell]
    bend = Point(-5546, 1968)                       # where the road turns towards the church
    best, bd = None, 1e9
    for p in trees:
        d = math.dist((p["x"], p["y"]), (bend.x, bend.y))
        if d < bd:
            best, bd = p, d
    if best:
        for ang in range(0, 360, 30):
            a = math.radians(ang)
            xx, yy = best["x"] + 1.8 * math.cos(a), best["y"] + 1.8 * math.sin(a)
            if ok(xx, yy):
                yield "furniture/bench", round(xx, 2), round(yy, 2), round(float(ground(xx, yy)) + .06, 2), (ang + 180) % 360, 1.0
                break
    # one more bench further up, by the old houses at the top of the street
    bend2 = Point(-5520, 1985)
    best, bd = None, 1e9
    for p in trees:
        d = math.dist((p["x"], p["y"]), (bend2.x, bend2.y))
        if d < bd:
            best, bd = p, d
    if best and bd < 40:
        for ang in range(0, 360, 30):
            a = math.radians(ang)
            xx, yy = best["x"] + 1.8 * math.cos(a), best["y"] + 1.8 * math.sin(a)
            if ok(xx, yy):
                yield "furniture/bench", round(xx, 2), round(yy, 2), round(float(ground(xx, yy)) + .06, 2), (ang + 180) % 360, 1.0
                break
    # waste containers at the mouth of the service lane by the sheds (west side of the road)
    made = 0
    for (px, py), ang in (((-5517.5, 1874.5), 20), ((-5516.0, 1876.5), 20)):
        x, y = R.push_out(px, py, .8) if R.in_lane(px, py, .4) else (px, py)
        if x is None or not ok(x, y, on_grass=False):
            continue
        yield "furniture/container" if made == 0 else "furniture/bin_steel", \
            round(x, 2), round(y, 2), round(float(ground(x, y)) + .06, 2), ang, 1.0
        made += 1