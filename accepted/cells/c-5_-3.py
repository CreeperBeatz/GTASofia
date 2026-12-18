"""Ground details of c-5_-3: the Дрян estate (small 1980s blocks between Дрян and
Лиляна Барева) and the village-house lanes of Планинец / Прохлада on the west slope.

build(): paved slab walks from every block door (main_edge) to the nearest road, clipped
to walkable ground; the paved corner plaza at Дрян x Лиляна Барева; a small playground on
the yard by Дрян 9В; a transformer kiosk; village yard details (woodpiles, plots, clothes
lines) and post-and-wire garden fences along the lanes.
place(): benches + bins at 9В / 17 / 13 / 6 and the corner, playground equipment,
parked cars at the curbs, shrubs.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

CELL = "c-5_-3"

BLOCKS = ("w1174569013", "w1174569014", "w1174569012", "w1174569011", "w170844949",
          "w170845112", "w170845154", "w170844956", "w170844937", "w427686607",
          "w170845172", "w427686612", "w170845167")
VILLAGE = ("w174497852", "w170845074", "m1737517836", "w170845056", "w170845170",
           "w170844926", "w427686608", "w427689546", "w427689554", "w170845012",
           "w170845162", "w170844964", "w170845183")
WALK_W = 2.0
WALK_DZ = 0.10
WALK_COL = "#ddd8ca"
PLAZA = (-2633., -2089.5)
PLAY = (-2645., -2084.5)
TRANSF = (-2633., -2064.)
CL_H = 2.2
CLOTH = ("#d9d5c9", "#9fb2bd", "#c4ae97", "#8d979f")
WOOD = "#7d6a4e"


def _gz(dz):
    return lambda xs, ys: ground(xs, ys) + dz


def _haz():
    """the checker's own lane and building polygons around this cell"""
    bx = D.cells[CELL]["bounds"]
    near = shapely.box(*bx).buffer(30)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in RO.drivable() if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)])
    return lane, [b.poly() for b in D.buildings if b.poly().intersects(near)]


_HAZ = None


def _clear(x, y, r=0.0):
    """r = radius of the thing standing here: keep it out of the lanes and r+0.5 m clear of buildings"""
    global _HAZ
    if _HAZ is None: _HAZ = _haz()
    lane, blds = _HAZ
    p = Point(x, y)
    for q in blds:
        if q.distance(p) < r + .5: return False
    return not lane.contains(p) and lane.distance(p) >= r + .2


def _door(bid):
    b = D.by_id[bid]
    e = b.main_edge()
    ring = b["ring"]
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    nx, ny = e["normal"]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    return (mx + nx * .9, my + ny * .9), (nx, ny), (-ny, nx)


def _nearest_road(p):
    best = None
    for r in D.in_cell("roads", CELL):
        ln = LineString(r["pts"])
        d = ln.distance(Point(p))
        if best is None or d < best[0]:
            q = ln.interpolate(ln.project(Point(p)))
            best = (d, (q.x, q.y))
    return best


def _free():
    sf = surfaces(CELL)
    keep = ("yard", "grass", "wood", "bare", "pavement", "path_paved", "path_unpaved", "parking", "industrial", "flowerbed", "playground", "pitch")
    skip = ("carriageway", "building", "cut", "tram_bed", "water", "steps", "cycleway")
    g = shapely.union_all([sf[k] for k in keep if sf.get(k) is not None and not sf[k].is_empty] or [Polygon()])
    bad = shapely.union_all([sf[k] for k in skip if sf.get(k) is not None and not sf[k].is_empty] or [Polygon()])
    return g.difference(bad).intersection(cell_box(CELL))


def _walk(m, door, nrm, free):
    d, t = _nearest_road(door)
    if d is None or d < 3: return
    tx, ty = door[0] + nrm[0] * 6, door[1] + nrm[1] * 6
    rx, ry = _nearest_road((tx, ty))[1]
    mid = ((tx + rx) / 2, (ty + ry) / 2)
    r = rng(door[0], door[1], "walk")
    pts = [door, (tx + r.uniform(-.6, .6), ty + r.uniform(-.6, .6)),
           (mid[0] + r.uniform(-1.2, 1.2), mid[1] + r.uniform(-1.2, 1.2)), (rx, ry)]
    piece = LineString(pts).buffer(WALK_W / 2, cap_style=2).intersection(free)
    if piece.is_empty: return
    parts = [piece] if piece.geom_type == "Polygon" else list(piece.geoms)
    for q in parts:
        if q.geom_type != "Polygon" or q.area < .8: continue
        m.drape("paving_slab", q, WALK_DZ, 3, WALK_COL)


