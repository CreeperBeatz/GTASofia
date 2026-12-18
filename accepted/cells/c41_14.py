"""c41_14 (Христо Смирненски – север, изток): the steep green quarter below
Детелин войвода.

build()  worn earth paths from the stair doors of бл. 43 / 43А out towards the
         footpath network on the slope, a path from the pavement to the little
         playground by Болярка, and vegetable plots with clothes lines in the
         yards of the old houses (Детелин войвода 41/41А, Иван Щерев 33,
         Румен войвода 20).
place()  benches under the trees along the slope paths, a bin by the playground
         and by the stair doors below бл. 43А, one container group there too.
Nothing stands in a traffic lane.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, roads, cell_box

# --------------------------------------------------------------- constants
PATH_W = 1.5            # worn earth-path width, m
PATH_DZ = 0.08          # above the terrain; the mown grass sits at 0.06
PATH_STEP = 2.0
GARDEN_L, GARDEN_W = 5.0, 3.0
PLOT_DZ = 0.115
ROW_DZ = 0.145
LINE_H = 1.85
SAG = 0.14
LAUNDRY = ("#c8c2b4", "#7d8ca3", "#a3562e", "#5b6e52", "#d9c9a8")


def _subtract(g, sf, keys):
    for k in keys:
        q = sf.get(k)
        if q is not None and not q.is_empty:
            g = g.difference(q)
    return g


def _no_buildings(cell):
    bx = cell_box(cell).buffer(30)
    g = [b.poly().buffer(-0.3) for b in D.buildings if b.poly().intersects(bx)]
    return shapely.union_all(g) if g else shapely.Point(1e9, 1e9)


def _lanes():
    return shapely.union_all([roads.line(r).buffer(r["width"] / 2 + 0.3, cap_style=2)
                              for r in roads.drivable() if not r["tunnel"] and not r["bridge"]])


def _near(pave, p, d):
    if pave is None or pave.is_empty:
        return False
    return p.distance(nearest_points(p, pave)[1]) <= d


def _paved(sf):
    ks = [k for k in ("pavement", "path_paved", "path_unpaved") if k in sf]
    return shapely.union_all([sf[k] for k in ks]) if ks else None


def _corridor(m, sf, lanes, hs, box, a, b, r, width=PATH_W, step=PATH_STEP):
    """one worn path with a slight wander, kept off asphalt, pavements,
    buildings and lanes"""
    (x0, y0), (x1, y1) = a, b
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 5:
        return
    nx, ny = -dy / L, dx / L
    pts = [a]
    for t in (0.33, 0.66):
        w = r.uniform(-1.5, 1.5) * min(1.0, L / 25)
        pts.append((x0 + dx * t + nx * w, y0 + dy * t + ny * w))
    pts.append(b)
    g = LineString(pts).buffer(width / 2, cap_style=1, join_style=1)
    g = _subtract(g, sf, ("building", "carriageway", "pavement", "path_paved",
                          "path_unpaved", "parking", "playground", "steps", "water", "tram_bed", "wood"))
    g = g.difference(lanes).difference(hs).intersection(box)
    if g.is_empty or g.area < 4:
        return
    m.drape("soil", g, PATH_DZ, step)


def _door(b, e):
    """2D position of a mapped entrance on the building ring"""
    R = b["ring"]
    i = e["edge"] % len(R)
    p0, p1 = R[i], R[(i + 1) % len(R)]
    L = math.dist(p0, p1)
    t = min(1.0, max(0.0, e["at"] / L)) if L else 0.5
    return p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t


def _paths(cell, m, step, lanes, hs, box):
    sf = surfaces(cell)
    r = rng(cell, "path")

    # ---- stair doors of the two tall blocks on the slope: paths downhill
    for bid in ("w166205543", "w251489351"):
        b = D.by_id.get(bid)
        if b is None:
            continue
        cx, cy = b["centre"]
        for e in b.get("entrances") or []:
            x, y = _door(b, e)
            ox, oy = x - cx, y - cy
            Lo = math.hypot(ox, oy) or 1.0
            ox, oy = ox / Lo, oy / Lo
            a = (x + ox * 2.0, y + oy * 2.0)
            bpt = (x + ox * 16 + r.uniform(-3, 3), y + oy * 16 + r.uniform(-3, 3))
            _corridor(m, sf, lanes, hs, box, a, bpt, r, step=step)

    # ---- the little playground by Болярка: from the nearest pavement edge
    pg = sf.get("playground")
    if pg is not None:
        pave = _paved(sf)
        if pave is not None:
            c = pg.centroid
            q = nearest_points(c, pave)[1]
            _corridor(m, sf, lanes, hs, box, (q.x, q.y), (c.x, c.y), r, width=1.2, step=step)


def _garden(m, yd, lanes, hs, box, cx, cy, ang, r):
    """raised vegetable plot with rows, and a clothes line beside it"""
    ca, sa = math.cos(ang), math.sin(ang)

    def P(u, v):
        return (cx + u * ca - v * sa, cy + u * sa + v * ca)

    plot = Polygon([P(-GARDEN_L / 2, -GARDEN_W / 2), P(GARDEN_L / 2, -GARDEN_W / 2),
                    P(GARDEN_L / 2, GARDEN_W / 2), P(-GARDEN_L / 2, GARDEN_W / 2)])
    plot = plot.intersection(yd).difference(lanes).difference(hs).intersection(box)
    if plot.is_empty or plot.area < 8:
        return
    m.drape("soil", plot, PLOT_DZ, 1.0)
    for i in range(3):
        v = -GARDEN_W / 2 + (i + 0.5) * GARDEN_W / 3
        q = Polygon([P(-GARDEN_L / 2 + 0.3, v - 0.16), P(GARDEN_L / 2 - 0.3, v - 0.16),
                     P(GARDEN_L / 2 - 0.3, v + 0.16), P(-GARDEN_L / 2 + 0.3, v + 0.16)])
        q = q.intersection(yd).difference(lanes).difference(hs).intersection(box)
        if not q.is_empty and q.area > 0.5:
            m.drape("grass", q, ROW_DZ, 1.0, color="#54683f")
    if r.random() < 0.8:
        v0 = GARDEN_W / 2 + 1.2
        p0, p1 = P(-1.5, v0), P(1.5, v0)
        if not all(yd.contains(Point(p)) for p in (p0, p1)):
            return
        if roads.in_lane(*p0, 0.5) or roads.in_lane(*p1, 0.5):
            return
        z0, z1 = ground(*p0), ground(*p1)
        for (x, y), z in ((p0, z0), (p1, z1)):
            m.tube("wood", [(x, y, z + 0.02), (x, y, z + LINE_H)], 0.045, 5, color="#6b4a33")
        n = 6
        wire = [(p0[0] + (p1[0] - p0[0]) * t / n, p0[1] + (p1[1] - p0[1]) * t / n,
                 z0 + (z1 - z0) * t / n + LINE_H - 0.07 - SAG * math.sin(math.pi * t / n)) for t in range(n + 1)]
        m.tube("metal", wire, 0.011, 4, color="#9a9a94")
        for k in range(3):
            if r.random() < 0.45:
                continue
            t = r.uniform(0.15, 0.75)
            i = min(int(t * n), n - 1)
            x, y, z = wire[i]
            h = r.uniform(0.7, 1.1)
            ax, ay = (p1[0] - p0[0]) / 3.0, (p1[1] - p0[1]) / 3.0
            m.quad("fabric", (x - ax / 2, y - ay / 2, z), (x + ax / 2, y + ay / 2, z),
                   (x + ax / 2, y + ay / 2, z - h), (x - ax / 2, y - ay / 2, z - h),
                   color=r.choice(LAUNDRY))


def _house_yards(cell, m, lanes, hs, box):
    sf = surfaces(cell)
    yard = sf.get("yard")
    if yard is None:
        return
    geoms = yard.geoms if yard.geom_type.startswith("Multi") else [yard]
    for b in D.buildings:
        if b["cell"] != cell or b["kind"] not in ("house", "detached", "semidetached_house", "bungalow"):
            continue
        if b["levels"] > 3 or b["area"] > 260 or (b.get("year_est") or 2000) >= 1995:
            continue
        r = rng(b["id"], "garden")
        if r.random() < 0.4:
            continue
        poly = b.poly()
        near = [q for q in geoms if q.intersects(poly.buffer(6)) and q.area > 35]
        if not near:
            continue
        yd = max(near, key=lambda q: q.intersection(poly.buffer(8)).area)
        c = yd.centroid
        hx, hy = poly.centroid.x, poly.centroid.y
        dx, dy = c.x - hx, c.y - hy
        L = math.hypot(dx, dy)
        if L < 3:
            continue
        cx, cy = hx + dx / L * (L * 0.62), hy + dy / L * (L * 0.62)
        if not yd.buffer(-0.6).covers(Point(cx, cy)):
            continue
        R = b["ring"]
        e = max(range(len(R)), key=lambda i: math.dist(R[i], R[(i + 1) % len(R)]))
        ang = math.atan2(R[(e + 1) % len(R)][1] - R[e][1], R[(e + 1) % len(R)][0] - R[e][0])
        _garden(m, yd, lanes, hs, box, cx, cy, ang, r)


def build(cell, m, lod):
    box = cell_box(cell).buffer(-1.5)
    lanes = _lanes()
    hs = _no_buildings(cell)
    _paths(cell, m, PATH_STEP if lod == 0 else 4.0, lanes, hs, box)
    if lod == 0:
        _house_yards(cell, m, lanes, hs, box)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "props")
    out = []
    pave = _paved(sf)
    yard = sf.get("yard")

    # ---- benches under the trees along the slope paths
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    r.shuffle(trees)
    n = 0
    for p in trees:
        if n >= 5:
            break
        x, y = p["x"], p["y"]
        if pave is None or not _near(pave, Point(x, y), 8.0):
            continue
        if not any(sf.get(k) is not None and sf[k].contains(Point(x, y)) for k in ("yard", "grass", "wood")):
            continue
        if roads.in_lane(x, y, 0.4):
            continue
        q = nearest_points(Point(x, y), pave)[1]
        bx, by = x + 1.1, y + 0.5
        out.append(("furniture/bench", bx, by, ground(bx, by) + 0.06,
                    math.degrees(math.atan2(q.y - y, q.x - x)), 1.0))
        n += 1

    # ---- bin and a container by the stair doors below бл. 43А
    b = D.by_id.get("w251489351")
    if b is not None and b.get("entrances"):
        x, y = _door(b, b["entrances"][0])
        cx, cy = b["centre"]
        ox, oy = x - cx, y - cy
        Lo = math.hypot(ox, oy) or 1.0
        x, y = x + ox / Lo * 2.5, y + oy / Lo * 2.5
        if yard is not None and yard.contains(Point(x, y)) and not roads.in_lane(x, y, 0.4) \
                and not _no_buildings(cell).contains(Point(x, y)):
            out.append(("furniture/bin_steel", x, y, ground(x, y) + 0.06, r.uniform(0, 360), 1.0))
            cx2, cy2 = x - 4.0, y + 1.0
            if not roads.in_lane(cx2, cy2, 0.6) and not roads.prop_blocks_lane("furniture/container", cx2, cy2, 8, 1) \
                    and not _no_buildings(cell).contains(Point(cx2, cy2)):
                out.append(("furniture/container", cx2, cy2, ground(cx2, cy2) + 0.06, 8.0, 1.0))

    # ---- a bin at the little playground
    pg = sf.get("playground")
    if pg is not None:
        c = pg.centroid
        x, y = c.x - 3.5, c.y - 1.0
        if not roads.in_lane(x, y, 0.3):
            out.append(("furniture/bin_steel", x, y, ground(x, y) + 0.06, 30.0, 1.0))

    return out