"""c47_17 — Hristo Botev northwest: a low village mahala (1-3 floor houses of 1937-2003,
sheds and a garage colony, orchard trees) crossed by the asphalt Източна тангента in the
east and three unpaved residential lanes (526-та, 527-ма, 528-ма) among the houses.

What the shared modules leave empty here:
  - worn dirt paths from every house front door to the unpaved lane it uses, and on the
    east side to the pavement of the tangenta
  - gravel / concrete aprons in front of the shed and garage doors
  - small fenced vegetable gardens beside ~9 houses: stake fence, tilled soil, rows,
    a clothes line now and then
  - two benches under the trees by the lanes
Nothing stands in a traffic lane, nothing floats: heights come from ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R
from ks.build import arch_of

PATH_W = 1.35          # m, worn path width
PATH_MIN = 1.2         # m2, a worn stub in front of a door still reads as a path
DZ_PATH = 0.09         # m: yard/grass sit at 0.06, +3 cm so the path shows
DZ_SOIL = 0.08
DZ_APRON = 0.10
SOIL = "#c9beaa"       # light tint: vertex colour can only darken the soil texture
CONC_APRON = "#b3aea4"
FENCE_H = 1.15         # m, low wooden stake fence of the gardens
GARDEN_MAX = 9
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
    cb = sbox(*D.cells[cell]["bounds"])
    return dict(sf=sf, free=pick(("grass", "yard", "bare")).intersection(cb), hs=hs, lane=lane,
                paved=pick(("pavement", "path_paved", "path_unpaved", "parking", "cycleway")), cb=cb)


def worn(m, ctx, pts, width=PATH_W, dz=DZ_PATH, color=SOIL, lod=0):
    """A worn path: strip along the line, kept only on dirt ground clear of lanes and buildings."""
    ls = LineString(pts).buffer(width / 2, cap_style=1, join_style=2)
    piece = ls.intersection(ctx["free"]).difference(ctx["hs"].buffer(.4)).difference(ctx["lane"]).difference(ctx["paved"])
    if piece.is_empty or piece.area < PATH_MIN:
        return
    m.drape("soil", piece, dz, 2.0 if not lod else 5.0, color)


def apron(m, ctx, b, r, mat="gravel"):
    """A worn apron in front of a shed / garage door: a rectangle hugging the wall
    (bay width along it, ~3 m out from it), corners jittered so no two are alike."""
    f = _wall_face(b)
    if not f:
        return
    p, q, n = f
    p = np.asarray(p, float); q = np.asarray(q, float); n = np.asarray(n, float)
    L = float(np.hypot(*(q - p)))
    if L < 1.5:
        return
    k_n = max(1, round(L / 9)) if L > 12 else 1
    u = (q - p) / L
    for k in range(k_n):
        t = (k + .5) / k_n
        c = p + (q - p) * t
        bw = min(4.4, L / k_n * .75) * (.9 + .2 * r.random())     # bay width along the wall
        dep = 2.6 + 1.2 * r.random()                              # depth out from the wall
        ang = (r.random() - .5) * .10
        ca, sa = math.cos(ang), math.sin(ang)
        uu = u * ca - n * sa                                      # along, jittered
        nn = u * sa + n * ca                                      # out, jittered
        corners = [c + uu * s * bw / 2 + nn * v for s, v in ((-1, .12), (1, .12), (1, dep), (-1, dep))]
        poly = Polygon([(pt[0], pt[1]) for pt in corners])
        piece = poly.intersection(ctx["free"]).difference(ctx["hs"].buffer(.3)).difference(ctx["lane"])
        if piece.is_empty or piece.area < 2:
            continue
        m.drape(mat, piece, DZ_APRON, 2.0, CONC_APRON if mat == "concrete" else None)


def _wall_face(b):
    """(p, q, normal) of the edge that faces the nearest street, else None."""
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
    return p, q, np.asarray(e["normal"], float)


def _door(b):
    """(x, y, nx, ny) of the front door, 0.9 m out from the wall: the mapped entrance if
    there is one, else the middle of the street-facing wall."""
    Rg = b["ring"]
    E = {e["i"]: e for e in b.get("edges") or []}
    for t in b.get("entrances") or []:
        i = t.get("edge")
        if i is None or i not in E:
            continue
        p = np.asarray(Rg[i], float); q = np.asarray(Rg[(i + 1) % len(Rg)], float)
        L = float(np.hypot(*(q - p)))
        if L < .5:
            continue
        at = min(max(float(t.get("at") or L / 2), .3), L - .3)
        mid = p + (q - p) * (at / L)
        n = np.asarray(E[i]["normal"], float)
        return mid[0] + n[0] * .9, mid[1] + n[1] * .9, n[0], n[1]
    f = _wall_face(b)
    if not f:
        return None
    p, q, n = f
    mid = (p + q) / 2
    return mid[0] + n[0] * .9, mid[1] + n[1] * .9, n[0], n[1]


def _doorstep_paths(m, ctx, ids, lod=0):
    """Worn dirt from the front door to the pavement or lane edge it actually uses."""
    target = unary_union([ctx["paved"], ctx["lane"]])
    hs = ctx["hs"]
    for bid in ids:
        b = D.by_id.get(bid)
        if not b:
            continue
        d = _door(b)
        if not d:
            continue
        x, y = d[0], d[1]
        _, q = nearest_points(Point(x, y), target)
        if math.dist((x, y), (q.x, q.y)) > 80:
            continue
        # a straight line that runs through a neighbour's house is no path
        n = max(2, int(math.hypot(q.x - x, q.y - y) / 1.0))
        bad = False
        for k in range(1, n):
            t = k / n
            if hs.covers(Point(x + (q.x - x) * t, y + (q.y - y) * t)):
                bad = True
                break
        if bad:
            continue
        worn(m, ctx, [(x, y), (q.x, q.y)], lod=lod)


def _garden_fence(m, ring_pts, r, hs=None, lane=None):
    """Low wooden stake fence around a rectangle of garden: stakes every ~1.8 m, two rails.
    Stakes that would stand inside a neighbour or in a traffic lane are skipped (the
    garden then opens to it and no rail runs across the lane)."""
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
            bad = (hs is not None and hs.buffer(.3).covers(Point(p[0], p[1]))) or \
                  (lane is not None and lane.covers(Point(p[0], p[1])))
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
    for b in D.buildings:
        if b.cell != cell:
            continue
        a = arch_of(b)
        if a == "house":
            houses.append(b.id)
        elif a == "utility":
            utils.append(b.id)

    # worn dirt paths: house front doors to the lane / pavement they use
    _doorstep_paths(m, ctx, houses, lod=lod)

    # gravel / concrete aprons in front of the shed and garage doors
    for bid in utils:
        b = D.by_id.get(bid)
        if not b:
            continue
        apron(m, ctx, b, r, mat="concrete" if b["kind"] in ("garage", "garages") else "gravel")

    if lod >= 1:
        return

    # small fenced vegetable gardens beside single-floor houses, with a clothes line
    made = 0
    hset = {b.id: b for b in D.buildings if b.cell == cell}
    for bid in sorted(houses):
        if made >= GARDEN_MAX:
            break
        b = hset.get(bid)
        if not b or (b["levels"] or 1) > 1:
            continue
        if rng(bid, "garden").random() > .5:
            continue
        d = _door(b)
        if not d:
            continue
        _, _, nx, ny = d
        cx, cy = b.poly().centroid.coords[0]
        cx, cy = float(cx), float(cy)
        rr = rng(bid, "garden")
        gw, gd = 4.5 + 1.5 * rr.random(), 5.0 + 2.0 * rr.random()
        tries = []
        for side, dep in ((1, 4.3 + 2.0 * rr.random()), (-1, 4.3 + 2.0 * rr.random()), (0, 6.0 + 2.5 * rr.random()),
                          (1, 6.8), (-1, 6.8), (0, 8.5)):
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
            if poly.intersection(ctx["lane"]).area > .5:
                continue                                            # no fence or rows in a traffic lane
            piece = poly.intersection(ctx["free"]).difference(ctx["hs"].buffer(.5)).difference(ctx["lane"])
            if piece.is_empty or piece.area < .5 * poly.area:
                continue
            tries.append((corners, piece, gx, gy, ca, sa))
            break
        if not tries:
            continue
        corners, piece, gx, gy, ca, sa = tries[0]
        made += 1
        _garden_fence(m, corners, rng(bid, "fence"), ctx["hs"], ctx["lane"])
        soil = piece.buffer(-.25)
        m.drape("soil", soil, DZ_SOIL, 2.0, SOIL)
        if soil.area > 12:
            rows = poly.buffer(-1.2).intersection(ctx["free"]).difference(ctx["lane"])
            for k in range(3):
                strip = LineString([corners[0] + (corners[1] - corners[0]) * (0.2 + .3 * k),
                                    corners[3] + (corners[2] - corners[3]) * (0.2 + .3 * k)]).buffer(.22)
                st = strip.intersection(rows)
                if not st.is_empty and st.area > 1:
                    m.drape("grass", st, DZ_SOIL + .05, 2.0, "#7a8a52")
        if rng(bid, "line").random() < .8:
            a = np.array([gx, gy]) + np.array([ca, sa]) * (gw / 2 - 1.0)
            bb = np.array([gx, gy]) - np.array([ca, sa]) * (gw / 2 - 1.0)
            if not (ctx["hs"].buffer(.4).covers(Point(*a)) or ctx["hs"].buffer(.4).covers(Point(*bb))):
                _clothesline(m, a, bb, rng(bid, "cloth"), 1 + int(rng(bid, "cloth2").random() * 3))


def place(cell):
    """Two benches under the trees by the lanes."""
    r = rng(cell, "props")
    cb = sbox(*D.cells[cell]["bounds"])
    sf = surfaces(cell)
    open_g = unary_union([sf[k] for k in ("grass", "yard") if k in sf and not sf[k].is_empty])
    hs = [b.poly() for b in D.buildings if b.cell == cell]
    trees = [p for p in D.points.get("tree", ()) if p.get("cell") == cell]

    def ok(x, y):
        if not cb.buffer(-2.0).covers(Point(x, y)):
            return False
        if R.in_lane(x, y, .5):
            return False
        if any(h.covers(Point(x, y)) for h in hs):
            return False
        if not open_g.covers(Point(x, y)):
            return False
        return True

    made = 0
    placed = []
    for p in trees:
        if made >= 2 or r.random() > .10:
            continue
        x, y = p["x"], p["y"]
        if any(math.dist((x, y), q) < 45 for q in placed):
            continue                                            # not two benches in one grove
        for ang in (0, 90, 180, 270, 45, 135, 225, 315):
            a = math.radians(ang)
            xx, yy = x + 1.6 * math.cos(a), y + 1.6 * math.sin(a)
            if not ok(xx, yy):
                continue
            z = float(ground(xx, yy)) + .06
            yield "furniture/bench", round(xx, 2), round(yy, 2), round(z, 2), (ang + 180) % 360, 1.0
            placed.append((xx, yy))
            made += 1
            break