def _clothesline(m, p, q, r, lod):
    zp, zq = ground(*p), ground(*q)
    for e, z in ((p, zp), (q, zq)):
        m.tube("metal", [(e[0], e[1], z), (e[0], e[1], z + CL_H)], .035, 5, "#6f7476")
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    if L < .5: return
    wire = [(p[0] + dx * t, p[1] + dy * t, zp + (zq - zp) * t + CL_H - .16 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 5)]
    m.tube("metal_dark", wire, .012, 4, "#43464a")
    if lod: return
    ux, uy = dx / L, dy / L
    for t in r.sample(np.linspace(.15, .85, 5).tolist(), r.randint(1, 4)):
        wdt, lng = r.uniform(.5, .8), r.uniform(.55, .85)
        col = r.choice(CLOTH)
        a = (p[0] + dx * t, p[1] + dy * t, zp + (zq - zp) * t + CL_H - .16 * math.sin(math.pi * t) - .02)
        b = (a[0] + ux * wdt, a[1] + uy * wdt, a[2])
        m.quad("fabric", a, b, (b[0], b[1], b[2] - lng), (a[0], a[1], a[2] - lng), col)
        m.quad("fabric", (a[0], a[1], a[2] - lng), (b[0], b[1], b[2] - lng), b, a, col)


def _plot(m, x, y, ang, r):
    w, d = r.uniform(2.2, 3.0), r.uniform(3.0, 4.0)
    ca, sa = math.cos(ang), math.sin(ang)
    ring = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in
            ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    z = ground(x, y)
    m.drape("soil", Polygon(ring), .10, 2, "#b9c2cc")
    for i in range(4):
        a, b = ring[i], ring[(i + 1) % 4]
        m.box("wood", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + .14),
              (math.dist(a, b), .09, .22), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), "#8a785c")


def _woodpile(m, x, y, ang, r):
    L, W, H = r.uniform(1.0, 1.6), .55, r.uniform(.35, .5)
    z = ground(x, y)
    m.box("wood", (x, y, z + H / 2), (L, W, H), ang, WOOD)
    if r.random() < .6:
        m.box("wood", (x + r.uniform(-.2, .2), y, z + H + .14), (L * .7, W * .8, .28), ang + r.uniform(-6, 6), "#8a765a")


def _fence(m, p, q, r):
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    if L < 1.2: return
    n = max(2, round(L / 2.6))
    tops = []
    for i in range(n + 1):
        t = i / n
        x, y = p[0] + dx * t, p[1] + dy * t
        z = ground(x, y)
        hh = 1.15 * r.uniform(.88, 1.06)
        tilt = r.uniform(-.07, .07)
        m.tube("wood", [(x, y, z), (x + tilt, y - tilt, z + hh)], .05, 5, "#6f6350")
        tops.append((x + tilt, y - tilt, z + hh - .05))
    for v in (.92, .5):
        m.tube("metal_dark", [(x, y, z - (1 - v) * .575) for x, y, z in tops], .011, 4, "#4c4a45")


