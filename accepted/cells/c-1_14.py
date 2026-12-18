"""c-1_14 (Ovcha kupel north): the quiet half - low houses with gardens along the winding
ул. Кърпикожух and 748-ра, a belt of sheds and warehouses on the west (the big one at the
corner of the cell), one 7-flavour modern block and a half-built house on the east, wood and
grass to the north-west. Details: plot fences with a gate and a worn path per house, gravel
aprons at the warehouses and sheds, a bench where the footway leaves the houses for the
wood, trash bags at the shed doors. lod 1 draws nothing."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-1_14"
_b = cell_box(CELL).bounds
BX = _b
BOX = shapely.box(_b[0] + 2.5, _b[1] + 2.5, _b[2] - 2.5, _b[3] - 2.5)

RESK = ("house", "detached", "semidetached_house", "bungalow")
ROADY = ("primary", "secondary", "tertiary", "residential", "unclassified", "living_street", "service")
FENCE_OK = ("grass", "yard", "bare", "industrial", "soil", "dirt")
OPEN_G = ("yard", "bare", "industrial", "grass", "soil", "dirt")
POST = "#a29e94"
WIRE = "#55585b"
WALLC = ("#cfc8b8", "#d8d2c2", "#c4bdac", "#d3c9ae")
CAPC = "#b3aea2"
SOIL = "#8a7355"
GRAVEL = "#a8a49a"
WOOD = "#6b4a33"
APRONS = ("w447086354", "w447086330", "w447086331", "w997190128",
          "w447086386", "w447086403", "w447086365", "w447086359")
BENCHES = ((-1850, 1339), (-1845, 1322), (-1826, 1296))


def _near():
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
        elif k == "yes" and b["levels"] <= 2 and b["area"] < 200: out.append(b)
        elif k == "apartments" and b["levels"] <= 3: out.append(b)
    return out


def _classer(sf):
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
    freeg = unary_union([g for k, g in items if k in OPEN_G])
    shapely.prepare(freeg)
    roads = _near()
    r = rng(CELL, "plots")
    for b in _houses():
        try: _plot(m, b, roads, hs, pav, items, cls, r)
        except Exception: continue
    _aprons(m, APRONS, hs, freeg, r)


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
    if d > 42: return
    w = float(rd.get("width") or 6)
    loc = shapely.line_locate_point(g, q)
    p_a = shapely.line_interpolate_point(g, max(0, loc - 1.0)); p_b = shapely.line_interpolate_point(g, min(g.length, loc + 1.0))
    t = shapely.LineString([p_a, p_b])
    tx, ty = shapely.get_coordinates(t)[1] - shapely.get_coordinates(t)[0]
    L = math.hypot(tx, ty) or 1.0; tx, ty = tx / L, ty / L
    nx, ny = -ty, tx
    if (mid.x - q.x) * nx + (mid.y - q.y) * ny < 0: nx, ny = -nx, -ny
    off = w / 2 + 2.3 + r.uniform(-.3, .6)
    fcx, fcy = q.x + nx * off, q.y + ny * off
    us = [(x - q.x) * tx + (y - q.y) * ty for x, y in poly.exterior.coords]
    u0, u1 = min(us) - 1.0, max(us) + 1.0
    if u1 - u0 > 34: return
    cu = (poly.centroid.x - q.x) * tx + (poly.centroid.y - q.y) * ty
    gate = r.uniform(cu - 2.0, cu + 2.0)
    gap = 3.0 + r.uniform(0, .8)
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
    kind = r.random()
    solid = kind < .38
    half = kind >= .82
    zmin = min(ground(x, y) for x, y, _ in run)
    if solid or half:
        for i in range(len(run) - 1):
            x0, y0, u0 = run[i]; x1, y1, u1 = run[i + 1]
            L = math.hypot(x1 - x0, y1 - y0); a = math.degrees(math.atan2(y1 - y0, x1 - x0))
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            zt = max(ground(x0, y0), ground(x1, y1)) + .72
            zb = min(zmin - .25, min(ground(x0, y0), ground(x1, y1)) - .25)
            m.box("plaster", (cx, cy, (zt + zb) / 2), (L + .02, .16, zt - zb), rot=a, color=r.choice(WALLC))
            m.box("concrete", (cx, cy, zt + .045), (L + .02, .24, .09), rot=a, color=CAPC)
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
    cx, cy = poly.centroid.x, poly.centroid.y
    bx, by = cx - n[0] * 4.5, cy - n[1] * 4.5
    if r.random() < .55:
        hx, hy = t[0] * 3.0, t[1] * 3.0
        if ok(bx - hx, by - hy) and ok(bx + hx, by + hy) and ok(bx, by):
            za = ground(bx - hx, by - hy); zb = ground(bx + hx, by + hy)
            m.box("metal", (bx - hx, by - hy, za + .9), (.05, .05, 1.8), color="#7d8083")
            m.box("metal", (bx + hx, by + hy, zb + .9), (.05, .05, 1.8), color="#7d8083")
            z = max(za, zb) + 1.72
            m.box("metal", (bx, by, z), (6.0, .02, .02), rot=math.degrees(math.atan2(t[1], t[0])), color="#63666a")
    if r.random() < .5:
        sx, sy = cx + t[0] * (poly.bounds[2] - poly.bounds[0]) / 2 * .8, cy + t[1] * (poly.bounds[3] - poly.bounds[1]) / 2 * .8
        a = math.radians(math.degrees(math.atan2(n[1], n[0])) + 90)
        ca, sa = math.cos(a), math.sin(a)
        ex, ey = ca * .78, sa * .78
        fx, fy = -sa * .55, ca * .55
        corners = [(sx + ex + fx, sy + ey + fy), (sx + ex - fx, sy + ey - fy),
                   (sx - ex + fx, sy - ey + fy), (sx - ex - fx, sy - ey - fy)]
        if all(ok(x, y) for x, y in corners):
            z0 = ground(sx, sy)
            m.box("wood", (sx, sy, z0 + .28), (1.3, .8, .56), rot=math.degrees(a), color=WOOD)
    if r.random() < .45:
        vx, vy = cx + n[0] * 5.5, cy + n[1] * 5.5
        if ok(vx - 1.6, vy - 1.1) and ok(vx + 1.6, vy + 1.1) and ok(vx - 1.6, vy + 1.1) and ok(vx + 1.6, vy - 1.1):
            m.drape("soil", shapely.box(vx - 1.6, vy - 1.1, vx + 1.6, vy + 1.1), .09, 2, color="#7c6a4e")


def _aprons(m, ids, hs, freeg, r):
    for gid in ids:
        b = D.by_id.get(gid)
        if b is None or b["cell"] != CELL: continue
        p = b.poly()
        apron = p.buffer(3.2, cap_style=2).difference(hs).intersection(freeg)
        if apron.is_empty or apron.area < 6: continue
        geoms = list(apron.geoms) if apron.geom_type in ("MultiPolygon", "GeometryCollection") else [apron]
        for pc in geoms:
            if pc.is_empty or pc.geom_type != "Polygon" or pc.area < 6: continue
            good = True
            for x, y in shapely.get_coordinates(pc.exterior)[::3]:
                if not (BOX.contains(Point(x, y)) and not R.in_lane(x, y, .3)):
                    good = False; break
            if not good: continue
            m.drape("gravel", pc, .035, 2, color=GRAVEL)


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
    def free(x, y, margin=.5):
        return BOX.contains(Point(x, y)) and not R.in_lane(x, y, margin) and cls(x, y) in ("yard", "industrial", "bare", "grass", "parking", "soil", "dirt", "pavement")
    def free_car(x, y):                                     # cars never on the pavement: yard / shoulder / bare ground
        return BOX.contains(Point(x, y)) and not R.in_lane(x, y, .8) and cls(x, y) in ("yard", "industrial", "bare", "grass", "parking", "soil", "dirt")
    # cars on the shoulder of Кърпикожух and 748-ра, in the plots
    for x, y, rot, name in ((-1888, 1240, -20, "punto"), (-1858, 1229, -20, "compact"),
                            (-1833, 1293, 105, "logan"), (-1842, 1302, 105, "hatch5"),
                            (-1916, 1266, 75, "wagon"), (-1905, 1252, 75, "vaz"),
                            (-1862, 1264, 100, "hatch")):
        if free_car(x, y):
            yield "vehicles/" + name, x, y, z(x, y), rot + r.uniform(-4, 4), 1.0
    # vans and a tractor-trailer at the warehouses and sheds
    for x, y, rot in ((-1966, 1212, 90), (-1962, 1218, 90), (-1923, 1231, 0), (-1912, 1240, 0), (-1806, 1272, 0)):
        if free_car(x, y):
            yield "vehicles/ducato", x, y, z(x, y), rot + r.uniform(-5, 5), 1.0
    if free_car(-1970, 1208): yield "vehicles/minivan", -1970, 1208, z(-1970, 1208), 95, 1.0
    # benches where the footway leaves the houses for the wood
    for x, y in BENCHES:
        if cls(x, y) in ("grass", "wood", "yard") and not R.in_lane(x, y, .4):
            yield "furniture/bench", x, y, z(x, y), r.uniform(0, 360), 1.0
    # trash bags and a block at the shed doors
    for x, y in ((-1907, 1252), (-1901, 1310), (-1858, 1219), (-1923, 1222)):
        if free(x, y, .4):
            if r.random() < .8: yield "furniture/trashbag", x, y, z(x, y), r.uniform(0, 360), r.uniform(.8, 1.1)
            else: yield "furniture/block", x, y, z(x, y), r.uniform(0, 180), 1.0