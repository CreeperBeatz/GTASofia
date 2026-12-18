"""Cell c00_01 (Bükston north, x -1800..-1600, y -1400..-1200): the old village street
Krasna Kitka with its 1950-70s houses and gardens, the garage and warehouse colony on
Belmeken / Goлям Братан, the 1990s block row (бл. 42-46) and the Lidl on Вихрен in the
south, and the 9-floor бл. 64 with its park, pitch and playground on the west edge.

What is added here (the shared modules leave these empty):
  - worn dirt paths from every house / block front door to the pavement they use
  - gravel aprons in front of the garage, shed and warehouse doors
  - small fenced vegetable gardens behind ~6 houses with a clothes line each
  - a prof-sheet construction fence round the mapped construction site
  - worn footpaths through the west park from the steps down to the pitch and playground
  - benches and a picnic table under the trees of the park and by the block entrances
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
SHEET_H = 2.0          # m, prof-sheet construction fence
SHEET = ["#6e7d84", "#7c6a54", "#6f7a70", "#84705a", "#5f6a6e"]   # faded prof-sheet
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


def _sheet_fence(m, poly, gate_at=None, gate_w=4.0):
    """Prof-sheet construction fence: posts every 3 m, one faded sheet per bay, a gap for the gate."""
    ring = list(poly.exterior.coords)
    if ring[0] != ring[-1]:
        ring = ring + [ring[0]]
    rr = rng("sheet", "c00_01")
    for i in range(len(ring) - 1):
        a = np.asarray(ring[i], float); b = np.asarray(ring[i + 1], float)
        L = float(np.hypot(*(b - a)))
        if L < .5:
            continue
        u = (b - a) / L
        n = int(max(1, round(L / 3.0)))
        Lb = L / n                                                              # one bay
        for k in range(n):
            p0 = a + u * (Lb * k); p1 = a + u * (Lb * (k + 1))
            mid = (p0 + p1) / 2
            if R.in_lane(mid[0], mid[1], .2) or R.in_lane(*p0, .2) or R.in_lane(*p1, .2):
                continue                                                        # never stand in a traffic lane
            if gate_at is not None and abs((mid[0] - a[0]) * u[0] + (mid[1] - a[1]) * u[1] -
                                           ((gate_at[0] - a[0]) * u[0] + (gate_at[1] - a[1]) * u[1])) < gate_w / 2:
                continue                                                        # the gate opening
            z0 = float(ground(*mid))
            ang = math.degrees(math.atan2(u[1], u[0]))
            h = SHEET_H - .06 * rr.random()
            m.box("metal", (mid[0], mid[1], z0 + h / 2), (Lb * .96, .04, h), ang, rr.choice(SHEET))
            m.box("metal_dark", (p0[0], p0[1], z0 + (h + .15) / 2), (.09, .09, h + .15), 0, "#5d666c")


# ------------------------------------------------------------------ the cell itself
def build(cell, m, lod):
    if lod >= 2:
        return
    ctx = _ctx(cell)
    r = rng(cell, "cell")
    houses, blocks, utils = [], [], []
    for b in D.buildings:
        if b.cell != cell:
            continue
        k = b["kind"]
        if k in ("utility",):
            utils.append(b.id)
        elif (k in ("house", "yes", "detached")) and (b["levels"] or 1) <= 3:
            houses.append(b.id)
        elif k in ("apartments",) and (b["levels"] or 0) >= 4:
            blocks.append(b.id)

    # worn dirt paths: house front doors to the pavement, block entrances to the parking / street
    _doorstep_paths(m, ctx, houses, every=1, lod=lod)
    _doorstep_paths(m, ctx, blocks, every=1, lod=lod)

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

    # footpaths through the west park: from the steps down off Krasna Kitka
    # towards the pitch and on to the playground
    park = [a for a in D.in_cell("areas", cell) if a["kind"] == "leisure=park"]
    if park:
        pp = Polygon(park[0]["ring"])
        top = pp.exterior.coords
        # entry near the mapped steps at (-1798, -1282)
        entry = Point(-1797.6, -1282.0)
        _, e = nearest_points(entry, pp)
        mid = pp.centroid
        pitch = [a for a in D.in_cell("areas", cell) if a["kind"] == "leisure=pitch"]
        play = [a for a in D.in_cell("areas", cell) if a["kind"] == "leisure=playground"]
        pts = [(e.x, e.y), (mid.x, mid.y)]
        if pitch:
            pc = Polygon(pitch[0]["ring"]).centroid
            pts.append((pc.x, pc.y))
        worn(m, ctx, pts, width=1.4, lod=lod)
        if play:
            gc = Polygon(play[0]["ring"]).centroid
            worn(m, ctx, [(mid.x, mid.y), (gc.x, gc.y)], width=1.2, lod=lod)

    # prof-sheet fence round the construction site, gate on the side facing the street
    con = [a for a in D.in_cell("areas", cell) if a["kind"] == "landuse=construction"]
    if con and lod == 0:
        poly = Polygon(con[0]["ring"])
        gate = None
        near = unary_union([R.line(rr).buffer(rr["width"] / 2 + .25, cap_style=2)
                            for rr in R.drivable() if R.line(rr).distance(poly) < 25] or [Point(1e7, 1e7)])
        if not near.is_empty:
            _, gp = nearest_points(poly.exterior, near)
            gate = (gp.x, gp.y)
        _sheet_fence(m, poly, gate_at=gate, gate_w=4.0)

    if lod >= 1:
        return

    # small fenced vegetable gardens beside/behind some houses, with a clothes line
    made = 0
    hset = {b.id: b for b in D.buildings if b.cell == cell}
    for bid in houses:
        if made >= 7:
            break
        b = hset.get(bid)
        if not b or (b["levels"] or 1) > 2:
            continue
        if rng(bid, "garden").random() > .55:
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
        _garden_fence(m, corners, rng(bid, "fence"), ctx["hs"])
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
    """Benches and a picnic table under the trees: park first, then the block entrances."""
    r = rng(cell, "props")
    cb = sbox(*D.cells[cell]["bounds"])
    hs = [b.poly() for b in D.buildings if b.cell == cell]
    sf = surfaces(cell)
    grass = sf.get("grass")
    trees = [p for p in D.points.get("tree", ()) if p.get("cell") == cell]

    def ok(x, y, on_grass=True):
        if not cb.buffer(-2.0).covers(Point(x, y)):
            return False
        if R.in_lane(x, y, .5):
            return False
        if any(p.covers(Point(x, y)) for p in hs):
            return False
        if on_grass and (grass is None or not grass.covers(Point(x, y))):
            return False
        return True

    made = 0
    for p in trees:
        if made >= 3 or r.random() > .10:
            continue
        x, y = p["x"], p["y"]
        for ang in (0, 90, 180, 270, 45, 135, 225, 315):
            a = math.radians(ang)
            xx, yy = x + 1.5 * math.cos(a), y + 1.5 * math.sin(a)
            if not ok(xx, yy):
                continue
            z = float(ground(xx, yy)) + .06
            yield "furniture/bench", round(xx, 2), round(yy, 2), round(z, 2), (ang + 180) % 360, 1.0
            made += 1
            break
    # one picnic table in the park, clear of the footpaths
    park = [a for a in D.in_cell("areas", cell) if a["kind"] == "leisure=park"]
    if park:
        pp = Polygon(park[0]["ring"])
        for k in range(24):
            a = math.radians(k * 37)
            rad = 6 + 10 * r.random()
            x, y = pp.centroid.x + rad * math.cos(a), pp.centroid.y + rad * math.sin(a)
            if pp.buffer(-1.5).covers(Point(x, y)) and ok(x, y):
                yield "furniture/picnic_table", round(x, 2), round(y, 2), round(float(ground(x, y)) + .06, 2), r.uniform(0, 180), 1.0
                break