def build(cell, m, lod):
    if cell != CELL: return
    free = _free()
    for bid in BLOCKS:
        door, nrm, _ = _door(bid)
        _walk(m, door, nrm, free)
    # ---- the paved corner plaza at Дрян x Лиляна Барева
    px, py = PLAZA
    t = np.linspace(0, 2 * math.pi, 12, endpoint=False)
    m.drape("paving_slab", Polygon([(px + 3.2 * math.cos(a), py + 2.8 * math.sin(a)) for a in t]), .155, 2, "#d5cfc0")
    # ---- village yard details on the west lanes
    sf = surfaces(CELL)
    gy = shapely.union_all([sf[k] for k in ("yard", "grass", "wood") if sf.get(k) is not None and not sf[k].is_empty])
    shapely.prepare(gy)
    cb = cell_box(CELL).buffer(-3)
    for bid in VILLAGE:
        rh = rng(bid, "yard")
        b = D.by_id[bid]
        hx, hy = b["centre"]
        if rh.random() < .35: continue
        for _ in range(6):
            a = rh.uniform(0, 2 * math.pi); dist = rh.uniform(4.5, 9.)
            x, y = hx + math.cos(a) * dist, hy + math.sin(a) * dist
            if not cb.covers(Point(x, y)): continue
            if not gy.covers(Point(x, y)): continue
            if not _clear(x, y, 2.5): continue
            break
        else:
            continue
        what = rh.random()
        if what < .4: _woodpile(m, x, y, rh.uniform(0, 180), rh)
        elif what < .7: _plot(m, x, y, rh.uniform(0, 180), rh)
        else:
            qx, qy = x + rh.uniform(-5, 5), y + rh.uniform(-5, 5)
            if all(_clear(x + (qx - x) * t, y + (qy - y) * t, .7) for t in (0., .25, .5, .75, 1.)):
                _clothesline(m, (x, y), (qx, qy), rh, lod)
            else:
                _woodpile(m, x, y, rh.uniform(0, 180), rh)
    # ---- garden fences along the lanes
    _fence(m, (-2757, -2057.5), (-2747.5, -2057.5), rng(CELL, "f1"))
    _fence(m, (-2747.3, -2057.5), (-2747.3, -2068), rng(CELL, "f2"))
    _fence(m, (-2740, -2104.8), (-2729, -2104.8), rng(CELL, "f3"))
    _fence(m, (-2719.5, -2090.5), (-2708.5, -2090.5), rng(CELL, "f4"))
    _fence(m, (-2786, -2030.5), (-2775.2, -2030.5), rng(CELL, "f5"))
    if lod: return
    # ---- small playground on the yard by Дрян 9В
    px, py = PLAY
    t = np.linspace(0, 2 * math.pi, 12, endpoint=False)
    m.drape("sand", Polygon([(px + 3.0 * math.cos(a), py + 2.2 * math.sin(a)) for a in t]), .09, 2, "#d8d0bd")
    # ---- transformer kiosk north-west of the 9В block
    x, y = TRANSF
    z = ground(x, y)
    m.box("concrete", (x, y, z + 1.0), (1.9, 1.3, 2.0), 30, "#b7b3a8")
    m.box("metal_dark", (x + .83, y + .48, z + .95), (.06, .8, 1.7), 30, "#565a58")
    m.box("concrete", (x, y, z + .06), (2.3, 1.7, .12), 30, "#a9a59a")


def place(cell):
    if cell != CELL: return
    g = ground
    Z = .06
    # ---- benches and bins at the blocks
    yield "furniture/bench", -2638., -2186.5, g(-2638, -2186.5) + Z, 180., 1.0
    yield "furniture/bin_steel", -2635.5, -2184.5, g(-2635.5, -2184.5) + Z, 0., 1.0
    yield "furniture/bench", -2666.5, -2139., g(-2666.5, -2139.) + Z, 235., 1.0
    yield "furniture/bin_steel", -2663.5, -2136.5, g(-2663.5, -2136.5) + Z, 0., 1.0
    yield "furniture/bench", -2695., -2013., g(-2695, -2013.) + Z, 0., 1.0
    yield "furniture/bin_steel", -2692.5, -2014.5, g(-2692.5, -2014.5) + Z, 0., 1.0
    # ---- the corner plaza
    zp = g(*PLAZA) + .155
    yield "furniture/bench", -2631.8, -2088.2, g(-2631.8, -2088.2) + .155, 225., 1.0
    yield "furniture/bin_steel", -2630.2, -2091., g(-2630.2, -2091.) + .155, 0., 1.0
    # ---- playground by 9В
    px, py = PLAY
    zq = g(px, py) + .09
    yield "furniture/swing", px - 1.5, py - .5, zq, 15., 1.0
    yield "furniture/slide", px + 1.5, py + 1.0, zq, 195., 1.0
    yield "furniture/bench", px - 4.0, py + 2.5, g(px - 4., py + 2.5) + Z, 330., 1.0
    yield "furniture/bin_steel", px - .5, py - 2.0, g(px - .5, py - 2.0) + Z, 0., 1.0
    # ---- cars at the curbs
    for x, y, rot, k in ((-2689.1, -2025.5, 76., "logan"), (-2686.8, -2014.8, 64., "saloon"),
                         (-2657.5, -2186., 92., "punto"), (-2658., -2194., 92., "hatch"),
                         (-2672.7, -2146.8, -57., "compact"), (-2649.7, -2092.2, 188., "wagon"),
                         (-2656.7, -2093.4, 183., "hatch5")):
        yield "vehicles/" + k, x, y, g(x, y) + .02, rot, 1.0
    yield "vehicles/suzuki", -2748., -2090., g(-2748, -2090.) + .02, 35., 1.0
    # ---- shrubs
    for x, y, s in ((-2652., -2179., .9), (-2615., -2180., .85), (-2660.5, -2134., .9),
                    (-2690.5, -2016.5, .9), (-2626., -2078., .85), (-2643.5, -2069.5, .9),
                    (-2628.5, -2093.5, .8), (-2646.5, -2095.5, .9)):
        yield "trees/shrub", x, y, g(x, y) + Z, 0., s