"""c-5_15 - the south edge of ж.к. Овча купел 1: two Бс-69 panel slabs on бул. Президент
Линкълн, the shopping strip and garage/service yards behind it, and the tail of the old
Ovcha kupel village on ул. 736-та / Барите.

Hand details the generic modules leave empty:
  - a paved footway along the shop frontages, bollards in the gaps between parked cars,
    benches, a row of cars parked parallel where people park in Sofia;
  - worn dirt paths: garage yards, village house drives, the path into the tree grove
    by Барите;
  - clothes lines in the village gardens.

Everything that stands up is placed only on ground verified free of the carriageway
lane and of building footprints, using the same masks the checker uses.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as SBox
from ks import D, ground, rng
from ks import roads as R

# the four gate points into the service yards (must stay clear)
GATES = [(-2644.9, 1454.7), (-2670.5, 1455.1), (-2610.0, 1460.3), (-2611.8, 1456.5)]


# ------------------------------------------------------------------ helpers
def _masks(cell):
    """The lane and building polygons the checker uses, prepared for fast queries."""
    bx = D.cells[cell]["bounds"]; near = shapely.box(*bx).buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                              and R.line(r).intersects(near)] or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)] or [shapely.Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(hs)
    return lane, hs


def _ok(lane, hs, x, y, ml=.45, mb=.5):
    """True where nothing is built and no car drives, with margins."""
    p = Point(x, y)
    return lane.distance(p) > ml and hs.distance(p) > mb


def _shop_fronts(lane, hs):
    """(minx, maxx, front_y) of the shop-row buildings facing бул. Президент Линкълн."""
    out = []
    for b in D.buildings:
        if b["cell"] != "c-5_15": continue
        x0, y0, x1, y1 = b.poly().bounds
        if y1 > 1450 and y0 < 1462 and x1 > -2745 and x0 < -2600:
            out.append((x0, x1, y0))
    return out


def _sidewalks(lane, hs):
    """Paved footway band in front of each shop, cut back off the carriageway."""
    bands = []
    for x0, x1, fy in _shop_fronts(lane, hs):
        g = SBox(x0, fy - 2.4, x1, fy - .3).difference(lane.buffer(.3)).difference(hs.buffer(.15))
        for q in (g.geoms if g.geom_type.startswith("Multi") else [g]):
            if q.geom_type == "Polygon" and q.area > 4:
                bands.append(q)
    return bands


def _path(m, pts, w=1.5, dz=.035):
    """A worn dirt path: soil draped along a line buffer."""
    m.drape("soil", LineString(pts).buffer(w / 2, cap_style=2, join_style=2), dz, 2)


def _clothesline(m, x, y, ang, ln=4.0, n=3):
    """Two wooden posts, a wire and a few pieces of laundry, in a village garden."""
    a = math.radians(ang)
    ux, uy, px, py = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
    z = ground(x, y)
    for s in (-.5, .5):
        bx, by = x + ux * ln * s, y + uy * ln * s
        m.box("wood", (bx, by, z + 1.05), (.08, .08, 2.1), math.degrees(a) + 90, "#7d6a52")
    m.tube("metal", [[x - ux * ln / 2, y - uy * ln / 2, z + 2.0], [x + ux * ln / 2, y + uy * ln / 2, z + 2.0]], .012, 4, "#b9b9b9")
    r = rng(round(x, 1), round(y, 1), "laundry")
    for i in range(n):
        u = -ln / 2 + ln * (i + 1) / (n + 1) + r.uniform(-.3, .3)
        cx, cy = x + ux * u, y + uy * u
        w = r.uniform(.5, .85); h = r.uniform(.7, 1.15)
        m.quad("fabric",
               [cx - px * w / 2, cy - py * w / 2, z + 1.98],
               [cx + px * w / 2, cy + py * w / 2, z + 1.98],
               [cx + px * w / 2 + r.uniform(-.06, .06), cy + py * w / 2, z + 1.98 - h],
               [cx - px * w / 2 + r.uniform(-.06, .06), cy - py * w / 2, z + 1.98 - h],
               r.choice(["#c8c2b4", "#7c8894", "#b0563e", "#d9d2c0", "#5f7488", "#c9a26a", "#8896a8"]))


def _line_span_ok(lane, hs, x, y, ang, ln, ml=.45, mb=.55):
    """Every point a clothes line occupies: both posts, the wire, the hanging laundry."""
    a = math.radians(ang)
    ux, uy, px, py = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
    pts = [(x + ux * ln * s, y + uy * ln * s) for s in (-.5, .5)]
    for u in (-ln / 3, 0, ln / 3):
        for v in (-.55, .55):
            pts.append((x + ux * u + px * v, y + uy * u + py * v))
    return all(_ok(lane, hs, qx, qy, ml, mb) for qx, qy in pts)


def _line_spots(lane, hs, n=3):
    """Deterministic scan of the village gardens for clothes-line positions."""
    cands = []
    x = -2772.0
    while x <= -2702.0:
        y = 1574.0
        while y <= 1597.0:
            for ang in (0, 90):
                if _line_span_ok(lane, hs, x, y, ang, 4.0):
                    cands.append((x, y, ang))
            y += 1.5
        x += 1.5
    rng("c-5_15", "lines").shuffle(cands)
    out = []
    for c in cands:
        if all(math.dist(c[:2], o[:2]) >= 13 for o in out):
            out.append(c)
        if len(out) == n: break
    return out


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod: return                                   # lod 1+: nothing, the props carry it
    lane, hs = _masks(cell)

    # ---- paved footway along the shop frontages
    for g in _sidewalks(lane, hs):
        m.drape("paving", g, .13, 2)

    # ---- worn dirt paths -------------------------------------------------
    # garage / service yards behind the shops
    _path(m, [(-2736, 1527.5), (-2734.5, 1531), (-2733.2, 1536.2)], 1.8)
    _path(m, [(-2742, 1523.5), (-2736, 1528), (-2733.4, 1534)], 1.5)
    _path(m, [(-2618.5, 1471), (-2615, 1478), (-2610, 1490), (-2606, 1500)], 1.5)
    # village: house drives off 736-та / Барите (north side houses)
    _path(m, [(-2748.5, 1562.5), (-2748.5, 1556), (-2748.3, 1554.2)], 1.6)
    _path(m, [(-2734.5, 1564.5), (-2734.5, 1558.5), (-2734.3, 1557)], 1.6)
    _path(m, [(-2716, 1565.5), (-2716, 1563)], 1.6)
    _path(m, [(-2767.5, 1553.5), (-2767.5, 1552.2)], 1.6)
    # the worn path into the tree grove by Барите
    _path(m, [(-2755, 1550), (-2765, 1546.5), (-2775, 1543.5), (-2788, 1540.5), (-2797, 1541)], 1.4)
    _path(m, [(-2775, 1543.5), (-2772, 1533), (-2766, 1524)], 1.2)

    # ---- clothes lines in the village gardens (verified free ground) -----
    for x, y, ang in _line_spots(lane, hs):
        _clothesline(m, x, y, ang, 4.0, 3)


# ------------------------------------------------------------------ props
def place(cell):
    lane, hs = _masks(cell)
    r = rng("c-5_15", "props")
    walks = _sidewalks(lane, hs)

    # ---- a row of cars parked parallel in front of the shops:
    #      on the dirt verge between the carriageway and the footway
    cars = []
    x = -2740.0
    while x <= -2604.0:
        if r.random() < .35 or any(abs(x - cx) < 5.0 for cx, _ in cars):
            x += 2.6; continue
        yc = None
        y = 1450.6
        while y <= 1458.0:
            rect = SBox(x - 2.2, y - .95, x + 2.2, y + .95)
            if not rect.intersects(lane) and not rect.intersects(hs) \
               and all(not rect.intersects(w) for w in walks) \
               and all(not rect.intersects(SBox(gx - 2, gy - 2, gx + 2, gy + 2)) for gx, gy in GATES):
                yc = y; break
            y += .22
        if yc is not None:
            cars.append((x, yc))
            rr = rng(round(x, 1), 5, "plaza")
            yield "vehicles/" + rr.choice(["punto", "compact", "hatch", "hatch5", "logan", "suzuki", "saloon", "wagon", "vaz", "minivan"]), \
                x, yc, ground(x, yc), rr.choice([0, 180]), 1.0
        x += 2.6

    # ---- bollards: a straight line along the kerb edge of each footway segment,
    #      only where no car is parked in front of it
    BENCH_YS = (-2709.0, -2703.0, -2697.5)
    for w in walks:
        x0, y0, x1, y1 = w.bounds
        if x1 - x0 < 6: continue
        y = y0 + .45
        x = x0 + 1.5
        while x <= x1 - 1.0:
            if any(abs(x - gx) < 3.0 for gx, gy in GATES): x += 3.0; continue
            if any(abs(x - bx) < 2.0 for bx in BENCH_YS) and y > 1456: x += 3.0; continue
            if _ok(lane, hs, x, y, .55, .5) and not any(
                    SBox(cx - 2.2, cy - .95, cx + 2.2, cy + .95).distance(Point(x, y)) < 1.2 for cx, cy in cars):
                yield "furniture/bollard", x, y, ground(x, y) + .13, 0, 1.0
            x += 3.0

    # ---- benches on the footway in front of the retail pavilion,
    #      and by the bus stop across the boulevard
    for x in (-2709.0, -2703.0, -2697.5):
        if _ok(lane, hs, x, 1457.5, .8, .7):
            yield "furniture/bench_iron", x, 1457.5, ground(x, 1457.5) + .13, 180, 1.0
    for x, y, rot in ((-2745.5, 1433.5, 0), (-2735.5, 1451.3, 180)):
        if _ok(lane, hs, x, y, .6, .7) and not any(SBox(cx - 2.2, cy - .95, cx + 2.2, cy + .95).distance(Point(x, y)) < 1.0 for cx, cy in cars):
            yield "furniture/bench_iron", x, y, ground(x, y) + .13, rot, 1.0
    for x, y in ((-2738.5, 1432.5), (-2730.5, 1452.0), (-2744.5, 1433.0)):
        if _ok(lane, hs, x, y, .6, .7) and not any(SBox(cx - 2.2, cy - .95, cx + 2.2, cy + .95).distance(Point(x, y)) < 1.0 for cx, cy in cars):
            yield "furniture/bin_steel", x, y, ground(x, y) + .13, r.uniform(0, 90), 1.0

    # ---- benches under the trees of the grove by Барите, one picnic table
    for x, y, rot in ((-2777.5, 1541.5, 200), (-2759, 1529.5, 120), (-2789.5, 1537.5, 250)):
        if _ok(lane, hs, x, y, 1.0, 1.0):
            yield "furniture/bench_iron", x, y, ground(x, y) + .06, rot, 1.0
    if _ok(lane, hs, -2771, 1546.5, 1.0, 1.0):
        yield "furniture/picnic_table", -2771, 1546.5, ground(-2771, 1546.5) + .06, 30, 1.0