"""c00_12 (west edge of the district): village strip on Стефан Кънев / Теменужка, shops on
бул. Президент Линкълн, a warehouse belt to the east and garage rows on the service road.
The generic modules leave the plots empty, so this file adds what a real Bulgarian
mahala edge has: low garden fences with a gate per plot, worn dirt paths from gate to
door, clothes lines, wood piles, little vegetable plots, gravel aprons in the warehouse
yard. lod 1 draws nothing (the budget is better spent on the near view)."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c00_12"
_b = cell_box(CELL).bounds
BX = _b
BOX = shapely.box(_b[0] + 2.5, _b[1] + 2.5, _b[2] - 2.5, _b[3] - 2.5)     # what my geometry may stand on

RESK = ("house", "detached", "semidetached_house", "bungalow", "apartments")
ROADY = ("primary", "secondary", "tertiary", "residential", "unclassified", "living_street", "service")
FENCE_OK = ("grass", "yard", "bare", "industrial", "soil", "dirt")
POST = "#a29e94"          # weathered concrete posts
WIRE = "#55585b"          # barbed / mesh wire
WALLC = ("#cfc8b8", "#d8d2c2", "#c4bdac", "#d3c9ae")     # lime-washed low walls
CAPC = "#b3aea2"
SOIL = "#8a7355"          # worn dirt path tint (soil texture is pale)
GRAVEL = "#a8a49a"
WOOD = "#6b4a33"


def _near():
    """roads whose line comes near this cell, whatever cell owns them"""
    near = shapely.box(*BX).buffer(60)
    out = []
    for r in D.roads:
        if r["kind"] in ROADY and len(r["pts"]) > 1:
            g = LineString([p[:2] for p in r["pts"]])
            if g.intersects(near): out.append((g, r))
    return out


def _houses():
    out = []
    for b in D.buildings:
        if b["cell"] != CELL: continue
        k = b["kind"]
        if k in RESK: out.append(b)
        elif k == "yes" and b["levels"] <= 2 and b["area"] < 200 and b["centre"][0] < -1668: out.append(b)
    return out


def _classer(sf):
    """(class, geom) list + a lookup"""
    items = [(k, g) for k, g in sf.items() if g is not None and not g.is_empty]
    def cls(x, y):
        pt = Point(x, y)
        for k, g in items:
            if shapely.covers(g, pt): return k
        return None
    return items, cls


def build(cell, m, lod):
    if cell != CELL or lod != 0: return
    sf = surfaces(cell)
    items, cls = _classer(sf)
    hs = unary_union([b.poly().buffer(-.3) for b in D.buildings if b["cell"] == CELL])
    shapely.prepare(hs)
    pav = unary_union([g for k, g in items if k in ("pavement", "path_paved", "carriageway", "cycleway")])
    shapely.prepare(pav)
    roads = _near()
    r = rng(CELL, "plots")
    for b in _houses():
        try: _plot(m, b, roads, hs, pav, items, cls, r)
        except Exception: continue


def _plot(m, b, roads, hs, pav, items, cls, r):
    poly = b.poly()
    if not poly.intersects(BOX): return
    e = b.main_edge()
    R0, R1 = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
    mid = Point((R0[0] + R1[0]) / 2, (R0[1] + R1[1]) / 2)
    best = None
    for g, rd in roads:
        q = nearest_points(mid, g)[1]
        d = math.dist((mid.x, mid.y), (q.x, q.y))
        if best is None or d < best[0]: best = (d, g, rd, q)
    if best is None: return
    d, g, rd, q = best
    if d > 42: return                                     # nothing close: leave the plot alone
    w = float(rd.get("width") or 6)
    loc = shapely.line_locate_point(g, q)
    p_a = shapely.line_interpolate_point(g, max(0, loc - 1.0)); p_b = shapely.line_interpolate_point(g, min(g.length, loc + 1.0))
    t = shapely.LineString([p_a, p_b])
    tx, ty = shapely.get_coordinates(t)[1] - shapely.get_coordinates(t)[0]
    L = math.hypot(tx, ty) or 1.0; tx, ty = tx / L, ty / L
    nx, ny = -ty, tx
    if (mid.x - q.x) * nx + (mid.y - q.y) * ny < 0: nx, ny = -nx, -ny      # normal points from road to house
    off = w / 2 + 2.3 + r.uniform(-.3, .6)
    fcx, fcy = q.x + nx * off, q.y + ny * off
    us = [(x - q.x) * tx + (y - q.y) * ty for x, y in poly.exterior.coords]
    u0, u1 = min(us) - 1.0, max(us) + 1.0
    if u1 - u0 > 34: return                                 # too big a block: not a village plot
    cu = (poly.centroid.x - q.x) * tx + (poly.centroid.y - q.y) * ty
    gate = r.uniform(cu - 2.0, cu + 2.0)
    gap = 3.0 + r.uniform(0, .8)
    # ---- sample the fence line, keep the parts that stand on free ground
    def ok(x, y):
        return BOX.contains(Point(x, y)) and not shapely.contains(hs, Point(x, y)) \
            and not R.in_lane(x, y, .15) and cls(x, y) in FENCE_OK
    step = .7
    pts, okf = [], []
    u = u0
    while u <= u1 + 1e-6:
        x, y = fcx + tx * u, fcy + ty * u
        good = ok(x, y) and not (abs(u - gate) < gap / 2)
        pts.append((x, y, u)); okf.append(good)
        u += step
    runs, run = [], []
    for (x, y, u), good in zip(pts, okf):
        if good: run.append((x, y, u))
        else:
            if len(run) >= 3: runs.append(run)
            run = []
    if len(run) >= 3: runs.append(run)
    for run in runs:
        _fence(m, run, r)
    # ---- worn path: gate to the front door
    gx, gy = fcx + tx * gate, fcy + ty * gate
    dx, dy = mid.x - gx, mid.y - gy
    dl = math.hypot(dx, dy)
    if dl > 1.2:
        dx, dy = dx / dl, dy / dl
        px, py = -dy, dx
        hw = .62
        quad = Polygon([(gx + px * hw, gy + py * hw), (gx - px * hw, gy - py * hw),
                        (mid.x - px * hw, mid.y - py * hw), (mid.x + px * hw, mid.y + py * hw)])
        for gcls, dz in (("pavement", .145), ("path_paved", .145), ("carriageway", .04), ("grass", .085), ("yard", .085), ("bare", .035), ("industrial", .035)):
            gg = unary_union([s for k, s in items if k == gcls])
            piece = quad.intersection(gg)
            if piece.is_empty or piece.area < .4: continue
            m.drape("soil", piece, dz, 2, color=SOIL)
        _garden(m, (gx, gy), (tx, ty), (nx, ny), mid, poly, cls, r, ok)


def _fence(m, run, r):
    """one straight fence run: [(x, y, u), ...] along the plot line"""
    kind = r.random()
    solid = kind < .38                                # low plastered wall
    half = kind >= .82                                # wall + two wire lines
    zmin = min(ground(x, y) for x, y, _ in run)
    if solid or half:
        top = max(ground(x, y) for x, y, _ in run) + (.72 if not solid else .72)
        bot = min(zmin - .25, min(ground(x, y) for x, y, _ in run) - .25)
        for i in range(len(run) - 1):
            x0, y0, u0 = run[i]; x1, y1, u1 = run[i + 1]
            L = math.hypot(x1 - x0, y1 - y0); a = math.degrees(math.atan2(y1 - y0, x1 - x0))
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            zt = max(ground(x0, y0), ground(x1, y1)) + .72
            zb = min(zmin - .25, min(ground(x0, y0), ground(x1, y1)) - .25)
            m.box("plaster", (cx, cy, (zt + zb) / 2), (L + .02, .16, zt - zb), rot=a, color=r.choice(WALLC))
            m.box("concrete", (cx, cy, zt + .045), (L + .02, .24, .09), rot=a, color=CAPC)   # cap stone
        if half:
            for hgt in (1.0, 1.32):
                for i in range(len(run) - 1):
                    x0, y0, u0 = run[i]; x1, y1, u1 = run[i + 1]
                    L = math.hypot(x1 - x0, y1 - y0); a = math.degrees(math.atan2(y1 - y0, x1 - x0))
                    z = max(ground(x0, y0), ground(x1, y1)) + hgt
                    m.box("metal", ((x0 + x1) / 2, (y0 + y1) / 2, z), (L, .03, .03), rot=a, color=WIRE)
        return
    posts = run[::max(1, round(2.4 / .7))]
    if posts[-1] is not run[-1]: posts.append(run[-1])
    for x, y, _ in posts:
        z0 = ground(x, y)
        m.box("concrete", (x, y, z0 + .5), (.09, .09, 1.4), color=POST)
    for i in range(len(posts) - 1):
        x0, y0, _ = posts[i]; x1, y1, _ = posts[i + 1]
        L = math.hypot(x1 - x0, y1 - y0); a = math.degrees(math.atan2(y1 - y0, x1 - x0))
        for hgt in (.5, .9, 1.28):
            z = max(ground(x0, y0), ground(x1, y1)) + hgt
            m.box("metal", ((x0 + x1) / 2, (y0 + y1) / 2, z), (L, .025, .025), rot=a, color=WIRE)


def _garden(m, gate, t, n, mid, poly, cls, r, ok):
    """a couple of small things in the plot, behind the fence line; ok(x, y) = free ground"""
    cx, cy = poly.centroid.x, poly.centroid.y
    # clothes line between two posts, on the far side of the house from the street
    bx, by = cx - n[0] * 4.5, cy - n[1] * 4.5
    if r.random() < .55:
        hx, hy = t[0] * 3.0, t[1] * 3.0
        if ok(bx - hx, by - hy) and ok(bx + hx, by + hy) and ok(bx, by):
            za = ground(bx - hx, by - hy); zb = ground(bx + hx, by + hy)
            m.box("metal", (bx - hx, by - hy, za + .9), (.05, .05, 1.8), color="#7d8083")
            m.box("metal", (bx + hx, by + hy, zb + .9), (.05, .05, 1.8), color="#7d8083")
            z = max(za, zb) + 1.72
            m.box("metal", (bx, by, z), (6.0, .02, .02), rot=math.degrees(math.atan2(t[1], t[0])), color="#8a8d90")
    # wood pile against the side of the house
    if r.random() < .5:
        sx, sy = cx + t[0] * (poly.bounds[2] - poly.bounds[0]) / 2 * .8, cy + t[1] * (poly.bounds[3] - poly.bounds[1]) / 2 * .8
        if ok(sx - .7, sy - .7) and ok(sx + .7, sy + .7):
            z0 = ground(sx, sy)
            m.box("wood", (sx, sy, z0 + .28), (1.3, .8, .56), rot=math.degrees(math.atan2(n[1], n[0])) + 90, color=WOOD)
    # vegetable plot
    if r.random() < .4:
        vx, vy = cx + n[0] * 5.5, cy + n[1] * 5.5
        if ok(vx - 1.6, vy - 1.1) and ok(vx + 1.6, vy + 1.1):
            m.drape("soil", shapely.box(vx - 1.6, vy - 1.1, vx + 1.6, vy + 1.1), .09, 2, color="#7c6a4e")


def place(cell):
    if cell != CELL: return
    r = rng(CELL, "props")
    sf = surfaces(cell)
    items = [(k, g) for k, g in sf.items() if g is not None]
    def cls(x, y):
        pt = Point(x, y)
        for k, g in items:
            if shapely.covers(g, pt): return k
        return None
    def z(x, y):
        c = cls(x, y)
        return float(ground(x, y)) + (.13 if c in ("pavement", "path_paved") else .06 if c in ("grass", "yard", "wood") else .02)
    # a bench by the bus stop on the boulevard, facing the road
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != CELL: continue
        for dx, dy in ((2.5, -2.0), (-2.5, 2.0), (3.0, 1.5)):
            x, y = p["x"] + dx, p["y"] + dy
            if cls(x, y) in ("grass", "yard") and not R.in_lane(x, y, .4) and BOX.contains(Point(x, y)):
                yield "furniture/bench", x, y, z(x, y), math.degrees(math.atan2(p["y"] - y, p["x"] - x)), 1.0
                break
    # a few bags and a block where the warehouse folk dump things
    for x, y in ((-1652, 918), (-1636, 953), (-1646, 940)):
        if cls(x, y) in ("yard", "industrial", "bare", "grass") and not R.in_lane(x, y, .4) and BOX.contains(Point(x, y)):
            if r.random() < .8: yield "furniture/trashbag", x, y, z(x, y), r.uniform(0, 360), r.uniform(.8, 1.1)
            else: yield "furniture/block", x, y, z(x, y), r.uniform(0, 180), 1.0