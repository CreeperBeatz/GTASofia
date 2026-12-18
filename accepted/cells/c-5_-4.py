"""Ground details of c-5_-4: the Панорама Бояна estate (five 1980s blocks) between the
Добри Божилов and Иван Багрянов roads, with the 2010 Добри Божилов 40 at the west end and
a handful of village houses on the cell corners.

build(): a paved slab walk from every block door (from main_edge()) to the nearest road,
clipped to the ground that is not carriageway or building; a small playground in the yard
between бл. 7/8/3; a transformer kiosk on the grass; village yard details (woodpiles,
plots, a clothes line, garden fence) at the houses on the corners.
place(): a bench + bin by every block door, bike racks, the playground equipment,
parked cars along Добри Божилов and the NS road, shrubs.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

CELL = "c-5_-4"

BLOCKS = ("w174497846", "w174497759", "w174497757", "w174497779", "w174497875", "w174497798", "w174497813", "w174497807")
VILLAGE = ("w174497824", "w430872249", "w430872247", "w170845203")
WALK_W = 2.2          # paved slab walk width
WALK_DZ = 0.10        # over yard/grass (0.06), just under the pavement (0.13)
WALK_COL = "#ddd8ca"
PLAY = (-2694., -2275.)
TRANSF = (-2741., -2266.)
CL_H = 2.2
CLOTH = ("#d9d5c9", "#9fb2bd", "#c4ae97")
WOOD = "#7d6a4e"
SOIL = "#c6cdd6"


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
    """(point 1 m out from the street-facing edge, outward normal, tangent)"""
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
    """door -> 6 m stub -> nearest road, clipped to walkable ground, draped as slabs"""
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
    for t in r.sample(np.linspace(.15, .85, 5).tolist(), r.randint(1, 3)):
        wdt, lng = r.uniform(.5, .75), r.uniform(.55, .8)
        col = r.choice(CLOTH)
        a = (p[0] + dx * t, p[1] + dy * t, zp + (zq - zp) * t + CL_H - .16 * math.sin(math.pi * t) - .02)
        b = (a[0] + ux * wdt, a[1] + uy * wdt, a[2])
        m.quad("fabric", a, b, (b[0], b[1], b[2] - lng), (a[0], a[1], a[2] - lng), col)
        m.quad("fabric", (a[0], a[1], a[2] - lng), (b[0], b[1], b[2] - lng), b, a, col)


def _plot(m, x, y, ang, r):
    """a small vegetable plot: soil inside a low wooden frame"""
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
    # ---- paved walks from every block door to the nearest road
    for bid in BLOCKS:
        door, nrm, _ = _door(bid)
        _walk(m, door, nrm, free)
    # ---- village yard details at the houses on the cell corners
    sf = surfaces(CELL)
    gy = sf.get("yard")
    cb = cell_box(CELL).buffer(-3)
    for bid in VILLAGE:
        rh = rng(bid, "yard")
        b = D.by_id[bid]
        hx, hy = b["centre"]
        if rh.random() < .35: continue
        for _ in range(6):
            a = rh.uniform(0, 2 * math.pi); dist = rh.uniform(4.5, 8.)
            x, y = hx + math.cos(a) * dist, hy + math.sin(a) * dist
            if not cb.covers(Point(x, y)): continue
            if gy is None or not gy.covers(Point(x, y)): continue
            if not _clear(x, y, 2.5): continue
            break
        else:
            continue
        what = rh.random()
        if what < .4: _woodpile(m, x, y, rh.uniform(0, 180), rh)
        elif what < .75: _plot(m, x, y, rh.uniform(0, 180), rh)
        else:
            qx, qy = x + rh.uniform(-4, 4), y + rh.uniform(-4, 4)
            if all(_clear(x + (qx - x) * t, y + (qy - y) * t, .7) for t in (0., .25, .5, .75, 1.)):
                _clothesline(m, (x, y), (qx, qy), rh, lod)
            else:
                _woodpile(m, x, y, rh.uniform(0, 180), rh)
    # ---- the garden fence east of Добри Божилов-side house (w174497824)
    _fence(m, (-2770, -2390), (-2770, -2401), rng(CELL, "f1"))
    _fence(m, (-2770, -2401), (-2776.5, -2401), rng(CELL, "f2"))
    if lod: return
    # ---- small playground in the yard between бл. 7 / 8 / 3
    px, py = PLAY
    t = np.linspace(0, 2 * math.pi, 12, endpoint=False)
    ring = [(px + 3.4 * math.cos(a), py + 2.6 * math.sin(a)) for a in t]
    m.drape("sand", Polygon(ring), .09, 2, "#d8d0bd")
    # ---- transformer kiosk on the grass west of бл. 7
    x, y = TRANSF
    z = ground(x, y)
    m.box("concrete", (x, y, z + 1.0), (1.9, 1.3, 2.0), 15, "#b7b3a8")
    m.box("metal_dark", (x + .96, y + .26, z + .95), (.06, .8, 1.7), 15, "#565a58")
    m.box("concrete", (x, y, z + .06), (2.3, 1.7, .12), 15, "#a9a59a")


def place(cell):
    if cell != CELL: return
    g = ground
    Z = .06
    # ---- bench + bin by every block door, two bike racks
    for i, bid in enumerate(BLOCKS):
        door, nrm, tan = _door(bid)
        bx, by = door[0] + tan[0] * 3.2 - nrm[0] * .6, door[1] + tan[1] * 3.2 - nrm[1] * .6
        rot = math.degrees(math.atan2(nrm[1], nrm[0]))
        yield "furniture/bench", bx, by, g(bx, by) + Z, rot, 1.0
        cx, cy = door[0] - tan[0] * 1.8 - nrm[0] * .7, door[1] - tan[1] * 1.8 - nrm[1] * .7
        yield "furniture/bin_steel", cx, cy, g(cx, cy) + Z, 0., 1.0
    for x, y, rot in ((-2675., -2234.5, 0.), (-2674.5, -2258.5, 90.)):
        yield "furniture/bike_rack", x, y, g(x, y) + Z, rot, 1.0
    # ---- playground
    px, py = PLAY
    zp = g(px, py) + .09
    yield "furniture/swing", px - 1.4, py - .6, zp, 30., 1.0
    yield "furniture/slide", px + 1.6, py + .7, zp, 210., 1.0
    yield "furniture/bench", px + 2.2, py - 1.8, g(px + 2.2, py - 1.8) + Z, 335., 1.0
    yield "furniture/bin_steel", px - 2.4, py + 1.6, g(px - 2.4, py + 1.6) + Z, 0., 1.0
    # ---- cars along Добри Божилов (south curb) and the NS road (east curb)
    for x, y, rot, k in ((-2684.4, -2229.1, 170., "hatch"), (-2676.4, -2227.6, 170., "punto"),
                         (-2668.4, -2226.2, 170., "logan"), (-2650.5, -2223., 168., "compact"),
                         (-2640.5, -2221.5, 168., "wagon"), (-2623., -2280., 87., "saloon"),
                         (-2623.5, -2272., 87., "hatch5"), (-2624.1, -2264., 88., "suzuki")):
        yield "vehicles/" + k, x, y, g(x, y) + .02, rot, 1.0
    yield "vehicles/compact", -2772., -2394., g(-2772, -2394.) + .02, 95., 1.0
    # ---- shrubs along the walks and the playground
    for x, y, s in ((-2698.5, -2270.5, .9), (-2690., -2278.5, .85), (-2706., -2271., 1.0),
                    (-2646., -2227., .9), (-2660., -2230., .85), (-2630., -2258.5, .9),
                    (-2737.5, -2263.5, .9), (-2744.5, -2269., .8)):
        yield "trees/shrub", x, y, g(x, y) + Z, 0., s