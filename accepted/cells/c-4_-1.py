"""Cell c-4_-1 (Гърдова глава – изток, x -2600..-2400, y -1800..-1600): a village-style
quarter on the southern slope - 1920s-1980s single-family houses with big tree gardens
along Преки път, Камен дел and Грамос, two garage colonies, one 4-storey brick block
(Преки път 85), a 5-storey block from 2008 and a little restaurant; a fenced
construction plot in the north with the bare earth already spread over it.

What this file adds (the shared modules leave these empty):
  - worn dirt paths from every house front door down to the pavement it uses
  - gravel aprons in front of the garage doors, worn across the verge
  - small fenced gardens (wooden stakes, some low wire) with a clothes line each
  - a prof-sheet construction fence round the mapped building plot, gate towards
    Преки път, with a site hut, spoil heaps and stacked blocks inside
  - benches under the street trees where the pavement widens

Nothing here is in a traffic lane or inside a building; every height comes from
ground(x, y); all geometry stays inside the cell box.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_W = 1.1           # m, worn path width
DZ_PATH = 0.10         # m above the terrain: yard/grass sit at .06, +4 cm so it reads
SOIL = "#c9beaa"       # light tint: vertex colour can only darken the soil texture
PATH_C = "#d0c4ac"     # worn paths: gravel tex under a warm grey tint (soil reads too rusty)
GRAVEL_DZ = 0.09
FENCE_H = 1.15         # m, low wooden stake fence of the gardens
WIRE_H = 1.10          # m, low wire fence
SHEET_H = 2.0          # m, prof-sheet construction fence
SHEET = ["#6e7d84", "#7c6a54", "#6f7a70", "#84705a", "#5f6a6e"]   # faded prof-sheet
CLOTH = ["#b7bdbf", "#a8b0a0", "#c4b8a8", "#8f9aa5", "#b9a8a0"]


# ------------------------------------------------------------------ shared helpers
def _ctx(cell):
    sf = surfaces(cell)
    pick = lambda names: unary_union([sf[n] for n in names if n in sf and not sf[n].is_empty]) \
        if any(n in sf and not sf[n].is_empty for n in names) else shapely.GeometryCollection()
    near = cell_box(cell).buffer(30)
    lane = unary_union([R.line(r).buffer(r["width"] / 2 + .25, cap_style=2)
                        for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                        and R.line(r).intersects(near)] or [Point(1e7, 1e7)])
    hs = unary_union([b.poly() for b in D.buildings if b.poly().intersects(near)] or [Point(1e7, 1e7)])
    cb = cell_box(cell).buffer(-.3)
    return dict(sf=sf, free=pick(("grass", "yard", "bare")), hs=hs, lane=lane, cb=cb,
                paved=pick(("pavement", "path_paved", "path_unpaved", "parking", "cycleway")))


def worn(m, ctx, pts, width=PATH_W, dz=DZ_PATH, color=PATH_C, mat="gravel", lod=0):
    """A worn path: strip along the line, kept only on dirt ground clear of lanes,
    buildings and pavement, and inside the cell."""
    ls = LineString(pts).buffer(width / 2, cap_style=1, join_style=2)
    piece = ls.intersection(ctx["free"]).intersection(ctx["cb"]) \
        .difference(ctx["hs"].buffer(.4)).difference(ctx["lane"]).difference(ctx["paved"])
    if piece.is_empty or piece.area < 2.5:
        return
    m.drape(mat, piece, dz, 2.0 if not lod else 5.0, color)


def pad(m, ctx, x, y, r, mat="gravel", dz=GRAVEL_DZ, color=None):
    piece = Point(x, y).buffer(r, 12).intersection(ctx["free"]).intersection(ctx["cb"]) \
        .difference(ctx["hs"]).difference(ctx["lane"])
    if piece.is_empty or piece.area < 2:
        return
    m.drape(mat, piece, dz, 2.0, color)


def _front(b):
    """(midpoint, outward normal) of the wall the house module puts the door in:
    the same edge main_edge() picks."""
    e = b.main_edge() or {}
    i = e.get("i")
    if i is None:
        return None
    Rg = b["ring"]
    p = np.asarray(Rg[i], float); q = np.asarray(Rg[(i + 1) % len(Rg)], float)
    return (p + q) / 2, np.asarray(e["normal"], float)


def _stake_fence(m, corners, r, hs=None):
    """Low wooden stake fence: stakes every ~1.8 m, two rails between standing stakes."""
    P = [np.asarray(p, float) for p in corners]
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
            bad = (hs is not None and hs.buffer(.3).covers(Point(p[0], p[1]))) or R.in_lane(p[0], p[1], .3)
            ok.append(not bad)
            if bad:
                continue
            zg = float(ground(p[0], p[1]))
            h = FENCE_H - .1 * r.random()
            m.box("wood", (p[0], p[1], zg + h / 2), (.07, .07, h), math.degrees(math.atan2(u[1], u[0])), "#7d6a52")
        for h in (.55, .95):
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


def _wire_fence(m, corners, r, hs=None):
    """Low wire fence: thin metal posts every ~2.5 m, three strands of wire."""
    P = [np.asarray(p, float) for p in corners]
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        L = float(np.hypot(*(b - a)))
        if L < .5:
            continue
        u = (b - a) / L
        n = int(max(2, round(L / 2.5)))
        ok = []
        for k in range(n + 1):
            p = a + u * (L * k / n)
            bad = (hs is not None and hs.buffer(.3).covers(Point(p[0], p[1]))) or R.in_lane(p[0], p[1], .3)
            ok.append(not bad)
            if bad:
                continue
            zg = float(ground(p[0], p[1]))
            m.box("metal_dark", (p[0], p[1], zg + WIRE_H / 2), (.05, .05, WIRE_H), 0, "#5d666c")
        for h in (.4, .75, WIRE_H - .05):
            run = []
            for k in range(n + 1):
                if ok[k]:
                    run.append(a + u * (L * k / n))
                else:
                    if len(run) > 1:
                        m.tube("rail", [[p[0], p[1], float(ground(p[0], p[1])) + h] for p in run], .008, 4, "#8f9294")
                    run = []
            if len(run) > 1:
                m.tube("rail", [[p[0], p[1], float(ground(p[0], p[1])) + h] for p in run], .008, 4, "#8f9294")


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


def _sheet_fence(m, ring, gate_at=None, gate_w=4.0):
    """Prof-sheet construction fence: posts every 3 m, one faded sheet per bay, a gap for the gate."""
    ring = list(ring)
    if ring[0] != ring[-1]:
        ring = ring + [ring[0]]
    rr = rng("sheet", "c-4_-1")
    for i in range(len(ring) - 1):
        a = np.asarray(ring[i], float); b = np.asarray(ring[i + 1], float)
        L = float(np.hypot(*(b - a)))
        if L < .5:
            continue
        u = (b - a) / L
        n = int(max(1, round(L / 3.0)))
        Lb = L / n
        for k in range(n):
            p0 = a + u * (Lb * k); p1 = a + u * (Lb * (k + 1))
            mid = (p0 + p1) / 2
            if R.in_lane(mid[0], mid[1], .2) or R.in_lane(*p0, .2) or R.in_lane(*p1, .2):
                continue
            if gate_at is not None and abs((mid[0] - a[0]) * u[0] + (mid[1] - a[1]) * u[1] -
                                           ((gate_at[0] - a[0]) * u[0] + (gate_at[1] - a[1]) * u[1])) < gate_w / 2:
                continue
            z0 = float(ground(*mid))
            ang = math.degrees(math.atan2(u[1], u[0]))
            h = SHEET_H - .06 * rr.random()
            m.box("metal", (mid[0], mid[1], z0 + h / 2), (Lb * .96, .04, h), ang, rr.choice(SHEET))
            m.box("metal_dark", (p0[0], p0[1], z0 + (h + .15) / 2), (.09, .09, h + .15), 0, "#5d666c")


def _heap(m, x, y, rad, h, mat, color):
    """A spoil heap: a low cone whose skirt follows the ground."""
    z = float(ground(x, y))
    n = 10
    ring = [(x + rad * math.cos(2 * math.pi * k / n), y + rad * math.sin(2 * math.pi * k / n)) for k in range(n)]
    zs = [float(ground(px, py)) for px, py in ring]
    apex = (x, y, z + h)
    for k in range(n):
        j = (k + 1) % n
        m.tri(mat, [(*ring[k], zs[k]), (*ring[j], zs[j]), apex], color=color)


# ------------------------------------------------------------------ the cell itself
def build(cell, m, lod):
    if lod >= 1:                      # far view: the terrain and the houses carry it
        return
    ctx = _ctx(cell)
    r = rng(cell, "cell")
    houses, utils = [], []
    for b in D.buildings:
        if b.cell != cell:
            continue
        k = b["kind"]
        if k in ("utility",):
            utils.append(b.id)
        elif (k in ("house", "yes", "detached")) and (b["levels"] or 1) <= 3:
            houses.append(b.id)

    # worn dirt paths: house front doors to the pavement they actually use
    for bid in houses:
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
        worn(m, ctx, [start, (q.x, q.y)], width=.95 + .35 * rng(bid, "pw").random(), lod=lod)

    # gravel aprons in front of the garage doors, worn across the verge
    for bid in utils:
        b = D.by_id.get(bid)
        if not b:
            continue
        f = _front(b)
        if not f:
            continue
        (mx, my), (nx, ny) = f
        pad(m, ctx, mx + nx * 2.6, my + ny * 2.6, 2.2 + r.random())

    # prof-sheet fence round the construction plot, gate on the side facing the street
    con = [a for a in D.in_cell("areas", cell) if a["kind"] == "landuse=construction"]
    if con:
        poly = Polygon(con[0]["ring"]).intersection(ctx["cb"])
        if not poly.is_empty and poly.area > 200:
            _sheet_fence(m, poly.exterior.coords,
                         gate_at=_gate_of(poly), gate_w=4.0)
            _site_inside(m, ctx, poly)

    # small fenced gardens beside/behind some houses, with a clothes line each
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
        (mx, my), (nx, ny) = f
        cx, cy = b.poly().centroid.coords[0]
        cx, cy = float(cx), float(cy)
        rr = rng(bid, "garden")
        gw, gd = 4.5 + 1.5 * rr.random(), 5.0 + 2.0 * rr.random()
        wire = rr.random() < .35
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
                continue
            piece = poly.intersection(ctx["free"]).difference(ctx["hs"].buffer(.5)).difference(ctx["lane"])
            if piece.is_empty or piece.area < .5 * poly.area:
                continue
            tries.append((corners, piece, gx, gy, ca, sa))
            break
        if not tries:
            continue
        corners, piece, gx, gy, ca, sa = tries[0]
        made += 1
        if wire:
            _wire_fence(m, corners, rng(bid, "fence"), ctx["hs"])
        else:
            _stake_fence(m, corners, rng(bid, "fence"), ctx["hs"])
        soil = piece.buffer(-.25)
        m.drape("soil", soil, .08, 2.0, SOIL)
        if soil.area > 12:
            rows = poly.buffer(-1.2)
            for k in range(3):
                strip = LineString([corners[0] + (corners[1] - corners[0]) * (0.2 + .3 * k),
                                    corners[3] + (corners[2] - corners[3]) * (0.2 + .3 * k)]).buffer(.22)
                st = strip.intersection(rows)
                if not st.is_empty and st.area > 1:
                    m.drape("grass", st, .13, 2.0, "#8fa06a")
        if rng(bid, "line").random() < .8:
            a = np.array([gx, gy]) + np.array([ca, sa]) * (gw / 2 - 1.0)
            bb = np.array([gx, gy]) - np.array([ca, sa]) * (gw / 2 - 1.0)
            if not (ctx["hs"].buffer(.4).covers(Point(*a)) or ctx["hs"].buffer(.4).covers(Point(*bb))):
                _clothesline(m, a, bb, rng(bid, "cloth"), 1 + int(rng(bid, "cloth2").random() * 3))


def _gate_of(poly):
    """A point on the fence line closest to a drivable road: that is where the gate goes."""
    near = unary_union([R.line(rr).buffer(rr["width"] / 2 + .25, cap_style=2)
                        for rr in R.drivable() if R.line(rr).distance(poly) < 25] or [Point(1e7, 1e7)])
    if near.is_empty:
        return None
    _, gp = nearest_points(poly.exterior, near)
    return (gp.x, gp.y)


def _site_inside(m, ctx, poly):
    """A little something on the plot: site hut by the gate, spoil heaps, stacked blocks."""
    gate = _gate_of(poly)
    if gate is None:
        return
    c = poly.centroid
    # hut: 8 m inside the plot, toward the middle, clear of the fence and of houses
    hx, hy = gate[0] + (c.x - gate[0]) * .25, gate[1] + (c.y - gate[1]) * .25
    if poly.buffer(-4).covers(Point(hx, hy)) and not ctx["hs"].buffer(1).covers(Point(hx, hy)):
        z = float(ground(hx, hy))
        ang = math.degrees(math.atan2(c.y - hy, c.x - hx))
        m.box("concrete", (hx, hy, z + 1.25), (3.0, 2.2, 2.5), ang, "#b9b5aa")
        m.box("metal", (hx, hy, z + 2.56), (3.3, 2.5, .12), ang, "#6f7a76")
        m.panel("door", _wall_at(hx, hy, ang), -0.5, 0, .9, 2.0, -.02, "#5d6f63")
    # two spoil heaps and a stack of blocks, all inside the plot
    for fx, fy, rad, h, mat, col in ((.35, .3, 3.0, 1.3, "gravel", "#b9b2a4"),
                                     (.6, .55, 2.4, 1.0, "soil", "#b3a48d")):
        x = poly.bounds[0] + (poly.bounds[2] - poly.bounds[0]) * fx
        y = poly.bounds[1] + (poly.bounds[3] - poly.bounds[1]) * fy
        if poly.buffer(-3).covers(Point(x, y)):
            _heap(m, x, y, rad, h, mat, col)
    bx = poly.bounds[0] + (poly.bounds[2] - poly.bounds[0]) * .5
    by = poly.bounds[1] + (poly.bounds[3] - poly.bounds[1]) * .8
    if poly.buffer(-3).covers(Point(bx, by)):
        z = float(ground(bx, by))
        m.box("wood", (bx, by, z + .08), (1.2, .8, .16), 12, "#8a765c")
        for k in range(3):
            m.box("concrete", (bx, by, z + .16 + .12 + .24 * k), (1.0 - .06 * k, .55, .24), 12, "#b5b1a6")


def _wall_at(x, y, ang):
    """A Wall facing `ang` degrees through (x, y), from the ground up 2.5 m."""
    from ks import Wall
    a = math.radians(ang)
    p = np.array([x - .01 * math.cos(a) - 1.5 * math.sin(a), y - .01 * math.sin(a) + 1.5 * math.cos(a)])
    q = np.array([x + .01 * math.cos(a) + 1.5 * math.sin(a), y + .01 * math.sin(a) - 1.5 * math.cos(a)])
    # flip so the normal points along +ang
    n = np.array([math.sin(a), -math.cos(a)])
    if n @ np.array([math.cos(a), math.sin(a)]) < 0:
        p, q = q, p
    return Wall(p, q, float(ground(x, y)), float(ground(x, y)) + 2.5)


def place(cell):
    """Benches under the street trees where the pavement widens, and one by the junction."""
    r = rng(cell, "props")
    cb = cell_box(cell).buffer(-2.0)
    sf = surfaces(cell)
    hs = [b.poly() for b in D.buildings if b.cell == cell]
    road = LineString([(-2327, -1657), (-2650, -1712)])       # Преки път through the cell
    kdm = LineString([(-2400, -1525), (-2433, -1661)])        # Камен дел

    def ok(x, y):
        if not cb.covers(Point(x, y)):
            return False
        if R.in_lane(x, y, .5):
            return False
        if any(p.covers(Point(x, y)) for p in hs):
            return False
        cls = None
        for k in ("pavement", "path_paved", "grass", "yard"):
            g = sf.get(k)
            if g is not None and g.covers(Point(x, y)):
                cls = k
                break
        return cls in ("pavement", "path_paved", "grass", "yard")

    made = 0
    trees = [p for p in D.points.get("tree", ()) if p.get("cell") == cell]
    for p in trees:
        if made >= 4:
            break
        x, y = p["x"], p["y"]
        pt = Point(x, y)
        dp, dq = road.distance(pt), road.project(pt)
        dk, qk = kdm.distance(pt), kdm.project(pt)
        if min(dp, dk) > 14 or r.random() > .30:
            continue
        road_, s_ = (road, dq) if dp <= dk else (kdm, qk)
        tp = road_.interpolate(s_)                        # the street this tree stands by
        toward = math.degrees(math.atan2(tp.y - y, tp.x - x))
        xx, yy = x + 1.6 * math.cos(math.radians(toward)), y + 1.6 * math.sin(math.radians(toward))
        if not ok(xx, yy):
            continue
        z = float(ground(xx, yy)) + .06
        yield "furniture/bench", round(xx, 2), round(yy, 2), round(z, 2), toward % 360, 1.0
        made += 1